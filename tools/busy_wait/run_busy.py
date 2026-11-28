"""Proves Doom waits out Daggerfall's announced slow work (busy announcements) and still reports a real hang.

Both real games, minimized on a private desktop, run Doom's own save/change/load test (-dfloadtest cycle) in the City
of Daggerfall, whose restore rebuilds the city. Daggerfall's -dfbusytest makes the slow work slower than Doom's 1 s
heartbeat limit (DoomerfallBusyTest.cs).

Usage:
  run_busy.py assemble                makes REVIEW from this worktree's builds and the batch16 stage's data and pk3s
  run_busy.py [case[xN] ...]          cases: plain, slow, unannounced, hang (default: plain slowx3 unannounced hang)
Results are appended to REVIEW/test/results.txt.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import winreg
from pathlib import Path

WORKTREE = Path(__file__).resolve().parents[2]
# BUSY_REVIEW and BUSY_UZBUILD let another card run the same series on its own copy and UZDoom build.
REVIEW = Path(os.environ.get("BUSY_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\busy-wait"))
UZBUILD = os.environ.get("BUSY_UZBUILD", "uzdoom-quiet")
STAGE = Path(r"D:\dev\DoomDaggerfall-loop\review\batch16-stage")
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
MAP = "DDT09183"  # the City of Daggerfall
REAL_KEY = r"Software\Daggerfall Workshop\Daggerfall Unity"
REAL_NAME, PRIVATE_NAME = b"Daggerfall Unity", b"Doomerfall Local"
FATAL = ("VM execution aborted", "DIED WITH FATAL", "Execution could not continue", "Unable to open map")
TIMEOUT = 60
SKIP = shutil.ignore_patterns("*.pdb", "*.ilk", "*.exp", "*.lib", "*.log", "CMakeFiles", "*.vcxproj*", "*.cmake")
CASES = {"plain": None, "slow": "slow:2500", "unannounced": "unannounced:2500", "hang": "hang:12000", "oldload": "oldload:2500", "short": "slow:900", "slowsave": "slowsave:2500", "slowat": "slow:2500", "plainat": None}
# The "at" cases load on a tic that is a multiple of BACKUPTICS (-dfloadtest cycleat), where the old
# "Unknown net command" crash always happened (work/notes/20261128-093130.md).
LOADTEST = {"slowat": "cycleat", "plainat": "cycleat"}


def registry_hash():
    """A hash of the owner's real Daggerfall key. The values are never printed."""
    digest = hashlib.sha256()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REAL_KEY) as key:
            for index in range(winreg.QueryInfoKey(key)[1]):
                digest.update(repr(winreg.EnumValue(key, index)).encode())
    except OSError:
        return "absent"
    return digest.hexdigest()[:16]


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    shutil.copytree(STAGE / "data", REVIEW / "data", dirs_exist_ok=True)
    for name in ("dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3"):
        shutil.copy2(STAGE / name, REVIEW / name)
    shutil.copy2(BUILD / "busy-launcher" / "Release" / "doomerfall-launcher.exe", REVIEW)
    dfu = REVIEW / "dfu"
    shutil.copytree(WORKTREE / "daggerfall-unity-master" / "Builds" / "Windows64", dfu, dirs_exist_ok=True, ignore=SKIP)
    (dfu / "Portable.txt").touch()
    manager = dfu / "DaggerfallUnity_Data" / "globalgamemanagers"
    data = manager.read_bytes()
    if REAL_NAME in data:
        manager.write_bytes(data.replace(REAL_NAME, PRIVATE_NAME))
    elif PRIVATE_NAME not in data:
        sys.exit("product name not found; refusing to run an unisolated Daggerfall copy")
    plugins = dfu / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BUILD / "busy-bridge" / "Release" / "doomerfall_bridge.dll", plugins)
    uz = REVIEW / "uzdoom"
    shutil.copytree(STAGE / "uzdoom", uz, dirs_exist_ok=True)
    for name in ("uzdoom.exe", "uzdoom.pk3", "game_support.pk3", "brightmaps.pk3", "lights.pk3", "game_widescreen_gfx.pk3"):
        shutil.copy2(BUILD / UZBUILD / "Release" / name, uz / name)
    print("assembled", REVIEW)


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def play(name, busy, mode="cycle"):
    run = REVIEW / "test" / name
    shutil.rmtree(run, ignore_errors=True)
    (run / "saves").mkdir(parents=True)
    uz_log, df_log, console = run / "uz.log", run / "df.log", run / "log-console.txt"
    uz = ["-noactivate", "-config", str(run / "uz.ini"), "-savedir", str(run / "saves"), "-dfbridgelog", str(uz_log), "-nosound",
          "-ddtowncache", str(REVIEW / "data" / "cache"), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"),
          "-ddarena2", str(GAME / "DAGGER" / "ARENA2"), "-noautoload", "-skill", "3", "-dfloadtest", f"{mode}:{run / 'saves' / 'bundle.zds'}",
          "+logfile", "console", "+map", MAP, "+vid_fullscreen", "0", "+wipetype", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    if busy:
        df += ["-dfbusytest", busy]
    command = [sys.executable, QUIET, "--timeout", str(TIMEOUT), "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"),
               "--iwad", str(GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(run), "--log", str(run / "launcher.log")]
    for mod in [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / n for n in ("dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3")]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end, reason = time.time() + TIMEOUT + 3, "timeout"
    while time.time() < end and proc.poll() is None:
        time.sleep(0.25)
        if any(k in read(console) for k in FATAL):
            reason = "fatal"
            break
        if re.search(r"load test: (PASS|FAIL)", read(uz_log)):
            reason = "finished"
            time.sleep(0.5)
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    subprocess.call(["taskkill", "/F", "/IM", "DaggerfallUnity.exe", "/FI", "MODULES eq doomerfall_bridge.dll"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return reason, read(uz_log), read(df_log)


def save_line(uz):
    return next((l for l in uz.splitlines() if re.search(r"save \d+: .*(committed|FAILED)", l)), "")


def frozen_ms(line):
    m = re.search(r"([\d.]+) ms frozen", line)
    return float(m.group(1)) if m else 0.0


def main():
    args = sys.argv[1:]
    if args == ["assemble"]:
        assemble()
        return
    cases = []
    for arg in args or ["plain", "slowx3", "unannounced", "hang"]:
        name, _, count = arg.partition("x")
        cases += [name] * int(count or 1)
    (REVIEW / "test").mkdir(parents=True, exist_ok=True)
    out = open(REVIEW / "test" / "results.txt", "a", encoding="utf-8")
    out.write(f"\n=== run {time.ctime()}\n")
    failed = 0
    registry = registry_hash()

    def check(label, ok, detail, keep):
        nonlocal failed
        failed += not ok
        line = f"{'PASS' if ok else 'FAIL'} {label}: {detail}"
        print(line, flush=True)
        out.write(line + "\n")
        for l in keep:
            out.write("    " + l[:260] + "\n")
        out.flush()

    for index, case in enumerate(cases):
        reason, uz, df = play(f"{case}-{index}", CASES[case], LOADTEST.get(case, "cycle"))
        net = read(REVIEW / "test" / f"{case}-{index}" / "log-console.txt").count("Unknown net command")
        if net:
            print(f"     note: {case} #{index} Doom logged 'Unknown net command' {net} time(s)", flush=True)
            out.write(f"note: {case} #{index} Doom logged 'Unknown net command' {net} time(s)\n")
        saved = save_line(uz)
        stopped = "stopped responding" in uz
        busy_waits = uz.count("Daggerfall is busy")
        stalls = df.count("busy test: stalling")
        keep = [l for l in uz.splitlines() if re.search(r"load test: (PASS|FAIL|saved)|save \d+:|load: |restored map|busy|stale|resumed|stopped", l)][:30]
        keep += [l for l in df.splitlines() if "busy test" in l][:10]
        if case in ("short", "slowsave"):
            ok = reason == "finished" and "load test: PASS" in uz and not stopped and "committed" in saved and stalls >= 1
            check(f"{case} #{index} ({'0.9 s stalls, under the old limit' if case == 'short' else 'a 2.5 s announced save stall only'})", ok, f"{reason}, save '{saved[-60:]}', stalls {stalls}, Doom busy waits {busy_waits}", keep)
        elif case == "oldload":
            ok = reason == "finished" and "load test: PASS" in uz and "committed" in saved and stalls >= 2
            check(f"oldload #{index} (comparison: unannounced load stalls, as before)", ok, f"{reason}, stalls {stalls}, Doom busy waits {busy_waits}", keep)
        elif case in ("plain", "slow", "plainat", "slowat"):
            ok = reason == "finished" and "load test: PASS" in uz and not stopped and "committed" in saved and (case.startswith("plain") or (stalls >= 2 and busy_waits >= 2))
            if case.endswith("at"):  # The load can land one tic after the hook asked; slots 0 and 1 both crashed before the fix.
                tic = re.search(r"restored map \S+ at tic (\d+)", uz)
                ok = ok and not net and tic is not None and int(tic.group(1)) % 175 in (0, 1)
            check(f"{case} #{index}", ok, f"{reason}, save '{saved[-90:]}', stalls {stalls}, Doom busy waits {busy_waits}, stopped {stopped}", keep)
        elif case == "unannounced":
            ok = stalls >= 1 and "FAILED" in saved and "Daggerfall stopped responding" in saved
            check(f"unannounced #{index} (control: without an announcement the save fails as before)", ok, f"{reason}, save '{saved[-110:]}'", keep)
        elif case == "hang":
            ms = frozen_ms(saved)
            ok = stalls >= 1 and "FAILED" in saved and "Daggerfall stopped responding" in saved and 4500 <= ms <= 9000
            check(f"hang #{index} (a 12 s hang inside a 5 s announcement is reported)", ok, f"{reason}, reported after {ms:.0f} ms frozen, save '{saved[-110:]}'", keep)
    check("owner registry key unchanged", registry == registry_hash(), "", [])
    print("failed:", failed)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
