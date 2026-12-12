<#
Overnight loop: one Claude session works on work/goal.md on its own branch.
When it reports DONE, real builds and a fresh read-only verifier check it. After a pass, the verifier's session is
resumed as a reviewer whose architecture and performance flags go to the owner without failing the work.
Passing work advances local integration. Nothing ever touches main.
Stops on: verified, blocked, budget, time, or round limit.
The agent is not told its budget. No round may cross the soft limit (SoftUsd); once agent spend reaches it, it gets
one wrap-up round with the rest of MaxUsd to commit and write a handoff, and the run then ends as 'budget' unless the
agent reports DONE and passes verification. MaxUsd covers the agent only; each verifier and reviewer call has its own
budget on top (VerifierMaxUsd, ReviewerMaxUsd).

Run:        .\scripts\overnight\run.ps1
Hard goal:  .\scripts\overnight\run.ps1 -Model opus
From chat:  .\scripts\overnight\run.ps1 -ContinueSession <session-id>
Push too:   .\scripts\overnight\run.ps1 -Push
#>
param(
    [string]$GoalFile,
    [guid]$ContinueSession,
    [string]$Model = 'sonnet',
    [double]$Hours = 8,
    [int]$MaxRounds = 12,
    [int]$MaxTurnsPerRound = 150,
    [double]$MaxUsd = 12,
    # Soft limit: once the agent has spent this much, the agent gets one wrap-up round with the rest of MaxUsd.
    # If MaxUsd is below SoftUsd + 0.5, the soft limit falls back to two thirds of MaxUsd so it stays below the cap.
    [double]$SoftUsd = 10,
    [double]$VerifierMaxUsd = 1,
    [int]$RetryMinutes = 15,
    [int]$MaxFailures = 12,
    [string]$RunDir,
    [string]$CheckScript = (Join-Path $PSScriptRoot 'check.ps1'),
    [string]$ClaudeExe = 'claude',
    [string]$ClaudePrefix = '',
    [string]$Target = 'integration',
    [string]$Lane = '',
    [switch]$Push
)

# --- Constants ---
$Integration = "refs/heads/$Target"
# Blocked up front by agent-settings.json. Rechecked here because shell subprocesses can bypass deny rules.
$Protected = 'AGENTS.md', 'CLAUDE.md', '.claude/', '.github/', 'scripts/overnight/', '.gitignore', 'GameResources/'
$AgentSchema = '{"type":"object","properties":{"status":{"type":"string","enum":["CONTINUE","DONE","BLOCKED"]},"summary":{"type":"string"},"questions":{"type":"array","items":{"type":"string"}},"oversights":{"type":"array","items":{"type":"string"}}},"required":["status","summary"]}'
# The reviewer resumes the verifier's session with the same schema, so the cached prefix still matches.
$VerifierSchema = '{"type":"object","properties":{"verdict":{"type":"string","enum":["PASS","FAIL"]},"problems":{"type":"string"},"owner_flags":{"type":"array","items":{"type":"string"}}},"required":["verdict","problems"]}'
$ReviewerMaxUsd = 0.5
$MaxDiffChars = 60000
$UnityArtifacts = @('daggerfall-unity-master/Assets/AddressableAssetsData/Windows/addressables_content_state.bin')

# --- Helpers ---
function RepoGit {
    $Dir = [string]$args[0]
    [string[]]$GitArgs = @($args | Select-Object -Skip 1)
    $previous = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    $output = & git -C $Dir -c core.quotepath=off @GitArgs 2>$null
    $code = $LASTEXITCODE; $ErrorActionPreference = $previous
    if ($code -ne 0) { throw "git $($GitArgs -join ' ') failed ($code)" }
    $output
}

function Write-Text([string]$Path, [string]$Text) {
    [IO.File]::WriteAllText($Path, $Text, (New-Object Text.UTF8Encoding($false)))
}

# Each child runs in a Windows job and inherits only its log files. When it is done, what it left behind (such as a
# test game) is closed, except build helpers meant to stay open. Leftover games otherwise kept lanes from finishing.
. (Join-Path $PSScriptRoot 'lane_job.ps1')

