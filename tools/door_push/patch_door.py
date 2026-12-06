"""Test helper: copy a ddruntime.pk3 with only class DFDoor replaced by this checkout's (tools/dungeon_converter/door_objects.zs).

    python tools/door_push/patch_door.py <source ddruntime.pk3> <output ddruntime.pk3>

Installed packages can be older than the checkout (a missing DFStartPlace, for one), so only the class this goal
changes is put in; tools/lockpick/patch_runtime_doors.py replaces every door class.
"""
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lockpick"))
from patch_runtime_doors import SOURCE, classes  # noqa: E402

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
new = SOURCE.read_text(encoding="utf-8").replace("\r\n", "\n")
a, b = classes(new)["DFDoor"]
done = 0
with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
    for info in zin.infolist():
        data = zin.read(info.filename)
        if info.filename.lower() == "zscript.zs":
            text = data.decode("utf-8").replace("\r\n", "\n")
            s, e = classes(text)["DFDoor"]
            data = (text[:s] + new[a:b] + text[e:]).encode("utf-8")
            done += 1
        zout.writestr(info, data)
print(f"replaced DFDoor in {done} script lump(s)")
sys.exit(0 if done else 1)
