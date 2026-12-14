<#
Take-notes step, run by queue.ps1 after each card whatever its result, and by tracking.py finish once after each group of
merges. A Sonnet note taker files every report in work\agent-reports\ (questions, oversights, manager notes) and moves each
to triaged\. See take-notes.md. A merged-*.md file there is a group of merges: the changelog, features and documents are updated
too. Only the run finish starts (-Lane merge) takes those; a lane's run leaves them. They are written by Opus on low effort, checked by two Haikus (check-notes.md), and corrected by Sonnet (fix-notes.md).
One note taker at a time across lanes, under work\.take-notes.lock ("<pid> <ISO time>"). A lock held by a live process
younger than 40 minutes is waited for (polled every 15 s); otherwise it is taken over. Never throws: a failure is
logged and returned, so the lane carries on. Never builds or launches game programs.

Run by hand: .\scripts\overnight\take_notes.ps1 -Lane manual -RunDir D:\dev\DoomDaggerfall-loop
#>
param(
    [string]$Lane = 'manual',
    [Parameter(Mandatory)][string]$RunDir,
    [string]$WorkDir,                # default: <main checkout>\work. Tests point it at a scratch copy.
    [double]$MaxUsd = $(if ($Lane -eq 'merge') { 3 } else { 1 }),
    [int]$TimeoutMinutes = $(if ($Lane -eq 'merge') { 18 } else { 10 }),
    [int]$LockStaleMinutes = 40,    # longer than every step's time limit together
    [int]$PollSeconds = 15,
    [string]$ClaudeExe = 'claude',
    [string]$ClaudePrefix = ''
)

