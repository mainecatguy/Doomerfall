"""Makes the ammo names demo (card ammotypes/07): review/ammotypes07-names with play.bat.

usage: names_demo.py <uzdoom Release folder>

DOOM.WAD E1M1 with the DRLA set and the Doomerfall mod, no Daggerfall. A row of every shell and bullet pickup, then the
rockets and cells, lies ahead of the player; walking over them shows each pickup message.
"""
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = Path(r"D:\dev\DoomDaggerfall-loop\review\ammotypes07-names")

DEMO = """version "4.10"
// Ammo names demo: one pickup of every ammo and tier in rows ahead of the player (bullets, shells, rockets, cells).
class ATNDemo : StaticEventHandler
{
	override void WorldLoaded(WorldEvent e)
	{
		if (e.IsSaveGame) return;
		let pmo = players[consoleplayer].mo;
		if (!pmo) return;
		static const String TypeNames[] = { "Clip", "Shell", "Rocket", "Cell" };
		for (int type = 0; type < 4; type++)
			for (int tier = 0; tier < 10; tier++)
			{
				Vector3 at = pmo.Vec3Angle(96 + 40 * tier, pmo.angle) + (Actor.AngleToVector(pmo.angle - 90, 40 * (type - 1.5)), 0);
				Actor.Spawn(String.Format("DFAmmo_%s_%d", TypeNames[type], tier), at);
			}
	}
}
"""

PLAY = r"""@echo off
rem The new ammo names (ammotypes 07). DOOM.WAD E1M1 with the DRLA set and the Doomerfall mod, no Daggerfall.
rem Ahead of you lie four rows of pickups, Regular nearest and Daedric farthest: from left to right bullets, shells,
rem rockets and cells. Walk over them: each pickup message gives the new name ("Picked up 4 Ebony Sand.").
rem Without Daggerfall the HUD shows Doom's own ammo names; with Daggerfall it shows these names (see the notes).
set "HERE=%~dp0"
"%HERE%uzdoom\uzdoom.exe" -iwad "D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD" -file "D:\dev\DoomDaggerfall\GameMods\DoomRL_Arsenal_1.1.5.pk3" "D:\dev\DoomDaggerfall\GameMods\DoomRL_Monsters_Beta_7.3.pk3" "D:\dev\DoomDaggerfall\GameMods\drlax_1.2b.pk3" "%HERE%doomerfall" "%HERE%doomerfall-drla" "%HERE%demo" -config "%HERE%demo.ini" -skill 3 -nomonsters +map E1M1
"""


def main():
    release = Path(sys.argv[1])
    for name, src in (("uzdoom", release), ("doomerfall", REPO / "mods/doomerfall/src"), ("doomerfall-drla", REPO / "mods/doomerfall/drla-src")):
        if (OUT / name).exists():
            shutil.rmtree(OUT / name)
        shutil.copytree(src, OUT / name, ignore=shutil.ignore_patterns("*.pdb", "*.ini", "*.log"))
    (OUT / "demo").mkdir(parents=True, exist_ok=True)
    (OUT / "demo" / "zscript.txt").write_text(DEMO)
    (OUT / "demo" / "mapinfo.txt").write_text('gameinfo { addeventhandlers = "ATNDemo" }\n')
    (OUT / "play.bat").write_text(PLAY.replace("\n", "\r\n"), newline="")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