function Invoke-Logged([string]$Exe, [string]$ArgLine, [string]$InputText, [string]$Log) {
    $in = "$Log.in"; Write-Text $in $InputText
    $child = Start-LaneChild $Exe $ArgLine $Worktree $in $Log "$Log.err"
    $p = $child.Process; $job = $child.Job
    try {
        $ms = [Math]::Max(60000, [int][Math]::Min(2147483000, ($Deadline - (Get-Date)).TotalMilliseconds))
        if (-not $p.WaitForExit($ms)) {
            # With a job, end only the child; Stop-LaneJob below closes the rest and keeps build helpers.
            if ($job -eq [IntPtr]::Zero) { & taskkill.exe /PID $p.Id /T /F 2>$null | Out-Null }
            else { try { $p.Kill() } catch { }; $null = $p.WaitForExit(10000) }
            return -1
        }
        $p.WaitForExit(); $p.ExitCode
    }
    finally {
        $ended = @(Stop-LaneJob $job)
        if ($ended.Count) { Write-Host "Closed what $(Split-Path $Log -Leaf) left running: $($ended -join ', ')" }
    }
}

function Read-Result([string]$Log) {
    try { Get-Content $Log -Raw -ErrorAction Stop | ConvertFrom-Json } catch { $null }
}

function Get-SchemaArg([string]$Schema) { "--json-schema `"$($Schema.Replace('"', '\"'))`"" }

function Get-Spent { $script:PriorSessionUsd + $script:SessionUsd + $script:VerifierUsd }
# The agent's own spend. MaxUsd and the soft limit apply to this; the verifier and reviewer have their own budgets.
function Get-AgentSpent { $script:PriorSessionUsd + $script:SessionUsd }

# Paths a save commit never takes when they are new (untracked): logs, build output, caches, binaries.
$SaveDenyPath = '(^|/)(Logs?|Builds?|Library|Temp|obj|bin|\.vs|node_modules|__pycache__|UserSettings|MemoryCaptures)/', '\.(log|tmp|pdb|ilk|obj|exe|dll|pyc|ulf|dmp|zip|7z|rar|bak)$'
# Text that marks a file as holding machine or license details. Checked on every line a save would add.
$SaveDenyContent = '\[Licensing', 'Machine ?Bindings?', 'Entitlement', '\.ulf\b', '(?i)[A-Z]:\\Users\\[^\\\s]+\\AppData'
$SaveMaxBytes = 5MB

# Decides which of the staged changes a save commit may keep. Returns objects with Path and Reason for those it
# must leave out. Modified and deleted tracked files are only checked for content; new files also for path and size.
function Get-SaveRejects([string]$Dir) {
    $rejects = @(); $keptNew = @{}; $newMeta = @()
    foreach ($line in @(RepoGit $Dir diff --cached --name-status --no-renames)) {
        $status, $path = $line -split "`t", 2
        if (-not $path -or $status -eq 'D') { continue }
        $isNew = $status -eq 'A'
        $reason = $null
        if ($isNew) {
            $base = $path -replace '\.meta$', ''
            foreach ($rx in $SaveDenyPath) { if ($base -match $rx) { $reason = 'log, build output or cache path'; break } }
            $full = Join-Path $Dir $path
            if (-not $reason -and (Test-Path -LiteralPath $full -PathType Leaf) -and (Get-Item -LiteralPath $full).Length -gt $SaveMaxBytes) { $reason = 'over 5 MB' }
        }
        if (-not $reason) {
            $added = @(RepoGit $Dir diff --cached -U0 --no-color -- $path | Where-Object { $_ -match '^\+(?!\+\+)' })
            foreach ($rx in $SaveDenyContent) { if ($added | Where-Object { $_ -match $rx }) { $reason = 'looks like machine or license details'; break } }
        }
        if ($reason) { $rejects += [pscustomobject]@{ Path = $path; Reason = $reason } }
        elseif ($isNew -and $path -like '*.meta') { $newMeta += $path }
        elseif ($isNew) { $keptNew[$path] = $true }
    }
    # A new .meta file is kept only with the thing it describes: its file, or at least one kept file in its folder.
    foreach ($m in $newMeta) {
        $target = $m -replace '\.meta$', ''
        $keep = $keptNew.ContainsKey($target) -or (Test-Path -LiteralPath (Join-Path $Dir $target) -PathType Leaf) -and -not ($rejects.Path -contains $target)
        if (-not $keep -and (Test-Path -LiteralPath (Join-Path $Dir $target) -PathType Container)) {
            $keep = [bool]($keptNew.Keys | Where-Object { $_.StartsWith("$target/") })
        }
        if (-not $keep) { $rejects += [pscustomobject]@{ Path = $m; Reason = 'metadata for something left out' } }
    }
    $rejects
}

