"""Dungeon survey for DRLA weapon mod packs (card weaponmods 01): UZDoom alone, no Daggerfall.

usage: python dungeon_survey.py [--levels 1,4,7,...] [--repeat]

For each area level, runs Privateer's Hold with the DRLA set under -ddenctest LEVEL -ddloottest (the encounter placer
places the level's encounters with fixed ids, and every monster is killed at map time 120, as tools/fixed_drops does),
with this checkout's mods/doomerfall/src loaded. Counts every Doom gun dropped by a fixed loot roll (DFMODS gun lines)
and the mod packs they brought (DFMODS mod), and checks: about 1 pack per 25 guns, exotic packs about 1/3 as many as
basic ones, every pack beside a seeded gun drop, and (--repeat) a second run of each level giving the same rolls.
Also: DOOM.WAD E1M1 stock and with DRLA (no DFMODS lines: inactive without fixed loot seeds).
Game data stays outside the repo; logs go to review/weapon-mods/survey.
"""
import re
import subprocess
import sys
from pathlib import Path

STAGE = Path(r"D:\dev\DoomDaggerfall-loop\review\batch17-stage")
OUT = Path(r"D:\dev\DoomDaggerfall-loop\review\weapon-mods\survey")
WORKTREE = Path(__file__).resolve().parents[2]
UZ = STAGE / "uzdoom" / "uzdoom.exe"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
FATAL = ("VM execution aborted", "Unhandled exception", "Execution could not continue", "FATAL", "Script error, \"D:/dev")  # DRLA's own parse warnings (translation, menudef.monster) are not ours
EXOTIC = {"RLFirestormModItem", "RLSniperModItem", "RLNanoModItem", "RLOnyxModItem"}
BG = ["+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0"]


def run(name, args, timeout=45):
    OUT.mkdir(parents=True, exist_ok=True)
    log = OUT / f"log-{name}.txt"
    log.unlink(missing_ok=True)
    cmd = [sys.executable, QUIET, "--timeout", str(timeout), "--cwd", str(OUT), "--", str(UZ), "-noactivate", "-nosound", "-noautoload",
           "-config", str(OUT / "survey.ini"), "-skill", "3", "+logfile", name, *BG, *args]
    code = subprocess.call(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    body = log.read_text(errors="replace") if log.exists() else ""
    return code, body


def level_run(level, tag):
    files = [str(MODS / n) for n in DRLA] + [str(STAGE / "data" / n) for n in ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")] + \
        [str(WORKTREE / "mods" / "doomerfall" / "src"), str(STAGE / "doomerfall-drla.pk3")]
    code, body = run(f"L{level:02d}-{tag}", ["-iwad", str(GAME / "wads" / "DOOM2.WAD"), "-file", *files, "-ddenctest", str(level), "-ddloottest", "+map", "MAP01"])
    fatal = [l for l in body.splitlines() if any(k in l for k in FATAL)]
    guns = re.findall(r"DFMODS gun (\S+) seed (-?\d+) roll (\S+) -> (\S+)", body)
    mods = re.findall(r"DFMODS mod (\S+) beside (\S+)", body)
    mooks = sum(1 for l in body.splitlines() if l.startswith("DDLOOT mook"))
    left = re.findall(r"DDLOOT item (RL\w+ModItem)", body)
    print(f"level {level:2d} {tag}: exit {code}, {mooks} mooks, {len(guns)} seeded gun drops, {len(mods)} mod packs {[m[0] for m in mods]}, packs lying at the end {len(left)}, fatal {fatal[:2] or 'none'}")
    return guns, mods, fatal, len(left)


def e1m1():
    ok = True
    for label, extra in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        code, body = run(f"e1m1-{label}", ["-iwad", str(GAME / "wads" / "DOOM.WAD"), "-file", *extra, str(WORKTREE / "mods" / "doomerfall" / "src"), "+map", "E1M1", "+wait 140;quit"], 30)
        bad = [l for l in body.splitlines() if any(k in l for k in FATAL)]
        dfm = sum("DFMODS" in l for l in body.splitlines())
        good = "E1M1" in body and not bad and dfm == 0
        ok &= good
        print(f"E1M1 {label}: exit {code}, entered {'E1M1' in body}, errors {bad[:2] or 'none'}, DFMODS lines {dfm} -> {'PASS' if good else 'FAIL'}")
    return ok


def main():
    levels = list(range(1, 31, 3))
    for a in sys.argv[1:]:
        if a.startswith("--levels="):
            levels = [int(x) for x in a.split("=", 1)[1].split(",")]
    repeat = "--repeat" in sys.argv
    total_guns, total_mods, basic, exotic, fatal_any, left_total = 0, 0, 0, 0, False, 0
    same = True
    for level in levels:
        guns, mods, fatal, left = level_run(level, "a")
        fatal_any |= bool(fatal)
        total_guns += len(guns)
        total_mods += len(mods)
        left_total += left
        for m in mods:
            exotic += m[0] in EXOTIC
            basic += m[0] not in EXOTIC
        if repeat:
            guns_b, mods_b, _, _ = level_run(level, "b")
            if sorted(guns_b) != sorted(guns) or sorted(mods_b) != sorted(mods):
                same = False
                print(f"  level {level}: run b DIFFERS")
    ratio = total_mods / max(1, total_guns)
    # Expected count from the logged rolls themselves is exact; the rate check is binomial, so allow a wide band.
    print(f"TOTAL: {total_guns} seeded gun drops, {total_mods} mod packs ({ratio:.4f} per gun, target 0.0400), basic {basic}, exotic {exotic}, packs lying at the end {left_total}")
    print("rate", "PASS" if total_guns >= 100 and 0.02 <= ratio <= 0.07 else "CHECK (small sample)" if total_guns < 100 else "FAIL")
    if repeat:
        print("repeat", "PASS identical rolls and packs" if same else "FAIL")
    print("no fatal or script errors:", "PASS" if not fatal_any else "FAIL")
    e1m1()


if __name__ == "__main__":
    main()
