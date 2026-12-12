"""Corpses decay after 3 game days (owner, 2026-12-04), in Privateer's Hold with stock monsters at area level 30.

usage: corpse_decay.py setup [UZDOOM_RELEASE BRIDGE_DLL LAUNCHER_EXE] | run NAME [--load] | report NAME FIRST

setup:  copies the location record's paired folder (review\\locrecord\\paired; game data stays outside the repo) to
        review\\corpsedecay without its runs, then this worktree's UZDoom, bridge, launcher and Daggerfall Unity builds,
        and builds doomerfall.pk3 from mods/doomerfall.
run:    the location ledger's dungeon route (tools/location_ledger/ledger2.zs, a real kill quest): enter, kill all but
        every tenth monster, leave. Daggerfall then passes 2 game days (-dfcorpsedecaytest 2 2), the player comes back
        (signature "reentry": every corpse still there), saves, leaves, and Daggerfall passes 2 more days (4 in all);
        the player saves outside. --load loads that save, enters (signature "loaded": no corpse still lies there, a
        Revenant and an Arachnotron included, and no killed monster is back), leaves, comes back again (signature "return"), leaves and
        saves outside. --load --again loads that last save, enters ("loaded") and comes back once more ("return").
report: checks the load run NAME against the first run FIRST and prints PASS or FAIL lines.
"""
import os
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "location_ledger"))
sys.path.insert(0, str(HERE.parent / "location_record"))
import ledger2  # noqa: E402

WORKTREE = HERE.parents[1]
SOURCE = Path(os.environ.get("DD_SOURCE", r"D:\dev\DoomDaggerfall-loop\review\locrecord\paired"))
REVIEW = Path(os.environ.get("DD_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\corpsedecay"))
BUILDS = Path(os.environ.get("DD_BUILD", r"D:\dev\DoomDaggerfall-build"))
UZ_TREE = Path(os.environ["DD_UZ_BUILD"]) if "DD_UZ_BUILD" in os.environ else BUILDS / "uzdoom-questsbasic" / "Release"        # these three are configured from this worktree
BRIDGE = Path(os.environ["DD_BRIDGE_DLL"]) if "DD_BRIDGE_DLL" in os.environ else BUILDS / "bridge-questsfull" / "Release" / "doomerfall_bridge.dll"
LAUNCHER = Path(os.environ["DD_LAUNCHER"]) if "DD_LAUNCHER" in os.environ else BUILDS / "launcher-questsfull" / "Release" / "doomerfall-launcher.exe"
FORMER = {"Revenant", "Arachnotron"}   # on the never-decay list until the owner removed it (2026-12-10); the route kills one of each

ledger2.REVIEW = REVIEW
for module in (ledger2.ef, ledger2.md, ledger2.pickup, ledger2.base):
    module.REVIEW = REVIEW
ledger2.base.BUILD, ledger2.base.RUN = REVIEW / "build", REVIEW / "run"
md = ledger2.md
md.EXTRA_DF = ["-dfarealevel", "30"]

_popen = subprocess.Popen


def _popen_pk3(command, *args, **kwargs):
    """md.run loads the mod's source folder; the real game loads doomerfall.pk3 (with doomerfall_corpses.txt)."""
    if isinstance(command, list) and "--uzdoom" in command:
        command[command.index(str(REVIEW / "doomerfall"))] = str(REVIEW / "doomerfall.pk3")
    return _popen(command, *args, **kwargs)


def setup():
    if REVIEW.exists():
        shutil.rmtree(REVIEW)
    shutil.copytree(SOURCE, REVIEW, ignore=shutil.ignore_patterns("run", "route", "route3", "test-taken"))
    for item in UZ_TREE.iterdir():
        if item.suffix.lower() in (".exe", ".pk3", ".dll"):
            shutil.copy2(item, REVIEW / "uzdoom" / item.name)
    shutil.copy2(LAUNCHER, REVIEW / "doomerfall-launcher.exe")
    dfu = REVIEW / "dfu"
    shutil.copytree(WORKTREE / "daggerfall-unity-master" / "Builds" / "Windows64", dfu, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("*.pdb", "PortableAppdata"))
    shutil.copy2(BRIDGE, dfu / "DaggerfallUnity_Data" / "Plugins" / "x86_64" / "doomerfall_bridge.dll")
    manager = dfu / "DaggerfallUnity_Data" / "globalgamemanagers"
    data = manager.read_bytes()
    if b"Daggerfall Unity" in data:
        manager.write_bytes(data.replace(b"Daggerfall Unity", b"Doomerfall Local"))
    elif b"Doomerfall Local" not in data:
        sys.exit("product name not found; refusing to run an unisolated Daggerfall copy")
    build = WORKTREE / "scripts" / "doomerfall" / "build_pk3.py"
    subprocess.run([sys.executable, str(build), str(REVIEW / "doomerfall.pk3")], check=True)
    print("set up", REVIEW, "from", UZ_TREE, BRIDGE, LAUNCHER)