function Save-Work {
    # Every Unity build rewrites these files, so they must never ride along in an automatic commit.
    foreach ($artifact in $UnityArtifacts) {
        if (RepoGit $Worktree status --porcelain -- $artifact) {
            RepoGit $Worktree restore --source=HEAD --staged --worktree -- $artifact | Out-Null
        }
    }
    if (RepoGit $Worktree status --porcelain) {
        RepoGit $Worktree add -A | Out-Null
        # The agent's real work is kept, including new files; logs, build output and anything that looks like
        # machine or license details stay out of the commit. What is left out is named in the lane log.
        $rejects = @(Get-SaveRejects $Worktree)
        foreach ($r in $rejects) {
            RepoGit $Worktree reset -q HEAD -- $r.Path | Out-Null
            Write-Host "Save left out $($r.Path) ($($r.Reason))."
        }
        # Line-ending-only changes can disappear when staged, and an empty commit would stop the run.
        if (RepoGit $Worktree diff --cached --name-only) {
            RepoGit $Worktree commit -q -m "overnight: save work in progress" | Out-Null
        }
    }
}

# Collects raw agent reports in the main checkout for the note taker (take_notes.ps1), one new file per round,
# <run>-r<round>-<lane>.md, so a filed report is never rewritten. An item already reported this run is skipped.
function Add-AgentReports($Items, $Kind) {
    $new = @($Items | ForEach-Object { ([string]$_ -replace '\s+', ' ').Trim() } | Where-Object { $_ -and -not $script:Reported.ContainsKey("$Kind|$_") })
    if (-not $new.Count) { return }
    $file = Join-Path $ReportsDir ("$Stamp-r$round" + $(if ($Lane) { "-$Lane" }) + '.md')
    $lines = @()
    if (-not (Test-Path -LiteralPath $file)) { $lines += "# Agent reports from run $Stamp round $round ($(Split-Path $GoalFile -Leaf))", '' }
    foreach ($q in $new) { $script:Reported["$Kind|$q"] = $true; $lines += "- [$Stamp] [$Kind] $q" }
    New-Item -ItemType Directory -Force $ReportsDir | Out-Null
    [IO.File]::AppendAllText($file, (($lines -join "`n") + "`n"), (New-Object Text.UTF8Encoding($false)))
}

# Stats cover the worker agent and its subagents, not the verifier or reviewer. A failed read leaves blanks.
function Get-RunStats {
    $blank = @{ PeakContext = ''; CacheReadTokens = ''; OutputTokens = ''; Messages = ''; ToolOutputChars = '' }
    try {
        $since = $StartedAt.ToUniversalTime().ToString('o')
        $text = & python -I (Join-Path $PSScriptRoot 'run_stats.py') --since $since @($SessionIds) 2>$null
        if ($LASTEXITCODE -ne 0) { return $blank }
        $parsed = $text | ConvertFrom-Json
        foreach ($name in @($blank.Keys)) { $blank[$name] = $parsed.$name }
    }
    catch { Write-Warning "Could not read run stats: $($_.Exception.Message)" }
    $blank
}

