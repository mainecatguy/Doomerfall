"""Writes a review demo for "no invisible enemies": one open room with DRLA's invisible monsters in view.

usage: python tools/no_invisible/make_demo.py <out folder> [--exe UZDOOM]

The WAD has two maps of the same room: DDSINVIS (a Daggerfall map by name, so Doomerfall makes them visible) and
MAP01 (a standard map, where DRLA's monsters stay as DRLA made them, for comparison). Across the room: three
RLStealthChaingunguy, RLStealthDoomImp, RLNightmareSpectre, RLCyberneticSpectre (Mechtre), and the controls RLSpectre
(shimmer, stays) and RLFormerCommandoChaingun. play.bat starts DDSINVIS with god mode; play-standard.bat starts MAP01.
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "tools" / "monster_deaths"))
import monster_deaths as md  # noqa: E402

MONSTERS = [(30901, 'RLStealthChaingunguy', 3), (30902, 'RLStealthDoomImp', 1), (30903, 'RLNightmareSpectre', 1),
            (30904, 'RLCyberneticSpectre', 1), (30905, 'RLSpectre', 1), (30906, 'RLFormerCommandoChaingun', 1)]


def map_lumps(name):
    t = ['namespace = "zdoom";']
    for x, y in ((-512, -768), (-512, 768), (1536, 768), (1536, -768)):
        t.append(f"vertex {{ x = {x}.0; y = {y}.0; }}")
    for i in range(4):
        t.append(f"linedef {{ v1 = {i}; v2 = {(i + 1) % 4}; sidefront = {i}; blocking = true; }}")
        t.append('sidedef { sector = 0; texturemiddle = "STONE2"; }')
    t.append('sector { heightfloor = 0; heightceiling = 256; texturefloor = "FLAT5"; textureceiling = "CEIL3_5"; lightlevel = 192; }')
    skills = "skill1 = true; skill2 = true; skill3 = true; skill4 = true; skill5 = true; single = true;"
    t.append(f"thing {{ x = -400.0; y = 0.0; angle = 0; type = 1; {skills} }}")
    y = -600
    for num, _, count in MONSTERS:
        for _ in range(count):
            t.append(f"thing {{ x = 1300.0; y = {y}.0; angle = 180; type = {num}; ambush = true; {skills} }}")
            y += 150
    return [(name, b""), ("TEXTMAP", "\n".join(t).encode()), ("ENDMAP", b"")]


BAT = r'''@echo off
rem No invisible enemies demo. %~1 picks the map: DDSINVIS (Daggerfall map, fix on) or MAP01 (standard, unchanged).
set MAP=%~1
if "%MAP%"=="" set MAP=DDSINVIS
set MODS=D:\dev\DoomDaggerfall\GameMods
"{exe}" -iwad D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD -noautoload -config "%~dp0demo.ini" -skill 3 ^
  -file "%MODS%\DoomRL_Arsenal_1.1.5.pk3" "%MODS%\DoomRL_Monsters_Beta_7.3.pk3" "%MODS%\drlax_1.2b.pk3" ^
  "%~dp0doomerfall.pk3" "%~dp0noinvis-demo.wad" +map %MAP% +god
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--exe", default=r"D:\dev\DoomDaggerfall-build\uzdoom-bugfixb\Release\uzdoom.exe")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    nums = "\n".join(f"\t{n} = {c}" for n, c, _ in MONSTERS)
    mapinfo = f"DoomEdNums\n{{\n{nums}\n}}\n"
    md.write_wad(out / "noinvis-demo.wad", [("MAPINFO", mapinfo.encode())] + map_lumps("DDSINVIS") + map_lumps("MAP01"))
    subprocess.run([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(out / "doomerfall.pk3")], check=True)
    (out / "play.bat").write_text(BAT.replace("{exe}", a.exe), newline="\r\n")
    (out / "play-standard.bat").write_text('@echo off\r\ncall "%~dp0play.bat" MAP01\r\n')
    print("wrote", out)


if __name__ == "__main__":
    main()
