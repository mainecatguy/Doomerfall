"""Enchanted guns on the floor (test only): a gun dropped from Daggerfall's inventory keeps its enchantments, condition
and Daggerfall name when taken again, across leaving and re-entering the area and across a save and load, and its look
label on the floor shows that name.

usage: enchantedguns.py <play folder> assemble|run|check [--mode magic|named] [--out <results folder name>]
  assemble  builds this lane's UZDoom, bridge and launcher (the *-quiet build trees) and puts a play folder together,
            with data made by this checkout's converter if the folder has none (Unity must be built).
  run       tools/droplabel's route, save run then load run, with Daggerfall's -dfenchanteddrop <mode>: the shotgun C is
            enchanted and given a name (magic: a MAGIC.DEF weapon's; named: the item maker's typed "Thunder Stick") and
            worn to 37% before -dfgundroptest drops it (D). The route looks at D, leaves the dungeon, comes back, looks
            again and takes it; the load run looks at D and takes it again.
  check     every gun taken back (EGTAKEN) has the name, enchantments and condition it was given (EGSET), and every look
            at D shows that name; prints ENCHANTED GUNS PASS or FAIL.
Wrap the whole script in quiet_run.py. Results go to <play folder>/../enchantedguns-<mode>.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "droplabel"))
import droplabel  # noqa: E402
paired = droplabel.paired


def assemble(play, uzdoom_tree="uzdoom-quiet", lane="quiet"):
    """paired.assemble with this lane's own build trees, so another lane's build is never replaced. Each tree must be
    configured for this checkout (--uzdoom-tree <name>, --lane <suffix> for bridge-<suffix> and launcher-<suffix>)."""
    import shutil
    import subprocess
    sys.path.insert(0, str(HERE.parents[1] / "scripts" / "play"))
    import install  # noqa: E402
    trees = Path(r"D:\dev\DoomDaggerfall-build")
    bridge = install.build("bridge", trees / f"bridge-{lane}", "doomerfall_bridge")
    launcher = install.build("launcher", trees / f"launcher-{lane}", "doomerfall-launcher")
    play.mkdir(parents=True, exist_ok=True)
    uzdoom = install.replace_tree(install.build("UZDoom", trees / uzdoom_tree, "zdoom"), play / "uzdoom")
    (uzdoom / "check.ini").unlink(missing_ok=True)
    for dll in ("sndfile.dll", "soft_oal.dll"):
        shutil.copy2(install.SOUND_DLLS / dll, uzdoom / dll)
    dfu = install.replace_tree(install.REPO / "daggerfall-unity-master" / "Builds" / "Windows64", play / "dfu")
    plugins = dfu / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(bridge / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (dfu / "Portable.txt").write_text("")
    install.isolate_registry(dfu)
    if not (play / "data").exists():
        install.make_data(trees / "enchantedguns-data", play)
    subprocess.check_call([sys.executable, str(install.REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(play / "doomerfall.pk3")])
    subprocess.check_call([sys.executable, str(install.REPO / "scripts" / "doomerfall" / "build_pk3.py"), "--drla", str(play / "doomerfall-drla.pk3")])
    shutil.copy2(launcher / "doomerfall-launcher.exe", play / "doomerfall-launcher.exe")
    paired.write_play_bat(play)
    print("assembled", play)


POOLS_TAKEN = re.compile(r"enchantedguntest: EGPOOLS pools \[(.*?)\] ammotier (\d+)")
POOL_DROP = re.compile(r"dfg drop: .*?, pools:(.*)$", re.M)
DROP_TIER = re.compile(r"gundroptest: drop 1 of .*? ammotier (\d+)")


def make_harness(out, name, play=None):
    """droplabel's harness, plus (save run) pool_drain.zs, which drains pool 0 of the enchanted gun before it is dropped."""
    harness = droplabel.make_harness(out, name, play)
    if name != "save":
        return harness
    import zipfile
    with zipfile.ZipFile(harness) as z:
        files = {n: z.read(n) for n in z.namelist()}
    files["zscript.txt"] += (HERE / "pool_drain.zs").read_bytes()
    files["mapinfo.txt"] = files["mapinfo.txt"].replace(b'"PDLabels"', b'"PDLabels", "EGPoolDrain"')
    with zipfile.ZipFile(harness, "w") as z:
        for n, data in files.items():
            z.writestr(n, data)
    return harness