# Export-Csv -Append rejects rows when the header is older, so add missing columns first. Old rows stay blank there.
function Add-MetricColumns([string]$Path, [string[]]$Columns) {
    if (-not (Test-Path -LiteralPath $Path)) { return }
    $stream = [IO.File]::Open($Path, 'Open', 'ReadWrite', 'None')
    try {
        $reader = New-Object IO.StreamReader($stream, [Text.Encoding]::UTF8, $true, 4096, $true)
        $text = $reader.ReadToEnd(); $reader.Dispose()
        $lines = @($text -split "`r?`n" | Where-Object { $_ })
        if (-not $lines.Count) { return }
        $existing = @(($lines[0] | ConvertFrom-Csv -Header (1..200)).PSObject.Properties.Value | Where-Object { $_ })
        $missing = @($Columns | Where-Object { $existing -notcontains $_ })
        if (-not $missing.Count) { return }
        $lines[0] += ($missing | ForEach-Object { ",`"$_`"" }) -join ''
        $padding = ',' * $missing.Count
        for ($i = 1; $i -lt $lines.Count; $i++) { $lines[$i] += $padding }
        $bytes = (New-Object Text.UTF8Encoding($true)).GetPreamble() + [Text.Encoding]::UTF8.GetBytes(($lines -join "`r`n") + "`r`n")
        $stream.SetLength(0); $stream.Write($bytes, 0, $bytes.Length)
    }
    finally { $stream.Dispose() }
}

# --- Verification: protected paths, real build, independent verifier ---
# Returns $null when verified, otherwise feedback for the agent.
function Test-Work([string]$Tag) {
    $changed = @(RepoGit $Worktree diff --name-only --no-renames $Base HEAD)
    if ($changed.Count -eq 0) { return 'You reported DONE, but the branch has no changes.' }
    $bad = @($changed | Where-Object { $f = $_; $Protected | Where-Object { $f -eq $_ -or ($_.EndsWith('/') -and $f.StartsWith($_, 'OrdinalIgnoreCase')) } })
    if ($bad.Count) { return "Undo your changes to these protected paths: $($bad -join ', ')" }

    $checkCode = Invoke-Logged 'powershell.exe' "-NoProfile -ExecutionPolicy Bypass -File `"$CheckScript`" -Worktree `"$Worktree`" -Base $Base" '' "$Tag-check.log"
    $checkTail = (Get-Content "$Tag-check.log", "$Tag-check.log.err" -Tail 30 -ErrorAction SilentlyContinue) -join "`n"
    if ($checkCode -ne 0) { $script:CheckFails++; return "The build and startup check failed with exit code $checkCode.`n$checkTail" }
    Save-Work

    # Give the verifier the diff, but not the author's reasoning.
    $head = RepoGit $Worktree rev-parse HEAD
    $diff = (RepoGit $Worktree diff --no-color $Base HEAD) -join "`n"
    if ($diff.Length -gt $MaxDiffChars) { $diff = $diff.Substring(0, $MaxDiffChars) + "`n[Diff truncated. Read the changed files for the rest.]" }
    $stat = (RepoGit $Worktree diff --stat $Base HEAD) -join "`n"
    $prompt = $VerifierPrompt.Replace('{{GOAL}}', $Goal).Replace('{{COMMITS}}', ((RepoGit $Worktree log --oneline "${Base}..HEAD") -join "`n")).Replace('{{STAT}}', $stat).Replace('{{DIFF}}', $diff).Replace('{{CHECK}}', $checkTail)
    $budget = $VerifierMaxUsd.ToString('0.####', [Globalization.CultureInfo]::InvariantCulture)
    $verifierArgs = "--setting-sources project --strict-mcp-config --model sonnet --tools Read,Grep,Glob --permission-mode dontAsk --allowedTools Read,Grep,Glob --output-format json $(Get-SchemaArg $VerifierSchema)"
    $line = ("$ClaudePrefix -p $verifierArgs --max-turns 40 --max-budget-usd $budget").Trim()
    $code = Invoke-Logged $ClaudeExe $line $prompt "$Tag-verifier.log"
    $result = Read-Result "$Tag-verifier.log"
    if ($result) { $script:VerifierUsd += [double]$result.total_cost_usd }
    if ((RepoGit $Worktree rev-parse HEAD) -ne $head -or (RepoGit $Worktree status --porcelain)) { throw 'The verifier changed the worktree.' }
    if ($code -ne 0 -or -not $result.structured_output) { return 'The verifier could not finish. Confirm your work is still complete, then report DONE again.' }
    if ($result.structured_output.verdict -eq 'PASS') {
        Invoke-Review $Tag $result $verifierArgs $head
        return $null
    }
    $script:VerifierFails++
    "An independent verifier rejected this work:`n$($result.structured_output.problems)"
}

# After a PASS, the verifier's session is resumed as a reviewer, reusing its cached reading. Its flags go to the owner
# and never fail the work, so any problem here is only a warning.
function Invoke-Review([string]$Tag, $Verified, [string]$VerifierArgs, [string]$Head) {
    try {
        if (-not $Verified.session_id) { Write-Warning 'No verifier session to review from.'; return }
        $spent = [double]$Verified.total_cost_usd
        $cap = $ReviewerMaxUsd
        # Budgets may count the whole resumed session, so the cap includes what the verifier spent.
        $budget = ($spent + $cap).ToString('0.####', [Globalization.CultureInfo]::InvariantCulture)
        $line = ("$ClaudePrefix -p $VerifierArgs --resume $($Verified.session_id) --max-turns 15 --max-budget-usd $budget").Trim()
        $code = Invoke-Logged $ClaudeExe $line $ReviewerPrompt "$Tag-review.log"
        $review = Read-Result "$Tag-review.log"
        if ($review) { $script:VerifierUsd += [Math]::Max(0, [double]$review.total_cost_usd - $spent) }
        if ((RepoGit $Worktree rev-parse HEAD) -ne $Head -or (RepoGit $Worktree status --porcelain)) { throw 'The reviewer changed the worktree.' }
        if ($code -ne 0 -or -not $review.structured_output) { Write-Warning "The review did not finish (exit $code)."; return }
        $script:ReviewFlags = @($review.structured_output.owner_flags | Where-Object { $_ })
        Add-AgentReports $script:ReviewFlags 'review'
    }
    catch {
        if ($_.Exception.Message -like '*changed the worktree*') { throw }
        Write-Warning "Review skipped: $($_.Exception.Message)"
    }
}

# --- Setup: paths, tools, branch, and persistent worktree ---
$Repo = RepoGit $PSScriptRoot rev-parse --show-toplevel
if (-not $GoalFile) { $GoalFile = Join-Path $Repo 'work\goal.md' }
if (-not (Test-Path $GoalFile)) { throw "Write the goal in $GoalFile first." }
if (-not $RunDir) { $RunDir = Join-Path (Split-Path $Repo -Parent) ((Split-Path $Repo -Leaf) + '-loop') }
$Worktree = Join-Path $RunDir 'worktree'
$Stamp = Get-Date -Format yyyyMMdd-HHmmss
$Branch = if ($Lane) { "agent/$Lane-$Stamp" } else { "agent/$Stamp" }
$Logs = Join-Path $RunDir "logs\$Stamp"
$Settings = Join-Path $PSScriptRoot 'agent-settings.json'
# Agents leave their one-click demos here, outside the repo, because demos contain files derived from game data.
$ReviewDir = Join-Path (Split-Path $Repo -Parent) ((Split-Path $Repo -Leaf) + '-loop\review')
New-Item -ItemType Directory -Force $ReviewDir | Out-Null
# Agents need the game data and shared engine builds for real tests. agent-settings.json denies edits to both.
$GameDataDir = Join-Path $Repo 'GameResources'
$GameModsDir = Join-Path $Repo 'GameMods'
$SharedBuildDir = Join-Path (Split-Path $Repo -Parent) ((Split-Path $Repo -Leaf) + '-build')
$StartedAt = Get-Date
$Deadline = $StartedAt.AddHours($Hours)

$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vsPath = if (Test-Path $vswhere) { & $vswhere -latest -property installationPath }
$toolDirs = @("$vsPath\MSBuild\Current\Bin", "$vsPath\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin", "$env:ProgramFiles\Unity\Hub\Editor\2019.4.41f2\Editor", "$env:LOCALAPPDATA\Programs\Python\Python313", "$RunDir\DoomDaggerfall-build\uzdoom\Release") | Where-Object { Test-Path $_ }
$env:Path = (@($toolDirs) + $env:Path) -join ';'
$env:GIT_TERMINAL_PROMPT = '0'; $env:GCM_INTERACTIVE = 'never'

$Base = RepoGit $Repo rev-parse --verify $Integration
if (@(RepoGit $Repo worktree list --porcelain | Where-Object { $_ -eq "branch $Integration" }).Count) { throw 'Switch away from integration before running.' }
New-Item -ItemType Directory -Force $Logs | Out-Null
RepoGit $Repo worktree prune | Out-Null
# Kept between runs so Unity and CMake can reuse their caches.
if (-not (Test-Path $Worktree)) { RepoGit $Repo worktree add -q --detach $Worktree $Base | Out-Null }
# The Unity CLI build rewrites this tracked file and adds StreamingAssets/aa; both are build output, so undo them.
RepoGit $Worktree checkout -- daggerfall-unity-master/Assets/AddressableAssetsData/Windows/addressables_content_state.bin 2>$null | Out-Null
foreach ($p in 'daggerfall-unity-master/Assets/StreamingAssets/aa', 'daggerfall-unity-master/Assets/StreamingAssets/aa.meta') {
    $full = Join-Path $Worktree $p
    if ((Test-Path $full) -and -not (RepoGit $Worktree ls-files -- $p)) { Remove-Item -Recurse -Force $full }
}
if (RepoGit $Worktree status --porcelain) { throw "$Worktree has uncommitted changes. Review them first." }
RepoGit $Worktree switch -q -c $Branch $Base | Out-Null

$Goal = [IO.File]::ReadAllText($GoalFile)
$QuestionsFile = Join-Path $Repo 'work\questions.md'
# One file per run and round (Add-AgentReports). The note taker moves each to triaged\ once filed.
$ReportsDir = Join-Path $Repo 'work\agent-reports'
$Reported = @{}
# Only triaged questions. Untriaged reports stay out of the prompt to keep it small; triage removes duplicates.
$OpenQuestions = if (Test-Path $QuestionsFile) { [IO.File]::ReadAllText($QuestionsFile) } else { '' }
if (-not $OpenQuestions) { $OpenQuestions = 'None.' }
$VerifierPrompt = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'verifier.md'))
$ReviewerPrompt = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'reviewer.md'))
$ReviewFlags = @()
$FirstPrompt = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'agent.md')).Replace('{{GOAL}}', $Goal).Replace('{{NOTES}}', "work/notes/$Stamp.md").Replace('{{QUESTIONS}}', $OpenQuestions)
if ($ContinueSession) {
    $FirstPrompt = "You are continuing from the planning conversation above, now as an unattended run in a separate checkout on branch $Branch. Use the decisions from that conversation, and use paths relative to the current directory.`n`n$FirstPrompt"
}
$ContinuePrompt = 'Continue working toward the goal. Check your notes and git log if you need to reorient.'
$SoftLimit = if ($MaxUsd -ge $SoftUsd + 0.5) { $SoftUsd } else { $MaxUsd * 2 / 3 }
$WrapUpPrompt = "You are near your budget limit. Finish or cleanly stop your current step, commit on branch $Branch with a descriptive message, and add a short progress update to work/notes/$Stamp.md: what is done and verified (with the command), what is not done, and what the next step is. Keep it brief. Then stop and report."

