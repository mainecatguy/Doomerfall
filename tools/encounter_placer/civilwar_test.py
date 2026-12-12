"""Encounter card 6: Civil War factions, run in UZDoom alone (no Daggerfall).

usage: civilwar_test.py war NAME            100 against 100 on an open test map (zscript/CivilWarTest.zs)
       civilwar_test.py save NAME           the same, saved at tic 245 (7 s, mid-war), then loaded and run to the end
       civilwar_test.py check NAME...       prints the DDWARTEST lines and the pass/fail checks
       --uz PATH                            the uzdoom.exe to run (else DD_UZDOOM, else the standard build)

Both armies are normal enemies to the player (owner, 2026-12-10): each must fight the other army and target the player
before the player shoots anything.
The test map is generated into the review folder; game data stays out of the repo.
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKTREE = HERE.parents[1]
sys.path.insert(0, str(WORKTREE / "tools" / "monster_deaths"))
import monster_deaths as md  # noqa: E402

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\civilwar")
UZ = Path(r"D:\dev\DoomDaggerfall-build\uzdoom-encounters\Release\uzdoom.exe")
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
FATAL = ("Script error", "VM execution aborted", "Unhandled exception", "Execution could not continue", "FATAL")


def make_map():
    """One open 4096 x 4096 room with a player start at the south, and two closed 800 x 800 side rooms (army A's at
    x 3000-3800, army B's at x 5000-5800) where each army's monsters cannot see the other army."""
    REVIEW.mkdir(parents=True, exist_ok=True)
    text = 'namespace = "zdoom";\n'
    for n, (x0, y0, x1, y1) in enumerate(((-2048, -2048, 2048, 2048), (3000, -400, 3800, 400), (5000, -400, 5800, 400))):
        for x, y in ((x0, y0), (x0, y1), (x1, y1), (x1, y0)):
            text += f"vertex {{ x = {x}.0; y = {y}.0; }}\n"
        for i in range(4):
            text += f"linedef {{ v1 = {n * 4 + i}; v2 = {n * 4 + (i + 1) % 4}; sidefront = {n * 4 + i}; blocking = true; }}\n"
            text += f'sidedef {{ sector = {n}; texturemiddle = "STONE2"; }}\n'
        text += 'sector { heightfloor = 0; heightceiling = 512; texturefloor = "FLAT5"; textureceiling = "F_SKY1"; lightlevel = 224; }\n'
    text += "thing { x = 0.0; y = -1000.0; angle = 90; type = 1; skill1 = true; skill2 = true; skill3 = true; skill4 = true; skill5 = true; single = true; }\n"
    path = REVIEW / "civilwar_map.wad"
    md.write_wad(path, [("MAP01", b""), ("TEXTMAP", text.encode()), ("ENDMAP", b"")])
    return path


def launch(name, extra, timeout=45):
    REVIEW.mkdir(parents=True, exist_ok=True)
    log = REVIEW / f"log-{name}.txt"
    log.unlink(missing_ok=True)
    wad = make_map()
    args = [str(UZ), "-iwad", IWAD, "-file", str(wad), str(WORKTREE / "mods" / "doomerfall" / "src"), "-noactivate", "-nosound", "-noautoload",
            "-config", str(REVIEW / "civilwar.ini"), "-skill", "3", "+logfile", name, "+vid_fullscreen", "0", "+i_pauseinbackground", "0",
            "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+set", "dd_civilwar_test", "1", *extra]
    code = subprocess.call([sys.executable, QUIET, "--timeout", str(timeout), "--cwd", str(REVIEW), "--", *args],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    body = log.read_text(errors="replace") if log.exists() else ""
    fatal = [k for k in FATAL if k in body]
    print(f"{name}: exit {code}, log {len(body)} bytes, fatal {fatal or 'none'}, done {'DDWARTEST done' in body}")
    return body


def war(name):
    launch(name, ["-ddtestquit", "1000", "+map", "MAP01"])


def save(name):
    zds = REVIEW / "doom.id.doom2.commercial" / f"{name}.zds"   # save_dir gets a per-game subfolder
    zds.unlink(missing_ok=True)
    # The save command refuses a full Windows path, so save by name into save_dir.
    launch(name + "-save", ["+set", "save_dir", REVIEW.as_posix(), "-ddtestsave", "245", name, "-ddtestquit", "270", "+map", "MAP01"])
    print(f"  save file {zds.name} exists {zds.exists()}")
    launch(name, ["+set", "save_dir", REVIEW.as_posix(), "-ddtestquit", "1000", "-loadgame", zds.name])   # relative to save_dir


def lines(name, key):
    p = REVIEW / f"log-{name}.txt"
    body = p.read_text(errors="replace") if p.exists() else ""
    return [ln for ln in body.splitlines() if ln.startswith(key)]


def check(name):
    for ln in lines(name, "DDWAR"):
        print(" ", ln)
    body = "\n".join(lines(name, "DDWAR"))
    armies = {a: dict(zip(("sight", "sound", "killed", "before", "retaliated", "sametarget", "samedamage", "cross", "toplayer"), map(int, g)))
              for a, *g in re.findall(r"DDWARTEST army (\w) sight-woke (\d+) sound-woke (\d+) killed (\d+) targeted-player-before-shot (\d+) shot-retaliated (\d) same-army-target (\d+) "
                                      r"same-army-damage (\d+) cross-damage (\d+) damage-to-player (\d+)", body)}
    if not armies:
        print(f"  {name}: no summary")
        return
    # Side-room wakes: a save run's visits before the save count too (its log ends at the save).
    for ln in lines(name + "-save", "DDWARTEST side room") + lines(name, "DDWARTEST side room"):
        m = re.match(r"DDWARTEST side room army (\w): facing the player (\d) of 3 .*facing away (\d) of 3", ln)
        if m and m.group(1) in armies:
            armies[m.group(1)]["sight"] = max(armies[m.group(1)]["sight"], int(m.group(2)))
            armies[m.group(1)]["sound"] = max(armies[m.group(1)]["sound"], int(m.group(3)))
    ok = True
    for a, r in armies.items():
        verdict = []
        if r["cross"] <= 0:
            verdict.append("FAIL no cross-army damage")
        if r["sametarget"] or r["samedamage"]:
            verdict.append(f"note same-army target {r['sametarget']} damage {r['samedamage']}")
        # Normal enemies (owner, 2026-12-10): out of the other army's sight, they notice the player by sight and sound.
        if not r["sight"]:
            verdict.append("FAIL no side-room monster facing the player targeted them (sight)")
        if not r["sound"]:
            verdict.append("FAIL no side-room monster facing away targeted the player after the noise (hearing)")
        ok &= not any(v.startswith("FAIL") for v in verdict)
        print(f"  army {a}: {'; '.join(verdict) or 'ok'}")
    bad = [ln for ln in lines(name, "DDWARTEST state") if re.search(r"bad-(species|hate|flags) [1-9]", ln)]
    if bad:
        ok = False
        print("  FAIL rig state:", *bad, sep="\n    ")
    end = "\n".join(lines(name, "DDWARTEST state end"))
    if "ended 1 winner 0" not in end:
        ok = False
        print("  FAIL the watcher did not end the war with army A the winner")
    if not re.search(r"survivors-targeted-player-after-wipe [1-9]", body):
        print("  note no survivor targeted the player after the wipe")
    print(f"  {name}: {'PASS' if ok else 'FAIL'}")


if __name__ == "__main__":
    if "--uz" in sys.argv:   # another UZDoom build than DD_UZDOOM or the default
        i = sys.argv.index("--uz")
        UZ = Path(sys.argv[i + 1])
        del sys.argv[i:i + 2]
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "war":
        war(sys.argv[2])
        check(sys.argv[2])
    elif cmd == "save":
        save(sys.argv[2])
        for ln in lines(sys.argv[2] + "-save", "DDWARTEST state"):
            print("  (before save)", ln)
        check(sys.argv[2])
    elif cmd == "check":
        for n in sys.argv[2:]:
            check(n)
    else:
        sys.exit(__doc__)
