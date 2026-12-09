"""Walk down the stairs beside the New Game start in Privateer's Hold, through the doorway at their foot, standing.

The stairs run from the start floor (z 576, x 562) down east to z 384, through a doorway at x 768 (Daggerfall door
29541482 stands beside it). Notes: work/notes/20261208-221208.md. Uses tools/qa/qa.py (UZDoom -ddqa).

usage: stairs_walk.py --session DIR --play DIR [--build DIR] [--paired] [--wad PATH] [--crouch] [--keep]
  --play    an installed play folder (scripts/play/install.py): its uzdoom, dfu, data and pk3s
  --build   folder holding the uzdoom.exe to test (default: the play folder's uzdoom)
  --paired  a real paired session (launcher, Daggerfall attached, entered through the dungeon door); else Doom alone
  --wad     another privateershold.wad (Doom alone only), e.g. the play folder's data/grid/privateershold.wad
  --crouch  hold crouch (the owner's workaround), to show the walk passes that way
Prints one line per lane (five lanes across the stairs) and "N/5 lanes passed"; exit code 0 only if all five pass.
Every launch goes through quiet_run.py (qa.py does that).
"""
import argparse, math, os, sys, time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--session", required=True)
ap.add_argument("--play", required=True)
ap.add_argument("--build")
ap.add_argument("--paired", action="store_true")
ap.add_argument("--wad")
ap.add_argument("--crouch", action="store_true")
ap.add_argument("--keep", action="store_true", help="leave the session running")
a = ap.parse_args()
os.environ.update(DDQA_SESSION=a.session, DDQA_PLAY=a.play, DDQA_BUILD=a.build or str(Path(a.play) / "uzdoom"),
                  DDQA_SECONDS=os.environ.get("DDQA_SECONDS", "600"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa"))
import qa  # noqa: E402  (reads the environment above at import)

qa.assemble()
if a.paired:
    qa.start(True)
else:
    d = Path(a.play) / "data"
    qa.start(False, solo=[str(d / "ddruntime.pk3"), a.wad or str(d / "privateershold.wad"), str(d / "privateershold_mesh.pk3"),
                          str(d / "privateershold_doors.pk3"), str(Path(a.play) / "doomerfall.pk3")])
qa.command(["god", "on"])


def clear_monsters():
    """Setup: kill monsters near the stairs so they cannot stand in the way (the test is about the map, not the fight)."""
    for m in qa.command(["actors", "700", "60"]).get("actors", []):
        if m.get("kind") != "item" and m.get("health", 0) > 0:
            qa.command(["kill", m["ref"]])


passed = 0
for y in (1432, 1436, 1440, 1444, 1448):
    qa.command(["teleport", "560", str(y), "576", "0"])
    clear_monsters()
    if a.crouch:
        qa.command(["con", "crouch"])
    time.sleep(0.3)
    qa.command(["move_to", "860", str(y), "8", "8"])
    t0, p = time.time(), {}
    while time.time() - t0 < 12:
        time.sleep(0.5)
        p = qa.command(["pos"])
        if p.get("x", 0) > 840:
            break
    if a.crouch:
        qa.command(["con", "crouch"])
    ok = p.get("x", 0) > 840
    passed += ok
    print(f"lane y {y}: end x {p.get('x')} z {p.get('z')} floorz {p.get('floorz')} ceilingz {p.get('ceilingz')}",
          "PASS" if ok else "STUCK", flush=True)
print(f"{passed}/5 lanes passed the doorway ({'paired' if a.paired else 'Doom alone'}, build {os.environ['DDQA_BUILD']})")
if not a.keep:
    qa.quit_session(quiet=True)
sys.exit(0 if passed == 5 else 1)
