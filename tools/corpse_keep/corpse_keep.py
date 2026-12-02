"""Corpses in Privateer's Hold with the DRLA set: kept across leaving, re-entering, and a save and load.

usage: corpse_keep.py setup | run NAME [--load] | report NAME [FIRST]

setup:  copies the location record's paired folder (review\\locrecord\\paired, game data stays outside the repo) to
        review\\corpsekeep without its runs, then copies this worktree's UZDoom, bridge, launcher and Daggerfall Unity
        builds in, and builds doomerfall.pk3 and doomerfall-drla.pk3 from mods/doomerfall.
run:    the location ledger's dungeon route (tools/location_ledger/ledger2.zs: Privateer's Hold at area level 30, a real
        kill quest), with DRLA, DRLA Monsters, DRLAX and doomerfall-drla.pk3 loaded, as the owner plays. The kill step
        cycles five ways to die (corpse_keep.zs): an exact kill (Death), an overkill (XDeath, gibs), fire ('Fire'),
        a real rocket explosion next to the monster, and DRLA's 'Acid'. It counts what each way left lying.
        A first run enters, kills, leaves, comes back (signature "reentry"), leaves again and saves outside.
        --load loads that save in a new paired launch, enters, and prints the place ("loaded").
report: leave vs reentry for a first run; with FIRST, FIRST's leave vs NAME's loaded.
"""
import inspect
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "location_ledger"))
sys.path.insert(0, str(HERE.parent / "location_record"))
import ledger2  # noqa: E402

WORKTREE = HERE.parents[1]
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\locrecord\paired")
REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\corpsekeep")
BUILDS = Path(r"D:\dev\DoomDaggerfall-build")
UZ_TREE = BUILDS / "uzdoom-questsbasic" / "Release"        # these three are configured from this worktree
BRIDGE = BUILDS / "bridge-questsbasic" / "Release" / "doomerfall_bridge.dll"
LAUNCHER = BUILDS / "launcher-questsbasic" / "Release" / "doomerfall-launcher.exe"

ledger2.REVIEW = REVIEW
for module in (ledger2.ef, ledger2.md, ledger2.pickup, ledger2.base):
    module.REVIEW = REVIEW
ledger2.base.BUILD, ledger2.base.RUN = REVIEW / "build", REVIEW / "run"
md = ledger2.md
# md.run allows 75 s; with DRLA a 2020-monster pack and its 1300 drops run far slower on a minimized private desktop.
_source = inspect.getsource(md.run)
assert "timeout = 75" in _source
exec(_source.replace("timeout = 75", "timeout = 240"), md.__dict__)

_popen = subprocess.Popen


def _popen_drla(command, *args, **kwargs):
    """md.run loads the mod's source folder; the real game loads doomerfall.pk3, and doomerfall-drla.pk3 with DRLA."""
    if isinstance(command, list) and "--uzdoom" in command:
        folder = str(REVIEW / "doomerfall")
        i = command.index(folder)
        command[i] = str(REVIEW / "doomerfall.pk3")
        command[i + 1:i + 1] = ["--mod", str(REVIEW / "doomerfall-drla.pk3")]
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
    subprocess.run([sys.executable, str(build), "--drla", str(REVIEW / "doomerfall-drla.pk3")], check=True)
    print("set up", REVIEW, "from", UZ_TREE, BRIDGE, LAUNCHER)


def route(mode):
    """ledger2.zs with corpse_keep.zs's kill step in place of its own."""
    text = (HERE.parent / "location_ledger" / "ledger2.zs").read_text().replace("@ROUTE@", mode)
    old = "\t\t\t\tmo.DamageMobj(p, p, mo.health + 1000, 'None', DMG_FORCED);\n\t\t\t\tst.killed++;\n"
    assert text.count(old) == 1
    text = text.replace(old, "\t\t\t\tCKill.Kill(mo, p, st.killed);\n\t\t\t\tst.killed++;\n")
    old = "\t\t\tSignature(\"leave\");\n"
    assert text.count(old) == 1
    text = text.replace(old, "\t\t\tCKill.Tally();\n" + old)
    folder = REVIEW / "route"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "harness.zs").write_text(text + "\n" + (HERE / "corpse_keep.zs").read_text())
    md.HERE = folder


def ways(name):
    for line in ledger2.log(name).splitlines():
        if line.startswith("CK"):
            print(" ", line[:220])


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "setup":
        setup()
    elif command == "run":
        subprocess.Popen = _popen_drla
        load = "--load" in sys.argv
        if "--level" in sys.argv:
            md.EXTRA_DF = ["-dfarealevel", sys.argv[sys.argv.index("--level") + 1]]
        route("load" if load else "first")
        if load:
            ledger2.stage_first_save()
        md.run(sys.argv[2], load, True)
        if not load:
            ledger2.keep_first_save()
        ways(sys.argv[2])
        ledger2.report(sys.argv[2])
    elif command == "report":
        ways(sys.argv[2])
        ledger2.report(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    else:
        sys.exit(__doc__)
