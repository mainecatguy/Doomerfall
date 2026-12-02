"""Entry zone, quest foes (owner, 2026-12-02): a quest foe standing by the way into a dungeon keeps its whole pack.

UZDoom alone (no Daggerfall) on the real Privateer's Hold map, through the real spawn path (dd_encounter_test.cpp,
-ddenctest): the army is planned with its entry zone, then one quest foe, listed as Daggerfall lists it, is planned
around the army (-ddenctestquest). Two runs per load order:
  in   the quest foe at the player start (the entry zone's own seed)
  out  the same quest foe at the army leader farthest from the player start (outside the zone)
A run passes when the army measured an entry zone, the quest pass has no "entry placements" line (nothing capped),
every planned quest mook spawned, and the quest pack spent its whole budget (at least 90% of its pool; a capped pack
would keep at most 30%). The out run is shown for comparison: another spot measures differently (room, walk distance,
treasure), so its pack may differ in make-up but not in budget.

usage: entry_quest_test.py <uzdoom.exe> <workdir> [--level N] [--type ENEMYTYPE]
Then checks DOOM.WAD E1M1 stock and with DRLA, and -norun (exit 1337).
"""
import math
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
OURS = re.compile(r'Script error, "(?!DoomRL_|drlax_|translation")[^"]*"')  # DRLA's own known menu and translation errors are not ours
MAP = Path(r"D:\dev\DoomDaggerfall-loop\review\entryroom\data\privateershold.wad")
FATAL = ("VM execution aborted", "Unhandled exception", "Execution could not continue", "FATAL")


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def run(exe, work, name, files, level, qtype, at=None):
    log = work / f"log-{name}.txt"
    log.unlink(missing_ok=True)
    quest = ["-ddenctestquest", str(qtype)] + ([f"{at[0]:.1f}", f"{at[1]:.1f}"] if at else [])
    cmd = [str(exe), "-iwad", str(GAME / "wads" / "DOOM2.WAD"), "-file", *files, "-noautoload", "-config", str(work / f"{name}.ini"),
           "-skill", "3", "+logfile", name, "+vid_fullscreen", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
           "+vid_lowerinbackground", "0", "+set", "dd_enc_log", "1", "-ddenctest", str(level), *quest, "+map", "MAP01"]
    subprocess.call([sys.executable, QUIET, "--timeout", "40", "--cwd", str(work), "--", *cmd],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    body = log.read_text(errors="replace") if log.exists() else ""
    fatal = [k for k in FATAL if k in body] + OURS.findall(body)
    if fatal or "DDENCTEST done" not in body:
        sys.exit(f"{name}: fatal {fatal}, done {'DDENCTEST done' in body}; see {log}")
    lines = body.splitlines()
    cut = next(i for i, l in enumerate(lines) if re.search(r"DDENC spawned .*, army$", l))
    army, quest_part = lines[:cut + 1], lines[cut + 1:]
    zone = next((l for l in army if "DDENC entry zone" in l), "")
    qplan = next(l for l in quest_part if "DDENC plan genes" in l)
    qspawn = next(l for l in quest_part if re.search(r"DDENC spawned .*, quest foes$", l))
    qmooks = [l for l in quest_part if l.startswith("DDENC mook ")]
    qat = re.search(r"DDENCTEST quest foe \S+ enemy type \d+ at (\S+),(\S+),(\S+)", body)
    start = tuple(float(v) for v in qat.groups())
    leaders = [tuple(float(v) for v in m.groups()) for m in (re.search(r"DDENC leader \S+ \S+ at (\S+),(\S+),(\S+)$", l) for l in army) if m]
    pts = [tuple(float(v) for v in re.search(r" at (\S+),(\S+),(\S+)", l).groups()) for l in qmooks]
    p = re.search(r"pool (\d+) spent (\d+) mooks (\d+)", qplan)
    s = re.search(r"spawned (\d+) mooks \((\d+) leaders\) of (\d+) planned", qspawn)
    return {
        "zone": zone, "zone_nodes": int(re.search(r"nodes (\d+)", zone).group(1)) if zone else 0,
        "capped": any("entry placements" in l for l in quest_part), "pool": int(p.group(1)), "spent": int(p.group(2)),
        "mooks": int(p.group(3)), "spawned": int(s.group(1)), "leaders": int(s.group(2)), "planned": int(s.group(3)),
        "near": sum(math.dist(q[:2], start[:2]) <= 500 for q in pts), "at": start, "leaders_at": leaders,
        "classes": sorted(re.search(r"DDENC mook \S+ (\S+)", l).group(1) for l in qmooks),
    }


def check_e1m1(exe, work):
    ok = True
    for label, files in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        log = work / f"log-e1m1-{label}.txt"
        log.unlink(missing_ok=True)
        subprocess.call([sys.executable, QUIET, "--timeout", "40", "--cwd", str(work), "--", str(exe), "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                         "-config", str(work / f"e1m1-{label}.ini"), "-noautoload", "-skill", "3", *(["-file", *files] if files else []),
                         "+logfile", f"e1m1-{label}", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
                         "+vid_fullscreen", "0", "+map", "E1M1", "+wait 140;quit"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        body = log.read_text(errors="replace") if log.exists() else ""
        fatal = any(k in body for k in FATAL) or bool(OURS.search(body))
        print(f"E1M1 {label}: entered {'E1M1' in body}, fatal {fatal}, DDENC lines {body.count('DDENC')}")
        ok &= "E1M1" in body and not fatal and "DDENC" not in body
    code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(work), "--", str(exe), "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                            "-norun", "-nosound", "-stdout"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("-norun exit", code)
    return ok and code == 1337


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    exe, work = Path(sys.argv[1]), Path(sys.argv[2])
    work.mkdir(parents=True, exist_ok=True)
    level, qtype = int(arg("--level", 10)), int(arg("--type", 7))
    src = str(REPO / "mods" / "doomerfall" / "src")
    ok = True
    for label, files in (("stock", [str(MAP), src]), ("drla", [str(MODS / n) for n in DRLA] + [str(MAP), src])):
        a = run(exe, work, f"{label}-in", files, level, qtype)
        far = max(a["leaders_at"], key=lambda q: math.dist(q[:2], a["at"][:2]))
        b = run(exe, work, f"{label}-out", files, level, qtype, far)
        for tag, r in (("in ", a), ("out", b)):
            print(f"{label} {tag}: quest foe at {r['at'][0]:.0f},{r['at'][1]:.0f}; quest pass pool {r['pool']} spent {r['spent']} mooks {r['mooks']}, "
                  f"spawned {r['spawned']} of {r['planned']} ({r['leaders']} leader), within 500 of it {r['near']}, capped {r['capped']}")
        print(f"{label}: army {a['zone']}")
        good = (a["zone_nodes"] > 0 and not a["capped"] and not b["capped"] and a["spawned"] == a["planned"] == a["mooks"] and a["leaders"] == 1
                and a["spent"] * 10 >= a["pool"] * 9 and a["pool"] == b["pool"])
        print(f"{label}:", "PASS" if good else "FAIL")
        ok &= good
    ok &= check_e1m1(exe, work)
    print("ALL PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
