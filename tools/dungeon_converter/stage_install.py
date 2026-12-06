"""Stages a test copy of an install with this checkout's UZDoom and converter, and an empty town cache.

usage: stage_install.py <source install> <target> <uzdoom Release dir> <converter dir>
Files of 1 MB or more are hard-linked (they are only read); smaller files, which tests may rewrite in place (configs,
saves), are copied, so the source install is never changed. uzdoom\\ and data\\converter\\ come from the given builds;
data\\cache and data\\cache-grid start empty, so every place converts with the staged converter.
"""
import os
import shutil
import sys
from pathlib import Path


def main():
    src, dst, uzdoom, conv = (Path(a) for a in sys.argv[1:5])
    if dst.exists():
        raise SystemExit(f"{dst} exists")
    fresh = {Path("uzdoom"): uzdoom, Path("data") / "converter": conv}
    empty = {Path("data") / "cache", Path("data") / "cache-grid"}
    for root, dirs, files in os.walk(src):
        rel = Path(root).relative_to(src)
        if rel in fresh or rel in empty:
            dirs[:] = []
            continue
        (dst / rel).mkdir(parents=True, exist_ok=True)
        for name in files:
            s, d = Path(root) / name, dst / rel / name
            if s.stat().st_size >= 1 << 20:
                os.link(s, d)
            else:
                shutil.copy2(s, d)
    for rel, from_dir in fresh.items():
        shutil.copytree(from_dir, dst / rel, ignore=shutil.ignore_patterns("*.pdb", "*.ilk", "*.exp", "*.lib"))
    old_uz = src / "uzdoom"
    for name in ("sndfile.dll", "soft_oal.dll"):  # the install's sound libraries, not in a UZDoom build
        if (old_uz / name).exists() and not (dst / "uzdoom" / name).exists():
            shutil.copy2(old_uz / name, dst / "uzdoom" / name)
    for rel in empty:
        (dst / rel).mkdir(parents=True, exist_ok=True)
    print("staged", dst)


if __name__ == "__main__":
    main()