def check_pools(out, name, df_text, df_lines):
    """The enchantment pools and ammo tier come back as the drop left them (owner, 2026-12-03): the pool values Doom put
    on the pickup when the gun was dropped (save run's Doom log, "dfg drop: ... pools:"), drained below full by
    pool_drain.zs, are the retaken gun's (EGPOOLS after each floor take, in both runs), and so is the ammo tier the gun
    had when it was dropped."""
    ok = True
    doom = (out / "log-save.txt").read_text(errors="replace")
    drained = re.search(r"EGPOOL drained slot 0 from (\d+) to (\d+)", doom)
    drops = POOL_DROP.findall(doom)
    if not drained or not drops:
        print(f"{name} pools: no drain ({bool(drained)}) or no drop line ({len(drops)})  NO")
        return False
    full = int(drained.group(1))
    dropped = dict(p.split("=") for p in drops[0].split())
    want = sorted(f"DoomerfallGunMagicPool{k[len('DoomerfallGunPool'):]}={v}" for k, v in dropped.items())
    slot0 = int(dropped.get("DoomerfallGunPool0", "0"))
    good = 0 < slot0 < full
    print(f"{name} pools on the dropped pickup {want}, pool 0 {slot0} of a full {full} (drained, not full)", "ok" if good else "NO")
    ok &= good
    drop_tier = (DROP_TIER.findall((out / "save-df.log").read_text(errors="replace")) or [None])[0]
    taken = [POOLS_TAKEN.search(df_lines[i + 1]) for i, l in enumerate(df_lines[:-1])
             if "EGTAKEN" in l and i > 0 and "doomitems: take" in df_lines[i - 1]]
    if not taken:
        print(f"{name} pools: no EGPOOLS line after a floor take  NO")
        return False
    for t in taken:
        got = sorted(p for p in (t.group(1).split(",") if t and t.group(1) else []))
        same = t is not None and got == want and t.group(2) == drop_tier
        print(f"{name} take pools {got} ammotier {t.group(2) if t else None} (dropped with {drop_tier})", "same" if same else "DIFFERENT")
        ok &= same
    return ok


IDENT = re.compile(r'enchantedguntest: (EGSET|EGTAKEN) name "(.*?)" pattern "(.*?)" magic \[(.*?)\] condition (\d+)/(\d+) material (\w+) identified (\w+) info "(.*)"')


