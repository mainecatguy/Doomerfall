"""Loads real saves into both real games and checks that both carry on afterwards.

A run passes when Doom's level ticks after the load, Daggerfall engages in the same place (indoors: the same
building or dungeon), its screen fade has ended and its quest machine keeps ticking (DoomerfallLoadProbeTest.cs,
-dfloadprobe). When the save carries the probe's test quest (saves from tools/load_freeze/make_saves.py), at least one
of its quest clocks must also run out after the load, so a quest timer is seen to work. "--nogui" stops Daggerfall's
FadeBehaviour getting GUI calls after each load (-dfloadprobenogui), the state of quest-foes t5 on 11-28, where the
load's fade never ended. Every game window opens on quiet_run's private desktop. "--normal" launches without the launcher's
--minimized.

Usage:
  run_interior_load.py assemble <uzdoom build> <bridge build> <launcher build> [<data stage>]
  run_interior_load.py run <case[xN]> ... [--normal] [--tag name] [--slowboot ms] [--quest] [--nogui]
Cases: bugged, building, dungeon, outdoor (a -loadgame at startup, which races Daggerfall's start), and
chain (an outdoor load at startup, then building, dungeon and building loads from Doom's console).
Menu cases load through Doom's own Load Game menu (harness menuload.zs presses Enter on the save): menu<save> at the
title (INTERIORLOAD_MENU_WAIT: tics before the menu opens), menuin<save> in play after a -loadgame of another save,
menudeath<save> over the death menu after a -loadgame of another save and the player's death.
INTERIORLOAD_REVIEW overrides the copy that is run; INTERIORLOAD_SAVES names a folder of fresh saves (building.zds,
dungeon.zds, outdoor.zds from tools/load_freeze/make_saves.py; "bugged" then uses building.zds). Results go to <review>/test/results.txt.
"""
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

WORKTREE = Path(__file__).resolve().parents[2]
LOOP = Path(r"D:\dev\DoomDaggerfall-loop\review")
REVIEW = Path(os.environ.get("INTERIORLOAD_REVIEW", LOOP / "interiorload"))
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
SAVES = {  # name in the run's save folder: (source, the place Daggerfall must end up in)
    "bugged": (LOOP / r"quest-foes\run\saves\bugged.zds", "building"),
    "building": (LOOP / r"hud-2\run\saves\00014631fb395ba4-auto00.zds", "building"),
    "dungeon": (LOOP / r"hud\run\saves\000145a9718430a4-newgame.zds", "dungeon"),
    "outdoor": (LOOP / r"hud\run\saves\000145a9718430a4-auto01.zds", "outdoor"),
}
if os.environ.get("INTERIORLOAD_SAVES"):  # Fresh saves from tools/load_freeze/make_saves.py; older saves stop loading once the converter changes.
    FRESH = Path(os.environ["INTERIORLOAD_SAVES"])
    SAVES = {name: (FRESH / f"{'building' if name == 'bugged' else name}.zds", place) for name, (_, place) in SAVES.items()}
CHAIN = ["outdoor", "bugged", "dungeon", "building"]
CHAIN_GAP_TICS = int(os.environ.get("INTERIORLOAD_CHAIN_GAP", 35 * 9))  # Between one console load and the next.
MENU_FIRST = {"building": "outdoor", "bugged": "outdoor", "outdoor": "dungeon", "dungeon": "building"}  # menuin: the save loaded before the menu load.
MENU_WAIT_TICS = {"menu": int(os.environ.get("INTERIORLOAD_MENU_WAIT", 35 * 3)), "menuin": 35 * 12, "menudeath": 35 * 6}  # Start-up (menudeath: the death) to opening the Load menu.
FATAL = ("VM execution aborted", "DIED WITH FATAL", "Execution could not continue", "Unable to open map")
SKIP = shutil.ignore_patterns("*.pdb", "*.ilk", "*.exp", "*.lib", "*.log", "CMakeFiles", "*.vcxproj*", "*.cmake")
TIMEOUT = 45
PROBE_PASS_TICKS = 30  # Daggerfall's quest machine ticks ten times a second.
NOGUI = "--nogui" in sys.argv  # Daggerfall's fade gets no GUI calls after each load (-dfloadprobenogui), as in quest-foes t5.
REQUIRE_QUEST = "--quest" in sys.argv  # The saves must carry the probe's test quest, and its timers must run.


