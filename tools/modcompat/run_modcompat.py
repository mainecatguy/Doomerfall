"""Paired Doomerfall runs with DRLA alone and with the patched Schism and Walpurgis copies, in two load orders.

Run under quiet_run.py (keys must reach Doom's window on the same private desktop):
  python D:\\dev\\DoomDaggerfall\\scripts\\overnight\\quiet_run.py --timeout 900 -- python tools\\modcompat\\run_modcompat.py <stage> <patched dir> [order ...]
orders: drla-only, recommended (Walpurgis, Schism, its patch, DRLA..., Doomerfall, modcompat.pk3), mods-after-drla
(DRLA..., Schism, its patch, Walpurgis, Doomerfall, modcompat.pk3). Default: all three.
<stage> as tools/no_class (uzdoom, dfu, data, launcher, dfitems.pk3, doomerfall.pk3, doomerfall-drla.pk3) plus modcompat.pk3.
Each run starts a new game through Doom's menu and Daggerfall's character creation (tools/new_game helpers), arrives, and
reads two probes: tools/no_class's (player class, perks, weapons, DRLA stamina and armor checks) and modcompat.pk3's
test hook (+set dd_modcompat_test 1: status bar, HUD state, stock replacements, then gives Frostmancy and Baselard).
PASS when every mod order matches drla-only in class, HUD, weapons, replacements and the DRLA checks, and both gifts
are held and raised. Logs: <stage>\\test-modcompat\\<order>-*.
"""
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "no_class"))
import run_no_class as nc  # noqa: E402
ng = nc.ng

MODS = nc.MODS
DRLA = nc.DRLA


def orders(patched):
    mods = [str(patched / f) for f in ("walpurgis-dfc.pk3", "schism-dfc.pk3", "schism-patch-dfc.pk3")]
    return {"drla-only": DRLA, "recommended": mods + DRLA, "mods-after-drla": DRLA + mods[1:] + mods[:1]}


def compat_lines(console):
    return re.findall(r"modcompat: (.*)", ng.read(console))


