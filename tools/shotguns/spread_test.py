"""Shotguns 25 gives a 20% narrower spread and Shotguns 100 a 35% faster reload (owner, 2026-12-02), on stock Doom's
Shotgun and Super Shotgun and on DRLA's Shotgun, Double Shotgun and Plasma Shotgun (projectile pellets).

usage: python quiet_run.py --timeout 600 -- python tools/shotguns/spread_test.py <uzdoom.exe> <doomerfall_bridge.dll> <work folder> [stock|drla ...]

A fake Daggerfall peer sends a character whose Shotguns skill is 0, 25 or 100; Doom's real rules (no dd_ruletest) make
the perks from it. Each skill runs in its own game with the same -rngseed and the same inputs, so every pellet draws
the same random numbers: at 25 each pellet must land at 0.8 x the angle it had at 0 (paired pellet by pellet), and the
spread as a whole must be 0.8 x as wide. The shot-to-ready cycle and the empty-magazine reload must be unchanged at
25 and about 35% shorter at 100 (the perk's own log says which frames it cut). DOOM2.WAD (it has the Super Shotgun);
the drla run adds play_drlax.bat's DRLA set.
"""
import ctypes as C, re, statistics, struct, subprocess, sys, time, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
from shotguns_test import Peer, arena, SHEET_INTS, SHEET_FORMAT_VERSION, MODS, DRLA  # noqa: E402

