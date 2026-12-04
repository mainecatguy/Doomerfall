"""The spread hook (StateProvider.DD_Spread, Inventory.ModifySpread) changes nothing without a Daggerfall character:
DOOM.WAD E1M1, stock and with play_drlax.bat's DRLA set, no Doomerfall mod and no bridge. The player fires the
shotgun 6 times with a fixed -rngseed in two engine pk3s, the one under test and one without the change, and every
puff must land in the same place.

usage: python quiet_run.py --timeout 300 -- python tools/shotguns/spread_e1m1.py <uzdoom.exe> <uzdoom.pk3 without the change> <work folder>
The exe's own uzdoom.pk3 is the one under test; the other is copied next to a second copy of the exe.
"""
import re, shutil, subprocess, sys, time, zipfile
from pathlib import Path

IWAD = Path(r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD")
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
# DRLAX prints a harmless 'Script error, "translation" line 1' in every engine, so only fatal ones and the harness's own.
BAD = re.compile(r'Script error, "(e1spread|uzdoom)\.pk3|(e1spread|uzdoom)\.pk3:zscript\S*, line \d+|\bFatal error|VM execution aborted', re.I)
HARNESS = """version "4.10"
class E1Spread : EventHandler
{
	int shots, fireTic;
	override void WorldThingSpawned(WorldEvent e)
	{
		let a = e.Thing;
		if (a && fireTic > 0 && (a.GetClassName() == 'BulletPuff' || a.GetClassName() == 'RLBulletPuff'))
			Console.Printf("E1SPREAD puff %d %.3f %.3f %.3f", shots, a.pos.X, a.pos.Y, a.pos.Z);
	}
	override void WorldTick()
	{
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		if (!mo || level.maptime < 20) return;
		if (level.maptime == 20)
		{
			String n = "RLShotgun"; // DRLA's own shotgun (A_FireBullets) when DRLA is loaded (looked up at run time)
			class<Weapon> k = n;
			if (!k) k = "Shotgun";
			mo.GiveInventory(k, 1); mo.GiveInventory("Shell", 50);
			p.PendingWeapon = Weapon(mo.FindInventory(k));
		}
		p.attackdown = false;
		if (shots >= 6) { if (level.maptime - fireTic > 60) { Console.Printf("E1SPREAD done %s", p.ReadyWeapon ? p.ReadyWeapon.GetClassName() : 'None'); shots = 99; } return; }
		if ((p.WeaponState & WF_WEAPONREADY) && p.PendingWeapon == WP_NOCHANGE && p.ReadyWeapon && level.maptime - fireTic > 10)
		{
			let w = p.ReadyWeapon;
			if (w.AmmoType1) { mo.GiveInventory(w.AmmoType1, 1); let m = mo.FindInventory(w.AmmoType1); if (m) m.Amount = max(m.Amount, min(8, m.MaxAmount)); }
			shots++; fireTic = level.maptime; mo.FireWeapon(null);
		}
	}
}
"""


def run(exe, files, work, name):
    out = work / f"{name}.out"
    args = [str(exe), "-iwad", str(IWAD), "-file", *map(str, files), "-config", str(work / f"{name}.ini"), "-nosound",
            "-noautoload", "-noactivate", "-stdout", "-nomonsters", "-rngseed", "777", "+i_pauseinbackground", "0",
            "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "-width", "320",
            "-height", "200", "-skill", "3", "+map", "E1M1"]
    with open(out, "wb") as f:
        p = subprocess.Popen(args, cwd=work, stdout=f, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 40
        try:
            while p.poll() is None and time.monotonic() < deadline:
                time.sleep(0.2)
                text = out.read_text(errors="replace")
                if "E1SPREAD done" in text or BAD.search(text):
                    break
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
    return out.read_text(errors="replace").splitlines()


def main():
    exe, oldpk3, work = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    work.mkdir(parents=True, exist_ok=True)
    olddir = work / "old-engine"
    olddir.mkdir(exist_ok=True)
    for f in exe.parent.iterdir():
        if f.is_file() and f.name != "uzdoom.pk3":
            shutil.copy2(f, olddir / f.name)
    shutil.copy2(oldpk3, olddir / "uzdoom.pk3")
    harness = work / "e1spread.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", HARNESS)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "E1Spread" }\n')
    fails = 0
    for setname, files in (("stock", [harness]), ("drla", [MODS / n for n in DRLA] + [harness])):
        got = {}
        for which, e in (("new", exe), ("old", olddir / exe.name)):
            lines = run(e, files, work, f"{setname}-{which}")
            bad = [l for l in lines if BAD.search(l)]
            done = [l for l in lines if "E1SPREAD done" in l]
            got[which] = [l for l in lines if l.startswith("E1SPREAD puff")]
            ok = not bad and done and len(got[which]) > 0
            fails += not ok
            print(f"{'PASS' if ok else 'FAIL'} {setname} {which}: E1M1 ran, {done[0] if done else 'not done'}, {len(got[which])} puffs {bad[:2]}")
        same = got["new"] == got["old"]
        fails += not same
        print(f"{'PASS' if same else 'FAIL'} {setname}: every puff lands in the same place with and without the change")
    print(f"RESULT {'FAIL' if fails else 'PASS'}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
