"""Stacked player damage (DoomerfallDamagePool, damagestacking 01) against a fake Daggerfall peer.

usage: python quiet_run.py --timeout 900 -- python tools/damagestacking/stacking_test.py <uzdoom.exe> <doomerfall_bridge.dll> <work folder>

The peer is Daggerfall's side of the bridge: it writes a real character sheet (attributes and skills, base and live; no
hand-picked rule set, no dd_ruletest), so Doom's rules produce every number. Two sheets:
  full  Strength, Agility, Luck 100; Shotguns, Automatics, Explosives, Pistols 100 (Willpower 50)
  low   Strength 0, Agility 0, Luck 50; those skills 50
The harness (stacking_test.zs) deals 400 real hits of 1000 per case on DOOM.WAD E1M1 with doomerfall.pk3 and prints
the median and the largest hit. Checks: every median is the rule "increased adds, more multiplies" (gamedesign.md):
1000 (+ flat) x (1 + sum of increased) x more; at Luck 100 the largest hit is the 5x crit of the median, at Luck 50
there is none. Also prints what the old all-multiplying stack would have given, for the notes.
"""
import re, subprocess, sys, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "automatics"))
import automatics_test as at  # noqa: E402

STATS_BASE, STATS_LIVE, SKILLS_BASE, SKILLS_LIVE = 16, 24, 32, 67
STR, WIL, AGI, LUCK = 0, 2, 3, 7
SHOT, AUTO, EXPL, PIST = 4, 5, 6, 7
CFG = {"full": dict(s=100, a=100, l=100, skill=100), "low": dict(s=0, a=0, l=50, skill=50)}
CASE = re.compile(r"STACK case (\w+) (\w+) n=(\d+) median=(\d+) max=(\d+) first=(\d+)")
PISTOL = re.compile(r"pistols: hit \S+ with \S+: \d+ -> \d+ \(x([\d.]+) scout")
BAD = re.compile(r'Script error, "(doomerfall|stacktest)\.pk3|(doomerfall|stacktest)\.pk3:zscript\S*, line \d+|\bFatal error|VM execution aborted', re.I)


def rules():
    r = {"off": {}}
    for name, c in CFG.items():
        d = {}
        for base in (STATS_BASE, STATS_LIVE):
            for i in range(8):
                d[base + i] = 50
            d[base + STR], d[base + AGI], d[base + LUCK] = c["s"], c["a"], c["l"]
        for base in (SKILLS_BASE, SKILLS_LIVE):
            for k in (SHOT, AUTO, EXPL, PIST):
                d[base + k] = c["skill"]
        r[name] = d
    return r