def replace(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def route(mode):
    """ledger2.zs, with a slower door (Daggerfall's clock jumps a second after each exit) and, on the load route, a
    second leave and return after the loaded check."""
    text = (HERE.parent / "location_ledger" / "ledger2.zs").read_text().replace("@ROUTE@", "load" if mode == "again" else mode)
    if mode == "again":   # the save carries the load route's state: start over at the door
        text = replace(text, "if (loadRoute && st.phase == 9)", "if (st.phase == 17)")
    text = replace(text, "\t\tcase 5:\n", "\t\tcase 5:\n\t\tcase 13:\n")
    text = replace(text, "if (st.timer < 50) break;", "if (st.timer < 140) break;")
    text = replace(text, "st.phase = st.phase == 0 && !loadRoute ? 1 : 6;", "st.phase = st.phase == 13 ? 14 : st.phase == 0 && !loadRoute ? 1 : 6;")
    text = replace(text, "\t\tcase 6: // Back inside", "\t\tcase 14:\n\t\tcase 6: // Back inside")
    text = replace(text, 'Signature(loadRoute ? "loaded" : "reentry");\n\t\t\tif (loadRoute) { Finish("passed"); break; }',
                   'Signature(st.phase == 14 ? "return" : loadRoute ? "loaded" : "reentry");\n'
                   '\t\t\tif (st.phase == 14) { st.phase = 15; st.timer = 0; break; }\n'
                   '\t\t\tif (loadRoute) { st.phase = 11; st.timer = 0; break; }')
    text = replace(text, "\t\tcase 9: // Outside: save",
                   "\t\tcase 11: // Loaded: leave again\n\t\t\tFreeze();\n\t\t\tif (st.timer < 70) break;\n\t\t\tGoToExit(p);\n\t\t\tst.phase = 12;\n\t\t\tst.timer = 0;\n\t\t\tbreak;\n"
                   "\t\tcase 12:\n\t\t\tp.vel = (0, 0, 0);\n\t\t\tif (st.timer == 5) CVar.FindCVar(\"dd_tm_use\").SetInt(1);\n"
                   "\t\t\tif (!inside) { st.phase = 13; st.timer = 0; }\n\t\t\telse if (st.timer > LIMIT) { Console.Printf(\"MDFAIL exit did not work\"); Finish(\"failed\"); }\n\t\t\tbreak;\n"
                   # After the return: leave once more and save outside, for the "again" run to load.
                   "\t\tcase 15:\n\t\t\tFreeze();\n\t\t\tif (st.timer < 70) break;\n\t\t\tGoToExit(p);\n\t\t\tst.phase = 16;\n\t\t\tst.timer = 0;\n\t\t\tbreak;\n"
                   "\t\tcase 16:\n\t\t\tp.vel = (0, 0, 0);\n\t\t\tif (st.timer == 5) CVar.FindCVar(\"dd_tm_use\").SetInt(1);\n"
                   "\t\t\tif (!inside) { st.phase = 17; st.timer = 0; }\n\t\t\telse if (st.timer > LIMIT) { Console.Printf(\"MDFAIL exit did not work\"); Finish(\"failed\"); }\n\t\t\tbreak;\n"
                   "\t\tcase 17:\n\t\t\tif (st.timer == 35 * 2) { Console.Printf(\"MDSAVE decayed outside\"); level.MakeAutoSave(); }\n\t\t\tif (st.timer > 35 * 4) Finish(\"passed\");\n\t\t\tbreak;\n"
                   "\t\tcase 9: // Outside: save")
    text = replace(text, 'if (st.timer == 35) { Console.Printf("MDSAVE outside"); level.MakeAutoSave(); }\n\t\t\tif (st.timer > 35 * 2) Finish("passed");',
                   'if (st.timer == 35 * 4) { Console.Printf("MDSAVE outside"); level.MakeAutoSave(); }\n\t\t\tif (st.timer > 35 * 6) Finish("passed");')
    # The pack at this level is all zombies, so the route also kills a Revenant and an Arachnotron (once on the
    # never-decay list) beside the player. They have no Daggerfall id: their corpses are kept as Doom's own rows.
    text = replace(text, "\t\t\tChangeItems(p);\n",
                   "\t\t\tChangeItems(p);\n"
                   "\t\t\tfor (int k = 0; k < 2; k++)\n\t\t\t{\n"
                   "\t\t\t\tlet nv = Actor.Spawn(k == 0 ? \"Revenant\" : \"Arachnotron\", p.pos + (k == 0 ? 96 : -96, 96, 0));\n"
                   "\t\t\t\tif (nv) { nv.DamageMobj(p, p, nv.health + 1, 'None', DMG_FORCED); Console.Printf(\"CDFORMER killed %s\", nv.GetClassName()); }\n"
                   "\t\t\t}\n")
    if mode == "again":   # ends at the return, so it never reaches its own phase 17
        text = replace(text, "if (st.phase == 14) { st.phase = 15; st.timer = 0; break; }", 'if (st.phase == 14) { Finish("passed"); break; }')
    folder = REVIEW / "route"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "harness.zs").write_text(text)
    md.HERE = folder