# --- Main loop: run the same session until a stop condition ---
$session = [guid]::NewGuid().ToString(); $started = $false
$next = $FirstPrompt; $round = 0; $failures = 0
$PriorSessionUsd = 0.0; $SessionUsd = 0.0; $VerifierUsd = 0.0
$Turns = 0; $Denials = 0; $CheckFails = 0; $VerifierFails = 0; $Verifications = 0
$SessionIds = @($session)
$result = 'limit'; $outcome = 'Stopped at the time or round limit.'; $exitCode = 1
# Set when a round is cut off at the soft limit, so a cost just under it cannot start another tiny round.
$softHit = $false
$wrapUpOutcome = "Stopped at the `$$([Math]::Round($SoftLimit, 2)) soft budget after a wrap-up round. The handoff is in work/notes/$Stamp.md."

try {
    while ($round -lt $MaxRounds -and (Get-Date) -lt $Deadline) {
        $spentNow = Get-AgentSpent
        $remaining = $MaxUsd - $spentNow
        if ($remaining -le 0) { $result = 'budget'; $outcome = "Stopped at the `$$MaxUsd budget."; break }
        # Normal rounds stop at the soft limit. Past it, one wrap-up round gets the rest of the hard budget.
        $wrapUp = $started -and ($softHit -or $spentNow -ge $SoftLimit)
        $cap = if ($wrapUp -or $spentNow -ge $SoftLimit) { $remaining } else { [Math]::Min($remaining, $SoftLimit - $spentNow) }
        # Built per round, so a retry after an outage does not add the wrap-up text twice.
        $prompt = if (-not $wrapUp) { $next } elseif ($next -eq $ContinuePrompt) { $WrapUpPrompt } else { "$next`n`n$WrapUpPrompt" }
        $round++
        $tag = Join-Path $Logs "round-$round"
        # Forking leaves the owner's planning chat untouched.
        $resume = if ($started) { "--resume $session" } elseif ($ContinueSession) { "--resume $ContinueSession --fork-session" } else { "--session-id $session" }
        $budget = $cap.ToString('0.####', [Globalization.CultureInfo]::InvariantCulture)
        Write-Output "[round $round] $Model, `$$($remaining.ToString('0.####', [Globalization.CultureInfo]::InvariantCulture)) left, round cap `$$budget$(if ($wrapUp) { ' (wrap-up)' })"
        $line = ("$ClaudePrefix -p --setting-sources project --strict-mcp-config --model $Model --permission-mode acceptEdits --settings `"$Settings`" --add-dir `"$ReviewDir`" --add-dir `"$GameDataDir`" --add-dir `"$GameModsDir`" --add-dir `"$SharedBuildDir`" $resume --max-turns $MaxTurnsPerRound --max-budget-usd $budget --output-format json $(Get-SchemaArg $AgentSchema)").Trim()
        $code = Invoke-Logged $ClaudeExe $line $prompt "$tag.log"
        Save-Work

        # total_cost_usd is cumulative across resumes of one session.
        $r = Read-Result "$tag.log"
        if ($r) {
            if ($r.session_id) { $session = $r.session_id; $SessionIds += $session }
            $SessionUsd = [double]$r.total_cost_usd
            $Turns += [int]$r.num_turns
            $Denials += @($r.permission_denials).Count
            Add-AgentReports $r.structured_output.questions 'question'
            Add-AgentReports $r.structured_output.oversights 'oversight'
        }

        # Limits exit nonzero too, so handle them before treating this as an outage.
        if ($r.subtype -eq 'error_max_budget_usd') {
            # Cut off at the soft limit: resume the same session with the wrap-up prompt instead of ending.
            if (-not $wrapUp -and $cap -lt $remaining) { $started = $true; $failures = 0; $softHit = $true; $next = $ContinuePrompt; continue }
            $result = 'budget'; $outcome = "Stopped at the `$$MaxUsd budget."; break
        }
        if ($r.subtype -eq 'error_max_turns') {
            if ($wrapUp) { $result = 'budget'; $outcome = $wrapUpOutcome; break }
            $started = $true; $failures = 0; $next = $ContinuePrompt; continue
        }

        if ($code -ne 0) {
            # Usually a usage limit or outage. Wait it out without counting a round.
            $round--; $failures++
            if ($failures -ge $MaxFailures) { $result = 'error'; $outcome = "Stopped after $failures failed Claude runs. Last exit code: $code."; break }
            if (-not $started) { $PriorSessionUsd += $SessionUsd; $SessionUsd = 0.0; $session = [guid]::NewGuid().ToString(); $SessionIds += $session; $next = $FirstPrompt }
            Write-Output "Claude exited with $code. Waiting $RetryMinutes minutes."
            $wait = [Math]::Min($RetryMinutes * 60, [Math]::Max(0, ($Deadline - (Get-Date)).TotalSeconds))
            Start-Sleep -Seconds ([int]$wait)
            continue
        }
        $started = $true; $failures = 0

        $status = $r.structured_output.status
        if ($status -eq 'BLOCKED') { $result = 'blocked'; $outcome = "The agent needs you: $($r.structured_output.summary)"; break }
        if ($status -ne 'DONE') {
            if ($wrapUp) { $result = 'budget'; $outcome = $wrapUpOutcome; break }
            $next = $ContinuePrompt; continue
        }

        Write-Output "[round $round] verifying"
        $Verifications++
        $feedback = Test-Work $tag
        if ($null -eq $feedback) {
            RepoGit $Repo update-ref $Integration (RepoGit $Worktree rev-parse HEAD) $Base | Out-Null
            if ($Push) { RepoGit $Repo push origin "${Integration}:${Integration}" | Out-Null }
            $result = 'verified'; $outcome = 'Verified and added to integration.'; $exitCode = 0
            break
        }
        if ($wrapUp) { $result = 'budget'; $outcome = "$wrapUpOutcome The verifier rejected the final DONE."; break }
        $next = "$feedback`n`nFix this, then report your status."
    }
}
catch { $result = 'error'; $outcome = "Stopped: $($_.Exception.Message)" }
finally { try { Save-Work } catch { Write-Warning 'Could not save final work.' } }
# Blocked cards and harness stops reach the manager through the note taker.
try {
    if ($result -eq 'blocked') { Add-AgentReports @($outcome) 'blocked' }
    elseif ($result -eq 'error') { Add-AgentReports @($outcome) 'harness' }
}
catch { Write-Warning "Could not write the final report line: $($_.Exception.Message)" }

# --- Morning report and run metrics ---
$commits = @(RepoGit $Worktree log --oneline "${Base}..$Branch")
$cost = [Math]::Round((Get-Spent), 4)
$minutes = [Math]::Round(((Get-Date) - $StartedAt).TotalMinutes, 1)
$harness = try { RepoGit $Repo rev-parse --short HEAD:scripts/overnight } catch { 'uncommitted' }
$stats = Get-RunStats
$metric = [pscustomobject]@{
    Run = $Stamp; Harness = $harness; Model = $Model; Result = $result; Rounds = $round; Turns = $Turns
    CostUsd = $cost; Minutes = $minutes; Commits = $commits.Count; Verifications = $Verifications
    CheckFails = $CheckFails; VerifierFails = $VerifierFails; Denials = $Denials; ReviewFlags = $ReviewFlags.Count
    PeakContext = $stats.PeakContext; CacheReadTokens = $stats.CacheReadTokens; OutputTokens = $stats.OutputTokens
    Messages = $stats.Messages; ToolOutputChars = $stats.ToolOutputChars
}
# The shared file can be locked, for example while it is open in a spreadsheet. Never lose the row.
$metricSaved = $false
foreach ($try in 1..12) {
    try {
        Add-MetricColumns (Join-Path $RunDir 'metrics.csv') @($metric.PSObject.Properties.Name)
        $metric | Export-Csv -LiteralPath (Join-Path $RunDir 'metrics.csv') -Append -NoTypeInformation -Encoding utf8 -ErrorAction Stop
        $metricSaved = $true; break
    }
    catch { Start-Sleep -Seconds 5 }
}
if (-not $metricSaved) {
    $metric | Export-Csv -LiteralPath (Join-Path $RunDir "metrics-$Stamp.csv") -NoTypeInformation -Encoding utf8
    Write-Warning "metrics.csv was locked. Saved this run to metrics-$Stamp.csv."
}

$report = Join-Path $RunDir 'report.md'
$openCount = @(Get-ChildItem -LiteralPath $ReportsDir -Filter '*.md' -File -ErrorAction SilentlyContinue | Get-Content | Where-Object { $_ -like '- *' }).Count
$entry = @("## Run $Stamp", "- Result: $outcome", "- Branch: $Branch ($($commits.Count) commits)", "- Rounds: $round, turns: $Turns, estimated cost: `$$cost, minutes: $minutes", "- Agent reports awaiting triage: $openCount (work/agent-reports/)", "- Notes: work/notes/$Stamp.md", "- Logs: $Logs")
if ($ReviewFlags.Count) { $entry += "- Review flags for the owner ($($ReviewFlags.Count)):"; $entry += @($ReviewFlags | ForEach-Object { "  - $(([string]$_ -replace '\s+', ' ').Trim())" }) }
$entry += ''
Add-Content -LiteralPath $report -Value $entry -Encoding utf8
$entry | Write-Output
exit $exitCode
