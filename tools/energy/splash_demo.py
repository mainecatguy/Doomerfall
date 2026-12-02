"""Hands-on demo of the Energy Weapons splash (energysplash 01): E1M1 with the DRLA set, a fake Daggerfall character
whose Energy Weapons perks give 20% splash (10% for wide-cone guns), and a pack of imps to shoot.

usage: python tools/energy/splash_demo.py <uzdoom.exe> <doomerfall_bridge.dll> <work folder>

Opens a normal UZDoom window. Console: `give RLBFG9000`, `give RLPlasmaShotgunMkII`, `give RLLaserShotgun` (10%),
`give RLRailgun`,
`give RLPlasmaRifle`, `give cell 300`. Every splash is logged to <work>/demo.out ("energy: splash ...": its share in bp,
how many hits it merged, the gun). Close the window to end.
"""
import subprocess, sys, time, zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import energy_test as et  # noqa: E402

HANDLER = '''version "4.10"
class SplashDemo : EventHandler
{
	bool placed;
	override void WorldTick()
	{
		PerkRuleFeed.Sync();
		let mo = players[consoleplayer].mo;
		if (placed || !mo || level.maptime < 10) return;
		placed = true;
		for (int i = 0; i < 24; i++)
			Actor.Spawn("DoomImp", mo.Vec3Offset(256 + (i % 6) * 40, -100 + (i / 6) * 40, 0));
		mo.GiveInventory("RLBFG9000", 1);
		mo.GiveInventory("RLPlasmaShotgunMkII", 1);
		mo.GiveInventory("Cell", 300);
	}
}
'''


def main():
    exe, dll, work = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    work.mkdir(parents=True, exist_ok=True)
    mod = work / "doomerfall.pk3"
    subprocess.run([sys.executable, str(et.REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(mod)], check=True)
    harness = work / "splashdemo.pk3"
    feed = Path(__file__).with_name("energy_test.zs").read_text()
    feed = feed[feed.index("class PerkRuleFeed"):]
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", HANDLER + feed)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "SplashDemo" }\n')
    peer = et.Peer(dll)
    peer.sheet("splash")
    args = [str(exe), "-iwad", str(et.IWAD), "-file", *map(str, [et.MODS / n for n in et.DRLA] + [mod, harness]),
            "-config", str(work / "demo.ini"), "-stdout", "+set", "dd_perklog", "1", "+set", "dd_ruletest", "1",
            "+map", "E1M1", "-dfbridge", peer.id]
    try:
        with open(work / "demo.out", "wb") as f:
            p = subprocess.Popen(args, cwd=work, stdout=f, stderr=subprocess.STDOUT)
            while p.poll() is None:
                peer.pump()
                time.sleep(0.01)
    finally:
        peer.close()


if __name__ == "__main__":
    main()
