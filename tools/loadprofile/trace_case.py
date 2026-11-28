"""CPU-samples one converter run with dotnet-trace and prints the hottest methods (work/notes/20261128-092351.md).

Usage: trace_case.py --trace-tool DOTNET_TRACE_EXE --converter EXE --out DIR CASE [--top 40]
CASE is as in profile_convert.py. Install the tool once, outside the repository:
  dotnet tool install dotnet-trace --tool-path D:\\dev\\DoomDaggerfall-build\\loadprofile\\tools
Writes <out>/<case>.nettrace and <out>/<case>.top.txt (inclusive and exclusive top methods).
"""
import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import profile_convert  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trace-tool", required=True)
    ap.add_argument("--converter", required=True)
    ap.add_argument("--quad-converter")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--top", type=int, default=40)
    ap.add_argument("case")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    safe = args.case.replace(":", "_")
    work, trace = args.out / (safe + "_work"), args.out / (safe + ".nettrace")
    work.mkdir(parents=True, exist_ok=True)
    cmd = profile_convert.case_command(args.case, args, work)
    r = subprocess.run([args.trace_tool, "collect", "-o", str(trace), "--"] + [str(c) for c in cmd],
                       capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL)
    if not trace.exists():
        sys.exit("trace failed:\n" + (r.stdout + r.stderr)[-1500:])
    out = []
    for inclusive in (True, False):
        rep = subprocess.run([args.trace_tool, "report", str(trace), "topN", "-n", str(args.top)] + (["--inclusive"] if inclusive else []),
                             capture_output=True, text=True, errors="replace")
        out.append(("INCLUSIVE" if inclusive else "EXCLUSIVE") + "\n" + rep.stdout + rep.stderr)
    text = "\n".join(out)
    (args.out / (safe + ".top.txt")).write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
