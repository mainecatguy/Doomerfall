"""Magic 6: titans and quest foes are immune to spells on enemies, and pack leaders get half, through the real placer path.

usage: crowd_rank.py
UZDoom alone (no Daggerfall) on Privateer's Hold with the DRLA set: the encounter placer's test (-ddenctest LEVEL) plans
and places the dungeon's mooks with one quest foe at the player start (-ddenctestquest), so the placer records the
titan and quest placements (UZDoom/src/dd_spellrank.cpp). DoomerfallCrowdTest.zs (+set dd_crowdtest 2) then logs each
placed monster's Actor.DD_SpellRank and casts a 4 s Paralyze for one enemy at each rank-2 monster, one leader and one
mook (DoomerfallCrowdHold.Cast).
"""
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
REVIEW = Path(os.environ.get("DD_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\magic6"))
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
FATAL = ("VM execution aborted", "Unhandled exception", "Execution could not continue", "FATAL")
QUEST_TYPE = 7  # as tools/encounter_placer/entry_quest_test.py
DEN_INDEX = int(sys.argv[sys.argv.index("--den") + 1]) if "--den" in sys.argv else 7  # the dungeon index (its genes) for the Dragon's Den run


def run(level, theme):
    runs = REVIEW / "run-rank"
    runs.mkdir(parents=True, exist_ok=True)
    name = f"rank-{level}-{theme or 'stronghold'}"
    log = runs / f"log-{name}.txt"
    log.unlink(missing_ok=True)
    data = REVIEW / "data"
    # The titans (Black and White EX monsters) are Colourful Hell's: the den run uses the project's CH load order.
    ch = [str(MODS / "ColourfulHell_1_04.pk3")] if theme else []
    compat = [r"D:\dev\DoomDaggerfall-build\ch-compat.pk3"] if theme else []
    files = ch + [str(MODS / n) for n in DRLA] + compat + [str(data / n) for n in ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3",
                                                                     "privateershold_doors.pk3")] + [str(REPO / "mods" / "doomerfall" / "src")]
    args = [str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM2.WAD"), "-file", *files, "-noactivate", "-nosound", "-noautoload",
            "-config", str(runs / "rank.ini"), "-skill", "3", "-ddenctest", str(level), "-ddenctestquest", str(QUEST_TYPE), "-ddenctestperf", "200",
            *(["-ddenctestdungeon", str(DEN_INDEX), theme] if theme else []),
            "+logfile", name, "+vid_fullscreen", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
            "+set", "dd_enc_log", "1", "+set", "dd_crowdtest", "2", "+map", "MAP01"]
    code = subprocess.call([sys.executable, QUIET, "--timeout", "45", "--cwd", str(runs), "--", *args], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
    return code, (log.read_text(errors="replace") if log.exists() else "")


def report(level, code, body):
    results = []

    def case(ok, what):
        results.append(bool(ok))
        print("CASE", "pass" if ok else "FAIL", f"level {level}:", what)

    fatal = [k for k in FATAL if k in body]
    plan = re.search(r"titan (-?\d+) leftover (-?\d+) titanclass (\S+)", body)
    quest = re.search(r"DDENCTEST quest foe \S+ enemy type \d+ at ([-\d.]+),([-\d.]+)", body)
    counts = re.search(r"DFCCRANK counts: rank 0 (\d+), rank 1 (\d+), rank 2 (\d+)", body)
    rank2 = re.findall(r"DFCCRANK rank 2 tid (\d+) (\S+) at ([-\d]+),([-\d]+)", body)
    print(f"level {level}: exit {code}, fatal {fatal or 'none'}, titan {plan and plan.group(1)} class {plan and plan.group(3)}, quest foe at {quest and quest.groups()}, "
          f"counts {counts and counts.groups()}")
    for t, cls, x, y in rank2:
        print(f"  rank 2: tid {t} {cls} at {x},{y}")
    case("DFCCRANK done" in body and not fatal, "the probe ran with no fatal error")
    # The quest foe is rank 2 (found by its class: the placer wakes everyone at 80 tics, so it may have walked off).
    qcls = re.search(r"DDENC leader a000000051e57000 (\S+) at .*\(quest\)", body)
    case(qcls and any(cls == qcls.group(1) for _, cls, _, _ in rank2), f"the quest foe ({qcls and qcls.group(1)}) is immune (rank 2)")
    case(len(rank2) == 1 + bool(plan and int(plan.group(1)) >= 0), f"only the quest foe and the titan are immune, not their packs ({len(rank2)} rank 2)")
    titan = plan and int(plan.group(1)) >= 0
    if titan:
        case(any(cls == plan.group(3) for _, cls, _, _ in rank2), f"the titan ({plan.group(3)}) is immune (rank 2)")
    else:
        print(f"  (no titan at level {level})")
    for t, _, _, _ in rank2:
        case(re.search(rf"DFCC immune paralyze \S+ tid {t} dist", body), f"a Paralyze at tid {t} skips it as immune")
    case(re.search(r"DFCC start paralyze \S+ tid 9100 tics 70 dist [\d.]+ rank 1", body), "a pack leader gets half the seconds (2 s)")
    case(re.search(r"DFCC start paralyze \S+ tid 9200 tics 140 dist [\d.]+ rank 0", body), "a mook gets the full 4 s")
    return results, titan


def main():
    # Privateer's Hold as itself (a Human Stronghold in the Civil War: no titan), then as a Dragon's Den (a titan always
    # stands on the deepest boss at area level 25 and up).
    runs = [(30, "DragonsDen")] if "--den" in sys.argv else [(30, None), (30, "DragonsDen")]
    total, titans = [], 0
    for level, theme in runs:
        code, body = run(level, theme)
        r, t = report(f"{level} {theme or 'HumanStronghold'}", code, body)
        total += r
        titans += bool(t)
    print(f"RESULT crowd rank: {sum(total)} passed, {len(total) - sum(total)} failed, runs with a titan {titans}/{len(runs)}")


main()
