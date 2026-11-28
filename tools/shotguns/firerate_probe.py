"""Measures every shotgun's base true fire rate in UZDoom (tools/shotguns/firerate_probe.zs) and prints the knockback
table for DoomerfallShotgunRates.zs and the notes.

usage: python quiet_run.py --timeout 900 -- python tools/shotguns/firerate_probe.py <uzdoom.exe> <work folder>

DOOM2.WAD MAP01 (for the stock Super Shotgun) with play_drlax.bat's DRLA set and doomerfall.pk3, no Daggerfall: every perk rule is off, so the numbers
are base values (owner, 2026-11-27, Q&A item 15: no skill reload or fire-rate bonuses). DRLA's autoreload is off so a
reload is timed on its own.

  fire interval  tics from a shot until the gun is ready again (median over a magazine)
  magazine       shots from a full magazine (1 for a gun with no magazine)
  reload         tics to reload the empty magazine until the gun is ready again (0 without a magazine)
  true rate      magazine / (magazine x interval + reload) shots per tic, x35 per second
  knock factor   (Double Shotgun true rate / this gun's true rate) ^ 1.2
"""
import re, statistics, subprocess, sys, time, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
IWAD = Path(r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD")
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
EXPONENT = 1.2
REF = "RLDoubleShotgun"
BAD = re.compile(r'Script error, "(doomerfall|rateprobe)\.pk3|(doomerfall|rateprobe)\.pk3:zscript\S*, line \d+|\bFatal error|VM execution aborted', re.I)
RATE = re.compile(r"^RATE (\w+) mag=(\d+) cycles=([\d,]*) reload=(-?\d+) refill=(\d) clip=\d+ use=\d+ magazine=(\d)")
GUN = re.compile(r"^RATEPROBE gun (\w+) first=(\w+) second=(\w+)")


def measure(exe, work, timeout=1500):
    mod = work / "doomerfall.pk3"
    subprocess.run([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(mod)], check=True)
    harness = work / "rateprobe.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.write(Path(__file__).with_name("firerate_probe.zs"), "zscript.txt")
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "FireRateProbe" }\n')
    out = work / "rateprobe.out"
    args = [str(exe), "-iwad", str(IWAD), "-file", *[str(MODS / n) for n in DRLA], str(mod), str(harness),
            "-config", str(work / "rateprobe.ini"), "-nosound", "-noautoload", "-noactivate", "-stdout", "-nomonsters",
            "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0",
            "-width", "320", "-height", "200", "-skill", "3", "+set", "DRLA_autoreload", "0", "+map", "MAP01"]
    with open(out, "wb") as f:
        p = subprocess.Popen(args, cwd=work, stdout=f, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + timeout
        try:
            while p.poll() is None and time.monotonic() < deadline:
                time.sleep(0.5)
                text = out.read_text(errors="replace")
                if "RATEPROBE done" in text or BAD.search(text):
                    break
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
    return out.read_text(errors="replace").splitlines()


def table(lines):
    cats, rows = {}, {}
    for l in lines:
        if m := GUN.search(l):
            cats[m.group(1)] = f"{m.group(2)}/{m.group(3)}"
        elif m := RATE.search(l):
            cycles = [int(x) for x in m.group(3).split(",") if x]
            mag, reload, refill = int(m.group(2)), int(m.group(4)), m.group(5) == "1"
            if not cycles:
                continue
            plain = cycles[:-1] if refill else cycles
            # With a refill the last cycle held the shot and the whole reload: the gun's own autoreload.
            interval = statistics.median(plain) if plain else cycles[-1] - reload
            if m.group(6) == "0":  # no magazine: every cycle is a whole shot
                interval, reload = statistics.median(cycles), 0
                total = interval
            else:
                total = sum(cycles) + (0 if refill else reload)
            rows[m.group(1)] = {"interval": interval, "mag": mag, "reload": reload, "refill": refill, "cycles": cycles,
                                "cycle_total": total}
    for r in rows.values():
        r["rate"] = r["mag"] / r["cycle_total"]  # shots per tic over a whole magazine and its reload
    ref = rows.get(REF, {}).get("rate")
    for r in rows.values():
        r["factor"] = (ref / r["rate"]) ** EXPONENT if ref else None
    return cats, rows


def main():
    exe, work = Path(sys.argv[1]), Path(sys.argv[2])
    work.mkdir(parents=True, exist_ok=True)
    lines = measure(exe, work)
    bad = [l for l in lines if BAD.search(l)]
    if bad:
        print("FAIL script errors:", bad[:3])
        return 1
    for l in lines:
        if "RATEPROBE" in l and "RATEPROBE gun" not in l:
            print(l)
    cats, rows = table(lines)
    print("\n| Gun | Skills | Fire interval (tics) | Magazine (shots) | Reload (tics) | True rate (shots/s) | Knock factor |")
    print("|---|---|---:|---:|---:|---:|---:|")
    for name, r in sorted(rows.items(), key=lambda kv: kv[1]["rate"]):
        print(f"| {name} | {cats.get(name, '?')} | {r['interval']:g} | {r['mag']} | {r['reload']:g} | "
              f"{r['rate'] * 35:.2f} | {r['factor']:.2f} |")
    # The game's table: interval, magazine, reload such that magazine / (magazine x interval + reload) is the measured
    # true rate (a refill cycle's reload is already the measured one).
    print("\nZSCRIPT")
    for name, r in sorted(rows.items()):
        reload = r["cycle_total"] - r["mag"] * int(round(r["interval"]))
        print(f'\t\t"{name}", {int(round(r["interval"]))}, {r["mag"]}, {int(round(reload))},')
    return 0 if rows.get(REF) else 1


if __name__ == "__main__":
    sys.exit(main())
