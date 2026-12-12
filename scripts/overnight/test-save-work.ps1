# Exercises the real save code (save_work.ps1, as called by run.ps1 Save-Work and overnight.ps1 Save-CrashedWork)
# in throwaway repos. Run: powershell -NoProfile -ExecutionPolicy Bypass -File scripts/overnight/test-save-work.ps1
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
. (Join-Path $here 'save_work.ps1')
function Get-Funcs($file, $names) {
    $ast = [Management.Automation.Language.Parser]::ParseFile((Join-Path $here $file), [ref]$null, [ref]$null)
    $ast.FindAll({ param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $names -contains $n.Name }, $true) | ForEach-Object { $_.Extent.Text }
}
# run.ps1's and overnight.ps1's own wrapper functions, loaded as written.
foreach ($t in (Get-Funcs 'run.ps1' 'RepoGit', 'Save-Work') + (Get-Funcs 'overnight.ps1' 'Save-CrashedWork')) { . ([scriptblock]::Create($t)) }
$runAst = [Management.Automation.Language.Parser]::ParseFile((Join-Path $here 'run.ps1'), [ref]$null, [ref]$null)
foreach ($a in $runAst.FindAll({ param($n) $n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -eq '$UnityArtifacts' }, $false)) { . ([scriptblock]::Create($a.Extent.Text)) }

$fails = @()
function Check($name, $cond) { if ($cond) { "ok   $name" } else { "FAIL $name"; $script:fails += $name } }
$base = Join-Path ([IO.Path]::GetTempPath()) "savework-test-$([guid]::NewGuid().ToString('N').Substring(0,8))"
New-Item -ItemType Directory $base | Out-Null
function W($root, $rel, $text) { $p = Join-Path $root $rel; New-Item -ItemType Directory -Force (Split-Path $p) | Out-Null; [IO.File]::WriteAllText($p, $text) }
function New-Repo($name) {
    $r = Join-Path $base $name; New-Item -ItemType Directory $r | Out-Null
    & git -C $r init -q -b t; & git -C $r config user.email t@t; & git -C $r config user.name t; & git -C $r config core.autocrlf false
    W $r 'src/a.cs' "class A {}`n"; W $r 'work/notes/old.md' "# old`n"
    W $r $UnityArtifacts[0] 'x'
    W $r 'absl/log/sink.h' "// tracked source in a folder named log`n"
    & git -C $r add -A; & git -C $r commit -q -m base
    $r
}
$fakeSerial = ('AB','CD12','EF34','GH56','JK78','LM90') -join '-'     # built here so no literal value is stored
# What both checks in run.ps1 require: nothing uncommitted.
function Dirty($r) { [bool](& git -C $r status --porcelain) }

# 1. Run.ps1's Save-Work.
$Worktree = New-Repo 'lane'; $Logs = Join-Path $base 'logs'
W $Worktree 'src/a.cs' "// the licensing module reads C:\Users\someone\AppData\Local\x`nclass A { int x; }`n"   # tracked edit that talks about licensing/AppData
W $Worktree 'src/NewTool.cs' "class B {}`n"; W $Worktree 'src/NewTool.cs.meta' "guid: 1`n"
W $Worktree 'work/notes/n.md' "# Notes on the unity license tool and %AppData% paths, [Licensing::Module] lines, .ulf files`n"
W $Worktree 'tools/helper.py' "print(1)`n"; W $Worktree 'absl/log/new.h' "// new source in a folder named log`n"
W $Worktree 'src/lib.dll' 'bin'; W $Worktree 'bin/x/tool.exe' 'bin'     # extensions/dirs the repo legitimately tracks elsewhere
W $Worktree $UnityArtifacts[0] 'changed'
W $Worktree 'lane/out.log' "log`n"
W $Worktree 'daggerfall-unity-master/Logs/cli-build.log' "build log`n"
W $Worktree 'daggerfall-unity-master/Logs.meta' "guid: 2`n"; W $Worktree 'daggerfall-unity-master/Logs/cli-build.log.meta' "guid: 3`n"
W $Worktree 'daggerfall-unity-master/Builds/Windows64/g.txt' 'b'; W $Worktree 'daggerfall-unity-master/Library/c.txt' 'c'
W $Worktree 'big.dat' ('x' * (6MB))
$out = @(Save-Work 6>&1 | ForEach-Object { "$_" }); $out | ForEach-Object { "LOG: $_" }
$files = @(& git -C $Worktree show --name-only --format= HEAD)
$expect = 'absl/log/new.h', 'src/NewTool.cs', 'src/NewTool.cs.meta', 'src/a.cs', 'src/lib.dll', 'tools/helper.py', 'work/notes/n.md', 'bin/x/tool.exe' | Sort-Object
Check 'commit holds exactly the lane work (tracked edit and new source, notes, tools, .dll/.exe)' (-not (Compare-Object ($files | Sort-Object) $expect))
Check 'tracked source and note mentioning licensing/AppData were kept' (($files -contains 'src/a.cs') -and ($files -contains 'work/notes/n.md'))
Check 'worktree is clean after save with leftovers (verifier/reviewer/next-run checks)' (-not (Dirty $Worktree))
$left = Join-Path $Logs 'left-out'
Check 'left-out files were moved to the log folder, not deleted' ((Test-Path "$left\lane\out.log") -and (Test-Path "$left\daggerfall-unity-master\Logs\cli-build.log") -and (Test-Path "$left\big.dat") -and (Test-Path "$left\daggerfall-unity-master\Logs.meta"))
Check 'lane log names what was left out' (($out -join "`n") -match 'Save left out lane/out.log' -and ($out -join "`n") -match 'cli-build.log')
$head = & git -C $Worktree rev-parse HEAD
Check 'a verifier-style check (HEAD unchanged and status clean) passes' (((& git -C $Worktree rev-parse HEAD) -eq $head) -and -not (Dirty $Worktree))
W $Worktree 'src/a.cs' "class A { int y; }`n"
Check 'a genuine later change is still caught by that check' (Dirty $Worktree)
Save-Work 6>&1 | Out-Null
Check 'a second save commits that change and leaves the tree clean' (-not (Dirty $Worktree) -and ((& git -C $Worktree rev-parse HEAD) -ne $head))
Save-Work 6>&1 | Out-Null
Check 'a save with nothing to do is a no-op' (-not (Dirty $Worktree))