def check(out, mode):
    ok = True
    expected = None
    for name in ("save", "load"):
        df = out / f"{name}-df.log"
        if not df.exists():
            print(name, "missing")
            ok = False
            continue
        text = df.read_text(errors="replace")
        rows = IDENT.findall(text)
        for m in re.findall(r"enchantedguntest: magic weapon .*", text):
            print(" ", m)
        sets = [r for r in rows if r[0] == "EGSET"]
        # A take from Doom's floor: the EGTAKEN line right after a "doomitems: take" line. (The load run's start can log
        # an EGTAKEN for a starting gun that sits in the inventory before the save is restored; no floor take.)
        lines = text.splitlines()
        floor = "\n".join(l for i, l in enumerate(lines) if "EGTAKEN" in l and i > 0 and "doomitems: take" in lines[i - 1])
        takes = [r for r in IDENT.findall(floor) if r[0] == "EGTAKEN"]
        if name == "save":
            if len(sets) != 1:
                print("save: expected one EGSET, got", len(sets))
                ok = False
                continue
            expected = sets[0]
            print("set:  ", expected[1:])
            good = expected[3] != "" and int(expected[4]) * 100 // max(1, int(expected[5])) in (36, 37) and expected[1] != ""
            if mode == "named":
                good &= expected[1] == "Thunder Stick"
            else:
                good &= expected[2].find("%it") >= 0 and expected[1].endswith(expected[2].replace("%it", "").strip()) and "%it" not in expected[1]
            print("  the gun was enchanted, named and worn as the test asked:", "ok" if good else "NO")
            ok &= good
        if expected is None:
            continue
        if not takes:
            print(f"{name}: the gun was not taken back")
            ok = False
        for t in takes:
            same = t[1:7] == expected[1:7]
            print(f"{name} take:", t[1:7], "same as set" if same else "DIFFERENT")
            ok &= same
        # Enchanted guns are never unidentified (owner, 2026-12-01): when made and when taken back.
        for r in ([expected] if name == "save" else []) + takes:
            print(f"{name} {r[0]} identified: {r[7]}", "ok" if r[7] == "True" else "NO")
            ok &= r[7] == "True"
            # ... and its info lists every power: Cast When Strikes (type 2) with its damage, each other one by
            # Daggerfall's name (magic mode: Vampiric, 6:1, "Vampiric effect when strikes").
            other = sum(1 for p in r[3].split(",") if p and not p.startswith("2:"))
            listed = 1 if "Vampiric effect" in r[8] else 0
            good = listed >= other
            print(f"{name} {r[0]} info lists {listed} non-strike power(s), the gun has {other}", "ok" if good else "NO")
            ok &= good
        # The floor gun glows (DoomerfallGunEnchant): attached at the drop and again when the area record rebuilds it on
        # coming back (save run). A load restores the pickup from Doom's save with its light (userlights), so the load
        # run checks the autosave it loaded: the gun's light is in it.
        if name == "save":
            glows = (out / "log-save.txt").read_text(errors="replace").count("dfg enchanted glow:")
            print(f"save enchanted glow attached {glows} times (want at least 2)", "ok" if glows >= 2 else "NO")
            ok &= glows >= 2
        else:
            import zipfile
            auto = sorted((out / "saves").glob("*auto*.zds"), key=lambda p: p.stat().st_mtime)
            saved = 0
            if auto:
                with zipfile.ZipFile(auto[-1]) as z:
                    saved = sum(z.read(n).decode("latin1").count('"name":"DoomerfallEnchanted"') for n in z.namelist() if n.endswith(".map.json"))
            print(f"load: the loaded autosave keeps {saved} enchanted glow light(s)", "ok" if saved >= 1 else "NO")
            ok &= saved >= 1
        ok &= check_pools(out, name, text, lines)
        looks = droplabel.labels(out, name)[0]
        for tag in ("D1", "D2"):
            if tag in looks or name == "save":
                same = looks.get(tag) == expected[1]
                print(f"{name} look {tag}: {looks.get(tag)!r}", "ok" if same else "NO")
                ok &= same
    print("ENCHANTED GUNS", "PASS" if ok else "FAIL")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    play = Path(sys.argv[1]).resolve()
    mode = sys.argv[sys.argv.index("--mode") + 1] if "--mode" in sys.argv else "named"
    out = play.parent / (sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else f"enchantedguns-{mode}")
    out.mkdir(parents=True, exist_ok=True)
    droplabel.PLAY = play
    paired.make_harness = make_harness
    paired.TIMEOUT = 360
    paired.TRY[:] = [
        "Enchanted guns on the floor (branch agent/enchantedguns).",
        " 1. Enchant a gun at a Mages Guild item maker and type a name for it. The inventory shows that name.",
        " 2. Drop it from the inventory and aim at it on the floor: the label shows the same name.",
        " 3. Take it back (E): its powers, condition and name are unchanged (open its info).",
        " 4. Leave the area and come back, or save and load, before taking it: the same.",
    ]
    if sys.argv[2] == "assemble":
        assemble(play, sys.argv[sys.argv.index("--uzdoom-tree") + 1] if "--uzdoom-tree" in sys.argv else "uzdoom-quiet",
                 sys.argv[sys.argv.index("--lane") + 1] if "--lane" in sys.argv else "quiet")
    elif sys.argv[2] == "check":
        check(out, mode)
    elif sys.argv[2] == "run":
        for name in ("save", "load"):
            paired.EXTRA_DF = ["-dfgundroptest", "-dfenchanteddrop", mode if name == "save" else "watch"]
            paired.run(play, out, name, 10)
        check(out, mode)
