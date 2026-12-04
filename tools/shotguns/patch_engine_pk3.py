"""Copy an engine pk3 with some files replaced from UZDoom/wadsrc/static: a quick stand-in for a full rebuild when only
engine zscript changed (the real build zips wadsrc/static the same way).

usage: python tools/shotguns/patch_engine_pk3.py <uzdoom.pk3 in> <uzdoom.pk3 out> <path under wadsrc/static> ...
"""
import sys, zipfile
from pathlib import Path

STATIC = Path(__file__).resolve().parents[2] / "UZDoom" / "wadsrc" / "static"


def main():
    src, dst, names = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
    tmp = dst.with_suffix(".tmp")
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        have = {i.filename.lower(): i.filename for i in zin.infolist()}
        for n in names:
            if n.lower() not in have:
                sys.exit(f"{n} is not in {src}")
        swap = {have[n.lower()] for n in names}
        for info in zin.infolist():
            data = (STATIC / info.filename).read_bytes() if info.filename in swap else zin.read(info)
            zout.writestr(info, data, zipfile.ZIP_DEFLATED)
    tmp.replace(dst)
    print(f"{dst}: replaced {len(swap)} files")


if __name__ == "__main__":
    main()
