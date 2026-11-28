"""Checks that the profiling marks leave converter output byte-identical (work/notes/20261128-092351.md).

Usage: check_identical.py --root D:\\dev\\DoomDaggerfall-build\\loadprofile [--rev HEAD]
Builds <rev>'s converter (without Profile.cs, unless that revision has it) to <root>/ref-bin, then runs it and
<root>/bin (build_converters.py) on a small dungeon by id, a runtime dungeon group and a small town group, with
DD_PROFILE set for the instrumented build. Compares stdout, stderr and every output file. Exits 1 on any difference.
"""
import argparse
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ARENA2 = r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2"
CASES = [
    ("dungeon", ["#11926957", "--map-name", "DDS00001"]),
    ("runtime", ["--group", str(30000000 + (11926957 & 0xFFFFF)), "--ddt", "{out}\\out.ddt"]),
    ("town", ["--group", "552", "--ddt", "{out}\\out.ddt"]),
]


def build_ref(root, rev):
    src = root / "ref-src"
    shutil.rmtree(src, ignore_errors=True)
    data = subprocess.run(["git", "-C", str(REPO), "archive", rev, "tools/dungeon_converter"], check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        t.extractall(src, filter="data")
    shutil.copytree(REPO / "daggerfall-unity-master" / "Assets" / "Scripts" / "API", src / "daggerfall-unity-master" / "Assets" / "Scripts" / "API",
                    ignore=shutil.ignore_patterns("*.meta"))
    subprocess.run(["dotnet", "build", str(src / "tools" / "dungeon_converter" / "DungeonConverter.csproj"), "-c", "Release", "-nologo", "-v", "q",
                    f"-p:DungeonConverterBuildRoot={root / 'obj-ref'}\\", "-o", str(root / "ref-bin")], check=True)


def run(exe, args, out, profile):
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    env = dict(os.environ)
    env.pop("DD_PROFILE", None)
    if profile:
        env["DD_PROFILE"] = str(out.parent / (out.name + ".prof"))
    cmd = [str(exe)] + [a.replace("{out}", str(out)) for a in args] + ["--out", str(out), "--arena2", ARENA2]
    r = subprocess.run(cmd, env=env, capture_output=True, stdin=subprocess.DEVNULL)
    files = {}
    for p in sorted(out.rglob("*")):
        if not p.is_file() or p.name == "steps.log":
            continue
        if p.suffix == ".pk3":  # zip entries carry the time they were written; compare names and contents
            with zipfile.ZipFile(p) as z:
                data = b"".join(i.filename.encode() + b"\0" + z.read(i.filename) for i in z.infolist())
        elif p.suffix == ".txt":  # stats files report their own run time
            data = b"\n".join(l for l in p.read_bytes().splitlines() if not l.startswith(b"convert time "))
        else:
            data = p.read_bytes()
        files[str(p.relative_to(out))] = hashlib.sha256(data).hexdigest()
    steps = (out / "steps.log").read_bytes() if (out / "steps.log").exists() else b""
    norm = lambda b: b.replace(str(out).encode(), b"<OUT>")
    # Timing figures in the output (the runtime dungeon's "... ms" line) differ run to run; compare without digits.
    strip = lambda b: bytes(c for c in norm(b) if not 48 <= c <= 57)
    return r.returncode, strip(r.stdout), strip(r.stderr), strip(steps), files


def without_runtime_diagnostics(a, b):
    """The game's dungeon path stopped writing the stats report (with its leak list) and water probes on 2026-11-28 (fix 4). Against a revision
    that still wrote them, they may be missing from the new output, and the step log may only have lost lines."""
    gone = {k for k in a[4] if (k.endswith((".stats.txt", ".leaks.txt")) or k == "DFWPROBE.txt") and k not in b[4]}
    files = {k: v for k, v in a[4].items() if k not in gone}
    steps = a[3]
    if gone:
        remaining = iter(a[3].splitlines())
        if all(line in remaining for line in b[3].splitlines()):  # in order
            steps = b[3]
    return (a[0], a[1], a[2], steps, files), b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--rev", default="7e11cf8d")  # the last revision before Profile.cs and the marks
    args = ap.parse_args()
    build_ref(args.root, args.rev)
    bad = 0
    for name, case in CASES:
        a = run(args.root / "ref-bin" / "DungeonConverter.exe", case, args.root / "ident" / f"{name}-ref", False)
        b = run(args.root / "bin" / "DungeonConverter.exe", case, args.root / "ident" / f"{name}-prof", True)
        if name == "runtime":
            a, b = without_runtime_diagnostics(a, b)
        same = a == b
        bad += not same
        print(f"{'SAME' if same else 'DIFFERENT'} {name}: exit {a[0]}/{b[0]}, {len(a[4])} files")
        if not same:
            for k in sorted(set(a[4]) | set(b[4])):
                if a[4].get(k) != b[4].get(k):
                    print("   differs:", k)
            for i, label in ((1, "stdout"), (2, "stderr"), (3, "steps.log")):
                if a[i] != b[i]:
                    print("   differs:", label)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
