"""Magic 6: an existing Daggerfall save with old crowd-control spells loads, and its spells get the new settings.

usage: crowd_save.py run | report
run: copies a plain Daggerfall test save (read only) into the magic6 review folder, adds old-style spells to its
  spellbook, and loads it in a paired session with tools/plain_load/run_plain_load.py. Daggerfall's bridge log then
  holds DoomerfallCrowdSpells.OnLoad's lines.
The added spells:
  Old Paralyze      Paralyze as Daggerfall Unity's spellmaker wrote it (magnitude spinners at 1)  -> standard
  Old Hush          Silence as a classic import writes it (no magnitude)                           -> standard
  Old Calm and Heal Pacify-Humanoid with Heal-Health: only the Pacify part changes                  -> standard
  New Charm         Charm marked as made in the new spellmaker                                     -> unchanged
The save's own spells (none on enemies) stay as they were.
"""
import os
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
REVIEW = Path(os.environ.get("DD_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\magic6"))
BASE = Path(os.environ.get("DD_BASE_SAVE", r"D:\dev\DoomDaggerfall-loop\review\loading-pause\dfu\PortableAppdata\Saves\SAVE901"))  # read only
SOURCE = REVIEW / "save-source" / "CROWDSAVE"
MARKER = "doomerfall-crowd-1"
# Expected standard settings (DoomerfallCrowdSpells.Standard): enemies, seconds, radius as base+plus/per.
STANDARD = {"Paralyze": "enemies 2+1/2, seconds 3+1/4, radius 5+1/4", "Silence": "enemies 4+1/2, seconds 6+1/2, radius 6+1/4",
            "Pacify-Humanoid": "enemies 3+1/2, seconds 20+2/1, radius 6+1/4"}


def settings(chance, duration, magnitude):
    c, d, m = chance, duration, magnitude
    return {"DurationBase": d[0], "DurationPlus": d[1], "DurationPerLevel": d[2], "ChanceBase": c[0], "ChancePlus": c[1], "ChancePerLevel": c[2],
            "MagnitudeBaseMin": m[0], "MagnitudeBaseMax": m[0], "MagnitudePlusMin": m[1], "MagnitudePlusMax": m[1], "MagnitudePerLevel": m[2]}


def spell(template, name, target, effects, tag=None):
    s = dict(template)
    s.update(Name=name, TargetType=target, Tag=tag, StandardSpellIndex=None, LegacyEffects=None,
             Effects=[{"Key": k, "Settings": v, "EnchantmentParam": None} for k, v in effects])
    return s


def make():
    if SOURCE.exists():
        shutil.rmtree(SOURCE)
    shutil.copytree(BASE, SOURCE)
    data = json.loads((SOURCE / "SaveData.txt").read_text())
    book = data["playerData"]["playerEntity"]["spellbook"]
    t = book[0]
    book += [
        spell(t, "Old Paralyze", "CasterOnly", [("Paralyze", settings((25, 5, 2), (3, 1, 1), (1, 1, 1)))]),
        spell(t, "Old Hush", "ByTouch", [("Silence", settings((40, 2, 1), (2, 1, 2), (0, 0, 0)))]),
        spell(t, "Old Calm and Heal", "CasterOnly", [("Pacify-Humanoid", settings((60, 5, 1), (1, 1, 1), (1, 1, 1))),
                                                    ("Heal-Health", settings((1, 1, 1), (1, 1, 1), (5, 2, 1)))]),
        spell(t, "New Charm", "CasterOnly", [("Charm", settings((7, 1, 3), (9, 1, 2), (12, 1, 4)))], tag=MARKER),
    ]
    (SOURCE / "SaveData.txt").write_text(json.dumps(data, indent=4))
    print("made", SOURCE, "spells", len(book))


def report():
    log = REVIEW / "test-run" / "nogun-df.log"
    text = log.read_text(errors="replace") if log.exists() else ""
    conv = re.findall(r"Doomerfall spells: converted '([^']+)' (\S+) \(([^)]*)\) to (enemies [^\n]+)", text)
    dropped = re.findall(r"Doomerfall spells: dropped '([^']+)'", text)
    results = []

    def case(ok, what):
        results.append(bool(ok))
        print("CASE", "pass" if ok else "FAIL", what)

    got = {(n, k): to.strip() for n, k, _, to in conv}
    case("plain load: both games running" in text, "the save with old crowd spells loads in a paired session")
    for name, key in (("Old Paralyze", "Paralyze"), ("Old Hush", "Silence"), ("Old Calm and Heal", "Pacify-Humanoid")):
        case(got.get((name, key)) == STANDARD[key], f"{name}: {key} converted to the standard settings, bridge log ({got.get((name, key))})")
    case(not any(n == "New Charm" for n, _ in got) and not any(k == "Heal-Health" for _, k in got),
         "New Charm (marked) and the Heal part are left as they were, bridge log")
    case(len(conv) == 3 and not dropped, f"exactly three effects converted, none dropped ({len(conv)} converted, dropped {dropped})")

    # The spellbook as saved after the load (the plain load test saves a Doomerfall bundle once both games run).
    bundles = sorted((REVIEW / "test-run" / "saves").glob("*.zds"), key=lambda p: p.stat().st_mtime)
    book = {}
    if bundles and bundles[-1].stat().st_mtime >= (SOURCE / "SaveData.txt").stat().st_mtime:
        with zipfile.ZipFile(bundles[-1]) as z:
            for s in json.loads(z.read("doomerfall/daggerfall/SaveData.txt"))["playerData"]["playerEntity"]["spellbook"]:
                for e in s["Effects"]:
                    v = e["Settings"]
                    book[(s["Name"], e["Key"])] = (s["Tag"], f"enemies {v['ChanceBase']}+{v['ChancePlus']}/{v['ChancePerLevel']}, seconds {v['DurationBase']}+"
                                                             f"{v['DurationPlus']}/{v['DurationPerLevel']}, radius {v['MagnitudeBaseMin']}+{v['MagnitudePlusMin']}/{v['MagnitudePerLevel']}")
    for name, key in (("Old Paralyze", "Paralyze"), ("Old Hush", "Silence"), ("Old Calm and Heal", "Pacify-Humanoid")):
        case(book.get((name, key)) == (MARKER, STANDARD[key]), f"saved after the load: {name} {key} has the standard settings and the marker ({book.get((name, key))})")
    case(book.get(("New Charm", "Charm"), ("", ""))[1] == "enemies 7+1/3, seconds 9+1/2, radius 12+1/4", f"saved after the load: New Charm kept its numbers ({book.get(('New Charm', 'Charm'))})")
    case(book.get(("Old Calm and Heal", "Heal-Health"), ("", ""))[1] == "enemies 1+1/1, seconds 1+1/1, radius 5+2/1", "saved after the load: the Heal part kept its numbers")
    case(sum(1 for (n, _) in book if not n.startswith(("Old ", "New "))) == 5, "saved after the load: the save's own five spells are all there")
    for line in text.splitlines():
        if "Doomerfall spells:" in line:
            print("df", line[:300])
    print(f"RESULT crowd save: {sum(results)} passed, {len(results) - sum(results)} failed")


def run():
    make()
    subprocess.call([sys.executable, str(REPO / "tools" / "plain_load" / "run_plain_load.py"), "nogun", "--root", str(REVIEW), "--source", str(SOURCE),
                     "--play-mods"])
    report()


cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
{"run": run, "report": report, "make": make}[cmd]()
