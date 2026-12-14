"""Kick with any weapon out (mods/doomerfall/src/zscript/DoomerfallKick.zs), against a fake Daggerfall peer.

usage: python quiet_run.py --timeout 600 -- python tools/kick/kicktest.py <uzdoom.exe> <doomerfall_bridge.dll> <work folder> [stock|drla]

Two runs of DOOM.WAD E1M1 (-nomonsters): stock (doomerfall.pk3) and drla (play_drlax.bat's DRLA set plus
doomerfall-drla.pk3). The harness (harness.zs) holds a kick on its hit frame with the fist, the pistol and the rocket
launcher out (a screenshot of each), then for Strength 0/100 x Hand-to-Hand 10/90 kicks a dummy 8 times with the
pistol out (firing the pistol during each kick) and punches it 24 times with the fist. Checks:
  - every kick hit is the fist's (DoomerfallShots: the fist's class, skill 30 Hand-to-Hand) though the pistol is held,
    and the pistol's own shots during kicks are the pistol's;
  - kick and punch damage both double from Strength 0 to 100 (+1% a point), and Hand-to-Hand moves neither;
  - kick damage at Strength 0 is DRLA's 2 x 12-24;
  - Hand-to-Hand uses and fatigue reach the bridge (skillxp: skill 30; fistfatigue: 10 a kick in the stock run; the
    posed kicks never reach their hit, so they cost nothing).
"""
import re, shutil, statistics, subprocess, sys, time, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "automatics"))
import automatics_test as at  # noqa: E402

CONFIGS = {"s0k10": (0, 10), "s0k90": (0, 90), "s100k10": (100, 10), "s100k90": (100, 90)}
at.RULES = {"off": {}, **{n: {16: s, 24: s, 62: k, 97: k} for n, (s, k) in CONFIGS.items()}}  # Strength base/live, Hand-to-Hand base/live
HIT = re.compile(r"KICKTEST hit cfg=(\w+) mode=(\w+) inflictor=(\w+) dmg=(\d+) gun=(\w+) skill=(-?\d+) held=(\w+) tic=(\d+)")
BAD = re.compile(r'Script error, "(doomerfall|doomerfall-drla|kicktest)\.pk3|(doomerfall|kicktest)\.pk3:zscript\S*, line \d+|\bFatal error|VM execution aborted', re.I)


def build(work):
    stock, drla = work / "doomerfall.pk3", work / "doomerfall-drla.pk3"
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(stock)])
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), "--drla", str(drla)])
    harness = work / "kicktest.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.write(Path(__file__).with_name("harness.zs"), "zscript.txt")
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "KickTest" }\n')
    return stock, drla, harness


