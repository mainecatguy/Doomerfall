"""The new ammo names in Doom (card ammotypes/07), Doom side, no bridge. Based on tools/ammoname/ammoname.py.

usage: names_test.py <uzdoom.exe> <work folder>

For stock DOOM.WAD and with the DRLA set: E1M1 with the mod as it was before this card (commit OLD) saves a game holding
a few spawned pickups; E1M1 with this worktree's mod prints every pickup's tag, the HUD name and the pickup message, which
must match NAMES; then the old save loads with the new mod and must show the new names. Any script error fails.
The Daggerfall side uses the same names (DoomerfallAmmoTiers.Name); this test also checks the two tables agree.
"""
import re
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OLD = "46a9f3d2"  # The mod before this card.
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map", "Script error")
# DRLA's own usual warnings, with or without our mod (see the old mod's run): not ours.
DRLA_USUAL = ('Script error, "translation" line 1:', 'Script error, "DoomRL_Monsters_Beta_7.3.pk3:menudef.')
SRC = "mods/doomerfall/src"

MATERIALS = ("Steel", "Silver", "Moonstone", "Dwemer", "Adamantium", "Orichalcum", "Mithril", "Ebony", "Daedric")
NAMES = [
    ["Bullets", "Steel Bullets", "Silver Bullets", "Gemini Rounds", "Dwemer Frag Rounds", "Adamantium Bullets",
     "Orichalcum Small Gauge", "Mithril Bullets", "Ebony Black Powder", "Daedric Bullets"],
    ["Shells", "Steel Slugs", "Silver Shells", "Fine Buckshot", "Dwemer Centurion Slugs", "Adamantium Penetrators",
     "Orichalcum Razor Buckshot", "Mithril Buckshot", "Ebony Sand", "Daedric Shells"],
    ["Rockets"] + [m + " Rockets" for m in MATERIALS],
    ["Energy Cells"] + [m + " Energy Cells" for m in MATERIALS],
]


def zip_src(out, commit):
    """The mod source as it was at a commit."""
    files = subprocess.check_output(["git", "-C", str(REPO), "ls-tree", "-r", "--name-only", commit, SRC], text=True).split()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.writestr(f[len(SRC) + 1:], subprocess.check_output(["git", "-C", str(REPO), "show", f"{commit}:{f}"]))


def launch(exe, runs, name, mods, extra):
    log = runs / f"log-{name}.txt"
    log.unlink(missing_ok=True)
    command = [sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(exe), "-noactivate",
               "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-config", str(runs / f"{name}.ini"), "-savedir", str(runs / "saves"), "-nosound",
               "-noautoload", "-skill", "3", "-file", *mods, "+logfile", name, "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
               "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", *extra]
    code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    body = log.read_text(errors="replace") if log.exists() else ""
    fatal = [l for l in body.splitlines() if any(k in l for k in FATAL) and not l.startswith(DRLA_USUAL)]
    print(f"{name}: exit {code}, {len(body.splitlines())} lines, fatal/script errors {len(fatal)}")
    for l in fatal[:5]:
        print("   ", l[:200])
    return body, not fatal


def daggerfall_names():
    """The shell and bullet names in DoomerfallAmmoTiers.cs, OwnNames."""
    text = (REPO / "daggerfall-unity-master/Assets/Scripts/Doomerfall/DoomerfallAmmoTiers.cs").read_text()
    block = text[text.index("OwnNames ="):]
    block = block[:block.index("};")]
    rows = re.findall(r"new\[\] \{(.*?)\}", block, re.S)
    return [["Bullets", "Shells"][i:i + 1] + re.findall(r'"([^"]+)"', r) for i, r in enumerate(rows)]


def main():
    exe, work = Path(sys.argv[1]), Path(sys.argv[2])
    runs = work / "run"
    (runs / "saves").mkdir(parents=True, exist_ok=True)
    new_pk3, old_pk3, harness = work / "doomerfall.pk3", work / "doomerfall-old.pk3", work / "harness.pk3"
    new_pk3 = REPO / SRC  # UZDoom loads the source folder, as the other ammo tests do.
    zip_src(old_pk3, OLD)
    drla_pk3 = REPO / "mods/doomerfall/drla-src"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "names_harness.zs").read_text())
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "ATNHarness" }\n')

    df = daggerfall_names()
    same_df = df == NAMES[:2]
    print("Daggerfall's table (DoomerfallAmmoTiers.OwnNames) matches:", same_df)
    ok = same_df
    for label, base in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        extra = [str(drla_pk3)] if base else []
        save = runs / "saves" / f"old-{label}.zds"
        save.unlink(missing_ok=True)
        _, clean_old = launch(exe, runs, f"old-{label}", base + [str(old_pk3)] + extra + [str(harness)],
                              ["+map", "E1M1", f"+wait 70;save {save.name};wait 35;quit"])
        body, clean = launch(exe, runs, f"new-{label}", base + [str(new_pk3)] + extra + [str(harness)], ["+map", "E1M1", "+wait 70;quit"])
        tags = re.findall(r"^ATNTAG type=(\d) tier=(\d) tag=(.*) hud=(.*)$", body, re.M)
        bad = [t for t in tags if t[2] != NAMES[int(t[0])][int(t[1])] or t[3] != t[2]]
        for t in bad:
            print("    wrong:", t, "want", NAMES[int(t[0])][int(t[1])])
        names_ok = len(tags) == 40 and not bad
        spawns = re.findall(r"^ATNSPAWN .*$", body, re.M)
        for l in spawns:
            print("   ", l)
        messages = ("message=Picked up 4 Fine Buckshot." in body and "message=Picked up 10 Ebony Black Powder." in body
                    and "message=Picked up 10 Gemini Rounds." in body and "message=Picked up 4 Ebony Sand." in body)
        loaded, clean_load = ("", False)
        if save.exists():
            loaded, clean_load = launch(exe, runs, f"load-{label}", base + [str(new_pk3)] + extra + [str(harness)], ["-loadgame", save.name, "+wait 70;quit"])
            for l in re.findall(r"^ATNLOAD .*$", loaded, re.M):
                print("   ", l)
        else:
            print(f"    no old save written ({save})")
        old = ("ATNLOAD class=DFAmmo_Clip_3 tag=Gemini Rounds message=Picked up 10 Gemini Rounds." in loaded
               and "ATNLOAD class=DFAmmo_Shell_8 tag=Ebony Sand" in loaded and "ATNLOAD class=DFAmmo_Clip_0 tag=Bullets" in loaded)
        result = names_ok and messages and old and clean and clean_old and clean_load
        ok &= result
        print(f"{label}: 40 tags as named, HUD = tag {names_ok}, pickup messages {messages}, old save shows new names {old},"
              f" no script errors {clean and clean_old and clean_load}: {'PASS' if result else 'FAIL'}")
    print("RESULT", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
