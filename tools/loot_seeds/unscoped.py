"""Unscoped loot test: loot that once reached LootTables' per-object fallback (enemies with no marker, house
containers) is the same at the same place and in-game time, across two fresh runs and a save/load. Paired games.

usage: unscoped.py assemble <base play folder>     copies uzdoom, data, dfitems.pk3, the launcher and the bridge DLL from
                                                    an installed play folder, this checkout's Daggerfall Unity build, and
                                                    a doomerfall.pk3 built from this checkout, into the review folder.
       unscoped.py run                              two fresh paired runs with -dflootseedtest; compares them.
Wrap the whole script in quiet_run.py: it starts the launcher. Output: review/loot-seeds-unscoped/run/.
"""
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PLAY = Path(r"D:\dev\DoomDaggerfall-loop\review\loot-seeds-unscoped")
OUT = PLAY / "run"
DAGGER = r"D:\dev\DoomDaggerfall\GameResources\DAGGER"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
DRLA = [Path(r"D:\dev\DoomDaggerfall\GameMods") / n for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
TIMEOUT = 240


def assemble(base):
    PLAY.mkdir(parents=True, exist_ok=True)
    for name in ("uzdoom", "data"):
        if not (PLAY / name).exists():
            shutil.copytree(base / name, PLAY / name)
    for name in ("dfitems.pk3", "doomerfall-launcher.exe"):
        shutil.copy2(base / name, PLAY / name)
    if (PLAY / "dfu").exists():
        shutil.rmtree(PLAY / "dfu")
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", PLAY / "dfu")
    plugins = Path("DaggerfallUnity_Data") / "Plugins" / "x86_64"
    (PLAY / "dfu" / plugins).mkdir(parents=True, exist_ok=True)
    shutil.copy2(base / "dfu" / plugins / "doomerfall_bridge.dll", PLAY / "dfu" / plugins / "doomerfall_bridge.dll")
    (PLAY / "dfu" / "Portable.txt").write_text("")
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(PLAY / "doomerfall.pk3")])
    print("assembled", PLAY)


def read(path):
    try:
        return path.read_text(errors="replace")
    except OSError:
        return ""


def run(name):
    out = OUT / name
    if out.exists():
        shutil.rmtree(out)
    (out / "saves").mkdir(parents=True)
    test_log, uz_log, df_log, launcher = out / "lootseed.log", out / "uz.log", out / "df.log", out / "launcher.log"
    data = PLAY / "data"
    uz = ["-noactivate", "-nosound", "-config", str(out / "uzdoom.ini"), "-savedir", str(out / "saves"), "-dfbridgelog", str(uz_log),
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", DAGGER + r"\ARENA2",
          "+logfile", "console", "+vid_fullscreen", "0", "+wipetype", "0", "-skill", "3", "+map", "DDOVER01",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
    df = ["-dfbridgelog", str(df_log), "-dfmute", "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800",
          "-dfsynctest", DAGGER, "-dflootseedtest", str(test_log)]
    command = [str(PLAY / "doomerfall-launcher.exe"), "--minimized", "--nodraw", "--uzdoom", str(PLAY / "uzdoom" / "uzdoom.exe"),
               "--dfu", str(PLAY / "dfu" / "DaggerfallUnity.exe"), "--iwad", IWAD, "--uzdoom-cwd", str(out), "--log", str(launcher)]
    for mod in DRLA + [data / n for n in DATA] + [PLAY / "dfitems.pk3", PLAY / "doomerfall.pk3"]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline, result = time.time() + TIMEOUT, "timeout"
    try:
        while time.time() < deadline and proc.poll() is None:
            time.sleep(0.5)
            if "LSDONE" in read(test_log):
                result = "done"
                break
            if "DIED WITH FATAL" in read(out / "console.txt"):
                result = "fatal"
                break
    finally:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    text = read(test_log)
    print(f"{name}: {result}")
    for line in text.splitlines():
        print("  " + (line if not line.startswith("LSSIG") else line[:120] + (" ..." if len(line) > 120 else "")))
    return text


def main():
    if sys.argv[1] == "assemble":
        assemble(Path(sys.argv[2]))
        return
    a, b = run("fresh1"), run("fresh2")
    sig = lambda t: (re.search(r"^LSSIG first (\S+) (.*)$", t, re.M) or [None, None, None])
    sa, sb = sig(a), sig(b)
    same = sa[0] is not None and sb[0] is not None and sa.group(2) == sb.group(2)
    unscoped = lambda t: (re.search(r"^LSSIG unscoped (.*)$", t, re.M) or [None, None])[1]
    same_u = unscoped(a) is not None and unscoped(a) == unscoped(b)
    place = lambda t: (re.search(r"^LSPLACE map (\S+) pixel (\S+) start \S+ t0 (\S+)", t, re.M) or [None])[0]
    report = [
        f"{'PASS' if same else 'FAIL'} two fresh runs give the same loot at the same place and time ({sa[1] if sa[0] else '-'} / {sb[1] if sb[0] else '-'})",
        f"{'PASS' if same_u else 'FAIL'} two fresh runs give the same unscoped fallback roll",
        f"places: {place(a)} / {place(b)}",
    ]
    fails = [l for t in (a, b) for l in t.splitlines() if l.startswith("FAIL") or l.startswith("LSFAIL")]
    report.append(f"{'PASS' if not fails else 'FAIL'} in-run checks ({len(fails)} failed)")
    (OUT / "summary.txt").write_text("\n".join(report) + "\n")
    print("\n".join(report))


if __name__ == "__main__":
    main()
