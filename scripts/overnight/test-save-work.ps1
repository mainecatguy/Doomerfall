# Exercises run.ps1's own Save-Work in a throwaway repo. Run: powershell -File scripts/overnight/test-save-work.ps1
$ErrorActionPreference = 'Stop'
$runPs1 = Join-Path $PSScriptRoot 'run.ps1'
$ast = [Management.Automation.Language.Parser]::ParseFile($runPs1, [ref]$null, [ref]$null)
$names = 'RepoGit', 'Get-SaveRejects', 'Save-Work'
foreach ($f in $ast.FindAll({ param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $names -contains $n.Name }, $true)) { . ([scriptblock]::Create($f.Extent.Text)) }
# The constants Save-Work reads, taken from run.ps1 itself.
foreach ($a in $ast.FindAll({ param($n) $n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -match '^\$(Save\w+|UnityArtifacts)$' }, $false)) { . ([scriptblock]::Create($a.Extent.Text)) }

$Worktree = Join-Path ([IO.Path]::GetTempPath()) "savework-test-$([guid]::NewGuid().ToString('N').Substring(0,8))"
New-Item -ItemType Directory $Worktree | Out-Null
function W($rel, $text) { $p = Join-Path $Worktree $rel; New-Item -ItemType Directory -Force (Split-Path $p) | Out-Null; [IO.File]::WriteAllText($p, $text) }
& git -C $Worktree init -q -b t; & git -C $Worktree config user.email t@t; & git -C $Worktree config user.name t
W 'src/a.cs' "class A {}`n"; W 'daggerfall-unity-master/Assets/AddressableAssetsData/Windows/addressables_content_state.bin' 'x'
& git -C $Worktree add -A; & git -C $Worktree commit -q -m base

W 'src/a.cs' "class A { int x; }`n"                       # tracked edit
W 'src/NewTool.cs' "class B {}`n"                          # new source
W 'src/NewTool.cs.meta' "guid: 1`n"                        # its meta
W 'work/notes/n.md' "# note`n"                             # new notes
W 'tools/helper.py' "print(1)`n"                           # new tool
W 'daggerfall-unity-master/Assets/AddressableAssetsData/Windows/addressables_content_state.bin' 'changed'
W 'lane/out.log' "log`n"; W 'build.log' "log`n"            # logs
W 'daggerfall-unity-master/Logs/cli-build.log' ("[Licen" + "sing::Module] fake`n")
W 'daggerfall-unity-master/Logs.meta' "guid: 2`n"; W 'daggerfall-unity-master/Logs/cli-build.log.meta' "guid: 3`n"
W 'daggerfall-unity-master/Builds/Windows64/game.txt' "b`n"  # build output
W 'daggerfall-unity-master/Library/c.txt' "c`n"
W 'work/notes/leak.md' ("Machine Bin" + "dings: fake`n")   # fake machine/license text in a .md
W 'big.dat' ('x' * (6MB))
$out = Save-Work 6>&1 | ForEach-Object { "$_" }
$out | ForEach-Object { "LOG: $_" }
$files = @(& git -C $Worktree show --name-only --format= HEAD)
"COMMITTED: $($files -join ', ')"
$expect = 'src/NewTool.cs', 'src/NewTool.cs.meta', 'src/a.cs', 'tools/helper.py', 'work/notes/n.md'
$ok = -not (Compare-Object ($files | Sort-Object) $expect)
$left = @(& git -C $Worktree status --porcelain)
"LEFT ON DISK: $($left.Count) entries"
if ($ok -and ($out -join "`n") -match 'cli-build.log' -and $left.Count -ge 8) { 'PASS' } else { 'FAIL'; exit 1 }
Remove-Item -Recurse -Force $Worktree
