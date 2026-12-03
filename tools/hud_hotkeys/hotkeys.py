"""Paired runs of the HUD's hotkey row (card hud 02), built on tools/hud/hud.py.

usage: hotkeys.py assemble | update | mod | row [WIDTH HEIGHT] | rects NAME... | check
assemble: builds review/hud-hotkeys from this worktree's builds (build_native.py trees and a Unity build), with the data
          of review/hud-3.
update:   copies only fresh builds and the mod into the review folder.
row:      paired session with -dfhotkeyrowtest (DoomerfallHotkeyRowTest.cs): assign, the hotkey menu, presses, using up,
          removing; a screenshot every 2 seconds and the HUD rectangles logged.
rects:    hud.py's region and overlap checks, plus the row's own region (x 458-1294, y 954-1058 at 1920x1080).
check:    DOOM.WAD E1M1 with no bridge, stock and with the DRLA set, plus the -norun startup check.
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hud"))
import hud  # noqa: E402

SUFFIX = "shoplvl"
hud.REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\hud-hotkeys")
hud.SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\hud-3")
hud.UZ_BUILD = hud.BUILD / f"uzdoom-{SUFFIX}" / "Release"
ROW = (458, 1294, 954, 1058)


_run = hud.run


def quiet_run(*args, **kwargs):
    """hud.run without its one line per screenshot."""
    import contextlib
    import io
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        _run(*args, **kwargs)
    print("\n".join(l for l in buffer.getvalue().splitlines() if "DTSHOT" not in l))


hud.run = quiet_run


def update():
    review = hud.REVIEW
    if (review / "uzdoom").exists():
        shutil.rmtree(review / "uzdoom")
    shutil.copytree(hud.UZ_BUILD, review / "uzdoom", ignore=shutil.ignore_patterns("*.pdb", "*.ini"))
    for dll in ("sndfile.dll", "soft_oal.dll"):
        shutil.copy2(hud.SOUND / dll, review / "uzdoom" / dll)
    shutil.copytree(hud.REPO / "daggerfall-unity-master" / "Builds" / "Windows64", review / "dfu", ignore=shutil.ignore_patterns("*.pdb", "*.ini"), dirs_exist_ok=True)
    plugins = review / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(hud.BUILD / f"bridge-{SUFFIX}" / "Release" / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (review / "dfu" / "Portable.txt").write_text("")
    hud.install.isolate_registry(review / "dfu")
    shutil.copy2(hud.BUILD / f"launcher-{SUFFIX}" / "Release" / "doomerfall-launcher.exe", review / "doomerfall-launcher.exe")
    hud.mod()


def assemble():
    review = hud.REVIEW
    review.mkdir(parents=True, exist_ok=True)
    if not (review / "data").exists():
        shutil.copytree(hud.SOURCE / "data", review / "data", ignore=shutil.ignore_patterns("work"))
    shutil.copy2(hud.SOURCE / "dfitems.pk3", review / "dfitems.pk3")
    update()


def row(width="1920", height="1080"):
    name = f"row{height}" if width == "1920" else f"row{width}x{height}"
    hud.run(name, width, height, seconds=100, every=2, at=[(13, "netevent df_inventory")], df_test="-dfhotkeyrowtest")
    df = hud.read(hud.REVIEW / "run" / name / "df.log")
    for line in df.splitlines():
        if "hotkey row" in line or "Exception" in line:
            print("df", line[:300])
    for line in hud.read(hud.REVIEW / "run" / name / "uz.log").splitlines():
        if "hotkey row" in line:
            print("uz", line[:200])


def saveload():
    """Session 1: the row test, then (once it is done) tools/overworld/door_harness.zs walks into a building, whose change
    autosave holds the hotkeys. Session 2 loads that save with no row test."""
    import zipfile
    pack = hud.harness("save")
    with zipfile.ZipFile(pack) as z:
        files = {n: z.read(n).decode() for n in z.namelist()}
    files["zscript.txt"] = files["zscript.txt"].replace("level.maptime < 70", "level.maptime < 35 * 75")  # After the row test
    later = pack.with_name("harness-save-late.pk3")
    with zipfile.ZipFile(later, "w") as z:
        for n, text in files.items():
            z.writestr(n, text)
    hud.run("hksave", seconds=110, every=2, extra_mods=[later], until="change autosave committed", df_test="-dfhotkeyrowtest")
    saves = sorted((hud.REVIEW / "run" / "hksave" / "shots").rglob("*.zds"))
    if not saves:
        sys.exit("no autosave")
    kept = hud.REVIEW / "run" / "hkresume.zds"
    shutil.copy2(saves[-1], kept)
    hud.run("hkload", seconds=55, every=2, extra_mods=[later], extra_uz=["-dfloadtest", f"resume:{kept}", "+dd_ui_test_hold", "1"], df_test="-dfnorowtest")
    for name in ("hksave", "hkload"):
        for line in hud.read(hud.REVIEW / "run" / name / "df.log").splitlines():
            if "hotkey row" in line or "hotkeys: loaded" in line:
                print(name, "df", line[:300])


def rects(*names):
    hud.rects(*names)
    for name in names:
        boxes, size = {}, None
        for line in hud.read(hud.REVIEW / "run" / name / f"log-{name}.txt").splitlines():
            if line.startswith("DDHUD "):
                _, size, what, x, y, w, h = line.split()
                boxes.setdefault(what, set()).add((int(x), int(y), int(w), int(h)))
        if not size:
            print(name, "no rectangles")
            continue
        width, height = map(int, size.split("x"))
        unit = height / 1080
        shift = 960 - width / 2 / unit
        problems, row_names = [], [w for w in boxes if w.startswith("hotkey") and not w.startswith("hotkeyStack")]
        for what in row_names if abs(width / unit - 1920) < 1 else ():  # The card's region is given for 16:9
            for x, y, w, h in boxes[what]:
                x0, x1, y0, y1 = x / unit + shift, (x + w) / unit + shift, y / unit, (y + h) / unit
                if x0 < ROW[0] - 0.5 or x1 > ROW[1] + 0.5 or y0 < ROW[2] - 0.5 or y1 > ROW[3] + 0.5:
                    problems.append(f"outside the row's region: {what} {(x, y, w, h)}")
        # hud.rects compares every rectangle an element ever had, so a slot's row picture and its own stack (never drawn in
        # the same frame) show up there. Here: every hotkey element against every other HUD element.
        others = [w for w in boxes if not w.startswith("hotkey")]
        for a in (w for w in boxes if w.startswith("hotkey")):
            for b in others:
                if any(p[0] < q[0] + q[2] - 1 and q[0] < p[0] + p[2] - 1 and p[1] < q[1] + q[3] - 1 and q[1] < p[1] + p[3] - 1
                       for p in boxes[a] for q in boxes[b]):
                    problems.append(f"overlaps the rest of the HUD: {a} / {b}")
        stacks = sorted(w for w in boxes if w.startswith("hotkeyStack"))
        print(name, "row elements:", len(row_names), "stack elements:", stacks, "row problems:", len(problems))
        for problem in problems[:20]:
            print("  !!", problem)


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "rects":
        rects(*sys.argv[2:])
    elif what == "row":
        row(*sys.argv[2:])
    else:
        {"assemble": assemble, "update": update, "mod": hud.mod, "check": hud.check, "saveload": saveload}[what]()
