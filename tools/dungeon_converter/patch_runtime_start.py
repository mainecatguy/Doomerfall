"""Test helper: copy an installed ddruntime.pk3 with this checkout's player start placement (door_objects.zs
DFStartPlace and its one-line hook in DFDoorHandler.WorldLoaded) added to it.

Usage: python patch_runtime_start.py <installed ddruntime.pk3> <output pk3>
The converter copies door_objects.zs verbatim into the package's zscript, so a change to it otherwise needs a full data
rebuild. Installed copies differ slightly between builds, so only the hook line and the new class are put in.
"""
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
GUARD = "if (e.IsSaveGame || e.IsReopen || !DFDungeonData.OnDungeonMap()) return;\n"
HOOK = "\t\tDFStartPlace.Place();\n"
source = (HERE / "door_objects.zs").read_text(encoding="utf-8").replace("\r\n", "\n")
placer = source[source.index("// [Doomerfall] The player's start on a converted dungeon."):]
done = 0
with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename.lower().endswith((".zs", ".txt", ".zsc")) and b"class DFDoorHandler" in data:
            text = data.decode("utf-8").replace("\r\n", "\n")
            at = text.find(GUARD)
            while at >= 0 and "DFDOORS" not in text[at:at + 200]:  # the door handler's guard, not the action handler's
                at = text.find(GUARD, at + 1)
            if "class DFStartPlace" not in text and at >= 0:
                at += len(GUARD)
                text = text[:at] + HOOK + text[at:] + "\n" + placer
                done += 1
            data = text.encode("utf-8")
        zout.writestr(item, data)
print(f"patched {done} script lump(s)")
sys.exit(0 if done else 1)