$Culture = [Globalization.CultureInfo]::InvariantCulture
$Repo = ((& git -C $PSScriptRoot rev-parse --show-toplevel) -replace '/', '\')
if (-not $WorkDir) { $WorkDir = Join-Path $Repo 'work' }
$WorkDir = [IO.Path]::GetFullPath($WorkDir)
$Reports = Join-Path $WorkDir 'agent-reports'
$LockFile = Join-Path $WorkDir '.take-notes.lock'
$Stamp = Get-Date -Format yyyyMMdd-HHmmss
$LogDir = Join-Path $RunDir 'take-notes'
New-Item -ItemType Directory -Force $LogDir | Out-Null
$Log = Join-Path $LogDir "$Stamp-$Lane-$PID.log"
$StepLog = Join-Path $RunDir 'take-notes.log'
$Me = "$PID $((Get-Date).ToString('o'))"

function Write-Step([string]$Text) {
    $line = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') [$Lane] take-notes: $Text"
    try { Add-Content -LiteralPath $StepLog -Value $line -Encoding utf8 } catch { }
    Write-Output $line
}

function Get-Inbox {
    Get-ChildItem -LiteralPath $Reports -File -Filter '*.md' -ErrorAction SilentlyContinue |
        Where-Object { $Lane -eq 'merge' -or $_.Name -notlike 'merged-*' }
}

# Returns once this process holds the lock. Its only output is log lines.
function Enter-NotesLock {
    $misses = 0; $last = ''
    while ($true) {
        $script:Me = "$PID $((Get-Date).ToString('o'))"   # the lock's age counts from when it is taken
        try {
            $s = [IO.File]::Open($LockFile, 'CreateNew', 'Write', 'None')
            $b = [Text.Encoding]::ASCII.GetBytes($Me); $s.Write($b, 0, $b.Length); $s.Dispose()
            return
        }
        catch { }
        $text = try { [IO.File]::ReadAllText($LockFile).Trim() } catch { $null }
        if ($null -eq $text) {   # released between our two calls, or the lock cannot be made at all
            if (++$misses -ge 50) { throw "cannot create or read $LockFile" }
            Start-Sleep -Milliseconds 200; continue
        }
        $holder = 0; $since = [datetime]::MinValue
        $parts = $text -split '\s+', 2
        $okPid = [int]::TryParse($parts[0], [ref]$holder)
        $okTime = $parts.Count -eq 2 -and [datetime]::TryParse($parts[1], $Culture, [Globalization.DateTimeStyles]::RoundtripKind, [ref]$since)
        $alive = $okPid -and $holder -ne $PID -and [bool](Get-Process -Id $holder -ErrorAction SilentlyContinue)
        $young = $okTime -and ((Get-Date) - $since).TotalMinutes -lt $LockStaleMinutes
        if ($alive -and $young) {
            if ($text -ne $last) { Write-Step "waiting for pid $holder (lock from $($parts[1]))"; $last = $text }
            Start-Sleep -Seconds $PollSeconds
            continue
        }
        # Take over: overwrite, then confirm after a moment, in case another waiter took it over at the same time.
        Write-Step "taking over lock '$text' (alive=$alive, young=$young)"
        try { [IO.File]::WriteAllText($LockFile, $Me) } catch { Start-Sleep -Seconds 1; continue }
        Start-Sleep -Seconds 2
        $now = try { [IO.File]::ReadAllText($LockFile).Trim() } catch { '' }
        if ($now -eq $Me) { return }
    }
}

function Exit-NotesLock {
    try {
        $now = [IO.File]::ReadAllText($LockFile).Trim()
        if ($now -eq $Me) { Remove-Item -LiteralPath $LockFile -Force }
        else { Write-Step "lock no longer ours at release ('$now'), left in place" }
    }
    catch { }
}

# Starts claude on a prompt. Several can run at once.
function Start-Claude([string]$Name, [string]$Prompt, [string]$Model, [string]$Allowed, [double]$Usd) {
    $out = if ($Name) { $Log -replace '\.log$', "-$Name.log" } else { $Log }
    [IO.File]::WriteAllText("$out.in", $Prompt, (New-Object Text.UTF8Encoding($false)))
    $tools = if ($Allowed) { 'Read,Grep,Glob,Edit,PowerShell' } else { 'Read,Grep,Glob' }
    $all = if ($Allowed) { "Read,Grep,Glob,$Allowed" } else { $tools }
    $line = ("$ClaudePrefix -p --setting-sources project --strict-mcp-config --model $Model --tools $tools --permission-mode dontAsk --allowedTools `"$all`" --add-dir `"$WorkDir`" `"$LogDir`" --max-turns 80 --max-budget-usd $($Usd.ToString('0.####', $Culture)) --output-format json").Trim()
    @{ Name = $(if ($Name) { $Name } else { 'write' }); Out = $out; Child = Start-LaneChild $ClaudeExe $line $Repo "$out.in" $out "$out.err" }
}

# Waits for it and puts its answer in $Run.Said, or nothing if it did not finish properly. Its only output is log lines.
function Wait-Claude($Run, [int]$Minutes) {
    $p = $Run.Child.Process
    try {
        if (-not $p.WaitForExit($Minutes * 60000)) {
            try { $p.Kill() } catch { }; $null = $p.WaitForExit(10000)
            Write-Step "$($Run.Name): timed out after $Minutes minutes (log $($Run.Out))"; return
        }
        $p.WaitForExit(); $code = $p.ExitCode
    }
    finally { $null = @(Stop-LaneJob $Run.Child.Job) }
    $r = try { [IO.File]::ReadAllText($Run.Out) | ConvertFrom-Json } catch { $null }
    $cost = if ($r) { ([double]$r.total_cost_usd).ToString('0.00', $Culture) } else { '?' }
    $denied = if ($r) { @($r.permission_denials).Count } else { '?' }
    Write-Step "$($Run.Name): exit $code, `$$cost, denials $denied (log $($Run.Out))"
    if ($code -eq 0 -and $r -and -not $r.is_error -and $r.result) { $Run.Said = ([string]$r.result).Trim() }
}

# The files a note taker may change, copied so the checkers can be shown exactly what is new.
function Copy-Records([string]$To) {
    foreach ($f in 'CHANGELOG.md', 'manual.md', 'architecture.md', 'test-procedures.md') {
        if (Test-Path -LiteralPath (Join-Path $Repo $f)) { New-Item -ItemType Directory -Force $To | Out-Null; Copy-Item -LiteralPath (Join-Path $Repo $f) -Destination $To }
    }
    New-Item -ItemType Directory -Force (Join-Path $To 'work') | Out-Null
    foreach ($f in 'features.md', 'questions-unchecked.md', 'secretary-to-manager.md') {
        if (Test-Path -LiteralPath (Join-Path $WorkDir $f)) { Copy-Item -LiteralPath (Join-Path $WorkDir $f) -Destination (Join-Path $To 'work') }
    }
    foreach ($d in 'oversights', 'backlog') {
        New-Item -ItemType Directory -Force (Join-Path $To "work\$d") | Out-Null
        Get-ChildItem -LiteralPath (Join-Path $WorkDir $d) -File -Filter '*.md' -ErrorAction SilentlyContinue | Copy-Item -Destination (Join-Path $To "work\$d")
    }
}

$held = $false
$copies = $Log -replace '\.log$', '-records'
try {
    . (Join-Path $PSScriptRoot 'lane_job.ps1')
    if (-not @(Get-Inbox).Count) {
        Write-Step 'no reports to file'; return
    }
    Enter-NotesLock; $held = $true
    Write-Step "lock held ($Me)"
    # Recheck under the lock: the previous holder may have filed everything.
    if (-not @(Get-Inbox).Count) {
        Write-Step 'no reports left to file'; return
    }
    New-Item -ItemType Directory -Force (Join-Path $Reports 'triaged'), (Join-Path $WorkDir 'oversights') | Out-Null

    $fill = { param($file) [IO.File]::ReadAllText((Join-Path $PSScriptRoot $file)).
        Replace('{{REPORTS}}', $Reports).Replace('{{WORK}}', $WorkDir).
        Replace('{{DECISIONS}}', (Join-Path $Repo 'gamedesign\decisions.md')).Replace('{{REPO}}', $Repo).
        Replace('{{TODAY}}', (Get-Date -Format 'yyyy-MM-dd')).
        Replace('{{MERGES}}', $(if ($Lane -eq 'merge') { 'handle it last, as "A group of merges" below says' } else { 'another run handles it, so leave it where it is' })) }
    # Edits are confined to the work folder and the documents a merge can make stale; the shell may only list, read, append,
    # create folders and move files.
    $w = ($WorkDir -replace '\\', '/') -replace '^([A-Za-z]):', '//$1'
    $r = ($Repo -replace '\\', '/') -replace '^([A-Za-z]):', '//$1'
    $docs = ('CHANGELOG.md', 'manual.md', 'architecture.md', 'test-procedures.md' | ForEach-Object { "Edit($r/$_)" }) -join ','
    $edits = "Edit($w/**),$docs"
    $shell = 'PowerShell(Add-Content *),PowerShell(Move-Item *),PowerShell(Get-ChildItem *),PowerShell(Test-Path *),PowerShell(Get-Content *),PowerShell(Select-String *),PowerShell(New-Item *)'

    $merged = @(Get-Inbox | Where-Object { $_.Name -like 'merged-*' } | ForEach-Object Name)
    if ($merged) { Copy-Records "$copies\a" }
    $model = if ($merged) { 'opus --effort low' } else { 'sonnet' }
    $run = Start-Claude '' (& $fill 'take-notes.md') $model "$edits,$shell" $MaxUsd
    Wait-Claude $run $TimeoutMinutes
    $left = @(Get-Inbox).Count
    Write-Step "$left left in inbox: $(if ($run.Said) { $run.Said -replace '\s+', ' ' } else { '(no result)' })"
    if (-not $merged) { return }

    Copy-Records "$copies\b"
    $written = $Log -replace '\.log$', '-written.diff'
    # Through cmd, as git's exit code is 1 when there are changes. git writes the file itself, so its text stays UTF-8.
    $null = & cmd /c "cd /d `"$copies`" && git -c core.autocrlf=false -c core.safecrlf=false diff --no-index -U3 --output=`"$written`" a b 2>nul"
    if (-not (Test-Path -LiteralPath $written) -or -not (Get-Item -LiteralPath $written).Length) { Write-Step 'NOT CHECKED: nothing was written'; return }
    $where = ($merged | ForEach-Object { if (Test-Path -LiteralPath "$Reports\$_") { "$Reports\$_" } else { "$Reports\triaged\$_" } }) -join '`, `'

    $ask = (& $fill 'check-notes.md').Replace('{{WRITTEN}}', $written).Replace('{{MERGED}}', $where)
    # One of each: in trials medium effort found more of what was left out, and high effort was steadier on wrong facts.
    $runs = @((Start-Claude 'check1' $ask 'haiku --effort medium' '' 0.25), (Start-Claude 'check2' $ask 'haiku --effort high' '' 0.25))
    foreach ($run in $runs) { Wait-Claude $run 6 }
    $found = @($runs | ForEach-Object { if ($_.Said) { $_.Said } else { '(this checker failed)' } })
    $failed = @($runs | Where-Object { -not $_.Said }).Count
    if ($failed) { Write-Step "NOT CHECKED by $failed of 2 checkers" }
    if (-not @($found | Where-Object { $_ -match 'WRONG:' })) { if ($failed -lt 2) { Write-Step 'the checkers found no mistakes' }; return }

    $ask = (& $fill 'fix-notes.md').Replace('{{WRITTEN}}', $written).Replace('{{MERGED}}', $where).
        Replace('{{RULES}}', (Join-Path $PSScriptRoot 'take-notes.md')).Replace('{{CHECK1}}', $found[0]).Replace('{{CHECK2}}', $found[1])
    $run = Start-Claude 'fix' $ask 'sonnet --effort medium' $edits 1
    Wait-Claude $run 8
    Write-Step $(if ($run.Said) { "checked and corrected:`n$($run.Said)" } else { "NOT CORRECTED: the checkers' lists are in $($runs[0].Out) and $($runs[1].Out)" })
}
catch { Write-Step "failed: $($_.Exception.Message)" }
finally {
    Remove-Item -LiteralPath $copies -Recurse -Force -ErrorAction SilentlyContinue
    if ($held) { Exit-NotesLock }
}