# 2. A real identifier is a loud failure, not a silent drop. Nothing is committed and the file stays visible.
$Worktree = New-Repo 'leak'; $Logs = Join-Path $base 'logs2'
W $Worktree 'src/ok.cs' "class Ok {}`n"; W $Worktree 'work/notes/leak.md' "Serial number assigned to: `"$fakeSerial`"`n"
$h = & git -C $Worktree rev-parse HEAD
$threw = $false; try { Save-Work 6>&1 | Out-Null } catch { $threw = $true }
Check 'identifier in a note makes the save throw' $threw
Check 'nothing was committed and the file was not moved or deleted' (((& git -C $Worktree rev-parse HEAD) -eq $h) -and (Test-Path (Join-Path $Worktree 'work/notes/leak.md')) -and (Dirty $Worktree))
$Worktree = New-Repo 'leak2'; $Logs = Join-Path $base 'logs3'
W $Worktree 'src/a.cs' "// $fakeSerial`n"
$threw = $false; try { Save-Work 6>&1 | Out-Null } catch { $threw = $true }
Check 'identifier added to a tracked source file also throws' $threw

# 3. Overnight.ps1's Save-CrashedWork.
$Lane = @{ RunDir = Join-Path $base 'crashlane'; Name = 'c' }
$wt = Join-Path $Lane.RunDir 'worktree'; New-Item -ItemType Directory -Force $Lane.RunDir | Out-Null
Move-Item (New-Repo 'tmpcrash') $wt
W $wt 'src/a.cs' "class A { int z; }`n"; W $wt 'src/New.cs' "class N {}`n"; W $wt 'x/out.log' "log`n"; W $wt 'Logs/b.txt' "b`n"
Save-CrashedWork $Lane 3>&1 6>&1 | Out-Null
$files = @(& git -C $wt show --name-only --format= HEAD)
Check 'crash save keeps real work, leaves out junk, and leaves the tree clean' ((-not (Compare-Object ($files | Sort-Object) ('src/New.cs', 'src/a.cs'))) -and -not (Dirty $wt) -and (Test-Path (Join-Path $Lane.RunDir 'left-out\x\out.log')))
W $wt 'work/notes/leak.md' "$fakeSerial`n"
$h = & git -C $wt rev-parse HEAD
Save-CrashedWork $Lane 3>&1 6>&1 | Out-Null
Check 'crash save with an identifier commits nothing and leaves the file in place' (((& git -C $wt rev-parse HEAD) -eq $h) -and (Test-Path (Join-Path $wt 'work/notes/leak.md')))

# 4. The patterns against what this repo already tracks (real repo, read-only).
$root = (& git -C $here rev-parse --show-toplevel)
$tracked = @(& git -C $root ls-files -z) -join '' -split "`0" | Where-Object { $_ }
$pathHits = @($tracked | Where-Object { $p = $_; ($SaveDenyPath | Where-Object { ($p -replace '\.meta$', '') -cmatch $_ }) })
Check "no tracked file matches the path denials ($($pathHits.Count) hits)" ($pathHits.Count -eq 0)
$contentHits = @(& git -C $root grep -lI -E -e '(^|[^A-Z0-9])[A-Z0-9]{2}(-[A-Z0-9]{4}){5}([^A-Z0-9]|$)' -e '<DeveloperData[[:space:]]+Value=\"[^\"]{16,}' -e '<SerialHash[[:space:]]+Value=\"[^\"]{8,}' -e '[Mm]achine[[:space:]]*[Bb]inding[s]?[[:space:]]*[:=][[:space:]]*[^[:space:]]{16,}' 2>$null)
Check "no tracked file matches the content patterns ($($contentHits.Count) hits)" ($contentHits.Count -eq 0)

Remove-Item -Recurse -Force $base -ErrorAction SilentlyContinue
if ($fails.Count) { "FAILED: $($fails.Count)"; exit 1 } else { 'PASS' }