IWAD = Path(r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD")
BAD = re.compile(r'Script error, "(doomerfall|spreadtest)\.pk3|(doomerfall|spreadtest)\.pk3:zscript\S*, line \d+|\bFatal error|VM execution aborted', re.I)
PEL = re.compile(r"SPREAD pel (\w+) (\d+) (-?[\d.]+) (-?[\d.]+)")
CYCLE = re.compile(r"SPREAD cycle (\w+) (\d+) (\d+)")
RELOAD = re.compile(r"SPREAD reload (\w+) (\d+)")
RFRAME = re.compile(r"shotguns: reload (\S+) frame (\d+) -> (\d+) tics")
GUNS = {"stock": ["Shotgun", "SuperShotgun"], "drla": ["RLShotgun", "RLDoubleShotgun", "RLPlasmaShotgun"]}


class SkillPeer(Peer):
    """The fake Daggerfall peer, sending a character with this Shotguns skill and no hand-picked rules."""
    skill = 0

    def sheet(self, cfg):
        v = [0] * SHEET_INTS
        v[0], v[1], v[2], v[159] = SHEET_FORMAT_VERSION, 1, 1, 1
        v[16:32] = [50] * 16
        v[16 + 3] = v[24 + 3] = 0  # Agility 0: no Agility reload speed in the timings
        v[32 + 4] = v[67 + 4] = self.skill  # Shotguns, live and base
        v[32 + 9] = v[67 + 9] = 0  # Energy Weapons below it, so the Plasma Shotgun uses Shotguns
        data = struct.pack(f"<{SHEET_INTS}i", *v)
        version = C.c_uint32()
        self.b.dfb_bulk_write(self.s, 0, data, len(data), C.byref(version))


def launch(exe, work, files, peer, name, timeout):
    out = work / f"{name}.out"
    args = [str(exe), "-iwad", str(IWAD), "-file", *map(str, files), "-config", str(work / f"{name}.ini"), "-nosound",
            "-noautoload", "-noactivate", "-stdout", "-nomonsters", "-rngseed", "4242", "+i_pauseinbackground", "0",
            "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "-width", "320",
            "-height", "200", "-skill", "3", "+set", "dd_perklog", "1", "+map", "SHOTMAP",
            "-dfbridge", peer.id, "-dfbridgelog", str(work / f"{name}-bridge.log")]
    with open(out, "wb") as f:
        p = subprocess.Popen(args, cwd=work, stdout=f, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + timeout
        try:
            while p.poll() is None and time.monotonic() < deadline:
                peer.pump()
                time.sleep(0.004)
                text = out.read_text(errors="replace")
                if "SPREAD done" in text or BAD.search(text):
                    break
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
    return out.read_text(errors="replace").splitlines()


def main():
    exe, dll, work = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    only = sys.argv[4:] or ["stock", "drla"]
    work.mkdir(parents=True, exist_ok=True)
    mod = work / "doomerfall.pk3"
    subprocess.run([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(mod)], check=True)
    harness = work / "spreadtest.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.write(HERE / "spread_test.zs", "zscript.txt")
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "SpreadTest" }\n')
        z.writestr("maps/shotmap.wad", arena())
    checks = []

    def check(label, ok, detail=""):
        checks.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {label}{'' if ok else '  ' + str(detail)}", flush=True)

    for run in only:
        files = ([MODS / n for n in DRLA] if run == "drla" else []) + [mod, harness]
        res = {}
        for skill in (0, 25, 100):
            peer = SkillPeer(dll)
            peer.skill = skill
            peer.sheet("")
            try:
                lines = launch(exe, work, files, peer, f"{run}{skill}", 240 if run == "drla" else 90)
            finally:
                peer.close()
            check(f"{run} {skill}: no script errors, finished", not any(BAD.search(l) for l in lines)
                  and any("SPREAD done" in l for l in lines) and not any(re.search(r"SPREAD (stuck|noselect|nosheet)", l) for l in lines),
                  [l for l in lines if BAD.search(l) or re.search(r"SPREAD (stuck|noselect|nosheet)", l)][:3])
            check(f"{run} {skill}: the sheet's Shotguns skill arrived", any(f"SPREAD skill {skill}" in l for l in lines))
            res[skill] = lines
        for gun in GUNS[run]:
            pel = {s: [(int(m.group(2)), float(m.group(3)), float(m.group(4))) for l in res[s] if (m := PEL.search(l)) and m.group(1) == gun] for s in res}
            cyc = {s: [int(m.group(3)) for l in res[s] if (m := CYCLE.search(l)) and m.group(1) == gun] for s in res}
            rel = {s: [int(m.group(2)) for l in res[s] if (m := RELOAD.search(l)) and m.group(1) == gun] for s in res}
            # At 25 (at 0 the Plasma Shotgun ties with Energy Weapons 0 and reads as Energy Weapons).
            slot = [l for l in res[25] if f"SPREAD gun {gun} slot=" in l]
            check(f"{gun}: reads as Shotguns (slot 4) at 25", slot and slot[0].endswith("slot=4"), slot)
            a, b = pel[0], pel[25]
            check(f"{gun}: pellets fired at 0 and 25 ({len(a)}, {len(b)}), the same count", a and len(a) == len(b), (len(a), len(b)))
            if a and len(a) == len(b):
                # Pellet by pellet: the same random draws, so 25's angle is 0.8 x 0's (pellets off the aim by > 0.3 deg).
                ratios = [y[1] / x[1] for x, y in zip(a, b) if abs(x[1]) > 0.3]
                near = sum(1 for r in ratios if abs(r - 0.8) <= 0.02)
                med = statistics.median(ratios) if ratios else 0
                check(f"{gun}: paired pellets at 25 land at 0.8 x the yaw at 0: median {med:.4f}, {near} of {len(ratios)} within 0.02",
                      ratios and abs(med - 0.8) <= 0.01 and near >= 0.9 * len(ratios))
                wide0 = statistics.pstdev(x[1] for x in a)
                wide25 = statistics.pstdev(x[1] for x in b)
                max0, max25 = max(abs(x[1]) for x in a), max(abs(x[1]) for x in b)
                check(f"{gun}: horizontal spread at 25 is 0.8 x: std {wide0:.3f} -> {wide25:.3f} deg (x{wide25 / wide0:.3f}), widest {max0:.3f} -> {max25:.3f} (x{max25 / max0:.3f})",
                      abs(wide25 / wide0 - 0.8) <= 0.02)
                v0, v25 = statistics.pstdev(x[2] for x in a), statistics.pstdev(x[2] for x in b)
                print(f"INFO {gun}: vertical spread std {v0:.3f} -> {v25:.3f} deg (x{v25 / max(v0, 1e-9):.3f}; hitscan includes the puff's own height jitter)")
            # Reload: unchanged at 25, about 35% of the eligible frames cut at 100.
            if rel[0]:
                check(f"{gun}: empty-magazine reload at 25 equals 0 ({rel[25]} vs {rel[0]})", rel[25] == rel[0])
                base, now = rel[0][0], (rel[100] or [None])[0]
                scope = res[100]
                lo = next((i for i, l in enumerate(scope) if re.search(rf"SPREAD cycle {gun} 12 ", l)), None)
                hi = next((i for i, l in enumerate(scope) if RELOAD.search(l) and gun in l), None)
                frames = [m for l in (scope[lo:hi] if lo is not None and hi is not None else []) if (m := RFRAME.search(l))]
            else:
                check(f"{gun}: shot-to-ready cycles at 25 equal 0 ({sum(cyc[25])} vs {sum(cyc[0])} tics)", cyc[25] == cyc[0], (cyc[0], cyc[25]))
                base, now = sum(cyc[0]), sum(cyc[100])
                frames = [m for l in res[100] if (m := RFRAME.search(l)) and m.group(1) == gun]
            cut = sum(int(m.group(2)) - int(m.group(3)) for m in frames)
            elig = sum(int(m.group(2)) for m in frames if int(m.group(2)) > 1)
            share = cut / elig if elig else 0
            check(f"{gun}: at 100 the perk cut {cut} of {elig} reload tics ({share:.0%}, want about 35%); measured {base} -> {now} tics",
                  elig and 0.25 <= share <= 0.40 and now is not None and abs((base - now) - cut) <= (1 if rel[0] else 3))
            no25 = [l for l in res[25] if RFRAME.search(l)]
            check(f"{gun}: no reload cut at 25", not no25, no25[:2])
    failed = checks.count(False)
    print(f"{len(checks) - failed} of {len(checks)} checks passed")
    print(f"RESULT {'FAIL' if failed else 'PASS'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
