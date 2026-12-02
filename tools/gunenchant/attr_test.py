"""Intelligence and Personality scale gun enchantment damage (DoomerfallRules.GunEnchantFactor), against a fake Daggerfall peer.

usage: python attr_test.py <uzdoom.exe> <doomerfall_bridge.dll> <work folder> [stock] [drla] [nobridge]
(run it through quiet_run.py: it starts UZDoom.)

The peer is Daggerfall's side of the bridge: it writes a character sheet with each config's Intelligence and Personality
(every other attribute 50). The harness (attr_harness.zs, gea_spec 1) gives the held gun two damage enchantments with
fixed rolls (bonus 300 Fire and 30 Ice per hit), makes 6 direct hits per config and prints what each slot's pool spent
and what it dealt. DOOM.WAD E1M1, stock doomerfall.pk3 and play_drlax.bat's DRLA set; nobridge runs without a peer.
Checks: every hit spends exactly the unscaled bonus (300 / 30) at every config, and deals round(spent x factor), with
factor = f(Int) x f(Per), f = 0.75 at 0, 1 at 50, 1.5 at 100 (owner, 2026-11-27).
"""
import re, subprocess, sys, time, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "automatics"))
import automatics_test as at  # noqa: E402

IWAD, MODS, DRLA = at.IWAD, at.MODS, at.DRLA
BAD = re.compile(r'Script error, "(doomerfall|doomerfall-drla|gea)\.pk3|(doomerfall|gea)\.pk3:zscript\S*, line \d+|\bFatal error|VM execution aborted', re.I)
INT, PER = 1, 5
CONFIGS = [("n", 50, 50), ("i0", 0, 50), ("i100", 100, 50), ("p0", 50, 0), ("p100", 50, 100), ("b0", 0, 0), ("b100", 100, 100),
           ("i25", 25, 50), ("p75", 50, 75)]
HIT = re.compile(r"GEA hit (-?\d+) (-?\d+) (\d) spent=(-?\d+) dealt=(-?\d+)")
MEASURED = re.compile(r"GEA measured (\d+) (-?\d+) (-?\d+)")


def f(v):
    if v < 0:
        return 1.0
    v = min(max(v, 0), 100)
    return 0.75 + v * 0.005 if v <= 50 else 1.0 + (v - 50) * 0.01


def factor(i, p):
    return f(i) * f(p)


def rules():
    r = {"off": {}}
    for name, i, p in CONFIGS:
        d = {}
        for base in (16, 24):  # DFB_SHEET_STATS_BASE, DFB_SHEET_STATS_LIVE
            for k in range(8):
                d[base + k] = 50
            d[base + INT], d[base + PER] = i, p
        r[name] = d
    return r


at.RULES = rules()


def harness_pk3(path, spec, count):
    with zipfile.ZipFile(path, "w") as z:
        z.write(Path(__file__).with_name("attr_harness.zs"), "zscript.txt")
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "GeaHarness" }\n')
        z.writestr("cvarinfo.txt", f"server int gea_spec = {spec};\nserver int gea_count = {count};\n")
    return path


def launch(exe, work, files, peer, name, timeout):
    out = work / f"{name}.out"
    args = [str(exe), "-iwad", str(IWAD), "-file", *map(str, files), "-config", str(work / f"{name}.ini"), "-nosound",
            "-noautoload", "-noactivate", "-stdout", "-nomonsters", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
            "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "-width", "320", "-height", "200", "-skill", "3",
            "+set", "dd_perklog", "1", "+map", "E1M1"]
    if peer:
        args += ["-dfbridge", peer.id, "-dfbridgelog", str(work / f"{name}-bridge.log")]
        peer.sheet(CONFIGS[0][0])
    sent = 1
    with open(out, "wb") as fh:
        p = subprocess.Popen(args, cwd=work, stdout=fh, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + timeout
        try:
            while p.poll() is None and time.monotonic() < deadline:
                if peer:
                    peer.pump()
                time.sleep(0.004)
                text = out.read_text(errors="replace")
                if "GEA done" in text or BAD.search(text):
                    break
                n = len(MEASURED.findall(text))
                if peer and n >= sent and sent < len(CONFIGS):
                    peer.sheet(CONFIGS[sent][0])
                    sent += 1
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
    return out.read_text(errors="replace").splitlines()


def analyse(name, lines, check, configs, fixed=True):
    """configs: (int, per) pairs expected. fixed: the harness's own fixed rolls (300 / 30 per hit)."""
    check(name, "no script errors", not any(BAD.search(l) for l in lines), [l for l in lines if BAD.search(l)][:3])
    hits = [tuple(int(x) for x in m.groups()) for m in map(HIT.search, lines) if m]
    print(f"  {'Int':>4} {'Per':>4} {'factor':>7}  slot  spent/hit  dealt/hit   (6 hits each)")
    for i, p in configs:
        fac = factor(i, p)
        for slot in (0, 1):
            hs = [h for h in hits if h[0] == i and h[1] == p and h[2] == slot]
            if not hs:
                check(name, f"Int {i} Per {p} slot {slot} measured", False)
                continue
            spent = [h[3] for h in hs]
            dealt = [h[4] for h in hs]
            want = [int(s * fac + 0.5) for s in spent]
            print(f"  {i:>4} {p:>4} {fac:7.4f}  {slot:>4}  {','.join(map(str, spent)):>18}  {','.join(map(str, dealt))}")
            check(name, f"Int {i} Per {p} slot {slot}: dealt = round(spent x {fac:.4f}) on every hit", dealt == want and all(s > 0 for s in spent),
                  f"dealt {dealt} want {want}")
            if fixed:
                unscaled = 300 if slot == 0 else 30
                check(name, f"Int {i} Per {p} slot {slot}: every hit spends the unscaled {unscaled} (cost unchanged)", all(s == unscaled for s in spent), spent)


def main():
    exe, dll, work = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    work.mkdir(parents=True, exist_ok=True)
    build = REPO / "scripts" / "doomerfall" / "build_pk3.py"
    mod, mod_drla = work / "doomerfall.pk3", work / "doomerfall-drla.pk3"
    subprocess.run([sys.executable, str(build), str(mod)], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, str(build), "--drla", str(mod_drla)], check=True, stdout=subprocess.DEVNULL)
    harn = harness_pk3(work / "gea.pk3", 1, len(CONFIGS))
    harn1 = harness_pk3(work / "gea1.pk3", 1, 1)
    failures = []

    def check(name, label, ok, detail=None):
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {label}" + (f"  {detail}" if detail and not ok else ""), flush=True)
        if not ok:
            failures.append(f"{name}: {label}")

    only = sys.argv[4:] or ["stock", "drla", "nobridge"]
    for name, files in (("stock", [mod, harn]), ("drla", [MODS / d for d in DRLA] + [mod, mod_drla, harn])):
        if name not in only:
            continue
        peer = at.Peer(dll)
        try:
            lines = launch(exe, work, files, peer, name, 120)
        finally:
            peer.close()
        analyse(name, lines, check, [(i, p) for _, i, p in CONFIGS])
    if "nobridge" in only:
        lines = launch(exe, work, [mod, harn1], None, "nobridge", 40)
        analyse("nobridge", lines, check, [(-1, -1)])
    print("RESULT:", "PASS" if not failures else f"FAIL ({len(failures)})")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
