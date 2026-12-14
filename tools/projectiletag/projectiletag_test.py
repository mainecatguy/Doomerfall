"""Projectile tagging on its own: our UZDoom with only ProjectileTag.zs and a small test mod (no Doomerfall, no Daggerfall).

usage: python quiet_run.py --timeout 300 -- python tools/projectiletag/projectiletag_test.py <uzdoom.exe> <work folder>

The harness (projectiletag_test.zs) fires gun A, holds its bomb still where gun B's bomb will throw its fragments,
switches to gun B and fires it into the same pack, then lets A's bomb go. Runs DOOM.WAD E1M1. Checks:
  - every actor spawned from a gun's shot (engine ground truth: the gun held when its spawn chain left the player)
    carries that gun, its gun material, its ammo type and its ammo material, after the switch too;
  - B's fragments, born beside A's held bomb, carry B; every family's blasts, fragments, sparks and embers are tagged;
  - blood and things spawned inside a hit's damage are never tagged; every hit is credited to its own gun.
"""
import re, sys, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "shottag"))
sys.path.insert(0, str(REPO / "tools" / "automatics"))
from automatics_test import BAD  # noqa: E402
from shottag_test import launch  # noqa: E402

SPAWN = re.compile(r"PTAG spawned (\S+) gun=(\S+) gen=(-?\d+) carrier=(\d) missile=(\d) puff=(\d) root=(\S+) gunmat=(\S+) ammo=(\S+) ammomat=(\S+) tic=(\d+)")
HIT = re.compile(r"PTAG hit inf=(\S+) found=(\d) gen=(-?\d+) gun=(\S+) held=(\S+) tic=(\d+)")
# What PTagTestRules and the guns' AmmoType give each gun.
FACTS = {"PTagGunA": ("Silver", "RocketAmmo", "Steel"), "PTagGunB": ("Ebony", "Cell", "Daedric"),
         "PTagGunC": ("Iron", "Clip", "Moonstone"), "PTagGunD": ("Dwarven", "Shell", "Mithril")}
# Real (non-carrier) tags per family: bomb, 3 blasts, 2 fragments, 3 sparks, 3 embers; gun C's puff (a carrier) gives
# fragment, blast, spark, ember.
FAMILY_TAGS = {"A": 12, "B": 12, "C": 4, "D": 12}
CARRIERS = {"PTagPuffC", "PTagHelperD"}


def facts(s):
    # Doom names are case-insensitive, and print with the first spelling the engine saw ('Iron' prints as IRON).
    return s.group(8).lower(), s.group(9), s.group(10).lower()


def want(gun):
    m, a, am = FACTS[gun]
    return m.lower(), a, am.lower()


