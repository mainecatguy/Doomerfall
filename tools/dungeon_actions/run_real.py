"""The real dungeon action records in their real converted dungeons, with both real games, minimized.

usage: run_real.py GROUP [--root DIR]
GROUP is the location group whose town door leads into the dungeon (9134 Lysandus' Tomb, 0 Mantellan Crux;
ddruntime.groups.tsv). take: tools/runtime_dungeons/run_entries.py enters by the real door, and real_harness.zs sets
off the map's own type 31, 11 and 12 records through their own triggers, then autosaves. load: loads that autosave in
fresh copies of both games and sets off the type 31 records again. Daggerfall runs with -dfactiontest (answers riddles,
closes texts, logs globals 36 and 43). Logs go to <root>/test/real-<GROUP>.
"""
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[sys.argv.index("--root") + 1]) if "--root" in sys.argv else Path(r"D:\dev\DoomDaggerfall-loop\review\dungeon-actions")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
DF_TEST = ["-dfactiontest", "two,one,bow", "36,43"]  # Mantellan Crux's riddles in map order: 5423 (wrong on purpose), 5406 "one", 5404 "bow"


def read(p):
    return p.read_text(errors="replace") if p.exists() else ""


def pk3(path, load):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", (HERE / "real_harness.zs").read_text().replace("@LOADRUN@", "1" if load else "0"))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "DAReal" }\n')
    return path


def main():
    group = int(sys.argv[1])
    out = ROOT / "test" / f"real-{group}"
    out.mkdir(parents=True, exist_ok=True)
    data = ROOT / "data"
    take = [sys.executable, str(HERE.parent / "runtime_dungeons" / "run_entries.py"), "--uzdoom", str(ROOT / "uzdoom" / "uzdoom.exe"), "--kit", str(ROOT),
            "--data", str(data), "--converter", str(data / "converter" / "DungeonConverter.exe"), "--out", str(out), "--timeout", "240", "--hold", "5600",
            "--mod", str(pk3(out / "real.pk3", False))]
    for a in DF_TEST:
        take.append("--dfu-flag=" + a)
    take.append(str(group))
    r = subprocess.run(take, capture_output=True, text=True, errors="replace")
    print("take:", r.stdout[-600:], r.stderr[-300:])
    run = out / f"run-{group}"
    console, df = read(run / "log-console.txt"), read(run / "df.log")
    for line in console.splitlines():
        if line.startswith(("DR", "DTARRIVE")) or any(k in line for k in FATAL):
            print("uz", line[:220])
    for line in df.splitlines():
        if "dungeon actions:" in line or "actiontest:" in line:
            print("df", line[:220])
    saves = sorted((run / "saves").glob("auto*.zds"), key=lambda p: p.stat().st_mtime)
    if not saves:
        print("FAIL no autosave in the dungeon")
        return 1

    # load
    uz_log, df_log, launcher = out / "load-uz.log", out / "load-df.log", out / "load-launcher.log"
    lconsole = out / "log-load.txt"
    for p in (uz_log, df_log, launcher, lconsole):
        p.unlink(missing_ok=True)
    uz = ["-config", str(out / "load.ini"), "-savedir", str(run / "saves"), "-dfbridgelog", str(uz_log), "-ddtowncache", str(out / "cache"),
          "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"), "-noautoload", "-skill", "3",
          "+logfile", "load", "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
          "+vid_lowerinbackground", "0", "+map", f"DDT{group:05d}", "-dfloadtest", f"resume:{saves[-1]}"]
    dfa = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"] + DF_TEST
    cmd = [sys.executable, QUIET, "--timeout", "90", "--", str(ROOT / "doomerfall-launcher.exe"), "--minimized", "--nodraw", "--uzdoom", str(ROOT / "uzdoom" / "uzdoom.exe"),
           "--dfu", str(ROOT / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(out), "--log", str(launcher)]
    for m in (data / "ddruntime.pk3", data / "overworld.pk3", data / "privateershold.wad", data / "privateershold_mesh.pk3", data / "privateershold_doors.pk3", run / "harness.pk3", pk3(out / "real.pk3", True)):  # same file name as in the save
        cmd += ["--mod", str(m)]
    for a in uz:
        cmd += ["--uzdoom-arg", a]
    for a in dfa:
        cmd += ["--dfu-arg", a]
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 93
    while time.time() < end and proc.poll() is None:
        time.sleep(0.5)
        body = read(lconsole)
        if "DRDONE" in body or any(k in body for k in FATAL):
            time.sleep(2)
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    lbody, ldf = read(lconsole), read(df_log)
    for line in lbody.splitlines():
        if line.startswith("DR") or any(k in line for k in FATAL):
            print("load uz", line[:220])
    for line in ldf.splitlines():
        if "dungeon actions:" in line or "actiontest: globals" in line:
            print("load df", line[:220])

    want = {9134: [43], 0: [36]}.get(group, [])
    uzb = read(run / "uz.log")
    checks = []
    if group == 0:
        checks += [("take: real texts showed in Doom", df.count("message box shown in Doom") >= 4),
                   ("take: real riddle 5423 refused a wrong answer", 'record 28639198 answer "two" refused' in df),
                   ("take: real riddles 5406 and 5404 accepted the right answers", 'record 28702745 answer "one" accepted' in df and 'record 28743005 answer "bow" accepted' in df),
                   ("take: Doom heard both answers", "actions: record 28702745 answered" in uzb and "actions: record 28743005 answered" in uzb)]
    checks += [("take: Doom's harness passed", "DRDONE passed" in console), ("load: Doom's harness passed", "DRDONE passed" in lbody)]
    for g in want:
        checks.append((f"take: quest global {g} set by the real record", re.search(rf"quest global {g} set$", df, re.M) is not None))
        before = ldf.split("dungeon actions: record")[0]
        seen = re.findall(r"actiontest: globals (.*)", before)
        checks.append((f"load: global {g} still set after the load", bool(seen) and f"{g}=1" in seen[-1]))
        checks.append((f"load: setting it off again changes nothing", f"quest global {g} set, it was already set" in ldf))
    bad = 0
    for what, ok in checks:
        print("PASS" if ok else "FAIL", what)
        bad += not ok
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
