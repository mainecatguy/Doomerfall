"""maploot 02 demo: two converted dungeons with different loot leans, playable in UZDoom with DRLA, DRLA X and
doomerfall.pk3 (no Daggerfall). Writes <review>/maploot-dungeon-loot with play.bat (first dungeon) and play2.bat.

usage: python make_demo.py <converter.exe> <uzdoom folder> <dungeon 1> <dungeon 2>
"""
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
G = Path(r"D:\dev\DoomDaggerfall")
OUT = Path(r"D:\dev\DoomDaggerfall-loop\review\maploot-dungeon-loot")
ARENA2 = G / "GameResources/DAGGER/ARENA2"


def main():
    conv, uz, targets = sys.argv[1], Path(sys.argv[2]), sys.argv[3:5]
    OUT.mkdir(parents=True, exist_ok=True)
    if not (OUT / "uzdoom").exists():
        shutil.copytree(uz, OUT / "uzdoom", ignore=shutil.ignore_patterns("*.ini", "log*", "*.log", "save*"))
    subprocess.run([sys.executable, str(REPO / "scripts/doomerfall/build_pk3.py"), str(OUT / "doomerfall.pk3")], check=True, stdout=subprocess.DEVNULL)
    mods = " ".join(f'"{G / "GameMods" / n}"' for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"))
    readme = ["maploot 02 demo: DRLA X loot in converted Daggerfall dungeons (no Daggerfall running, so guns are picked up",
              "by Doom directly here; in the real game Use puts them in Daggerfall's inventory). No monsters.", ""]
    for n, target in enumerate(targets, 1):
        folder = OUT / f"dungeon{n}"
        res = subprocess.run([conv, target, "--out", str(folder), "--arena2", str(ARENA2)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        wad = next(folder.glob("*.wad"))
        lines = [l for l in res.stdout.splitlines() if l.startswith(("loot", "pickups:"))]
        data = wad.read_bytes()
        mapname = "MAP01"
        import struct
        cnt, off = struct.unpack_from("<ii", data, 4)
        names = [data[off + 16 * k + 8:off + 16 * k + 16].rstrip(b"\0").decode() for k in range(cnt)]
        if "TEXTMAP" in names:
            mapname = names[names.index("TEXTMAP") - 1]
        bat = OUT / ("play.bat" if n == 1 else f"play{n}.bat")
        bat.write_text(f'@echo off\r\ncd /d "%~dp0"\r\nstart "" uzdoom\\uzdoom.exe -iwad "{G / "GameResources/wads/DOOM.WAD"}" -config demo.ini '
                       f'-noautoload -nomonsters -skill 3 -file {mods} doomerfall.pk3 "dungeon{n}\\{wad.name}" +map {mapname}\r\n')
        readme += [f"{bat.name}: {target}", *("  " + l for l in lines), ""]
    readme += ["Look for: guns (more of the leaned family), mod packs, powerups, backpacks, small caches of 1-3 items on one",
               "spot (supply crate contents), in rooms and in long hallways, on top of the usual health and ammo."]
    (OUT / "README.txt").write_text("\n".join(readme))  # text mode writes Windows line ends
    print((OUT / "README.txt").read_text())


if __name__ == "__main__":
    main()