def analyse(lines, check):
    check("no script errors", not any(BAD.search(l) for l in lines), [l for l in lines if BAD.search(l)][:3])
    check("finished", any("AUTOTEST done" in l for l in lines))
    stuck = [l for l in lines if "PTAG stuck" in l or "PTAG noshot" in l or "PTAG nogun" in l]
    check("no stuck case", not stuck, stuck[:3])
    cases, cur = {}, None
    for l in lines:
        if m := re.search(r"PTAG case (\S+) (\S+)", l):
            cur = (m.group(1), m.group(2))
            cases[cur] = {"hits": [], "spawned": [], "held": 0, "release": None}
        elif cur and "PTAG end" in l:
            cur = None
        elif cur and (m := re.search(r"PTAG held (\d+)", l)):
            cases[cur]["held"] = int(m.group(1))
        elif cur and (m := re.search(r"PTAG release \d+ held=(\S+)", l)):
            cases[cur]["release"] = m.group(1)
        elif cur and (m := HIT.search(l)):
            cases[cur]["hits"].append(m)
        elif cur and (m := SPAWN.search(l)):
            cases[cur]["spawned"].append(m)
    check("both cases ran", len(cases) == 2, list(cases))
    fam = {"A": "PTagGunA", "B": "PTagGunB", "C": "PTagGunC", "D": "PTagGunD"}
    for (a, b), d in cases.items():
        c = f"{a}+{b}"
        spawned, hits = d["spawned"], d["hits"]
        check(f"{c}: A's shot held in the pack, and the player held B when it was let go", d["held"] > 0 and d["release"] == b,
              (d["held"], d["release"]))
        shot = [s for s in spawned if s.group(7) != "other"]
        wrong = [s.group(0) for s in shot if s.group(2) != s.group(7) or facts(s) != want(s.group(7))]
        check(f"{c}: all {len(shot)} actors the guns' shots spawned carry their own gun, material and ammo", shot and not wrong, wrong[:4])
        wrong = [s.group(0) for s in shot if fam.get(s.group(1)[-1]) != s.group(2)]
        check(f"{c}: every spawned actor carries its own family's gun", not wrong, wrong[:3])
        # After the switch: what A's bomb spawned when it burst, with B in hand, still names A and A's material and ammo.
        late = [s for s in shot if s.group(1)[-1] == a[-1] and s.group(1)[4:-1] in ("Blast", "Frag", "Spark", "Ember")]
        check(f"{c}: {len(late)} spawns of A's shot after the switch keep A's gun, material and ammo",
              late and all(s.group(2) == a and facts(s) == want(a) for s in late), [s.group(0) for s in late][:3])
        if a == "PTagGunA":
            fragsB = [s for s in spawned if s.group(1) == "PTagFragB"]
            check(f"{c}: B's fragments, born beside A's held bomb, carry gun B", len(fragsB) == 2 and all(s.group(2) == b for s in fragsB),
                  [s.group(0) for s in fragsB])
        badcarrier = [s.group(0) for s in spawned if (s.group(4) == "1") != (s.group(1) in CARRIERS)]
        check(f"{c}: only the puff and the helper are carriers", not badcarrier, badcarrier[:3])
        for g in (a[-1], b[-1]):
            n = sum(1 for s in spawned if s.group(4) == "0" and s.group(1)[-1] == g and s.group(2) == fam[g])
            check(f"{c}: gun {g}: {FAMILY_TAGS[g]} real tags expected, got {n}", n == FAMILY_TAGS[g], n)
        for kind in ("PTagBlood", "PTagSideFx"):
            k = [x for x in spawned if x.group(1) == kind]
            check(f"{c}: {len(k)} {kind} spawned during hits, none tagged or chained to a gun",
                  (k or (kind == "PTagBlood" and a != "PTagGunC")) and all(x.group(2) == "None" and x.group(7) == "other" for x in k),
                  [x.group(0) for x in k if x.group(2) != "None" or x.group(7) != "other"][:3])
        badhit = [h.group(0) for h in hits if not h.group(1).startswith("PTagPuff") and (h.group(2) != "1" or fam.get(h.group(1)[-1]) != h.group(4))]
        check(f"{c}: {len(hits)} hits, each credited to its own gun", hits and not badhit, badhit[:3])
        by_class = {}
        for s in shot:
            by_class.setdefault(s.group(1), set()).add(f"{s.group(2)}/{s.group(8)}/{s.group(9)}/{s.group(10)}")
        print(f"  {c}: " + ", ".join(f"{k}->{'|'.join(sorted(v))}" for k, v in sorted(by_class.items())))


def main():
    exe, work = Path(sys.argv[1]), Path(sys.argv[2])
    work.mkdir(parents=True, exist_ok=True)
    (work / "saves").mkdir(exist_ok=True)
    pk3 = work / "autotest.pk3"
    with zipfile.ZipFile(pk3, "w") as z:
        z.write(REPO / "mods" / "doomerfall" / "src" / "zscript" / "ProjectileTag.zs", "zscript/ProjectileTag.zs")
        z.write(Path(__file__).with_name("projectiletag_test.zs"), "zscript/test.zs")
        z.writestr("zscript.txt", 'version "3.3"\n#include "zscript/ProjectileTag.zs"\n#include "zscript/test.zs"\n')
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "ProjectileTagger", "ProjectileTagTest" }\n')
    results = []

    def check(label, ok, detail=""):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {label} {detail if not ok else ''}", flush=True)

    lines = launch(exe, work, [pk3], None, "standalone", 90, ["+map", "E1M1"])
    analyse(lines, check)
    failed = results.count(False)
    print(f"\n{len(results) - failed} of {len(results)} checks passed")
    print("RESULT", "PASS" if not failed else "FAIL")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
