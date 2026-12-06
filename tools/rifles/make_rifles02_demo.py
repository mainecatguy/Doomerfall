"""Builds the rifles 02 review demo: standalone UZDoom on DOOM2 MAP01 with Doomerfall's new rifles in hand.

usage: python tools/rifles/make_rifles02_demo.py <uzdoom.exe> <demo folder>

play.bat: DRLA + doomerfall.pk3 + a tiny giver pk3 (Bolt-Action, Infantry, Lever-Action, Hunting rifles, DRLA's Battle
Rifle for comparison, 400 bullets). play-schism.bat: the same plus the patched Schism copies and modcompat.pk3, and the
Heavy Rifle. Not part of the game; no Daggerfall (Daggerfall's damage rules are not applied).
"""
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
WADS = r"D:\dev\DoomDaggerfall\GameResources\wads"
MODS = r"D:\dev\DoomDaggerfall\GameMods"
COMPAT = r"D:\dev\DoomDaggerfall-build\modcompat"
GIVER = '''version "4.10"
class Rifles02Demo : EventHandler
{
	override void WorldTick()
	{
		let mo = players[consoleplayer].mo;
		if (!mo || level.maptime != 5) return;
		static const String guns[] = { "DoomerfallBoltActionRifle", "DoomerfallInfantryRifle", "DoomerfallLeverActionRifle",
			"DoomerfallHuntingRifle", "DoomerfallHeavyRifle", "RLBattleRifle" };
		for (int i = 0; i < guns.Size(); i++) { class<Actor> k = guns[i]; if (k) mo.GiveInventory((class<Inventory>)(k), 1); }
		mo.GiveInventory("Backpack", 1);
		mo.GiveInventory("Clip", 400);
		mo.GiveInventory("Shell", 50);
	}
}
'''


def main():
    exe, demo = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    game = demo / "game"
    game.mkdir(parents=True, exist_ok=True)
    if not (game / "uzdoom").exists():
        shutil.copytree(exe.parent, game / "uzdoom", ignore=shutil.ignore_patterns("*.ini", "*.log", "*.pdb"))
    subprocess.run([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(game / "doomerfall.pk3")], check=True)
    subprocess.run([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), "--drla", str(game / "doomerfall-drla.pk3")], check=True)
    subprocess.run([sys.executable, str(REPO / "scripts" / "modcompat" / "build_pk3.py"), str(game / "modcompat.pk3")], check=True)
    with zipfile.ZipFile(game / "rifles02-demo.pk3", "w") as z:
        z.writestr("zscript.txt", GIVER)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "Rifles02Demo" }\n')
    shutil.copy2(REPO / "credits.txt", demo / "credits.txt")
    drla = " ".join(f'"{MODS}\\{f}"' for f in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"))
    base = (f'start "" "%~dp0game\\uzdoom\\{exe.name}" -iwad "{WADS}\\DOOM2.WAD" -config "%~dp0game\\demo.ini" '
            f'-skill 3 +map MAP01 -file ')
    (demo / "play.bat").write_text(
        "@echo off\nrem Rifles 02 demo: the four new rifles and DRLA's Battle Rifle on key 4, 400 bullets. Alt fire scopes the Hunting Rifle.\n"
        + base + drla + ' "%~dp0game\\doomerfall.pk3" "%~dp0game\\rifles02-demo.pk3"\n', newline="\r\n")
    (demo / "play-schism.bat").write_text(
        "@echo off\nrem Rifles 02 demo with Schism: adds the Heavy Rifle (needs the patched Schism copies from scripts/modcompat/patch_mods.py).\n"
        + base + f'"{COMPAT}\\schism-dfc.pk3" "{COMPAT}\\schism-patch-dfc.pk3" ' + drla
        + ' "%~dp0game\\doomerfall.pk3" "%~dp0game\\doomerfall-drla.pk3" "%~dp0game\\modcompat.pk3" "%~dp0game\\rifles02-demo.pk3"\n', newline="\r\n")
    print("wrote", demo)


if __name__ == "__main__":
    main()
