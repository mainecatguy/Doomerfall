"""A projectile keeps the damage bonus of the gun and ammo that fired it (DoomerfallShotTag.bonusBp, DD_BridgeDamageBonus).

usage: python quiet_run.py --timeout 600 -- python tools/projectiletag/kept_bonus_test.py <uzdoom.exe> <doomerfall_bridge.dll> <work folder> [stock|drla ...]

The fake Daggerfall peer publishes dfb_df_state.damage_bonus_bp as the harness (kept_bonus_test.zs) asks: the bonus
Daggerfall would send for the gun in hand and its loaded ammo. Each case fires a rocket with one bonus, holds it, then
publishes another bonus and switches guns, then lets the rocket hit a target. Runs DOOM.WAD E1M1:
  stock  doomerfall.pk3 and the harness
  drla   play_drlax.bat's DRLA set as well: the harness cases again, then RLRocketLauncher switched to RLPistol
Checks: every hit by the rocket, its explosion and its child takes the fire bonus; a switched case does exactly the
damage of the same case without a switch (today's behaviour); the engine's log shows the kept bonus ("shot").
"""
import ctypes as C, re, subprocess, sys, time, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "automatics"))
from automatics_test import Peer, MODS, DRLA, BAD, IWAD  # noqa: E402

HIT = re.compile(r"KBTEST hit case=(\S+) inf=(\S+) dmg=(-?\d+) bp=(-?\d+) live=(-?\d+) held=(\S+)")
CASE = re.compile(r"KBTEST case (\S+) gun (\S+) fire (-?\d+) hit (-?\d+) switch ?(\S*)")
FIRED = re.compile(r"KBTEST fired (\S+) kept=(\d) bp=(-?\d+)")
ENGINE = re.compile(r"damage bonus: KBTarget hit by the player, (\d+) -> (\d+) \((-?\d+) bp\)( shot)?")
SETBP = re.compile(r"KBTEST setbp (-?\d+)")


