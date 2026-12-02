"""Demo of stacked damage (damagestacking 01): UZDoom on DOOM.WAD E1M1 (monsters on) with doomerfall.pk3 and a fake
Daggerfall character sheet that the owner picks: "full" (Strength, Agility, Luck 100; Shotguns, Automatics, Explosives,
Pistols 100) or "low" (Strength 0, Agility 0, Luck 50; those skills 50). Damage numbers over monsters show each hit.

usage: python tools/damagestacking/demo.py <uzdoom.exe> <doomerfall_bridge.dll> <folder with doomerfall.pk3> [full|low]
"""
import subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "automatics"))
import automatics_test as at  # noqa: E402
import stacking_test as st  # noqa: E402


def main():
    exe, dll, folder = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    cfg = sys.argv[4] if len(sys.argv) > 4 else "full"
    at.RULES = st.rules()
    peer = at.Peer(dll)
    peer.sheet(cfg)
    args = [str(exe), "-iwad", str(at.IWAD), "-file", str(folder / "doomerfall.pk3"), "-config", str(folder / "demo.ini"),
            "-noautoload", "-skill", "3", "+map", "E1M1", "+give", "all", "-dfbridge", peer.id]
    p = subprocess.Popen(args, cwd=folder)
    try:
        while p.poll() is None:
            peer.pump()
            time.sleep(0.01)
    finally:
        peer.close()


if __name__ == "__main__":
    main()
