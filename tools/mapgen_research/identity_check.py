"""Shared map generator research: proves the research hooks leave default converter output unchanged.

Usage: python tools/mapgen_research/identity_check.py --base-rev <git rev> --out <dir outside the repo>

Builds the converter at <base-rev> (a temporary copy beside tools/dungeon_converter, removed afterwards) and at the
working tree, converts a town group, a building interior and a dungeon with each, and compares the outputs byte for
byte. No window opens: only the converter runs.
"""
import argparse
import filecmp
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
SRC = os.path.join(TOOLS, "dungeon_converter")
CASES = [("town", ["--group", "2154"]), ("interior", ["--group", "3205705"]), ("dungeon", ["#9570447"])]


def build(src, root):
    subprocess.run(["dotnet", "build", os.path.join(src, "DungeonConverter.csproj"), "-c", "Release", "-v", "q", "-nologo",
                    f"-p:DungeonConverterBuildRoot={root}\\"], check=True)
    return os.path.join(root, "bin", "Release", "net9.0", "DungeonConverter.exe")


def convert(exe, out):
    for name, args in CASES:
        work = os.path.join(out, name)
        os.makedirs(work, exist_ok=True)
        extra = ["--ddt", os.path.join(work, "out.ddt")] if args[0] == "--group" else []
        subprocess.run([exe] + args + extra + ["--out", work], capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-rev", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    base_src = os.path.join(TOOLS, "dc_identity_base")
    shutil.rmtree(base_src, ignore_errors=True)
    shutil.copytree(SRC, base_src)
    try:
        listing = subprocess.run(["git", "ls-tree", "--name-only", a.base_rev, "tools/dungeon_converter/"], capture_output=True, text=True, check=True).stdout.split()
        names = {os.path.basename(p) for p in listing}
        for f in os.listdir(base_src):
            if f.endswith(".cs") and f not in names:
                os.remove(os.path.join(base_src, f))
        for p in listing:
            if p.endswith(".cs"):
                data = subprocess.run(["git", "show", f"{a.base_rev}:{p}"], capture_output=True, check=True).stdout
                open(os.path.join(base_src, os.path.basename(p)), "wb").write(data)
        base_exe = build(base_src, os.path.join(a.out, "base-build"))
    finally:
        shutil.rmtree(base_src, ignore_errors=True)
    new_exe = build(SRC, os.path.join(a.out, "new-build"))
    convert(base_exe, os.path.join(a.out, "base"))
    convert(new_exe, os.path.join(a.out, "new"))
    same = True
    for name, _ in CASES:
        b, n = os.path.join(a.out, "base", name), os.path.join(a.out, "new", name)
        files = sorted(f for f in os.listdir(b) if not f.endswith((".log", ".txt")) or f.endswith(".points.txt"))
        for f in files:
            bf, nf = os.path.join(b, f), os.path.join(n, f)
            if os.path.isdir(bf):
                d = filecmp.dircmp(bf, nf)
                _, mismatch, errors = filecmp.cmpfiles(bf, nf, d.common_files, shallow=False)
                ok = not (d.left_only or d.right_only or mismatch or errors)
            else:
                ok = os.path.exists(nf) and filecmp.cmp(bf, nf, shallow=False)
            same &= ok
            print(f"{name:9} {f:40} {'SAME' if ok else 'DIFFERENT'}")
    print("RESULT", "SAME" if same else "DIFFERENT")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
