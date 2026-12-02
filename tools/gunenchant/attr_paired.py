"""Intelligence and Personality scale gun enchantment damage: paired test with the real Daggerfall Unity (-dfflow, DRLA).

usage: attr_paired.py assemble | run | check
assemble: the review folder D:\\dev\\DoomDaggerfall-loop\\review\\gunenchant-attributes from the batch21-stage review
  folder (UZDoom, bridge, launcher, data; no engine change) plus this worktree's Daggerfall Unity build and Doomerfall packages,
  and play.bat (a normal flow session, no test flags).
run: Doom loads the find-NPC stage's save; Daggerfall's -dfgunenchattrtest (DoomerfallGunEnchantAttrTest.cs) enchants
  the held gun with Wizard's Fire and Ice Bolt and steps Intelligence and Personality through PAIRED;
  attr_harness.zs (gea_spec 0) hits a dummy at each pair. Checks: each hit deals round(spent x factor); the points Doom
  spent reach Daggerfall unchanged (df.log "gunmagic: ... spent"), so the wear does not depend on the attributes.
check: DOOM.WAD E1M1 with no bridge, stock and with the DRLA set, and -norun (tools/gunenchant/e1m1_check.py).
"""
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "scripts" / "play"))
sys.path.insert(0, str(HERE))
argv, sys.argv = sys.argv, sys.argv[:1]
import install  # noqa: E402  (only for its registry isolation)
sys.argv = argv
import attr_test as T  # noqa: E402

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\gunenchant-attributes")
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\batch21-stage")  # UZDoom and bridge built from the header this lane starts from
STAGE = Path(r"D:\dev\DoomDaggerfall-loop\review\findnpc-stage")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
SAVE = STAGE / "run" / "saves" / "save18.zds"
# DoomerfallGunEnchantAttrTest.Configs: 1 stands for 0, because Daggerfall kills a player whose live attribute is 0.
PAIRED = [(50, 50), (1, 50), (100, 50), (50, 1), (50, 100), (1, 1), (100, 100), (25, 50), (50, 75)]
SPENT = re.compile(r'gunmagic: ".*" slot (\d) .* spent (\d+) points')


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name, source in (("uzdoom", SOURCE / "uzdoom"), ("dfu", REPO / "daggerfall-unity-master" / "Builds" / "Windows64"), ("data", SOURCE / "data")):
        if (REVIEW / name).exists():
            shutil.rmtree(REVIEW / name)
        shutil.copytree(source, REVIEW / name, ignore=shutil.ignore_patterns("*.pdb", "*.ini", "*.ilk", "*.exp", "*.lib", "*.log", "PortableAppdata", "work"))
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64" / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    for name in ("doomerfall-launcher.exe", "dfitems.pk3"):
        shutil.copy2(SOURCE / name, REVIEW / name)
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(REVIEW / "doomerfall.pk3")])
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), "--drla", str(REVIEW / "doomerfall-drla.pk3")])
    (REVIEW / "saves").mkdir(exist_ok=True)
    shutil.copy2(SAVE, REVIEW / "saves" / "start.zds")
    write_demo()
    print("assembled", REVIEW)