def parts(cfg, case, m):
    """(flat, [increased parts], [more parts]) for a case, from the rules in DoomerfallRules.zs."""
    c = CFG[cfg]
    s, a, k = c["s"], c["a"], c["skill"]
    sg, agi, agirp = (s * 40 - 2000) / 1e4, (a - 50) * 20 / 1e4, (a - 50) * 40 / 1e4
    if case == "shotgun":
        return 0, [7500 * k // 100 / 1e4, sg, agi], []
    if case in ("chaingun", "burst"):
        inc = [6000 * k // 100 / 1e4, sg, agi] + ([0.3] if case == "burst" and k >= 25 else [])
        return (25 if k >= 50 else 0), inc, []
    if case in ("direct", "splash"):
        return 0, [6000 * k // 100 / 1e4, sg, agi] + ([0.5] if case == "direct" and k >= 50 else []), []
    if case == "pistol":
        return 0, [agirp], [m]
    if case == "fist":
        return 0, [s / 100], []
    raise ValueError(case)


def main():
    exe, dll, work = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    work.mkdir(parents=True, exist_ok=True)
    mod = work / "doomerfall.pk3"
    subprocess.run([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(mod)], check=True)
    harness = work / "stacktest.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.write(Path(__file__).with_name("stacking_test.zs"), "zscript.txt")
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "StackTest" }\n')
    at.RULES = rules()
    at.BAD = BAD
    peer = at.Peer(dll)
    try:
        lines = launch(exe, work, [mod, harness], peer)
    finally:
        peer.close()
    checks = []

    def check(label, ok, detail=""):
        checks.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {label} {'' if ok else detail}", flush=True)

    check("no script errors", not any(BAD.search(l) for l in lines), [l for l in lines if BAD.search(l)][:3])
    check("finished", any("STACK done" in l for l in lines))
    # The Pistols multiplier each pistol case logged (its own lines, up to its STACK case line).
    mult_of, seen = {}, []
    for l in lines:
        if (pm := PISTOL.search(l)):
            seen.append(float(pm.group(1)))
        elif (cm := CASE.search(l)):
            if cm.group(2) == "pistol":
                mult_of[cm.group(1)] = sorted(set(seen))
            seen = []
    print(f"pistol multipliers logged per sheet: {mult_of}")
    table = []
    for mt in CASE.finditer("\n".join(lines)):
        cfg, case, n, med, mx, first = mt.group(1), mt.group(2), int(mt.group(3)), int(mt.group(4)), int(mt.group(5)), int(mt.group(6))
        ms = mult_of.get(cfg, [])
        m = ms[0] if len(ms) == 1 else float("nan")  # one multiplier per sheet, or the pistol check fails
        flat, inc, more = parts(cfg, case, m)
        mult = 1.0
        for x in more:
            mult *= x
        want = (1000 + flat) * max(0.0, 1 + sum(inc)) * mult
        old = 1000
        for x in inc:
            old *= 1 + x
        old = (old + flat * (1 + inc[0])) * mult  # before: each bonus its own multiplier (flat raised by the skill bonus)
        tol = max(1.0, want * 0.002) if more else 1.0
        check(f"{cfg} {case}: median {med} = (1000 + {flat}) x (1 + {'+'.join(f'{x:.2f}' for x in inc)}){''.join(f' x {x:.3f}' for x in more)} = {want:.1f}",
              abs(med - want) <= tol, f"(old stack would give {old:.1f})")
        crit = CFG[cfg]["l"] >= 100 and case != "splash"
        if crit:
            check(f"{cfg} {case}: largest hit {mx} is the 5x crit of the pool ({5 * want:.1f})", abs(mx - 5 * want) <= 5 * tol)
        else:
            check(f"{cfg} {case}: no crit (largest {mx})", abs(mx - med) <= tol + 1)
        if case == "pistol" and CFG[cfg]["skill"] >= 50:
            check(f"{cfg} pistol: the first hit takes the 100 bonus after every multiplier ({first} = {want:.1f} + 100)", abs(first - want - 100) <= tol)
        table.append(f"| {cfg} | {case} | {want:.1f} | {med} | {mx} | {old:.1f} |")
    check("all 14 cases measured", len(table) == 14, len(table))
    print("\n| sheet | case | rule | median | largest | old stack |\n|---|---|---|---|---|---|")
    print("\n".join(table))
    failed = checks.count(False)
    print(f"\n{len(checks) - failed} of {len(checks)} checks passed")
    print("RESULT", "PASS" if not failed else "FAIL")
    return 1 if failed else 0


def launch(exe, work, files, peer, timeout=180):
    import time
    out = work / "stack.out"
    args = [str(exe), "-iwad", str(at.IWAD), "-file", *map(str, files), "-config", str(work / "stack.ini"), "-nosound",
            "-noautoload", "-noactivate", "-stdout", "-nomonsters", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
            "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "-width", "320", "-height", "200", "-skill", "3",
            "+set", "dd_perklog", "1", "+map", "E1M1", "-dfbridge", peer.id, "-dfbridgelog", str(work / "stack-bridge.log")]
    asked = set()
    with open(out, "wb") as f:
        p = subprocess.Popen(args, cwd=work, stdout=f, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + timeout
        try:
            while p.poll() is None and time.monotonic() < deadline:
                peer.pump()
                time.sleep(0.004)
                text = out.read_text(errors="replace")
                for m in re.finditer(r"STACK want (\w+)", text):
                    if m.group(1) not in asked:
                        asked.add(m.group(1))
                        peer.sheet(m.group(1))
                if "STACK done" in text or BAD.search(text):
                    break
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
    return out.read_text(errors="replace").splitlines()


if __name__ == "__main__":
    sys.exit(main())
