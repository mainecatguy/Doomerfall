"""Builds and runs a one-file C++ micro-benchmark that includes UZDoom/src/dd_tint_core.cpp (materialtint 07).

usage: python bench_run.py BENCH.cpp [OUTDIR]   same compiler flags as build_tools.py; pinned to logical CPU 12.
"""
import ctypes
import subprocess
import sys
from pathlib import Path

VCVARS = r"C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat"
src = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2] if len(sys.argv) > 2 else r"D:\dev\DoomDaggerfall-build\tint-port\bench")
out.mkdir(parents=True, exist_ok=True)
exe = out / (src.stem + ".exe")
cl = f'cl /nologo /std:c++20 /O2 /EHsc /fp:precise "{src}" /Fo"{out / (src.stem + ".obj")}" /Fe"{exe}"'
if subprocess.call(f'call "{VCVARS}" >nul && {cl}', shell=True, cwd=out):
    sys.exit(1)
p = subprocess.Popen([str(exe)], creationflags=0x80)
ctypes.windll.kernel32.SetProcessAffinityMask(int(p._handle), 1 << 12)
sys.exit(p.wait())