def run_one(stage, run, name, first):
    uz_log, df_log, console, launcher = (run / f"{name}-uz.log", run / f"{name}-df.log", run / f"log-{name}.txt", run / f"{name}-launcher.log")
    for p in (uz_log, df_log, console, launcher):
        p.unlink(missing_ok=True)
    saves = run / f"saves-{name}"
    saves.mkdir(parents=True, exist_ok=True)
    data = stage / "data"
    uz_args = ["-noactivate", "-nosound", "-config", str(run / f"{name}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log), "-dfflow", "-dfuitest", "0",
               "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", ng.DAGGER + r"\ARENA2",
               "+logfile", console.stem[4:], "+set", "dd_modcompat_test", "1", "+set", "dd_encounter_pooldump", "1", *nc.BG]
    dfu_args = ["-dfbridgelog", str(df_log), "-dfflow", ng.DAGGER, "-dfmute", "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800"]
    cmd = [str(stage / "doomerfall-launcher.exe"), "--minimized", "--nodraw", "--uzdoom", str(stage / "uzdoom" / "uzdoom.exe"),
           "--dfu", str(stage / "dfu" / "DaggerfallUnity.exe"), "--iwad", ng.IWAD, "--uzdoom-cwd", str(run), "--log", str(launcher)]
    mods = first + [str(data / m) for m in ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")] + \
        [str(stage / m) for m in ("dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3", "modcompat.pk3")] + [nc.probe_pk3(run)]
    for mod in mods: cmd += ["--mod", mod]
    for a in uz_args: cmd += ["--uzdoom-arg", a]
    for a in dfu_args: cmd += ["--dfu-arg", a]
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline, result, last, tries, hwnd, arrived = time.time() + 280, "timeout", "", 0, None, 0.0
    try:
        while time.time() < deadline and not hwnd and not nc.fatal(console):
            time.sleep(0.5)
            hwnd = ng.doom_window(launcher) if "noclass probe: menu" in ng.read(console) else None
        time.sleep(3.0)
        if hwnd:
            nc.open_new_game(hwnd, console, lambda: "new game: chosen in Doom's menu" in ng.read(uz_log) or "PlayerClassProxyMenu" in "".join(nc.menus(console)), deadline)
        while time.time() < deadline and proc.poll() is None:
            uz = ng.read(uz_log)
            if nc.fatal(console): result = "fatal"; break
            if any("classmenu" in m.lower() for m in nc.menus(console)): result = "class menu shown"; break
            if "difficulty chosen" not in uz and "asking for a difficulty" in uz:
                ng.key(hwnd, nc.VK_ENTER); time.sleep(0.8); continue
            opened = list(re.finditer(r"opened menu \d+ at (\d+)x(\d+)", uz))
            size = opened[-1] if opened else None
            if not size or "ui: closed" in uz[size.start():]:
                if "both games running" in uz:
                    arrived = arrived or time.time()
                    done = any(l.startswith("raised Baselard") for l in compat_lines(console)) and nc.checks(console).get("hit")
                    if done or time.time() - arrived > 110: result = "arrived"; break
                time.sleep(0.2); continue
            ng.SURFACE[:] = [int(size.group(1)), int(size.group(2))]
            top = ng.top_window(df_log)
            tries = tries + 1 if top == last else 0
            last = top
            ng.act(hwnd, top, tries)
            time.sleep(0.15)
    finally:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    r = nc.reports(console)
    pool = sorted(set(re.findall(r"ENCPOOL monster (\S+)", ng.read(console))))
    return {"pool": pool, "result": result, "report": r[-1] if r else None, "checks": nc.checks(console), "compat": compat_lines(console),
            "classes": re.findall(r"noclass probe: \d+ player classes:.*", ng.read(console))[:1]}


def summary(res):
    """The parts that must match DRLA alone."""
    c = [l for l in res["compat"] if l.startswith(("map ", "replacements"))]
    inv = next((sorted(l.split()[1:]) for l in res["compat"] if l.startswith("inventory")), None)
    first = re.sub(r"^map \S+ ", "", c[0]) if c else None  # the map name differs with nothing; kept out only for clarity
    rep = res["report"]
    weapons = " ".join(w for w in rep[3].split() if w not in ("Frostmancy", "Baselard")) if rep else None  # the test's gifts
    return {"class": rep[1] if rep else None, "perks": rep[2].strip() if rep else None, "weapons": weapons,
            "check map": res["checks"].get("start", [None])[0],
            "compat": first, "replacements": c[1] if len(c) > 1 else None, "classes": res["classes"],
            "inventory": inv, "encounter pool": (len(res["pool"]), hash(tuple(res["pool"]))) if res["pool"] else None,
            "drla checks": sorted(res["checks"]) == ["drain", "hit", "refill", "start", "worn"]}


def main():
    stage, patched = Path(sys.argv[1]), Path(sys.argv[2])
    want = sys.argv[3:] or ["drla-only", "recommended", "mods-after-drla"]
    run = stage / "test-modcompat"
    run.mkdir(parents=True, exist_ok=True)
    out = {}
    for name in want:
        out[name] = run_one(stage, run, name, orders(patched)[name])
        s = summary(out[name])
        print(f"== {name}: {out[name]['result']}")
        for k, v in s.items(): print(f"   {k}: {v}")
        for l in out[name]["compat"]: print("   compat:", l)
        print("   checks:", out[name]["checks"])
    ok = True
    if "drla-only" in out:
        base = summary(out["drla-only"])
        ok = out["drla-only"]["result"] == "arrived" and base["class"] == "DoomerfallPlayer" and base["drla checks"]
        for name in [n for n in out if n != "drla-only"]:
            s, gifts = summary(out[name]), out[name]["compat"]
            same = out[name]["result"] == "arrived" and s == base
            held = all(any(re.match(rf"raised {g} held 1 ready {g}$", l) for l in gifts) for g in ("Frostmancy", "Baselard"))
            print(f"{name}: matches drla-only {same}, gifts held and raised {held}")
            if not same: print("   differs:", {k: (base[k], s[k]) for k in base if base[k] != s[k]})
            ok &= same and held
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
