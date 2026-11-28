"""Prints the notes' tables from a saved rifle_perks.py log, so no number is copied by hand.

usage: python tools/rifles/summarize.py <log-perks.txt>

Each figure is followed by its line number in the log.
"""
import re
import sys
from pathlib import Path

lines = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace").splitlines()
shots, reloads, case = {}, {}, None
for n, line in enumerate(lines, 1):
    m = re.match(r"RIFLET case (\w+) (\d+)", line)
    if m:
        case = (m.group(1), int(m.group(2)))
    m = re.match(r"RIFLET shot 1 (.*) used=", line)
    if m:
        lost = [int(x.split("/")[0]) for x in m.group(1).split()]
        shots[case] = (", ".join(str(x) for x in lost if x), n)
    m = re.match(r"RIFLET reload tics=(\d+)", line)
    if m:
        reloads[case] = (int(m.group(1)), n)

guns = list(dict.fromkeys(g for g, _ in shots))
for title, data in (("Health lost, first shot", shots), ("Reload tics", reloads)):
    print(f"\n{title} (log line):\n\n| Rifle | skill 0 | 25 | 50 | 75 | 100 |\n|---|---|---|---|---|---|")
    for gun in guns:
        cells = [f"{data[(gun, s)][0]} ({data[(gun, s)][1]})" for s in (0, 25, 50, 75, 100)]
        print(f"| {gun} | " + " | ".join(cells) + " |")

print("\nSniper at 100, its hit lines:")
start = next(n for n, l in enumerate(lines) if l.startswith("RIFLET case RLSniperRifle 100"))
for n in range(start, len(lines)):
    if lines[n].startswith("RIFLET reload"):
        break
    if re.match(r"RIFLET shot|rifles: (shot pool|hit|pool|crippled)", lines[n]) and "from None" not in lines[n]:
        print(f"{n + 1}: {lines[n]}")

print("\nWalker and other gun:")
walking = False
for n, line in enumerate(lines, 1):
    walking |= line.startswith("RIFLET walk")
    if line.startswith("RIFLET walk") or line.startswith("RIFLET other") or (walking and "rifles: crippled RPWalker" in line and "BulletPuff" in line):
        print(f"{n}: {line}")