def launch(exe, work, files, peer, name, timeout):
    out = work / f"{name}.out"
    blog = work / f"{name}-bridge.log"
    args = [str(exe), "-iwad", str(IWAD), "-file", *map(str, files), "-config", str(work / f"{name}.ini"), "-nosound",
            "-noautoload", "-noactivate", "-stdout", "-nomonsters", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
            "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "-width", "320", "-height", "200", "-skill", "3",
            "+set", "dd_perklog", "1", "+map", "E1M1", "-dfbridge", peer.id, "-dfbridgelog", str(blog)]
    seen = 0
    with open(out, "wb") as f:
        p = subprocess.Popen(args, cwd=work, stdout=f, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + timeout
        try:
            while p.poll() is None and time.monotonic() < deadline:
                text = out.read_text(errors="replace")
                asks = SETBP.findall(text)
                if len(asks) > seen:
                    peer.state.damage_bonus_bp = int(asks[-1])
                    seen = len(asks)
                peer.pump()
                time.sleep(0.004)
                if "AUTOTEST done" in text or BAD.search(text):
                    break
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
    return out.read_text(errors="replace").splitlines(), blog.read_text(errors="replace").splitlines() if blog.exists() else []


def analyse(name, lines, blog, check):
    check(name, "no script errors", not any(BAD.search(l) for l in lines), [l for l in lines if BAD.search(l)][:3])
    check(name, "finished", any("AUTOTEST done" in l for l in lines))
    check(name, "no stuck case", not any(re.search(r"KBTEST (stuck|noshot|nogun|nosheet)", l) for l in lines),
          [l for l in lines if re.search(r"KBTEST (stuck|noshot|nogun|nosheet)", l)][:3])
    cases, cur = {}, None
    for l in lines:
        if m := CASE.search(l):
            cur = m.group(1)
            cases[cur] = {"gun": m.group(2), "fire": int(m.group(3)), "hit": int(m.group(4)), "switch": m.group(5), "hits": [], "fired": []}
        elif cur and (m := FIRED.search(l)):
            cases[cur]["fired"].append(m)
        elif cur and (m := HIT.search(l)):
            cases[cur]["hits"].append(m)
        elif "KBTEST end" in l:
            cur = None
    check(name, "cases ran", len(cases) >= 7, list(cases))
    for c, d in cases.items():
        hits = d["hits"]
        check(name, f"{c}: the rocket kept the fire bonus {d['fire']}", d["fired"] and all(f.group(2) == "1" and int(f.group(3)) == d["fire"] for f in d["fired"]),
              [f.group(0) for f in d["fired"]])
        infs = {h.group(2) for h in hits}
        check(name, f"{c}: {len(hits)} hits, all with the fire bonus {d['fire']} while the live bonus is {d['hit']}",
              hits and all(int(h.group(4)) == d["fire"] and int(h.group(5)) == d["hit"] for h in hits), [h.group(0) for h in hits][:4])
        if d["switch"]:
            check(name, f"{c}: hit while {d['switch']} is held", hits and all(h.group(6) == d["switch"] for h in hits), {h.group(6) for h in hits})
        if d["gun"] == "KBRocketGun":
            check(name, f"{c}: the rocket, its explosion and its child all hit", {"KBRocket", "KBBlast"} <= infs, infs)
            direct = [h for h in hits if h.group(2) == "KBRocket"]
            want = max(1, int(20 * (1 + d["fire"] / 10000)))
            check(name, f"{c}: the direct hit's first damage is 20 x {1 + d['fire'] / 10000:g} = {want}", direct and int(direct[0].group(3)) == want,
                  [h.group(0) for h in direct][:2])
        print(f"  {name} {c}: " + ", ".join(f"{h.group(2)} {h.group(3)}" for h in hits), flush=True)
    # A switched case does exactly the damage the same shot does with no switch: today's damage.
    for a, b in (("keep", "same"), ("gunmat", "gunmatsame"), ("iron", "ironsame")):
        if a in cases and b in cases:
            da = [(h.group(2), h.group(3)) for h in cases[a]["hits"]]
            db = [(h.group(2), h.group(3)) for h in cases[b]["hits"]]
            check(name, f"{a} does exactly the damage of {b}", da and da == db, f"{da} vs {db}")
    if "keep" in cases and "zero" in cases:
        check(name, "keep (Ebony fired, Regular pistol held at the hit) does more than zero",
              sum(int(h.group(3)) for h in cases["keep"]["hits"]) > sum(int(h.group(3)) for h in cases["zero"]["hits"]))
    # The engine applied the kept bonus: every line for the target names a fire bonus, never a later one alone.
    eng = [m for l in blog if (m := ENGINE.search(l))]
    fires = {d["fire"] for d in cases.values()}
    hit_only = {d["hit"] for d in cases.values()} - fires
    check(name, f"engine: {len(eng)} bonus lines for the target, all a kept shot bonus", eng and all(m.group(4) for m in eng), [m.group(0) for m in eng if not m.group(4)][:3])
    check(name, f"engine: no line uses a bonus only published at hit time {sorted(hit_only)}", not any(int(m.group(3)) in hit_only for m in eng),
          [m.group(0) for m in eng if int(m.group(3)) in hit_only][:3])


def main():
    exe, dll, work = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    only = sys.argv[4:]
    work.mkdir(parents=True, exist_ok=True)
    mod = work / "doomerfall.pk3"
    subprocess.run([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(mod)], check=True)
    harness = work / "autotest.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.write(Path(__file__).with_name("kept_bonus_test.zs"), "zscript.txt")
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "KeptBonusTest" }\n')
    results = []

    def check(name, label, ok, detail=""):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {label} {detail if not ok else ''}", flush=True)

    stock = [mod, harness]
    for name, files in (("stock", stock), ("drla", [MODS / n for n in DRLA] + stock)):
        if only and name not in only:
            continue
        peer = Peer(dll)
        try:
            lines, blog = launch(exe, work, files, peer, name, 120 if name == "stock" else 240)
        finally:
            peer.close()
        analyse(name, lines, blog, check)
    failed = results.count(False)
    print(f"\n{len(results) - failed} of {len(results)} checks passed")
    print("RESULT", "PASS" if not failed else "FAIL")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
