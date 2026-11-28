"""Local war rooms (owner, 2026-11-27): a local war room sleeps until its door opens, then its two halves fight.
Run in UZDoom alone (no Daggerfall) on a generated door map, with zscript/LocalWarTest.zs.

usage: localwar_test.py [--exe UZDOOM] [NAME]

The map: the player's room (south), a short corridor, and the war room (north). The door is the line between the
corridor and the war room: it blocks sight and movement but not sound, like a converted Daggerfall door's sight
blocker; the test opens it at tic 300 by clearing those flags. The map is generated into the review folder.
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKTREE = HERE.parents[1]
sys.path.insert(0, str(WORKTREE / "tools" / "monster_deaths"))
import monster_deaths as md  # noqa: E402

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\localwar")
UZ = Path(r"D:\dev\DoomDaggerfall-build\uzdoom-quiet\Release\uzdoom.exe")
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
FATAL = ("Script error", "while compiling","VM execution aborted", "Unhandled exception", "Execution could not continue", "FATAL")


def make_map(markers=0):
    """markers: that many encounter markers (MapSpot, arg0 7365, as the converter writes them) on a grid in the player's
    room, for the spawn mode."""
    REVIEW.mkdir(parents=True, exist_ok=True)
    v = [(-1024, -1024), (-1024, 0), (-64, 0), (64, 0), (1024, 0), (1024, -1024),   # 0-5 the player's room
         (-64, 64), (64, 64),                                                           # 6-7 the corridor's far end
         (-512, 64), (-512, 832), (512, 832), (512, 64)]                                # 8-11 the war room
    # (v1, v2, front sector, back sector or None, door)
    lines = [(0, 1, 0, None, 0), (1, 2, 0, None, 0), (2, 3, 0, 1, 0), (3, 4, 0, None, 0), (4, 5, 0, None, 0), (5, 0, 0, None, 0),
             (2, 6, 1, None, 0), (6, 7, 1, 2, 1), (7, 3, 1, None, 0),
             (8, 9, 2, None, 0), (9, 10, 2, None, 0), (10, 11, 2, None, 0), (11, 7, 2, None, 0), (6, 8, 2, None, 0)]
    text = 'namespace = "zdoom";\n'
    for x, y in v:
        text += f"vertex {{ x = {x}.0; y = {y}.0; }}\n"
    sides = []
    for a, b, front, back, door in lines:
        f = len(sides)
        sides.append((front, back is None))
        if back is None:
            text += f"linedef {{ v1 = {a}; v2 = {b}; sidefront = {f}; blocking = true; }}\n"
        else:
            sides.append((back, False))
            extra = " blocking = true; blocksight = true;" if door else ""
            text += f"linedef {{ v1 = {a}; v2 = {b}; sidefront = {f}; sideback = {f + 1}; twosided = true;{extra} }}\n"
    for sector, solid in sides:
        text += f'sidedef {{ sector = {sector}; {"texturemiddle = \"STONE2\"; " if solid else ""}texturetop = "STONE2"; texturebottom = "STONE2"; }}\n'
    for ceil in (256, 128, 256):
        text += f'sector {{ heightfloor = 0; heightceiling = {ceil}; texturefloor = "FLAT5"; textureceiling = "CEIL3_5"; lightlevel = 200; }}\n'
    text += "thing { x = 0.0; y = -500.0; angle = 90; type = 1; skill1 = true; skill2 = true; skill3 = true; skill4 = true; skill5 = true; single = true; }\n"
    for i in range(markers):
        x, y = -420 + (i % 6) * 168, 140 + (i // 6) * 120   # in the war room, behind the closed door
        text += (f"thing {{ x = {x}.0; y = {y}.0; type = 9001; arg0 = 7365; arg1 = {1000 + i}; arg2 = {7919 * (i + 1)}; arg3 = 0; arg4 = 0; "
                 "skill1 = true; skill2 = true; skill3 = true; skill4 = true; skill5 = true; single = true; }\n")
    path = REVIEW / ("localwar_markers.wad" if markers else "localwar_map.wad")
    md.write_wad(path, [("MAP01", b""), ("TEXTMAP", text.encode()), ("ENDMAP", b"")])
    return path


def spawn(exe, first, count, level):
    """The real spawn path (dd_encounter_test.cpp, -ddenctest): plans and spawns encounters on 36 markers for dungeon
    indexes first..first+count-1 until a plan has a local war room, then reports the rig of the spawned monsters."""
    wad = make_map(36)
    for index in range(first, first + count):
        name = f"spawn{index}"
        log = REVIEW / f"log-{name}.txt"
        log.unlink(missing_ok=True)
        cmd = [str(exe), "-iwad", IWAD, "-file", str(wad), str(WORKTREE / "mods" / "doomerfall" / "src"), "-noactivate", "-nosound", "-noautoload",
               "-config", str(REVIEW / "localwar.ini"), "-skill", "3", "+logfile", name, "+vid_fullscreen", "0", "+i_pauseinbackground", "0",
               "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "-ddenctest", str(level), "-ddenctestdungeon", str(index),
               "HumanStronghold", "+set", "dd_localwar_test", "2", "+map", "MAP01"]
        subprocess.call([sys.executable, QUIET, "--timeout", "40", "--cwd", str(REVIEW), "--", *cmd],
                        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        body = log.read_text(errors="replace") if log.exists() else ""
        fatal = [k for k in FATAL if k in body]
        war = [ln for ln in body.splitlines() if "DDWAR" in ln or "DDLWSPAWN" in ln]
        plan = re.search(r"DDENC plan genes \S+ theme \S+ civilwar (\d)", body)
        print(f"{name}: fatal {fatal or 'none'}, done {'DDENCTEST done' in body}, civilwar {plan.group(1) if plan else '?'}, war lines {len(war)}")
        if fatal:
            sys.exit(1)
        for ln in war:
            print(" ", ln)
        if any("local war rooms" in ln for ln in war):
            return
    print("no local war room in these plans")


def main():
    args = sys.argv[1:]
    if args and args[0] == "spawn":
        exe = Path(args[args.index("--exe") + 1]) if "--exe" in args else UZ
        spawn(exe, int(args[1]), int(args[2]), int(args[3]) if len(args) > 3 and not args[3].startswith("--") else 10)
        return
    exe = UZ
    if "--exe" in args:
        at = args.index("--exe")
        exe = Path(args[at + 1])
        del args[at:at + 2]
    name = args[0] if args else "localwar"
    wad = make_map()
    log = REVIEW / f"log-{name}.txt"
    log.unlink(missing_ok=True)
    cmd = [str(exe), "-iwad", IWAD, "-file", str(wad), str(WORKTREE / "mods" / "doomerfall" / "src"), "-noactivate", "-nosound", "-noautoload",
           "-config", str(REVIEW / "localwar.ini"), "-skill", "3", "+logfile", name, "+vid_fullscreen", "0", "+i_pauseinbackground", "0",
           "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+set", "dd_localwar_test", "1",
           "-ddtestquit", "1030", "+map", "MAP01"]
    code = subprocess.call([sys.executable, QUIET, "--timeout", "45", "--cwd", str(REVIEW), "--", *cmd],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    body = log.read_text(errors="replace") if log.exists() else ""
    fatal = [k for k in FATAL if k in body]
    print(f"{name}: exit {code}, log {len(body)} bytes, fatal {fatal or 'none'}, done {'DDLWTEST done' in body}")
    for ln in body.splitlines():
        if ln.startswith("DDLWTEST") or "DDWAR" in ln:
            print(" ", ln)
    m = re.search(r"DDLWTEST summary (.*)", body)
    if not m:
        print(f"{name}: FAIL no summary")
        sys.exit(1)
    s = {k: int(v) for k, v in re.findall(r"([\w-]+) (-?\d+)", m.group(1))}
    checks = [
        ("no war member noticed anything before the door opened, though the gunfire noise reached the room", s["woke-before-door"] == 0),
        ("the unrigged control monsters woke on the noise as usual", 0 <= s["control-woke-tic"] < 300),
        ("the room woke after the door opened", s["wake-tic"] >= 300),
        ("the halves fought each other", s["cross-damage"] > 0 and s["killed-a"] + s["killed-b"] > 0),
        ("rigged asleep: tids, species, ambush, no hate", s["bad-rig"] == 0),
        ("after waking: each half hates the other (or survivors hunt the player once the war ends)", s["bad-open"] == 0),
        ("no fatal error", not fatal),
    ]
    failed = 0
    for text, ok in checks:
        failed += not ok
        print(("PASS " if ok else "FAIL ") + text)
    print(f"same-half damage {s['same-damage']} (splash between members of one half), damage to the player {s['damage-to-player']}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
