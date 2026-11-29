"""Assembles the Shotguns knockback demo folder (review/shotgun-knockback) from an earlier perk demo's Daggerfall build
and launcher, this branch's UZDoom build and a fresh doomerfall.pk3.

usage: python tools/shotguns/make_demo.py <base demo folder> <uzdoom Release dir> <out folder>
"""
import shutil, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
base, uz, out = (Path(a) for a in sys.argv[1:4])
out.mkdir(parents=True, exist_ok=True)
if (out / "dfu").exists():
    shutil.rmtree(out / "dfu")
shutil.copytree(base / "dfu", out / "dfu")
for f in ("dfitems.pk3", "doomerfall-launcher.exe"):
    shutil.copy2(base / f, out / f)
(out / "uzdoom").mkdir(exist_ok=True)
for f in list(uz.glob("*.pk3")) + [uz / "uzdoom.exe"] + list((base / "uzdoom").glob("*.dll")):
    shutil.copy2(f, out / "uzdoom" / f.name)
for d in ("fm_banks", "soundfonts"):
    if (base / "uzdoom" / d).exists() and not (out / "uzdoom" / d).exists():
        shutil.copytree(base / "uzdoom" / d, out / "uzdoom" / d)
subprocess.run([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(out / "doomerfall.pk3")], check=True)
subprocess.run([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), "--drla", str(out / "doomerfall-drla.pk3")], check=True)
print("ok", out)
