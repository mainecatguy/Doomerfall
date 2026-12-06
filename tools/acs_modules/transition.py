"""Paired check for "invalid ACS module": the overworld -> Privateer's Hold exterior -> overworld map changes, with the
owner's mod set (patched Walpurgis and Schism, DRLA set, Doomerfall's pk3s, modcompat.pk3).

usage: transition.py <play folder> <patched mods folder> <run name>
  <play folder>   a scripts/play/install.py layout (uzdoom, dfu, data, doomerfall-launcher.exe, dfitems.pk3,
                  doomerfall.pk3, doomerfall-drla.pk3, modcompat.pk3)
  <patched mods>  scripts/modcompat/patch_mods.py output (walpurgis-dfc.pk3, schism-dfc.pk3, schism-patch-dfc.pk3)
Starts in Daggerfall city (DDOVER01, -dfsynctest), then transition.zs warps, walks into DDT07154 and back out.
PASS when both map changes happen and the console log has no "invalid ACS module" line. lifeshield.py checks that
the module the fix compiles works.
Wrap the whole script in quiet_run.py. Logs go to <play folder>/../acs-modules/<run name>-*.
"""
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "new_game"))
import run_new_game as ng  # noqa: E402

MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = [MODS / n for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
TIMEOUT = 240


def main():
    play, patched, name = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    out = play.parent / "acs-modules"
    out.mkdir(exist_ok=True)
    harness = out / "amt-harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "transition.zs").read_text())
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "AMTHarness" }\n')
    uz_log, df_log, console, launcher = out / f"{name}-uz.log", out / f"{name}-df.log", out / f"log-{name}.txt", out / f"{name}-launcher.log"
    for p in (uz_log, df_log, console, launcher):
        p.unlink(missing_ok=True)
    saves = out / f"saves-{name}"
    saves.mkdir(exist_ok=True)
    data = play / "data"
    uz = ["-noactivate", "-nosound", "-config", str(out / f"{name}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log),
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", ng.DAGGER + r"\ARENA2",
          "+logfile", name,  # written as log-<name>.txt "+vid_fullscreen", "0", "+wipetype", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "-skill", "3", "+map", "DDOVER01"]
    df = ["-dfbridgelog", str(df_log), "-dfmute", "-dfsynctest", ng.DAGGER, "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800"]
    mods = [patched / n for n in ("walpurgis-dfc.pk3", "schism-dfc.pk3", "schism-patch-dfc.pk3")] + DRLA + [data / n for n in DATA] + \
        [play / n for n in ("dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3", "modcompat.pk3")] + [harness]
    cmd = [str(play / "doomerfall-launcher.exe"), "--minimized", "--nodraw", "--uzdoom", str(play / "uzdoom" / "uzdoom.exe"),
           "--dfu", str(play / "dfu" / "DaggerfallUnity.exe"), "--iwad", ng.IWAD, "--uzdoom-cwd", str(out), "--log", str(launcher)]
    for m in mods: cmd += ["--mod", str(m)]
    for a in uz: cmd += ["--uzdoom-arg", a]
    for a in df: cmd += ["--dfu-arg", a]
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    result, deadline = "timeout", time.time() + TIMEOUT
    try:
        while time.time() < deadline and proc.poll() is None:
            time.sleep(0.5)
            text = ng.read(console)
            if "DIED WITH FATAL" in text or "VM execution aborted" in text:
                result = "fatal"; break
            m = re.search(r"AMTDONE (.*)", text)
            if m:
                result = m.group(1).strip(); time.sleep(1); break
    finally:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    text = ng.read(console)
    bad = [l for l in text.splitlines() if "invalid acs module" in l.lower()]
    maps = re.findall(r"AMTMAP (\S+)", text)
    loaded = [l for l in text.splitlines() if re.match(r"adding .*dfc\.pk3", l)]
    print(f"{name}: result {result}; maps {' -> '.join(maps)}; invalid ACS module lines: {len(bad)}")
    for l in loaded + bad[:6]: print("   ", l)
    ok = result == "ok" and maps[-3:] == ["DDOVER01", "DDT07154", "DDOVER01"] and not bad
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
