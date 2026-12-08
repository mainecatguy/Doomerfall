"""Runs port_prof.exe (stage profile) or port_check.exe on a list of guns.

usage: python prof_run.py prof|check EXEDIR REFDIR GUN[,GUN...]|all [MAT,...]
prof: one port_prof line per gun and material (default material 0, Silver).
check: port_check on REFDIR (all guns) or, given guns, on a folder of junctions to them (made in EXEDIR/sel).
"""
import subprocess
import sys
from pathlib import Path

mode, exedir, ref, guns = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
mats = sys.argv[5].split(",") if len(sys.argv) > 5 else ["0"]
if mode == "prof":
    for g in guns.split(","):
        for m in mats:
            subprocess.call([str(exedir / "port_prof.exe"), str(ref), g, m])
else:
    target = ref
    if guns != "all":
        target = exedir / "sel"
        if target.exists():
            for p in target.iterdir(): p.rmdir()
        target.mkdir(exist_ok=True)
        for g in guns.split(","):
            subprocess.call(f'mklink /J "{target / g}" "{ref / g}"', shell=True, stdout=subprocess.DEVNULL)
    # pinned to logical CPU 12 (a free core on this machine), high priority, so per-set times compare across builds
    import ctypes
    p = subprocess.Popen([str(exedir / "port_check.exe"), str(target)], creationflags=0x80)
    ctypes.windll.kernel32.SetProcessAffinityMask(int(p._handle), 1 << 12)
    sys.exit(p.wait())
