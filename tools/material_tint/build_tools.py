"""Builds port_check.exe and port_prof.exe from the current UZDoom/src/dd_tint_core.cpp.

usage: python build_tools.py [OUTDIR]   (default D:\\dev\\DoomDaggerfall-build\\tint-port)
Same flags as the notes give: cl /std:c++20 /O2 /EHsc /fp:precise.
"""
import subprocess
import sys
from pathlib import Path

VCVARS = r"C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat"
HERE = Path(__file__).resolve().parent
args = [a for a in sys.argv[1:] if not a.startswith("-")]
defs = " ".join(a for a in sys.argv[1:] if a.startswith("-"))	# e.g. -DDDTINT_PROF
out = Path(args[0] if args else r"D:\dev\DoomDaggerfall-build\tint-port")
out.mkdir(parents=True, exist_ok=True)
cl = " && ".join(f'cl /nologo /std:c++20 /O2 /EHsc /fp:precise {defs} {n}.cpp /Fo"{out / (n + ".obj")}" /Fe"{out / (n + ".exe")}"'
                 for n in ("port_prof", "port_check"))
sys.exit(subprocess.call(f'call "{VCVARS}" >nul && {cl}', shell=True, cwd=HERE))
