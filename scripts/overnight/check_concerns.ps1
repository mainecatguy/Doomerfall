<#
Checks the newest unchecked concerns in work\oversights\, run by queue.ps1 after each card. A Sonnet agent with
read-only tools compares each claim with the code (check-concerns.md); scripts\tracking\tracking.py then closes the fixed
and unreal ones and drafts a card for each confirmed one. Starts no agent when nothing is waiting. One at a time across
lanes: a second lane skips it. Never throws, so the lane carries on.

Run by hand: .\scripts\overnight\check_concerns.ps1 -Lane manual -RunDir D:\dev\DoomDaggerfall-loop
#>
param(
    [string]$Lane = 'manual',
    [Parameter(Mandatory)][string]$RunDir,
    [int]$Count = 5,
    [double]$MaxUsd = 1,
    [int]$TimeoutMinutes = 10,
    [string]$ClaudeExe = 'claude',
    [string]$ClaudePrefix = ''
)

$Culture = [Globalization.CultureInfo]::InvariantCulture
$Repo = ((& git -C $PSScriptRoot rev-parse --show-toplevel) -replace '/', '\')
$Tracking = Join-Path $Repo 'scripts\tracking\tracking.py'
$Work = Join-Path $Repo 'work'
$LogDir = Join-Path $RunDir 'check-concerns'
$Log = Join-Path $LogDir "$(Get-Date -Format yyyyMMdd-HHmmss)-$Lane-$PID.log"
$lock = $null
try {
    New-Item -ItemType Directory -Force $LogDir | Out-Null
    . (Join-Path $PSScriptRoot 'lane_job.ps1')
    # Held open for the whole run, so the system frees it if this process dies.
    try { $lock = [IO.File]::Open((Join-Path $Work '.check-concerns.lock'), 'OpenOrCreate', 'ReadWrite', 'None') }
    catch { 'another lane is checking'; return }

    $files = @(& python $Tracking concerns --next $Count)
    if ($LASTEXITCODE -ne 0) { 'tracking.py could not list the concerns'; return }
    $files = @($files | Where-Object { $_ })
    if (-not $files.Count) { 'nothing to check'; return }

    $utf8 = New-Object Text.UTF8Encoding($false)
    $features = [IO.File]::ReadAllLines((Join-Path $Work 'features.md')) | Where-Object { $_ -match '^### ' } |
        Select-Object -Unique | ForEach-Object { '- ' + $_.Substring(4) }
    $prompt = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'check-concerns.md')).Replace('{{WORK}}', $Work).
        Replace('{{FILES}}', (($files | ForEach-Object { "- $_" }) -join "`n")).Replace('{{FEATURES}}', ($features -join "`n"))
    $in = "$Log.in"; [IO.File]::WriteAllText($in, $prompt, $utf8)
    $schema = '{"type":"object","properties":{"verdicts":{"type":"array","items":{"type":"object","properties":{"file":{"type":"string"},"verdict":{"type":"string","enum":["fixed","not real","confirmed","unsure"]},"evidence":{"type":"string"},"title":{"type":"string"},"problem":{"type":"string"},"done_when":{"type":"string"},"feature":{"type":"string"}},"required":["file","verdict","evidence"]}}},"required":["verdicts"]}'.Replace('"', '\"')
    $budget = $MaxUsd.ToString('0.####', $Culture)
    $line = ("$ClaudePrefix -p --no-session-persistence --setting-sources project --strict-mcp-config --model sonnet --tools Read,Grep,Glob --permission-mode dontAsk --allowedTools Read,Grep,Glob --max-turns 60 --max-budget-usd $budget --output-format json --json-schema `"$schema`"").Trim()

    $child = Start-LaneChild $ClaudeExe $line $Repo $in $Log "$Log.err"
    try {
        if (-not $child.Process.WaitForExit($TimeoutMinutes * 60000)) { "timed out after $TimeoutMinutes minutes (log $Log)"; return }
    }
    finally { $null = @(Stop-LaneJob $child.Job) }

    $r = try { [IO.File]::ReadAllText($Log) | ConvertFrom-Json } catch { $null }
    if (-not $r -or -not $r.structured_output) { "no verdicts, so nothing changed (log $Log)"; return }
    $verdicts = "$Log.verdicts.json"
    [IO.File]::WriteAllText($verdicts, ($r.structured_output | ConvertTo-Json -Depth 6), $utf8)
    "checked $($files.Count) for `$$(([double]$r.total_cost_usd).ToString('0.00', $Culture))"
    & python $Tracking concerns --apply $verdicts
}
catch { "failed: $($_.Exception.Message)" }
finally { if ($lock) { $lock.Dispose() } }