def launch(exe, work, files, peer, name, timeout=320):
    out = work / f"{name}.out"
    (work / f"{name}-bridge.log").unlink(missing_ok=True)  # the bridge log appends
    shots = work / f"shots-{name}"
    shutil.rmtree(shots, ignore_errors=True)
    shots.mkdir(parents=True)
    args = [str(exe), "-iwad", str(at.IWAD), "-file", *map(str, files), "-config", str(work / f"{name}.ini"), "-nosound", "-noautoload",
            "-noactivate", "-stdout", "-nomonsters", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
            "+vid_fullscreen", "0", "-width", "1280", "-height", "800", "-skill", "3", "+set", "screenshot_dir", str(shots), "+set", "dd_perklog", "1",
            "+map", "E1M1", "-dfbridge", peer.id, "-dfbridgelog", str(work / f"{name}-bridge.log"),
            "+wait 300;screenshot;wait 350;screenshot;wait 350;screenshot"]
    asked = set()
    with open(out, "wb") as f:
        p = subprocess.Popen(args, cwd=work, stdout=f, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + timeout
        try:
            while p.poll() is None and time.monotonic() < deadline:
                peer.pump()
                time.sleep(0.004)
                text = out.read_text(errors="replace")
                for m in re.finditer(r"KICKTEST want (\w+)", text):
                    if m.group(1) not in asked:
                        asked.add(m.group(1))
                        peer.sheet(m.group(1))
                if "KICKTEST done" in text or BAD.search(text):
                    time.sleep(2)  # let the last skillxp flush reach the bridge log
                    break
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
    return out.read_text(errors="replace"), (work / f"{name}-bridge.log").read_text(errors="replace") if (work / f"{name}-bridge.log").exists() else ""


def analyse(name, text, bridge, drla, check):
    fist, pistol = ("RLFist", "RLPistol") if drla else ("Fist", "Pistol")
    check(name, "no script errors", not BAD.search(text), [l for l in text.splitlines() if BAD.search(l)][:3])
    check(name, "the harness finished", "KICKTEST done" in text)
    poses = re.findall(r"KICKTEST pose (\w+) held=(\w+)", text)
    check(name, "a kick held on its hit frame with the fist, the pistol and the rocket launcher", len(poses) == 3 and all(a == b for a, b in poses), poses)
    hits = [m.groups() for m in HIT.finditer(text)]
    kicks = [h for h in hits if h[1] == "kick" and "Kick" in h[2]]
    shots = [h for h in hits if h[1] == "kick" and "Kick" not in h[2]]
    punches = [h for h in hits if h[1] == "punch"]
    check(name, "kicks hit with the pistol held", len(kicks) >= 24 and all(h[6] == pistol for h in kicks), len(kicks))
    check(name, "every kick hit is the fist's, Hand-to-Hand (skill 30)", all(h[4] == fist and h[5] == "30" for h in kicks),
          sorted({(h[4], h[5]) for h in kicks}))
    check(name, "the pistol fired during kicks and its hits are the pistol's", len(shots) > 0 and all(h[4] == pistol for h in shots),
          (len(shots), sorted({(h[2], h[4], h[5]) for h in shots})))
    check(name, "every punch is the fist's, Hand-to-Hand", len(punches) >= 4 * 20 and all(h[4] == fist and h[5] == "30" for h in punches), len(punches))
    mean = {}
    for cfg in CONFIGS:
        for label, group in (("kick", kicks), ("punch", punches)):
            d = [int(h[3]) for h in group if h[0] == cfg]
            mean[(cfg, label)] = statistics.mean(d) if d else 0
            print(f"  {name} {cfg:8} {label:5} n={len(d):2} mean={mean[(cfg, label)]:7.1f} {d}")
    for label in ("kick", "punch"):
        # The stock punch (2-20) is too spread for 24 samples a setting, so punches are judged over both skill values,
        # which the next check shows deal the same.
        for ks in ((("k10",), ("k90",)) if label == "kick" else (("k10", "k90"),)):
            lo = statistics.mean(mean[(f"s0{k}", label)] for k in ks)
            hi = statistics.mean(mean[(f"s100{k}", label)] for k in ks)
            check(name, f"{label} {'+'.join(ks)}: Strength 100 about doubles Strength 0 ({lo:.1f} -> {hi:.1f})", lo > 0 and 1.6 < hi / lo < 2.4)
        a, b = mean[("s0k10", label)] + mean[("s100k10", label)], mean[("s0k90", label)] + mean[("s100k90", label)]
        check(name, f"{label}: Hand-to-Hand 10 and 90 deal the same ({a:.1f} vs {b:.1f})", a > 0 and 0.75 < b / a < 1.33)
    s0 = [int(h[3]) for h in kicks if h[0].startswith("s0")]
    check(name, "kick at Strength 0 is 2 x 12-24", s0 and all(24 <= d <= 48 for d in s0), (min(s0 or [0]), max(s0 or [0])))
    if drla:  # boots, at Strength 100 (x2): Shockwave adds its waves; Leonidas is 4 x 12-24 (x2: 96-192) or a 500 (x2) crit
        shock = [h for h in hits if h[1] == "shockwave"]
        sparta = [h for h in hits if h[1] == "sparta"]
        check(name, "boot kicks are the fist's, Hand-to-Hand", shock and sparta and all(h[4] == fist and h[5] == "30" for h in shock + sparta),
              sorted({(h[2], h[4], h[5]) for h in shock + sparta}))
        check(name, "Shockwave boots: the kick and its waves hit", any("Kick" in h[2] for h in shock) and any("Wave" in h[2] for h in shock),
              sorted({h[2] for h in shock}))
        sp = [int(h[3]) for h in sparta if "Kick" in h[2]]
        rel = re.search(r"KICKTEST reload mag=(-?\d+)", text)
        check(name, "the pistol reloads during a kick, and the kick hits", "KICKTEST reload start" in text and rel and int(rel.group(1)) > 2
              and any(h[1] == "reload" and "Kick" in h[2] for h in hits), rel.group(0) if rel else None)
        check(name, "Leonidas boots: 4 x 12-24 or a crit", len(sp) >= 5 and all(96 <= d <= 192 or d == 1000 for d in sp), sp)
    uses = re.findall(r"skillxp: sent \d+ XP, (\d+) uses of skill (-?\d+)", bridge)
    check(name, "Hand-to-Hand uses sent to Daggerfall (skill 30) and no other skill's but the pistol's",
          any(s == "30" and int(u) > 0 for u, s in uses) and all(s in ("30", "7", "-1") for u, s in uses), uses[:6])
    stamina = [int(x) for x in re.findall(r"fistfatigue: sent (\d+) stamina", bridge)]
    if drla:
        check(name, "fatigue sent through DRLA's stamina", sum(stamina) >= 10 * 35, sum(stamina))
    else:
        check(name, "fatigue: 10 stamina (0.4 fatigue) a kick, punches free", sum(stamina) == 10 * 4 * (KICKS + 1), (sum(stamina), len(stamina)))


KICKS = 8


def main():
    exe, dll, work = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    work.mkdir(parents=True, exist_ok=True)
    stock, drla, harness = build(work)
    results = []

    def check(name, label, ok, detail=""):
        results.append(bool(ok))
        print(f"CASE {'pass' if ok else 'FAIL'} {name}: {label}" + (f" -- {detail}" if detail != "" else ""), flush=True)

    for name, files, is_drla in (("stock", [stock, harness], False),
                                 ("drla", [at.MODS / n for n in at.DRLA] + [stock, drla, harness], True)):
        if len(sys.argv) > 4 and name != sys.argv[4]:
            continue  # only the run named on the command line
        peer = at.Peer(dll)
        try:
            text, bridge = launch(exe, work, files, peer, name)
        finally:
            peer.close()
        analyse(name, text, bridge, is_drla, check)
    print(f"RESULT: {sum(results)} passed, {len(results) - sum(results)} failed")


if __name__ == "__main__":
    main()
