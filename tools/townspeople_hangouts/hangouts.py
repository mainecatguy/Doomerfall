r"""Townspeople hangouts: a live look at the City of Daggerfall's crowds, with screenshots.

usage: hangouts.py assemble | run NAME --hour H [--seconds S] [--review DIR] | demo
assemble  copies this lane's UZDoom (DoomDaggerfall-build\uzdoom-hangouts) and Daggerfall Unity build into REVIEW,
          with batch31's bridge and launcher, through tools/quest_foes, and writes the demo.
run       starts in the City of Daggerfall (DDT09183) with Daggerfall's clock at hour H. The harness waits for the town,
          then three times moves the player next to the densest knot of townspeople Doom shows and asks for a
          screenshot (through -ddqa's "con screenshot"). Every 5 s it prints the largest number of townspeople within
          5 m and 10 m of any one of them. --review runs the same with another review folder's build (for a before).
demo      writes REVIEW\play.bat: the City of Daggerfall at noon.
"""
import os
import sys
import time
import types
import zipfile
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REVIEW_DIR = r"D:\dev\DoomDaggerfall-loop\review\townspeople-hangouts"
if "--review" in sys.argv:
    REVIEW_DIR = sys.argv[sys.argv.index("--review") + 1]
os.environ["QF_REVIEW"] = REVIEW_DIR
for key, value in (("QF_UZ", r"uzdoom-hangouts"), ("QF_BRIDGE", r"batch31\bridge"), ("QF_LAUNCHER", r"batch31\launcher")):
    os.environ.setdefault(key, value)

_source = (HERE.parent / "quest_foes" / "quest_foes.py").read_text()
qf = types.ModuleType("quest_foes")
qf.__file__ = str(HERE.parent / "quest_foes" / "quest_foes.py")
exec(compile(_source[:_source.index("ap = argparse.ArgumentParser()")].replace('"DDT07154"', '"DDT09183"'), qf.__file__, "exec"), qf.__dict__)

HARNESS = """version "4.10"
class THHarness : EventHandler
{
    int tics, stage, shots, wait;
    Actor Densest(double r, out int best)
    {
        best = 0;
        Actor pick = null;
        let it = ThinkerIterator.Create((class<Actor>)("DFTownsperson"));
        Actor a;
        while (a = Actor(it.Next()))
        {
            if (a.bINVISIBLE) continue;
            int n = 0;
            let jt = ThinkerIterator.Create((class<Actor>)("DFTownsperson"));
            Actor b;
            while (b = Actor(jt.Next()))
                if (!b.bINVISIBLE && a.Distance2D(b) <= r) n++;
            if (n > best) { best = n; pick = a; }
        }
        return pick;
    }
    override void WorldTick()
    {
        if (!playeringame[0] || !players[0].mo) return;
        let p = players[0].mo;
        p.bNOTARGET = true;
        players[0].cheats |= CF_GODMODE;
        if (level.maptime < 8 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) return;
        tics++;
        if (tics % 175 == 0)
        {
            int count = 0, n5, n10;
            let it = ThinkerIterator.Create((class<Actor>)("DFTownsperson"));
            Actor a;
            while (a = Actor(it.Next())) if (!a.bINVISIBLE) count++;
            Densest(150, n5); Densest(300, n10);
            Console.Printf("THROWS %d shown, most within 5 m %d, within 10 m %d, at %d s", count, n5, n10, tics / 35);
        }
        // Every 20 s: go to the densest knot (within 10 m), then 8 s later stand back from it and take a picture.
        if (tics % 700 == 350 && shots < 3)
        {
            int n;
            Actor knot = Densest(300, n);
            if (knot)
            {
                // A different knot each time: step away from the last one first.
                vector2 off = (cos(shots * 120.0), sin(shots * 120.0)) * 200;
                p.SetOrigin((knot.pos.xy + off, knot.pos.z), false);
                p.vel = (0, 0, 0);
                p.angle = atan2(-off.y, -off.x);
                Console.Printf("THMOVE to knot of %d near %.0f,%.0f", n, knot.pos.x, knot.pos.y);
            }
        }
        if (tics % 700 == 630 && shots < 3)
        {
            Console.Printf("THSHOT %d", shots);
            shots++;
        }
        if (tics == @TICS@)
            Console.Printf("THDONE");
    }
}
"""

