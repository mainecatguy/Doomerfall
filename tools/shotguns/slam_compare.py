"""Wall slam and collision damage of this tree's Shotguns perk against an earlier commit's, shot for shot.

usage: python quiet_run.py --timeout 900 -- python tools/shotguns/slam_compare.py <uzdoom.exe> <doomerfall_bridge.dll> <work folder> <commit> [stock|drla|seed=N ...]

Runs shotguns_test.py's harness twice per run with the same random seed: once with doomerfall.pk3 as this tree builds it,
once with <commit>'s copy of every mod source file that differs swapped in. Writes <work folder>/slam_compare.txt: per case the pellet damage, slam damage and collision
damage of both. Exits 1 if any wall or collision damage differs by more than TOLERANCE of the rule's most.
"""
import re, subprocess, sys, zipfile
from pathlib import Path

import shotguns_test as t

SEED = "1234"
TOLERANCE = 0.05
SETS = ("knock", "knock100", "knockfar", "knock100far", "collide")


def build_both(commit, work):
    """doomerfall.pk3 from this tree, and the same with <commit>'s version of each mod source file that differs."""
    mods = {"before": work / "before.pk3", "after": work / "after.pk3"}
    subprocess.run([sys.executable, str(t.REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(mods["after"])], check=True)

    def git(*args):
        return subprocess.run(["git", "-C", str(t.REPO), *args], check=True, capture_output=True).stdout

    src = "mods/doomerfall/src/"
    old = {f[len(src):].lower(): git("show", f"{commit}:{f}")
           for f in git("diff", "--name-only", commit, "--", src).decode().split()}
    swapped = set()
    with zipfile.ZipFile(mods["after"]) as now, zipfile.ZipFile(mods["before"], "w") as before:
        for name in now.namelist():
            if name.lower() in old:
                swapped.add(name.lower())
                before.writestr(name, old[name.lower()])
            else:
                before.writestr(name, now.read(name))
    if swapped != set(old):
        sys.exit(f"not found in the pk3: {set(old) - swapped}")
    print(f"before.pk3 has {commit}'s {sorted(swapped)}")
    return mods


def read(lines):
    """(set, gun, heavy) -> pellet damage and the slam/collision damage of the shot."""
    cases = {}
    for (cfg, gun, sub), c in t.split_cases(lines).items():
        if cfg not in SETS:
            continue
        hit = next((m for l in c["lines"] if (m := t.KNOCKT.search(l))), None)
        if not hit:
            continue
        slams = [m for l in c["lines"] if (m := t.SLAM.search(l))]
        wall = sum(int(m.group(4)) for m in slams if m.group(1) == "slam")
        collide = sum(int(m.group(4)) for m in slams if m.group(1) != "slam")
        pellets = int(hit.group(7)) - wall - sum(int(m.group(4)) for m in slams if m.group(1) == "collide")
        cases[(cfg, gun, sub)] = (pellets, wall, collide)
    return cases


def main():
    exe, dll, work, commit = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
    rest = sys.argv[5:]
    seed = next((a[5:] for a in rest if a.startswith("seed=")), SEED)
    runs = [a for a in rest if not a.startswith("seed=")] or ["stock", "drla"]
    work.mkdir(parents=True, exist_ok=True)
    mods = build_both(commit, work)
    harness = work / "shottest.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        # The harness with only the sets that can hit something.
        text = Path(t.__file__).with_name("shotguns_test.zs").read_text(encoding="utf-8")
        every = re.search(r"static const String c\[\] = \{[^}]*\};", text).group(0)
        only = ", ".join(f'"{s}"' for s in ("off", *SETS))
        z.writestr("zscript.txt", text.replace(every, f"static const String c[] = {{ {only} }};"))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "ShotPerkTest" }\n')
        z.writestr("maps/shotmap.wad", t.arena())

    popen = subprocess.Popen

    def seeded(args, **kw):
        i = args.index("+map")
        return popen(args[:i] + ["+rngseed", "set", seed] + args[i:], **kw)

    out, worst, differ = [f"random seed {seed}"], 0.0, 0
    for run in runs:
        got = {}
        for side, mod in mods.items():
            files = ([t.MODS / n for n in t.DRLA] if run == "drla" else []) + [mod, harness]
            peer = t.Peer(dll)
            t.subprocess.Popen = seeded
            try:
                got[side] = read(t.launch(exe, work, files, peer, f"{run}-{side}", 700 if run == "drla" else 200))
            finally:
                t.subprocess.Popen = popen
                peer.close()
        out.append(f"{run}: {len(got['before'])} cases before, {len(got['after'])} after ({commit} -> this tree)")
        out.append(f"{'set':12}{'gun':20}{'heavy':6}{'pellets':>11}{'wall slam':>13}{'collision':>13}")
        for key, (p0, w0, c0) in got["before"].items():
            p1, w1, c1 = got["after"].get(key, (-1, -1, -1))
            most = 400 if "100" in key[0] else 200
            off = max(abs(w1 - w0), abs(c1 - c0)) / most
            worst = max(worst, off)
            differ += off > TOLERANCE
            out.append(f"{key[0]:12}{key[1]:20}{'yes' if key[2] else '':6}{p0:>4} -> {p1:<4}{w0:>5} -> {w1:<5}{c0:>5} -> {c1:<5}"
                       + ("  DIFFERS" if off > TOLERANCE else ""))
        if not got["before"] or set(got["before"]) != set(got["after"]):
            differ += 1
            out.append(f"{run}: the two runs do not have the same cases")
    out.append(f"largest difference {worst:.1%} of the rule's most damage; {differ} over {TOLERANCE:.0%}")
    (work / "slam_compare.txt").write_text("\n".join(out) + "\n")
    print("\n".join(l for l in out if "DIFFERS" in l or "largest" in l or "cases" in l or "seed" in l))
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main())