def launch_args(here, run, extra_uz=(), extra_df=(), extra_mods=()):
    data = here / "data"
    uz = ["-dfflow", "-config", str(run / "uzdoom.ini"), "-savedir", str(run / "saves"), "-dfbridgelog", str(run / "uz.log"),
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+vid_fullscreen", "0", *extra_uz]
    df = ["-dfflow", str(GAME / "DAGGER"), "-dfbridgelog", str(run / "df.log"), "-screen-fullscreen", "0", *extra_df]
    command = ["--nodraw", "--uzdoom", str(here / "uzdoom" / "uzdoom.exe"), "--dfu", str(here / "dfu" / "DaggerfallUnity.exe"),
               "--iwad", str(GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(run), "--log", str(run / "launcher.log")]
    for mod in [MODS / n for n in DRLA] + [data / n for n in DATA] + [here / "dfitems.pk3", here / "doomerfall.pk3", here / "doomerfall-drla.pk3", *extra_mods]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    return command


def write_demo():
    def quote(a):
        return f'"{a}"' if " " in a or "\\" in a else a
    args = launch_args(Path("%HERE%"), Path("%HERE%play"), ["+wait 700;load start.zds"], ["-screen-width", "1280", "-screen-height", "800"])
    line = " ".join(quote(str(a)).replace("%HERE%\\", "%HERE%") for a in args)
    (REVIEW / "play.bat").write_text(
        "@echo off\r\n"
        "rem Intelligence and Personality scale gun enchantments. About 20 s after Doom's title, Doom loads a saved game in the\r\n"
        "rem town by Privateer's Hold. Enchant a gun with a Cast When Strikes damage spell at a Mages Guild item maker, then\r\n"
        "rem fight with it at different Intelligence and Personality: each changes the extra damage numbers, -25% at 0,\r\n"
        "rem normal at 50, +50% at 100, multiplied together (x2.25 with both at 100). The pool drains at the same rate.\r\n"
        "set \"HERE=%~dp0\"\r\n"
        "if not exist \"%HERE%play\\saves\" mkdir \"%HERE%play\\saves\"\r\n"
        "copy /y \"%HERE%saves\\start.zds\" \"%HERE%play\\saves\\start.zds\" >nul\r\n"
        f"start \"\" \"%HERE%doomerfall-launcher.exe\" {line}\r\n",
        newline="")


def run():
    d = REVIEW / "run"
    shutil.rmtree(d, ignore_errors=True)
    (d / "saves").mkdir(parents=True)
    shutil.copy2(SAVE, d / "saves" / "start.zds")
    shutil.rmtree(REVIEW / "dfu" / "PortableAppdata" / "Saves", ignore_errors=True)
    harness = T.harness_pk3(d / "gea.pk3", 0, len(PAIRED))
    test, console = d / "gea-test.log", d / "log-gea.txt"
    extra_uz = ["-noactivate", "-nosound", "+logfile", "gea", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
                "+vid_lowerinbackground", "0", "+dd_perklog", "1", "+wait 1400;load start.zds"]
    extra_df = ["-dfgunenchattrtest", str(test), "-screen-width", "640", "-screen-height", "360"]
    command = [sys.executable, QUIET, "--timeout", "240", "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized"] + launch_args(REVIEW, d, extra_uz, extra_df, [harness])
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 235
    while time.time() < end and proc.poll() is None:
        if "GEADONE" in read(test) or "GEA done" in read(console) or any(k in read(console) for k in FATAL):
            time.sleep(4)  # the last spent report (once a second) reaches Daggerfall
            break
        time.sleep(1)
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    lines = read(console).splitlines()
    for line in lines:
        if line.startswith("GEA") and not line.startswith("GEA hit") or any(k in line for k in FATAL) or "Script error" in line:
            print("uz", line[:200])
    print(read(test))
    failures = []

    def check(name, label, ok, detail=None):
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {label}" + (f"  {detail}" if detail and not ok else ""), flush=True)
        if not ok:
            failures.append(label)

    T.analyse("paired", lines, check, PAIRED, fixed=False)
    doom = [0, 0]
    for m in map(T.HIT.search, lines):
        if m:
            doom[int(m.group(3))] += int(m.group(4))
    df = [0, 0]
    for m in map(SPENT.search, read(d / "df.log").splitlines()):
        if m and int(m.group(1)) < 2:
            df[int(m.group(1))] += int(m.group(2))
    # Daggerfall also gets points spent outside the harness's hits (none expected); the harness's are the floor.
    check("paired", f"Daggerfall got the points Doom spent, unscaled: Doom {doom}, Daggerfall {df}", doom == df and doom[0] > 0, None)
    kinds = sorted({l[:150] for l in read(REVIEW / "dfu" / "PortableAppdata" / "Player.log").splitlines() if "Exception" in l})
    print("Player.log exception kinds:", len(kinds), kinds[:6])
    print("RESULT:", "PASS" if not failures else f"FAIL ({len(failures)})")


def check():
    subprocess.call([sys.executable, str(HERE / "e1m1_check.py"), str(REVIEW / "uzdoom" / "uzdoom.exe"), str(REVIEW / "run-check")])


{"assemble": assemble, "run": run, "check": check}[sys.argv[1]]()