PLAY = r"""@echo off
rem Townspeople hangouts: the City of Daggerfall at noon (change HOUR below; 20 is evening).
rem Walk the streets: people stand in couples and small circles at open spots near houses, shops and taverns, or alone
rem near a door; no building should have a crowd of 20 at its door. Daggerfall's log is run\play-df.log.
cd /d "%~dp0"
set HOUR=12
if not exist run\saves mkdir run\saves
set G=D:\dev\DoomDaggerfall\GameResources
set M=D:\dev\DoomDaggerfall\GameMods
start "" doomerfall-launcher.exe --uzdoom "%~dp0uzdoom\uzdoom.exe" --dfu "%~dp0dfu\DaggerfallUnity.exe" --iwad "%G%\wads\DOOM2.WAD" --uzdoom-cwd "%~dp0run" --log "%~dp0run\play-launcher.log" ^
 --mod "%M%\DoomRL_Arsenal_1.1.5.pk3" --mod "%M%\DoomRL_Monsters_Beta_7.3.pk3" --mod "%M%\drlax_1.2b.pk3" ^
 --mod "%~dp0data\ddruntime.pk3" --mod "%~dp0data\overworld.pk3" --mod "%~dp0data\privateershold.wad" --mod "%~dp0data\privateershold_mesh.pk3" --mod "%~dp0data\privateershold_doors.pk3" ^
 --mod "%~dp0dfitems.pk3" --mod "%~dp0doomerfall.pk3" --mod "%~dp0doomerfall-drla.pk3" ^
 --uzdoom-arg -config --uzdoom-arg "%~dp0run\play.ini" --uzdoom-arg -savedir --uzdoom-arg "%~dp0run\saves" ^
 --uzdoom-arg -dfbridgelog --uzdoom-arg "%~dp0run\play-uz.log" --uzdoom-arg -ddtowncache --uzdoom-arg "%~dp0data\cache" ^
 --uzdoom-arg -ddconverter --uzdoom-arg "%~dp0data\converter\DungeonConverter.exe" --uzdoom-arg -ddarena2 --uzdoom-arg "%G%\DAGGER\ARENA2" ^
 --uzdoom-arg +map --uzdoom-arg DDT09183 ^
 --dfu-arg -dfsynctest --dfu-arg "%G%\DAGGER" --dfu-arg -dfbridgelog --dfu-arg "%~dp0run\play-df.log" --dfu-arg -dftownhour --dfu-arg %HOUR%
"""


def demo():
    (qf.REVIEW / "play.bat").write_text(PLAY, newline="\r\n")
    print("demo", qf.REVIEW / "play.bat")


def run(name, hour, seconds):
    runs = qf.REVIEW / "run"
    shots = runs / f"shots-{name}"
    qa = runs / f"qa-{name}"
    for d in (shots, qa):
        d.mkdir(parents=True, exist_ok=True)
    (qa / "inbox.txt").write_text("")
    harness = runs / f"{name}_harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", HARNESS.replace("@TICS@", str(seconds * 35)))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "THHarness" }\n')
    extra_uz = ["-file", str(harness), "-ddqa", str(qa), "+screenshot_dir", str(shots), "+vid_defwidth", "1280", "+vid_defheight", "720"]
    # quest_foes.launch with a screenshot request whenever the harness prints THSHOT.
    console = runs / f"log-{name}.txt"
    orig_sleep = qf.time.sleep
    asked = set()

    def sleep(t):
        orig_sleep(t)
        for line in qf.read(console).splitlines():
            if line.startswith("THSHOT") and line not in asked:
                asked.add(line)
                with open(qa / "inbox.txt", "a") as f:
                    f.write(f"s{len(asked)} con screenshot\n")
    qf.time = types.SimpleNamespace(sleep=sleep, time=time.time)
    console, uz_log, df_log = qf.launch(name, extra_uz, ["-dftownreport", "-dftownhour", str(hour)], seconds + 120, "THDONE", town=True)
    for line in qf.read(console).splitlines():
        if line.startswith(("THROWS", "THMOVE", "THSHOT")) or any(k in line for k in qf.FATAL):
            print("UZ", line[:200])
    for line in qf.read(df_log).splitlines():
        if ("town:" in line and "town: person" not in line and "town: habits" not in line) or "exception" in line.lower():
            if "clock set" in line or "places" in line or "exception" in line.lower() or "hangout" in line:
                print("DF", line[:400])
    print("screenshots:", sorted(str(p) for p in shots.glob("*")))


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "assemble":
        qf.assemble(None)
        demo()
    elif command == "demo":
        demo()
    elif command == "run":
        a = sys.argv
        run(a[2], float(a[a.index("--hour") + 1]), int(a[a.index("--seconds") + 1]) if "--seconds" in a else 90)
    else:
        sys.exit(__doc__)
