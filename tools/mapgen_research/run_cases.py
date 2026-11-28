"""Shared map generator research (work/notes/20261128-113243-mapgen.md): runs converter cases and prints the key lines.

Usage:
  python tools/mapgen_research/run_cases.py --converter <exe> --out <dir outside the repo> CASE [CASE ...]

CASE is one of:
  town:<group>[:extra,args]        town raster (--fidelity) plus the span-grid prototype (--span-exterior)
  interior:<space id>[:extra,args] one building interior with --fidelity (add interior-smooth for the sliver passes)
  buildings:<group>                lists the group's building space ids and types

Every case runs the converter only (no window). Output is derived from game data, so keep it outside the repo.
"""
import argparse
import os
import re
import subprocess
import sys
import time

KEYS = re.compile(r"^(FIDELITY|SPANEXT|convert time|interior |sectors |raster |Unhandled|.*Exception|BUILDING|building has)")


def run(converter, out, case, cache):
    kind, _, rest = case.partition(":")
    ident, _, extra = rest.partition(":")
    extra = [("--" + x) if not x.startswith("-") and not x[0].isdigit() else x for x in extra.split(",") if x]
    work = os.path.join(out, f"{kind}_{ident}" + ("_" + "_".join(x.strip("-") for x in extra) if extra else ""))
    os.makedirs(work, exist_ok=True)
    args = [converter, "--group", ident, "--ddt", os.path.join(work, "g.ddt"), "--out", work]
    if kind == "town":
        args += ["--fidelity", "--span-exterior", "--fidelity-cache", cache]
    elif kind == "interior":
        args += ["--fidelity", "--fidelity-cache", cache]
    elif kind == "buildings":
        args += ["--list-buildings"]
    args += extra
    start = time.time()
    proc = subprocess.run(args, capture_output=True, text=True)
    seconds = time.time() - start
    text = proc.stdout + proc.stderr
    with open(os.path.join(work, "log.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    print(f"== {case} exit {proc.returncode} wall {seconds:.1f}s ({work})", flush=True)
    for line in text.splitlines():
        if KEYS.match(line):
            print("  " + line, flush=True)
    return proc.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--converter", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", default=None)
    ap.add_argument("cases", nargs="+")
    a = ap.parse_args()
    cache = a.cache or os.path.join(a.out, "cache")
    bad = 0
    for case in a.cases:
        bad |= run(a.converter, a.out, case, cache) != 0
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
