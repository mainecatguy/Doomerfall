# Shared by run.ps1 (Save-Work) and overnight.ps1 (Save-CrashedWork): commit a lane worktree's own work without
# logs, build output or machine/license details. Dot-source this file.

# New (untracked) files in these places are lane output, not work: logs, build output, caches, temp files.
# Matched case-sensitively so a source folder such as absl/log is not caught.
$SaveDenyPath = '(^|/)(Logs|Builds|Library|Temp|obj|\.vs|node_modules|__pycache__|UserSettings|MemoryCaptures)/', '\.(log|tmp|pyc|ulf|dmp|bak)$'
# Values that identify a machine or a Unity license (a full serial, a license file's developer data, machine binding
# values), not words about licensing. A hit means the file must not be committed, and the save fails loudly.
$SaveDenyContent = '\b[A-Z0-9]{2}(-[A-Z0-9]{4}){5}\b', '<DeveloperData\s+Value="[^"]{16,}', '<SerialHash\s+Value="[^"]{8,}', '(?i)machine\s*bindings?\s*[:=]\s*\S{16,}'
$SaveMaxBytes = 5MB

function Invoke-SaveGit {
    $Dir = [string]$args[0]
    [string[]]$GitArgs = @($args | Select-Object -Skip 1)
    $previous = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    $output = & git -C $Dir -c core.quotepath=off @GitArgs 2>$null
    $code = $LASTEXITCODE; $ErrorActionPreference = $previous
    if ($code -ne 0) { throw "git $($GitArgs -join ' ') failed ($code)" }
    $output
}

# Classifies the staged changes. Returns Move (untracked junk: leave out and move aside) and Block (content that
# identifies a machine or license: leave out and fail). Content is checked on every added line, tracked files included.
function Get-SaveRejects([string]$Dir) {
    $move = @(); $block = @(); $keptNew = @{}; $newMeta = @()
    foreach ($line in @(Invoke-SaveGit $Dir diff --cached --name-status --no-renames)) {
        $status, $path = $line -split "`t", 2
        if (-not $path -or $status -eq 'D') { continue }
        $isNew = $status -eq 'A'
        $added = @(Invoke-SaveGit $Dir diff --cached -U0 --no-color -- $path | Where-Object { $_ -cmatch '^\+(?!\+\+)' })
        $hit = $false
        foreach ($rx in $SaveDenyContent) { if ($added | Where-Object { $_ -cmatch $rx }) { $hit = $true; break } }
        if ($hit) { $block += [pscustomobject]@{ Path = $path; Reason = 'matches a machine or license identifier' }; continue }
        $reason = $null
        if ($isNew) {
            $base = $path -replace '\.meta$', ''
            foreach ($rx in $SaveDenyPath) { if ($base -cmatch $rx) { $reason = 'log, build output or cache'; break } }
            $full = Join-Path $Dir $path
            if (-not $reason -and (Test-Path -LiteralPath $full -PathType Leaf) -and (Get-Item -LiteralPath $full).Length -gt $SaveMaxBytes) { $reason = 'over 5 MB' }
        }
        if ($reason) { $move += [pscustomobject]@{ Path = $path; Reason = $reason } }
        elseif ($isNew -and $path -like '*.meta') { $newMeta += $path }
        elseif ($isNew) { $keptNew[$path] = $true }
    }
    # A new .meta file is kept only with the thing it describes: its file, or at least one kept file in its folder.
    $gone = @($move.Path) + @($block.Path)
    foreach ($m in $newMeta) {
        $target = $m -replace '\.meta$', ''
        $full = Join-Path $Dir $target
        $keep = $false
        if (Test-Path -LiteralPath $full -PathType Leaf) { $keep = -not ($gone -contains $target) }
        elseif (Test-Path -LiteralPath $full -PathType Container) { $keep = [bool]($keptNew.Keys | Where-Object { $_.StartsWith("$target/") }) }
        if (-not $keep) { $move += [pscustomobject]@{ Path = $m; Reason = 'metadata for something left out' } }
    }
    [pscustomobject]@{ Move = $move; Block = $block }
}

# Stages and commits the worktree's changes. Untracked files left out are moved (not deleted) into $Quarantine under
# their own relative path, so the worktree is clean afterwards and the files can still be found. If a file matches
# a machine or license identifier it is unstaged, left where it is, and this throws without committing anything.
function Save-LaneWork([string]$Dir, [string]$Quarantine, [string]$Message) {
    if (-not (Invoke-SaveGit $Dir status --porcelain)) { return }
    Invoke-SaveGit $Dir add -A | Out-Null
    $r = Get-SaveRejects $Dir
    foreach ($b in $r.Block) {
        Invoke-SaveGit $Dir reset -q HEAD -- $b.Path | Out-Null
        Write-Host "Save BLOCKED $($b.Path) ($($b.Reason))."
    }
    foreach ($m in $r.Move) {
        Invoke-SaveGit $Dir reset -q HEAD -- $m.Path | Out-Null
        $dest = Join-Path $Quarantine ($m.Path -replace '/', '\')
        New-Item -ItemType Directory -Force (Split-Path $dest) | Out-Null
        Move-Item -LiteralPath (Join-Path $Dir $m.Path) -Destination $dest -Force
        Write-Host "Save left out $($m.Path) ($($m.Reason)); moved to $dest."
    }
    if ($r.Block.Count) { throw "Save stopped: $($r.Block.Path -join ', ') matches a machine or license identifier. Nothing was committed." }
    # Line-ending-only changes can disappear when staged, and an empty commit would stop the run.
    if (Invoke-SaveGit $Dir diff --cached --name-only) { Invoke-SaveGit $Dir commit -q -m $Message | Out-Null }
}