def dead(name, when):
    head, rows = ledger2.signature(name, when)
    corpses = Counter(r.split(" ")[1] for r in rows if r.startswith("dead "))
    alive = sum(r.startswith("alive ") for r in rows)
    return head, corpses, alive


def report(name, first):
    ok = True

    def check(cond, text):
        nonlocal ok
        ok &= bool(cond)
        print("PASS" if cond else "FAIL", text)

    _, leave, alive_leave = dead(first, "leave")
    _, day2, alive_day2 = dead(first, "reentry")
    _, day4, alive_day4 = dead(name, "loaded")
    _, back, alive_back = dead(name, "return")
    print(f"at leaving: {sum(leave.values())} corpses ({dict(leave)}), {alive_leave} alive")
    print(f"2 days:     {sum(day2.values())} corpses, {alive_day2} alive")
    print(f"4 days:     {sum(day4.values())} corpses ({dict(day4)}), {alive_day4} alive")
    print(f"returned:   {sum(back.values())} corpses ({dict(back)}), {alive_back} alive")
    decaying = sum(leave.values())
    check(decaying > 0 and sum(day2.values()) == decaying, f"2 days: all {decaying} corpses still lie there")
    check(sum(day4.values()) == 0 and FORMER <= set(leave), f"4 days: every corpse is gone, the formerly never-decaying Revenant and Arachnotron too (at leaving: {dict(leave)})")
    check(alive_day4 <= alive_leave and alive_back <= alive_leave, f"no killed monster came back (alive {alive_leave} at leaving, {alive_day4} loaded, {alive_back} returned)")
    check(day4 == back, "leaving and returning after the decay changes nothing")
    for line in ledger2.log(name).splitlines() + ledger2.log(first).splitlines():
        if line.startswith(("DDCORPSE", "DDLOC", "DDTM place")) and "decayed:" not in line:
            print(" ", line[:200])
    decays = [l for l in ledger2.log(name).splitlines() if l.startswith("DDCORPSE") and "decayed:" in l]
    print(f"  {len(decays)} DDCORPSE decayed lines; first: {decays[0][:160] if decays else 'none'}")
    for log in (REVIEW / "run" / f"{first}-df.log", REVIEW / "run" / f"{name}-df.log"):
        for line in ledger2.base.read(log).splitlines():
            if "corpsedecaytest:" in line or "locations: record" in line or "locations: sent" in line:
                print("  df", line[:200])
    print("RESULT", "PASS" if ok else "FAIL")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "setup":
        # setup [UZDoom Release folder] [bridge dll] [launcher exe]: in place of DD_UZ_BUILD, DD_BRIDGE_DLL, DD_LAUNCHER
        UZ_TREE, BRIDGE, LAUNCHER = [Path(a) for a in sys.argv[2:5]] + [UZ_TREE, BRIDGE, LAUNCHER][len(sys.argv[2:5]):]
        setup()
    elif command == "run":
        subprocess.Popen = _popen_pk3
        load = "--load" in sys.argv
        md.EXTRA_DF = ["-dfarealevel", "30"] + ([] if load else ["-dfcorpsedecaytest", "2", "2"])
        route(("again" if "--again" in sys.argv else "load") if load else "first")
        if load and "--again" not in sys.argv:   # --again: load the newest save (the load run's, made after the decay)
            ledger2.stage_first_save()
        md.run(sys.argv[2], load)
        for line in ledger2.log(sys.argv[2]).splitlines():
            if line.startswith("CDFORMER"):
                print(line)
        if not load:
            ledger2.keep_first_save()
    elif command == "report":
        report(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