def assemble(uz_build, bridge_build, launcher_build, stage):
    stage = Path(stage)
    REVIEW.mkdir(parents=True, exist_ok=True)
    shutil.copytree(stage / "data", REVIEW / "data", dirs_exist_ok=True)
    shutil.copy2(stage / "dfitems.pk3", REVIEW / "dfitems.pk3")
    subprocess.check_call([sys.executable, str(WORKTREE / "scripts/doomerfall/build_pk3.py"), str(REVIEW / "doomerfall.pk3")])
    subprocess.check_call([sys.executable, str(WORKTREE / "scripts/doomerfall/build_pk3.py"), "--drla", str(REVIEW / "doomerfall-drla.pk3")])
    shutil.copy2(BUILD / launcher_build / "Release" / "doomerfall-launcher.exe", REVIEW)
    uz = REVIEW / "uzdoom"
    shutil.copytree(stage / "uzdoom", uz, dirs_exist_ok=True)
    for name in ("uzdoom.exe", "uzdoom.pk3", "game_support.pk3", "brightmaps.pk3", "lights.pk3", "game_widescreen_gfx.pk3"):
        shutil.copy2(BUILD / uz_build / "Release" / name, uz / name)
    dfu = REVIEW / "dfu"
    shutil.copytree(WORKTREE / "daggerfall-unity-master" / "Builds" / "Windows64", dfu, dirs_exist_ok=True, ignore=SKIP)
    (dfu / "Portable.txt").touch()
    sys.path.insert(0, str(WORKTREE / "scripts" / "play"))
    from install import isolate_registry  # The copy must not share the owner's Daggerfall settings.
    isolate_registry(dfu)
    plugins = dfu / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BUILD / bridge_build / "Release" / "doomerfall_bridge.dll", plugins)
    print("assembled", REVIEW)


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def judge(place, uz, df):
    """What is still missing after the last load in the logs, or an empty list."""
    resumed = [m.start() for m in re.finditer(r"load \d+: both games resumed", uz)]
    if not resumed:
        return ["Doom never resumed the load"]
    tail = uz[resumed[-1]:]
    maptimes = [int(v) for v in re.findall(r"\btic=\d+ maptime=(\d+)", tail)]
    df_tail = df[max(0, df.rfind("restoring Daggerfall from the bundle")):]
    probes = re.findall(r"loadprobe: quest_ticks=(\d+) fade=(\w+) in_game=(\w+) paused=(\w+) inside=(\w+)", df_tail)
    missing = []
    if len(maptimes) < 2 or maptimes[-1] <= maptimes[0]:
        missing.append(f"level time does not advance {maptimes[-3:]}")
    status = re.findall(r"sync engaged=(\w+)", df_tail)
    if not status or status[-1] != "True":
        missing.append("Daggerfall did not engage")
    if not probes:
        missing.append("no probe line")
    else:
        ticks, fade, in_game, paused, inside = probes[-1]
        if fade != "False":
            missing.append("screen fade stuck")
        if in_game != "True":
            missing.append("Daggerfall has no game in progress")
        if paused != "False":
            missing.append("Daggerfall is paused")
        if inside != place:
            missing.append(f"Daggerfall is {inside}, wanted {place}")
        if int(ticks) < PROBE_PASS_TICKS:
            missing.append(f"only {ticks} quest ticks since the load")
    # A save with the probe's test quest: one of its clocks must run out after the load (a clock runs 15 s real).
    restored = re.findall(r"loadprobe: restored timers_fired=(\w+)", df_tail)
    if REQUIRE_QUEST and (not restored or restored[-1] == "none"):
        missing.append("the save has no test quest (make it with tools/load_freeze/make_saves.py)")
    elif restored and restored[-1] != "none":
        fired = re.findall(r"loadprobe: .* timers_fired=(\d+)", df_tail)
        if not fired or int(fired[-1]) <= int(restored[-1]):
            missing.append(f"no quest timer ran out since the load (restored {restored[-1]}, now {fired[-1:] or '?'})")
    return missing


