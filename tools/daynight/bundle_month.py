"""Copies a bundled save (.zds with a doomerfall/daggerfall half) with the Daggerfall clock moved to another month.

usage: bundle_month.py SOURCE.zds TARGET.zds MONTH

Keeps the day and hour (whole 30-day months, as firstseason_flow.py --month). Test tool only: used to get a summer
bundle from a winter one, because a summer plain load meets a courier popup that refuses -dfsavetest's save.
"""
import json
import sys
import zipfile

MONTH_SECONDS = 30 * 24 * 3600


def main():
    source, target, month = sys.argv[1], sys.argv[2], int(sys.argv[3])
    with zipfile.ZipFile(source) as zin, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "doomerfall/daggerfall/SaveData.txt":
                save = json.loads(data)
                t = save["dateAndTime"]["gameTime"]
                t += (month - (t // MONTH_SECONDS) % 12) * MONTH_SECONDS
                save["dateAndTime"]["gameTime"] = t
                data = json.dumps(save, indent=4).encode()
                print(f"month {(t // MONTH_SECONDS) % 12}, hour {(t // 3600) % 24}")
            zout.writestr(info, data)


if __name__ == "__main__":
    main()
