"""Builds a play/test folder for coven_site.py from an existing stage and this worktree's Daggerfall Unity build.

usage: stage.py --base DIR --out DIR [--cache DIR]
Copies everything from --base (an installed play folder: launcher, uzdoom, doomerfall pk3s, data/) except its dfu,
puts daggerfall-unity-master/Builds/Windows64 in as dfu with the base's bridge DLL, and copies any town files from
--cache into data/cache. The base's UZDoom, bridge and launcher must match this worktree's bridge layout.
"""
import argparse
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "scripts" / "play"))
argv, sys.argv = sys.argv, sys.argv[:1]
import install  # noqa: E402  (only for its registry isolation)
sys.argv = argv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cache", type=Path)
    args = ap.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    for item in args.base.iterdir():
        if item.name in ("dfu", "run"):
            continue
        target = out / item.name
        if item.is_dir():
            shutil.rmtree(target, ignore_errors=True)
            shutil.copytree(item, target, ignore=shutil.ignore_patterns("work", "*.ini"))
        else:
            shutil.copy2(item, target)
    dfu = out / "dfu"
    shutil.rmtree(dfu, ignore_errors=True)
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", dfu, ignore=shutil.ignore_patterns("*.pdb", "*.ini"))
    plugins = dfu / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.base / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64" / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (dfu / "Portable.txt").write_text("")
    install.isolate_registry(dfu)
    if args.cache:
        (out / "data" / "cache").mkdir(parents=True, exist_ok=True)
        for town in args.cache.glob("T*.ddt"):
            shutil.copy2(town, out / "data" / "cache" / town.name)
    print("stage ready:", out)


if __name__ == "__main__":
    main()
