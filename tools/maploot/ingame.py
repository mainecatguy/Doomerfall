"""maploot 02 in-game check (no bridge): a converted dungeon WAD with DRLA, DRLA X and doomerfall.pk3, and DOOM.WAD E1M1
stock and with DRLA. A harness logs every loot item class present after the map loads; the script compares that with
the DoomerfallLoot markers in the map's TEXTMAP (arg0 -> LootTable.g.cs class).

usage: python ingame.py <workdir> <converted.wad> [<uzdoom.exe>]
"""
import re
import struct
import subprocess
import sys
import time
import zipfile
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
G = Path(r"D:\dev\DoomDaggerfall")
DOOM = G / "GameResources/wads/DOOM.WAD"
MODS = [G / "GameMods" / n for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
HARNESS = """
class MaplootHarness : EventHandler
{
	int t;
	override void WorldTick()
	{
		if (++t != 20) return;
		ThinkerIterator it = ThinkerIterator.Create("Inventory");
		Inventory i;
		while (i = Inventory(it.Next())) if (!i.Owner) Console.Printf("MLITEM %s", i.GetClassName());
		Console.Printf("MLDONE %s", level.MapName);
	}
}
"""


def lumps(path):
    data = path.read_bytes()
    n, off = struct.unpack_from("<ii", data, 4)
    return [(data[off + 16 * k + 8:off + 16 * k + 16].rstrip(b"\0").decode(), data[slice(*(lambda a, s: (a, a + s))(*struct.unpack_from("<ii", data, off + 16 * k)))]) for k in range(n)]


def run(work, exe, name, files, mapname):
    log = work / f"log-{name}-log.txt"  # quiet_run.py's name for +logfile <name>.log
    log.unlink(missing_ok=True)
    cmd = [sys.executable, str(G / "scripts/overnight/quiet_run.py"), "--timeout", "30", "--cwd", str(work), "--",
           str(exe), "-iwad", str(DOOM), "-config", str(work / "maploot.ini"), "-noautoload", "-skill", "3", "-nomonsters",
           "-file", *map(str, files), "+logfile", f"{name}.log", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
           "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "+map", mapname]
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 30
    while time.time() < end and proc.poll() is None and "MLDONE" not in (log.read_text(errors="replace") if log.exists() else ""):
        time.sleep(0.25)
    if proc.poll() is None:
        subprocess.call(["taskkill", "/T", "/F", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    body = log.read_text(errors="replace") if log.exists() else ""
    # DRLA and DRLA X log their own known errors (DRPGDRLAActive, a DRLA X translation); only ours or fatal ones count.
    errors = [l for l in body.splitlines() if re.search(r"\bfatal\b|execution could not continue", l, re.I)
              or ("doomerfall" in l.lower() and re.search(r"error|unknown", l, re.I))]
    return body, errors


def main():
    work = Path(sys.argv[1])
    work.mkdir(parents=True, exist_ok=True)
    wad = Path(sys.argv[2])
    exe = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(r"D:\dev\DoomDaggerfall-build\uzdoom\Release\uzdoom.exe")
    mod = work / "doomerfall.pk3"
    subprocess.run([sys.executable, str(REPO / "scripts/doomerfall/build_pk3.py"), str(mod)], check=True, stdout=subprocess.DEVNULL)
    harness = work / "mlharness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", "version \"4.10\"\n" + HARNESS)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "MaplootHarness" }\n')
    table = re.findall(r'\(LootKind\.\w+, "(\w+)", "(\w*)"', (REPO / "tools/dungeon_converter/LootTable.g.cs").read_text())
    ls = lumps(wad)
    k = next(i for i, l in enumerate(ls) if l[0] == "TEXTMAP")
    mapname = ls[k - 1][0]
    text = ls[k][1].decode(errors="replace")
    want = Counter()
    for m in re.finditer(r"type = 31656; arg0 = (\d+);|type = 31656; skill1", text):
        want[table[int(m[1]) if m[1] else 0][0].lower()] += 1
    ok = True
    for name, files, mp in (("e1m1-stock", [mod, harness], "E1M1"), ("e1m1-drla", [*MODS, mod, harness], "E1M1"),
                            ("dungeon-drla", [*MODS, mod, harness, wad], mapname)):
        body, errors = run(work, exe, name, files, mp)
        done = "MLDONE" in body
        print(f"{name}: {'loaded' if done else 'NO MLDONE'}; errors: {errors[:5] if errors else 'none'}")
        ok &= done and not errors
        if name == "dungeon-drla":
            have = Counter(l.split()[1].lower() for l in body.splitlines() if l.startswith("MLITEM "))
            missing = {c: n for c, n in want.items() if have[c] < n}
            print(f"  loot markers {sum(want.values())} ({len(want)} classes); all present: {not missing}; missing {missing}")
            ok &= not missing
    print("RESULT", "pass" if ok else "FAIL")


if __name__ == "__main__":
    main()
