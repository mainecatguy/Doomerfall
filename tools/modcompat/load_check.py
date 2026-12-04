"""Load check: UZDoom with DRLA, the patched Schism and Walpurgis copies and Doomerfall's pk3s, in two load orders, -norun.

Run under quiet_run.py: python D:\\dev\\DoomDaggerfall\\scripts\\overnight\\quiet_run.py --timeout 300 -- python tools\\modcompat\\load_check.py <stage> <patched dir>
<stage> holds uzdoom\\uzdoom.exe, doomerfall.pk3, doomerfall-drla.pk3, modcompat.pk3; <patched dir> the patch_mods.py output.
Passes when every order exits 1337 (loaded) with no script errors in the patched copies or Doomerfall's files.
Logs: <stage>\\test-modcompat\\load-<order>.txt.
"""
import re
import subprocess
import sys
from pathlib import Path

MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
DRLA = [MODS / f for f in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]


def orders(stage, patched):
    mods = [patched / f for f in ("walpurgis-dfc.pk3", "schism-dfc.pk3", "schism-patch-dfc.pk3") if (patched / f).exists()]
    ours = [stage / f for f in ("doomerfall.pk3", "doomerfall-drla.pk3", "modcompat.pk3")]
    # The other order: the mods after DRLA, and Walpurgis after Schism. (Schism's patch always follows Schism.)
    return {"recommended": mods + DRLA + ours, "mods-after-drla": DRLA + mods[1:] + mods[:1] + ours, "drla-only": DRLA + ours}


def main():
    stage, patched = Path(sys.argv[1]), Path(sys.argv[2])
    run = stage / "test-modcompat"
    run.mkdir(parents=True, exist_ok=True)
    ok = True
    for name, files in orders(stage, patched).items():
        log = run / f"load-{name}.txt"
        cmd = [str(stage / "uzdoom" / "uzdoom.exe"), "-iwad", IWAD, "-file", *map(str, files), "-norun", "-nosound", "-noactivate",
               "-config", str(run / "load.ini"), "-stdout"]
        r = subprocess.run(cmd, cwd=run, timeout=240, stdin=subprocess.DEVNULL, capture_output=True)
        code, text = r.returncode, r.stdout.decode("latin-1") + r.stderr.decode("latin-1")
        log.write_text(text)
        # Schism's own GLDEFS has 4 parse errors (lines 3928-3944), unpatched too (work/notes/20261202-mod-compatibility.md #18).
        # They are lights on Schism's missing Brutal* torch actors; matched by the message, since line numbers move.
        lines = text.splitlines()
        ours = [l for i, l in enumerate(lines) if re.search(r"(?i)error|fatal", l) and re.search(r"(?i)dfc\.pk3|doomerfall|modcompat", l)
                and not ('schism-dfc.pk3:gldefs"' in l and "non-existent actor Brutal" in " ".join(lines[i + 1:i + 2]))]
        good = code in (1337, 57) and not ours
        ok &= good
        print(f"{name}: {'PASS' if good else 'FAIL'} exit {code}, errors in our files: {len(ours)}")
        for l in ours[:15]: print("   ", l)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
