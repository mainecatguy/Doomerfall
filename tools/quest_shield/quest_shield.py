"""Quest targets stay out of monster fights (owner, 2026-12-10), paired with Daggerfall Unity.

usage: quest_shield.py assemble PLAY [--from FOLDER] [--uzdoom RELEASE_DIR]
       quest_shield.py run PLAY [NAME] [--area N]
       quest_shield.py check PLAY [NAME]
assemble  copies a play folder (default review/building-locks: Daggerfall Unity, bridge, launcher, data) to PLAY, puts
          this lane's UZDoom build in it and builds doomerfall.pk3 from this checkout.
run       a real New Game arrival in Privateer's Hold (a Civil War at area level 10), where Daggerfall starts the kill
          quest M0C00Y11 (-dfquestfoetest: its foe is placed in front of the player). quest_shield.zs puts the foe in
          the Civil War's crossfire and counts every hit and target between it and the other monsters, hits each way
          directly, then checks it fights the player and lets the player kill it. Uses tools/fixed_drops/paired.py's
          runner (wrap the whole script in quiet_run.py). Output goes to PLAY/../quest-shield-paired.
check     reads a run's results and prints PASS or FAIL for each condition.
"""
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "tools" / "fixed_drops"))
import paired  # noqa: E402

QUEST = "M0C00Y11"  # "place foe _monster_ at _house_" and "killed 1 _monster_": a one-foe kill quest


def make_harness(out, name, play=None):
    harness = out / f"quest-shield-{name}.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "quest_shield.zs").read_text())
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "QSHarness" }\n')
    return harness


def assemble(play, source, release):
    if play.exists():
        sys.exit(f"{play} exists")
    shutil.copytree(source, play, ignore=shutil.ignore_patterns("run", "play*.bat", "*.log"))
    for f in release.iterdir():
        if f.is_file() and f.suffix.lower() in (".exe", ".pk3", ".dll"):
            shutil.copy2(f, play / "uzdoom" / f.name)
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(play / "doomerfall.pk3")])
    print("assembled", play)


def check(out, name):
    text = (out / f"result-{name}.txt").read_text()
    df = (out / f"{name}-df.log").read_text(errors="replace") if (out / f"{name}-df.log").exists() else ""
    ok = True

    def case(good, what):
        nonlocal ok
        ok &= bool(good)
        print("CASE", "pass" if good else "FAIL", what)

    def num(pattern):
        m = re.search(pattern, text)
        return int(m.group(1)) if m else None

    print(text.splitlines()[0])
    for line in text.splitlines():
        if line.startswith("PDQS"):
            print(" ", line[:240])
    case(re.search(r"^result: ok$", text, re.M), "the run finished (leader found, kept alive until the player killed it)")
    case(re.search(r"PDQSLEADER .* war 1 riggedA [1-9]\d* riggedB [1-9]", text), "a Civil War was running (both armies rigged)")
    case(re.search(r"PDQSLEADER .* shield 1 tid 0 hate 0 rank2 1 ", text), "the quest foe is shielded, in no army, and is the only rank-2 monster")
    case(re.search(r"PDQSPLACE war monsters alive [1-9]\d*, beside .*: 1$", text, re.M), "the quest foe was put beside a war army")
    case(num(r"hits-by-monsters (\d+)") == 0 and num(r"damage-by-monsters (\d+)") == 0, "other monsters never damaged it")
    case(num(r"hits-on-monsters (\d+)") == 0, "it never damaged another monster")
    case(num(r"targeted-tics (\d+)") == 0 and num(r"targeters (\d+)") == 0, "no other monster ever targeted it")
    case(num(r"leader-targeted-monster-tics (\d+)") == 0, "it never targeted another monster")
    case(re.search(r"PDQSDIRECT tries [1-9]\d* dealt-to-leader 0 dealt-by-leader 0 target-switches 0 ", text), "direct hits each way dealt nothing and switched no target")
    # The first report is taken just before the player's kill, so it covers only the foe's own fight with the player.
    shots = (num(r"attack-tics (\d+)") or 0) + (num(r"hits-on-player (\d+)") or 0)
    case((num(r"player-target-tics (\d+)") or 0) > 0 and shots > 0, f"it targeted the player and shot at it ({shots} shots or hits)")
    case(re.search(r"PDQSDIED leader .* by \S+ \(player kill phase 1\)", text), "it died only to the player's kill")
    case(re.search(r"questfoetest: started " + QUEST, df), f"Daggerfall started {QUEST} in the dungeon")
    case(re.search(r"questfoetest: " + QUEST + r" \S+: monster kills 1", df), "Daggerfall counted the kill (_monster_ kills 1)")
    print("QUEST SHIELD", "PASS" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    play = Path(sys.argv[2]).resolve()
    out = play.parent / "quest-shield-paired"
    args = [a for a in sys.argv[3:]]
    name = next((a for a in args if not a.startswith("--") and not a.isdigit() and not Path(a).exists()), "fresh")
    if sys.argv[1] == "assemble":
        src = Path(args[args.index("--from") + 1]) if "--from" in args else Path(r"D:\dev\DoomDaggerfall-loop\review\building-locks")
        rel = Path(args[args.index("--uzdoom") + 1]) if "--uzdoom" in args else Path(r"D:\dev\DoomDaggerfall-build\uzdoom-oversightfix\Release")
        assemble(play, src, rel)
    elif sys.argv[1] == "run":
        out.mkdir(exist_ok=True)
        area = int(args[args.index("--area") + 1]) if "--area" in args else 10
        paired.make_harness = make_harness
        paired.TIMEOUT = 360
        paired.EXTRA_DF += ["-dfquestfoetest", QUEST]
        paired.run(play, out, name, area)
        check(out, name)
    elif sys.argv[1] == "check":
        check(out, name)
    else:
        sys.exit(__doc__)
