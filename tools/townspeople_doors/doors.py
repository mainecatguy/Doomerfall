r"""Townspeople through real doors: assembles a review folder and runs paired town checks, minimized.

usage: doors.py assemble | demo | run NAME --hour H [--seconds S] | check
assemble  copies batch31's UZDoom, bridge and launcher and this checkout's Daggerfall Unity build into REVIEW (with the
          find-NPC stage's data), through tools/quest_foes, then writes the demo.
demo      writes REVIEW\play.bat (town mode, clock at 06:30) and demo_start.pk3, which only moves the player once to
          the middle of town.
run       starts in town DDT07154 with Daggerfall's clock set to hour H (-dftownhour) and -dftownreport, stands still
          for S seconds (default 45, about 9 game minutes), and prints Daggerfall's town lines: the door count, the
          two-day schedule sweep, who is out by hour, and the live poll checks.
check     E1M1 of DOOM.WAD with no bridge, stock and with DRLA (quest_foes' check).
"""
import os
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ.setdefault("QF_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\townspeople-doors")
for key, value in (("QF_UZ", r"batch31\uzdoom"), ("QF_BRIDGE", r"batch31\bridge"), ("QF_LAUNCHER", r"batch31\launcher")):
    os.environ.setdefault(key, value)
import types  # noqa: E402

# quest_foes.py parses its command line and runs at import, so only its definitions (before the parser) are loaded.
_source = (HERE.parent / "quest_foes" / "quest_foes.py").read_text()
qf = types.ModuleType("quest_foes")
qf.__file__ = str(HERE.parent / "quest_foes" / "quest_foes.py")
exec(compile(_source[:_source.index("ap = argparse.ArgumentParser()")], qf.__file__, "exec"), qf.__dict__)

# Moves the player into town in front of a building door (as tools/townspeople/harness.zs), stands, and counts the
# townspeople Doom shows every 5 seconds.
HARNESS = """version "4.10"
class TDHarness : EventHandler
{
    static const double DOORDATA[] = { @DOOR@ };
    int tics, placed;
    override void WorldTick()
    {
        if (!playeringame[0] || !players[0].mo) return;
        let p = players[0].mo;
        p.bNOTARGET = true;
        players[0].cheats |= CF_GODMODE;
        tics++;
        if (placed < 420)
        {
            if (level.maptime < 8 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) return;
            vector2 normal = (DOORDATA[3], DOORDATA[4]);
            p.SetOrigin(((DOORDATA[0], DOORDATA[1]) + normal * 64, DOORDATA[2]), false);
            p.vel = (0, 0, 0);
            p.angle = atan2(normal.y, normal.x);
            placed++;
            tics = 0;
            return;
        }
        if (tics % 175 == 0)
        {
            int count = 0;
            let it = ThinkerIterator.Create((class<Actor>)("DFTownsperson"));
            while (it.Next()) count++;
            Console.Printf("TDROWS %d at %d s", count, tics / 35);
        }
        if (tics == @TICS@)
            Console.Printf("TDDONE");
    }
}
"""


BRIEF = False  # run --brief: only the clock, the town sweep line and the live totals


def middle_door():
    """The town building door nearest the middle of town ("1" rows are Privateer's Hold)."""
    rows = [l.split() for l in qf.ddt_lumps(qf.REVIEW / "data" / "cache" / "T07154.ddt")["DDDOORS"].decode().splitlines() if l.startswith("0 ")]
    mx, my = sum(float(r[3]) for r in rows) / len(rows), sum(float(r[4]) for r in rows) / len(rows)
    return min(rows, key=lambda r: (float(r[3]) - mx) ** 2 + (float(r[4]) - my) ** 2)


# The demo's only change: once the town is live, put the player in front of a door in the middle of town.
DEMO = """version "4.10"
class TDDemoStart : EventHandler
{
    static const double DOORDATA[] = { @DOOR@ };
    bool done;
    override void WorldTick()
    {
        if (done || !playeringame[0] || !players[0].mo || level.maptime < 8 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) return;
        let p = players[0].mo;
        vector2 normal = (DOORDATA[3], DOORDATA[4]);
        p.SetOrigin(((DOORDATA[0], DOORDATA[1]) + normal * 64, DOORDATA[2]), false);
        p.vel = (0, 0, 0);
        p.angle = atan2(normal.y, normal.x) + 180;
        done = true;
    }
}
"""

