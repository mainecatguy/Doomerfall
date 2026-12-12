"""Load and death audit (work/notes/20261212-092935.md): paired runs in the clean_load kit (tools/clean_load assemble).

usage: load_audit.py hold | move
hold: Doom's -ddloadinghold 75000 holds the game 20 s into the map and blocks its main thread for 75 s (Doom publishes
  nothing, as in a 150 s conversion). Daggerfall (-dfloadingpausetest) must stay paused until Doom's hold ends, not
  release at 60 s: tools/loading_hold/check_df_pause.py in its normal mode, and Daggerfall must log that Doom's process
  still runs.
move: Doom's -dfloadtest cycle saves, changes the game and loads the save. Daggerfall's -dfloadaudittest sends a quest
  move just after the save, so the load starts while it is under way. Both games must drop it at the load, nothing of it
  may run after, and Doom's own load test must pass (hp and position as saved).
"""
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\clean-load")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
GROUP = 7154
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def main(mode):
    run = REVIEW / f"test-audit-{mode}"
    run.mkdir(parents=True, exist_ok=True)
    uz_log, df_log, console, launcher = run / "uz.log", run / "df.log", run / "log-audit.txt", run / "launcher.log"
    save = run / "saves" / "audit.zds"
    for path in (uz_log, df_log, console, launcher, save):
        path.unlink(missing_ok=True)
    uz = ["-noactivate", "-config", str(run / "uz.ini"), "-savedir", str(run / "saves"), "-dfbridgelog", str(uz_log), "-nosound", "-noautoload", "-skill", "3",
          "-ddtowncache", str(REVIEW / "data" / "cache"), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", "audit", "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
          "+map", f"DDT{GROUP:05d}"]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "400"]
    if mode == "hold":
        uz += ["-ddloadinghold", "75000"]
        df += ["-dfloadingpausetest"]
        done, seconds = r"block ended", 200
    else:
        uz += ["-dfloadtest", f"cycle:{save}"]
        df += ["-dfloadaudittest", str(save)]
        done, seconds = r"load test: (PASS|FAIL)", 150
    command = [sys.executable, QUIET, "--timeout", str(seconds + 40), "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(run), "--log", str(launcher)]
    for m in [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / n for n in ("dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3")]:
        command += ["--mod", str(m)]
    for a in uz:
        command += ["--uzdoom-arg", a]
    for a in df:
        command += ["--dfu-arg", a]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + seconds
    try:
        while time.time() < end and proc.poll() is None and not re.search(done, read(uz_log)):
            if any(k in read(console) for k in FATAL):
                break
            time.sleep(0.5)
        time.sleep(8 if mode == "hold" else 3)  # hold: Daggerfall's release and the poison's first tick after it
    finally:
        if proc.poll() is None:
            subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            proc.wait()
    results = []

    def case(ok, what):
        results.append(bool(ok))
        print("CASE", "pass" if ok else "FAIL", what)

    uzt, dft = read(uz_log), read(df_log)
    for line in read(console).splitlines():
        if any(k in line for k in FATAL):
            print("uz", line[:200])
    if mode == "hold":
        case(re.search(done, uzt), "Doom held the game and blocked for 75 s (" + "; ".join(re.findall(r"blocking the main thread[^\n]*|block ended[^\n]*", uzt)) + ")")
        holds = re.findall(r"loading: Doom's state is[^\n]*", dft)
        case(any("still runs" in h for h in holds), f"Daggerfall saw a state over 60 s old and checked Doom's process: {holds[:2]}")
        case(subprocess.call([sys.executable, str(REPO / "tools" / "loading_hold" / "check_df_pause.py"), str(df_log), str(uz_log)]) == 0,
             "check_df_pause.py: Daggerfall's clock and HP stayed put until Doom's hold ended")
    else:
        sent = re.search(r"quest move: a quest put the player in[^\n]*", dft)
        case(sent, f"Daggerfall sent the quest move after the save ({sent and sent.group(0)[:120]})")
        got = uzt.find("quest move: Daggerfall moved the player")
        dropped = re.search(r"quest move: dropped at stage (\d+), a game is being loaded", uzt)
        restored = uzt.find("Doom restored map")
        case(got >= 0 and dropped and got < dropped.start() < restored, f"Doom dropped the move at the load ({dropped and dropped.group(0)})")
        released = re.search(r"quest move: position sync released, a game was loaded during the quest's teleport[^\n]*", dft)
        case(released, "Daggerfall released its hold at the load")
        after = [l for l in uzt[restored:].splitlines() if "quest move:" in l] if restored >= 0 else ["(no restore)"]
        case(not after, f"nothing of the move ran after the load ({after[:3]})")
        df_after = [l for l in dft[released.end():].splitlines() if "quest move:" in l] if released else []
        case(not df_after, f"Daggerfall did nothing of the move after the load ({df_after[:3]})")
        case(re.search(r"load test: PASS", uzt), "Doom's own load test passed (hp and position as saved)")
        con = read(console)
        # The static handlers' resets must run at the synchronized load (the last such line comes after the map's start).
        # The run deals no damage and fires nothing, so the values they clear are 0 here.
        heat = re.findall(r"heat: a load or New Game cooled (\d+) guns, hottest ([\d.]+)", con)
        case(len(heat) >= 1 and int(heat[-1][0]) >= 1, f"the load reset the heat of every tracked gun (static heat handler: {heat})")
        case(re.search(r"skillxp: a load or New Game dropped", con) and re.search(r"gunmagic: a load or New Game dropped", con),
             "the load dropped the unreported XP and gun-magic remainders: " + "; ".join(re.findall(r"(?:skillxp|gunmagic): a load or New Game dropped[^\n]*", con)[-2:]))
    bad = results.count(False)
    print(f"RESULT load_audit {mode}: {len(results) - bad} passed, {bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("hold", "move"):
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
