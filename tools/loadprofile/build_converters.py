"""Builds the profiling converters outside the repository (work/notes/20261128-092351.md).

Usage: build_converters.py --root D:\\dev\\DoomDaggerfall-build\\loadprofile
  <root>/bin       this checkout's converter (with tools/dungeon_converter/Profile.cs)
  <root>/quad-bin  agent/collisionshape-20261128-074035's converter (square 8 and quad 12/6 grids), with Profile.cs
                   and the same stage marks added by patch_main.py and patch_more.py
"""
import argparse
import io
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
QUAD_BRANCH = "agent/collisionshape-20261128-074035"


def build(project_dir, root, out):
    subprocess.run(["dotnet", "build", str(project_dir / "DungeonConverter.csproj"), "-c", "Release", "-nologo", "-v", "q",
                    f"-p:DungeonConverterBuildRoot={root}\\", "-o", str(out)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--skip-quad", action="store_true")
    args = ap.parse_args()
    api = REPO / "daggerfall-unity-master" / "Assets" / "Scripts" / "API"
    build(REPO / "tools" / "dungeon_converter", args.root / "obj-main", args.root / "bin")
    if args.skip_quad:
        return 0
    src = args.root / "quad-src"
    shutil.rmtree(src, ignore_errors=True)
    data = subprocess.run(["git", "-C", str(REPO), "archive", QUAD_BRANCH, "tools/dungeon_converter"], check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        t.extractall(src, filter="data")
    conv = src / "tools" / "dungeon_converter"
    # The project compiles Daggerfall Unity's readers by relative path; this checkout's copies are the same files.
    shutil.copytree(api, src / "daggerfall-unity-master" / "Assets" / "Scripts" / "API", ignore=shutil.ignore_patterns("*.meta"))
    shutil.copy2(REPO / "tools" / "dungeon_converter" / "Profile.cs", conv / "Profile.cs")
    here = Path(__file__).parent
    subprocess.run([sys.executable, str(here / "patch_main.py"), str(conv / "Program.cs")], check=True)
    subprocess.run([sys.executable, str(here / "patch_more.py"), str(conv)], check=True)
    build(conv, args.root / "obj-quad", args.root / "quad-bin")
    return 0


if __name__ == "__main__":
    sys.exit(main())
