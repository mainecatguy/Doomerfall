"""Paired check: damage from rifle-tagged guns raises Daggerfall's Rifles use tally; Shotguns and Automatics still tally.

usage: python tools/rifle_tag/rifle_paired.py <play folder> <work folder>

<play folder> is a paired play folder (doomerfall-launcher.exe, uzdoom/, dfu/ with a portable Daggerfall Unity). It is
copied once to <work folder>/play, and doomerfall.pk3 there is built from this worktree. One launch through the launcher
and quiet_run.py, about a minute: UZDoom on DOOM.WAD E1M1 with play_drlax.bat's DRLA set and the test harness
(rifle_paired.zs); Daggerfall Unity with -dfsynctest (a blank character, every tally 0). The harness fires the Light
Carbine, two DRLA rifles, a DRLA shotgun and a DRLA chaingun in turn at fresh held-still Cyberdemons and logs the damage
each dealt.

Checks: Daggerfall's tally (its bridge log) for Rifles is the three rifles' damage / 250, and each rifle dealt enough
to raise it; Shotguns and Automatics are their gun's damage / 250; no other skill was tallied.
"""
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
DAGGER = r"D:\dev\DoomDaggerfall\GameResources\DAGGER"
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
SECONDS = 150
HP_PER_USE = 250
RIFLES, SHOTGUNS, AUTOMATICS = 8, 4, 5
EXPECT = {"DoomerfallBoltActionRifle": RIFLES, "RLMarksmanRifle": RIFLES, "RLGaussRifle": RIFLES,
          "RLShotgun": SHOTGUNS, "RLChaingun": AUTOMATICS}
PHASE = re.compile(r"RIFLEP phase (\w+) hp=(\d+) uses=(-?\d+) shots=(\d+)")
TALLY = re.compile(r"skillxp: \+\d+ XP, pool \d+; (\d+) uses of skill (-?\d+), tally (\d+)")
BAD = re.compile(r'Script error, "(doomerfall|rifle-harness)\.pk3|(doomerfall|rifle-harness)\.pk3:zscript\S*, line \d+|\bFatal error|VM execution aborted', re.I)


def read(path):
    return path.read_text(encoding="utf-8", errors="replace").splitlines() if path.exists() else []


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, work = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
    work.mkdir(parents=True, exist_ok=True)
    play = work / "play"
    if not play.exists():
        shutil.copytree(source, play, ignore=shutil.ignore_patterns("run", "Saves"))
    subprocess.run([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(play / "doomerfall.pk3")], check=True)
    harness = work / "rifle-harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.write(Path(__file__).with_name("rifle_paired.zs"), "zscript.txt")
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "RiflePaired" }\n')

    run = play / "run"
    run.mkdir(exist_ok=True)
    # +logfile takes a plain name and writes log-<name>.txt in UZDoom's working folder (run).
    uz_log, df_log, con_log = run / "rifle-uz.log", run / "rifle-df.log", run / "log-rifle.txt"
    for path in (uz_log, df_log, con_log):
        path.unlink(missing_ok=True)
    uz = ["-noactivate", "-config", str(run / "rifle.ini"), "-savedir", str(run / "saves"), "-dfbridgelog", str(uz_log),
          "+logfile", "rifle", "-nosound", "-noautoload", "-skill", "3", "-nomonsters", "+map", "E1M1", "+vid_fullscreen", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", DAGGER, "-screen-fullscreen", "0", "-screen-width", "640",
          "-screen-height", "360"]
    command = [sys.executable, QUIET, "--timeout", str(SECONDS), "--", str(play / "doomerfall-launcher.exe"), "--minimized",
               "--uzdoom", str(play / "uzdoom" / "uzdoom.exe"), "--dfu", str(play / "dfu" / "DaggerfallUnity.exe"), "--iwad", IWAD,
               "--uzdoom-cwd", str(run), "--log", str(run / "rifle-launcher.log")]
    for mod in [MODS / f for f in DRLA] + [play / "doomerfall.pk3", harness]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + SECONDS
    while time.time() < end and proc.poll() is None:
        con = read(con_log)
        if any("RIFLEP done" in l or "RIFLEP absent" in l or BAD.search(l) for l in con):
            time.sleep(3)
            break
        time.sleep(1)
    if proc.poll() is None:  # only the process tree this script started
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()

    con, df_lines = read(con_log), read(df_log)
    for l in con:
        if "RIFLEP" in l or BAD.search(l):
            print("uz", l)
    for l in df_lines:
        if "skillxp:" in l:
            print("df", l)
    phases = {m.group(1): (int(m.group(2)), int(m.group(3))) for m in map(PHASE.search, con) if m}
    sent, tally = {}, {}
    for m in map(TALLY.search, df_lines):
        if m and int(m.group(1)):
            skill = int(m.group(2))
            sent[skill] = sent.get(skill, 0) + int(m.group(1))
            tally[skill] = int(m.group(3))
    dealt = lambda slot: sum(phases.get(g, (0, 0))[0] for g, s in EXPECT.items() if s == slot)

    checks = [("no script errors", not any(BAD.search(l) for l in con)), ("harness finished", any("RIFLEP done" in l for l in con))]
    for gun, slot in EXPECT.items():
        hp, uses = phases.get(gun, (0, -1))
        checks.append((f"{gun} reads skill {slot} and dealt {hp} HP", uses == slot and hp >= 3 * HP_PER_USE))
    for name, slot in (("Rifles", RIFLES), ("Shotguns", SHOTGUNS), ("Automatics", AUTOMATICS)):
        want = dealt(slot) // HP_PER_USE
        checks.append((f"Daggerfall's {name} tally is {tally.get(slot)} (from 0), expected {want}",
                       want > 0 and tally.get(slot) == want and sent.get(slot) == want))
    checks.append((f"no other skill tallied {sorted(tally)}", set(tally) == {RIFLES, SHOTGUNS, AUTOMATICS}))
    for label, ok in checks:
        print(("PASS " if ok else "FAIL ") + label)
    failed = sum(1 for _, ok in checks if not ok)
    print("RESULT", "PASS" if not failed else f"FAIL ({failed})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
