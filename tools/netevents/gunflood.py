"""Paired stress run for the netevents card: in one paused inventory visit, drop N modded DRLA guns to Doom and loot
every pile in a dungeon padded with extra piles, then check that nothing crashed and Doom answered every drop.

usage: gunflood.py [--guns 60] [--piles 30] [--name flood] -- <extra containers.py options, such as --review DIR>

It runs tools/containers/containers.py (Privateer's Hold, DRLA, both games minimized through quiet_run) with
Daggerfall's -dfgunflood N (DoomerfallGunFloodTest.cs) and -dfextrapiles M (DoomerfallLootTest.cs). The review folder
must be assembled first (containers.py assemble). PASS needs: no fatal error in Doom's console log, N "gunflood"
drops sent, N drops answered by Doom ("doomitems: dropped"), and the piles looted.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTAINERS = HERE.parent / "containers" / "containers.py"
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Attempted to write past end of stream")

ap = argparse.ArgumentParser()
ap.add_argument("--guns", type=int, default=60)
ap.add_argument("--piles", type=int, default=30)
ap.add_argument("--name", default="flood")
ap.add_argument("--review", type=Path, default=Path(r"D:\dev\DoomDaggerfall-loop\review\containers"))
ap.add_argument("rest", nargs="*")
args = ap.parse_args()

command = [sys.executable, str(CONTAINERS), "--review", str(args.review), "run", args.name, "--timeout", "110", "--until", "CTNEVER",
           "--df-arg=-dfgunflood", f"--df-arg={args.guns}", "--df-arg=-dfextrapiles", f"--df-arg={args.piles}"] + args.rest
print(" ".join(command))
subprocess.call(command)

runs = args.review / "run"
console = (runs / f"log-{args.name}.txt").read_text(errors="replace") if (runs / f"log-{args.name}.txt").exists() else ""
df = (runs / f"{args.name}-df.log").read_text(errors="replace") if (runs / f"{args.name}-df.log").exists() else ""
uz = (runs / f"{args.name}-uz.log").read_text(errors="replace") if (runs / f"{args.name}-uz.log").exists() else ""
fatal = [k for k in FATAL if k in console or k in uz]
sent = re.search(r"gunflood: dropped (\d+) modded guns", df)
looted = re.search(r"gunflood: looted (\d+) piles \((\d+) items\)", df)
answered = len(re.findall(r"doomitems: dropped \d+ \"RLShotgunPickup\w*\": status 0", df))
burst = re.findall(r"DDLOCALEVENTS (\d+) events in one tic", console + uz)
print(f"fatal: {fatal or 'none'}")
print(f"guns sent: {sent.group(1) if sent else 0}, answered by Doom: {answered}")
print(f"piles looted: {looted.group(1) + ' (' + looted.group(2) + ' items)' if looted else 'none'}")
print(f"largest local event burst in one tic: {max(map(int, burst)) if burst else 'not logged'}")
ok = not fatal and sent and int(sent.group(1)) == args.guns and answered == args.guns and looted and int(looted.group(1)) > 0
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