def menu_harness(run, target):
    """A pk3 with menuload.zs: Doom's Load Game menu that picks <target>.zds and presses Enter by itself."""
    harness = run / "lfmenu.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.zs", (Path(__file__).with_name("menuload.zs")).read_text().replace("@TARGET@", f"{target}.zds"))
        z.writestr("menudef.txt", 'ListMenu "LFLoadMenu"\n{\n\tCaptionItem "$MNU_LOADGAME"\n\tPosition 80,40\n\tClass "LFLoadMenu"\n\tSize Clean\n}\n')
    return harness


def play(case, run, normal, slow):
    shutil.rmtree(run, ignore_errors=True)
    (run / "saves").mkdir(parents=True)
    for name, (source, _) in SAVES.items():
        shutil.copy2(source, run / "saves" / f"{name}.zds")
    uz_log, df_log, console = run / "uz.log", run / "df.log", run / "log-console.txt"
    # Menu cases: "menu<save>" loads from Doom's Load Game menu at the title; "menuin<save>" first -loadgames another
    # save, then loads <save> from the same menu in play; "menudeath<save>" does the same after the player dies, over
    # the death menu.
    menu = next((m for m in ("menudeath", "menuin", "menu") if case.startswith(m)), "")
    case = case[len(menu):]
    chain = case == "chain"
    first = CHAIN[0] if chain else MENU_FIRST[case] if menu in ("menuin", "menudeath") else case
    uz = ["-noactivate", "-nosound", "-dfflow", "-config", str(run / "uz.ini"), "-savedir", str(run / "saves"), "-dfbridgelog", str(uz_log),
          "-ddtowncache", str(REVIEW / "data" / "cache"), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"),
          "-ddarena2", str(GAME / "DAGGER" / "ARENA2"), "+logfile", "console", "+vid_fullscreen", "0", "+wipetype", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
    if menu != "menu":
        uz += ["-loadgame", f"{first}.zds"]
    harness = []
    if menu:
        harness = [menu_harness(run, case)]
        die = f"wait {MENU_WAIT_TICS['menuin']}; kill; " if menu == "menudeath" else ""
        (run / "menu.cfg").write_text(f"{die}wait {MENU_WAIT_TICS[menu]}; openmenu LFLoadMenu\n")
        uz += ["+exec", str(run / "menu.cfg")]
    if chain:
        # Each wait counts from the previous load's command; a load takes a few seconds of its own.
        (run / "chain.cfg").write_text("; ".join(f"wait {CHAIN_GAP_TICS}; load {name}" for name in CHAIN[1:]) + "\n")
        uz += ["+exec", str(run / "chain.cfg")]
    df = ["-dfflow", str(GAME / "DAGGER"), "-dfbridgelog", str(df_log), "-dfloadprobe", "-screen-fullscreen", "0",
          "-screen-width", "640", "-screen-height", "360"]
    if slow:
        df += ["-dfslowboot", str(slow)]
    if NOGUI:
        df.append("-dfloadprobenogui")
    limit = TIMEOUT + (max(45, CHAIN_GAP_TICS * (len(CHAIN) - 1) // 35 + 18) if chain else 0)
    command = [sys.executable, QUIET, "--timeout", str(limit), "--", str(REVIEW / "doomerfall-launcher.exe")]
    if not normal:
        command.append("--minimized")
    command += ["--nodraw", "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"),
                "--iwad", str(GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(run), "--log", str(run / "launcher.log")]
    for mod in [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / n for n in ("dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3")] + harness:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    places = [SAVES[n][1] for n in CHAIN] if chain else [SAVES[first][1], SAVES[case][1]] if menu in ("menuin", "menudeath") else [SAVES[case][1]]
    end, passed_at = time.time() + limit + 3, None
    while time.time() < end and proc.poll() is None:
        time.sleep(0.5)
        if any(k in read(console) for k in FATAL):
            break
        u = read(uz_log)
        if len(re.findall(r"load \d+: both games resumed", u)) >= len(places) and not judge(places[-1], u, read(df_log)):
            break
    if proc.poll() is None:  # Only this run's own process tree.
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    uz_text, df_text = read(uz_log), read(df_log)
    missing = judge(places[-1], uz_text, df_text)
    if any(k in read(console) for k in FATAL):
        missing.append("fatal error")
    if menu:
        if "LFMENU pressing Enter" not in read(console):
            missing.append("the Load menu never pressed Enter")
        resumed = len(re.findall(r"load \d+: both games resumed", uz_text))
        if resumed < len(places):
            missing.append(f"only {resumed} of {len(places)} loads resumed")
    if chain:
        resumed = len(re.findall(r"load \d+: both games resumed", uz_text))
        if resumed < len(places):
            missing.append(f"only {resumed} of {len(places)} loads resumed")
        # The places Daggerfall was in after each load, in order.
        for index, part in enumerate(df_text.split("restoring Daggerfall from the bundle")[1:]):
            inside = re.findall(r"loadprobe: quest_ticks=(\d+) fade=False in_game=True paused=False inside=(\w+)", part)
            if index < len(places) and (not inside or inside[-1][1] != places[index] or int(inside[-1][0]) < PROBE_PASS_TICKS):
                missing.append(f"load {index + 1} ({CHAIN[index]}): {inside[-1:] or 'no good probe'}")
    # Whether this run met the race the bug needs: the load request reaching Daggerfall before its start finished.
    ready, restore = df_text.find("flow: Daggerfall is ready"), df_text.find("restoring Daggerfall from the bundle")
    order = "load before ready" if 0 <= restore < ready else "ready before load" if 0 <= ready < restore else "?"
    return missing, order


def main():
    args = sys.argv[1:]
    if args[:1] == ["assemble"]:
        stage = args[4] if len(args) > 4 else LOOP / "hud-3"
        assemble(args[1], args[2], args[3], stage)
        return
    if args[:1] != ["run"]:
        sys.exit(__doc__)
    args = args[1:]
    normal = "--normal" in args
    if REQUIRE_QUEST:
        args.remove("--quest")
    if NOGUI:
        args.remove("--nogui")
    if normal:
        args.remove("--normal")
    tag = ""
    slow = 0
    if "--slowboot" in args:  # Daggerfall's frames take this long until its start ends, so the load arrives first.
        at = args.index("--slowboot")
        slow = int(args[at + 1])
        del args[at:at + 2]
    if "--tag" in args:
        at = args.index("--tag")
        tag = args[at + 1] + "-"
        del args[at:at + 2]
    (REVIEW / "test").mkdir(parents=True, exist_ok=True)
    failed = total = 0
    with open(REVIEW / "test" / "results.txt", "a", encoding="utf-8") as out:
        out.write(f"\n=== run {time.ctime()} {'normal' if normal else 'minimized'} {tag} slowboot={slow}\n")
        for arg in args:
            case, count = re.match(r"([a-z]+?)(?:x(\d+))?$", arg).groups()
            for index in range(int(count or 1)):
                name = f"{tag}{case}-{'n' if normal else 'm'}{index}"
                started = time.time()
                missing, order = play(case, REVIEW / "test" / name, normal, slow)
                total += 1
                failed += bool(missing)
                line = f"{'FAIL' if missing else 'PASS'} {name}: {order}, {time.time() - started:.0f} s {'; '.join(missing)}"
                print(line, flush=True)
                out.write(line + "\n")
                out.flush()
        summary = f"{total - failed} of {total} passed"
        print(summary)
        out.write(summary + "\n")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