PLAY = r"""@echo off
rem Townspeople through real doors: Gothway Garden at 06:30 (change HOUR below for another time; 21.5 is bedtime).
rem You start in the middle of town. Watch house doors: people come out of them as they wake and go in again at night;
rem nobody should appear or vanish in the open street. Daggerfall's log is run\play-df.log.
cd /d "%~dp0"
set HOUR=6.5
if not exist run\saves mkdir run\saves
set G=D:\dev\DoomDaggerfall\GameResources
set M=D:\dev\DoomDaggerfall\GameMods
start "" doomerfall-launcher.exe --uzdoom "%~dp0uzdoom\uzdoom.exe" --dfu "%~dp0dfu\DaggerfallUnity.exe" --iwad "%G%\wads\DOOM2.WAD" --uzdoom-cwd "%~dp0run" --log "%~dp0run\play-launcher.log" ^
 --mod "%M%\DoomRL_Arsenal_1.1.5.pk3" --mod "%M%\DoomRL_Monsters_Beta_7.3.pk3" --mod "%M%\drlax_1.2b.pk3" ^
 --mod "%~dp0data\ddruntime.pk3" --mod "%~dp0data\overworld.pk3" --mod "%~dp0data\privateershold.wad" --mod "%~dp0data\privateershold_mesh.pk3" --mod "%~dp0data\privateershold_doors.pk3" ^
 --mod "%~dp0dfitems.pk3" --mod "%~dp0doomerfall.pk3" --mod "%~dp0doomerfall-drla.pk3" --mod "%~dp0demo_start.pk3" ^
 --uzdoom-arg -config --uzdoom-arg "%~dp0run\play.ini" --uzdoom-arg -savedir --uzdoom-arg "%~dp0run\saves" ^
 --uzdoom-arg -dfbridgelog --uzdoom-arg "%~dp0run\play-uz.log" --uzdoom-arg -ddtowncache --uzdoom-arg "%~dp0data\cache" ^
 --uzdoom-arg -ddconverter --uzdoom-arg "%~dp0data\converter\DungeonConverter.exe" --uzdoom-arg -ddarena2 --uzdoom-arg "%G%\DAGGER\ARENA2" ^
 --uzdoom-arg +map --uzdoom-arg DDT07154 ^
 --dfu-arg -dfsynctest --dfu-arg "%G%\DAGGER" --dfu-arg -dfbridgelog --dfu-arg "%~dp0run\play-df.log" --dfu-arg -dftownhour --dfu-arg %HOUR%
"""


def demo():
    with zipfile.ZipFile(qf.REVIEW / "demo_start.pk3", "w") as z:
        z.writestr("zscript.txt", DEMO.replace("@DOOR@", ", ".join(middle_door()[3:8])))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "TDDemoStart" }\n')
    (qf.REVIEW / "play.bat").write_text(PLAY, newline="\r\n")
    for old in ("play-b0c00y13.bat", "play-m0c00y11.bat"):
        (qf.REVIEW / old).unlink(missing_ok=True)
    print("demo", qf.REVIEW / "play.bat")


def run(name, hour, seconds):
    runs = qf.REVIEW / "run"
    runs.mkdir(parents=True, exist_ok=True)
    harness = runs / f"{name}_harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", HARNESS.replace("@TICS@", str(seconds * 35)).replace("@DOOR@", ", ".join(middle_door()[3:8])))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "TDHarness" }\n')
    console, uz_log, df_log = qf.launch(name, ["-file", str(harness)], ["-dftownreport", "-dftownhour", str(hour)], seconds + 60, "TDDONE", town=True)
    for line in qf.read(console).splitlines():
        if line.startswith("TDROWS") or any(k in line for k in qf.FATAL):
            print("UZ", line[:200])
    import re
    totals, visible = [0, 0, 0, 0], []
    for line in qf.read(df_log).splitlines():
        live = re.search(r"live since last report: (\d+) moves .* (\d+) shown and (\d+) hidden by schedule, (\d+) of them", line)
        if live:
            totals = [t + int(v) for t, v in zip(totals, live.groups())]
            if any(int(v) for v in (live.group(1), live.group(4))):
                print("DF", line[:400])
            continue
        report = re.search(r"report hour ([\d.]+) .* visible (\d+)", line)
        if report:
            visible.append((report.group(1), int(report.group(2))))
            continue
        if ("town:" in line and "town: person" not in line) or "exception" in line.lower():
            if not BRIEF or "exception" in line.lower() or "clock set" in line or ("sweep over" in line and len(visible) == 0 and "Daggerfall city" not in line):
                print("DF", line[:700])
    if visible:
        print(f"LIVE {len(visible)} reports, hours {visible[0][0]}-{visible[-1][0]}, listed {min(v for _, v in visible)}-{max(v for _, v in visible)};"
              f" {totals[0]} moves over a cell, {totals[1]} shown and {totals[2]} hidden by schedule, {totals[3]} away from every door")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "assemble":
        qf.assemble(None)
        demo()
    elif command == "demo":
        demo()
    elif command == "run":
        a = sys.argv
        BRIEF = "--brief" in a
        run(a[2], float(a[a.index("--hour") + 1]), int(a[a.index("--seconds") + 1]) if "--seconds" in a else 45)
    elif command == "check":
        qf.check() if hasattr(qf, "check") else sys.exit("quest_foes has no check")
    else:
        sys.exit(__doc__)
