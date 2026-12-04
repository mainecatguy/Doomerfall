"""Loads one converted map in UZDoom, stands at a spot, takes a screenshot and times frames (test only).

Usage: python exact_view.py <map.wad> <out dir> <x> <y> <z> <yaw> [--frames 300]
Runs through quiet_run (private desktop, minimized), so frame times are minimized-window times, not real performance.
Prints: map started, errors, DFXFRAME line, screenshot path and whether it is blank. See work/notes/20261202-225844.md.
"""
import argparse
import os
import subprocess
import sys
import zlib
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
UZDOOM = r"D:\dev\DoomDaggerfall-build\uzdoom\Release\uzdoom.exe"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"


def png_spread(path):
    """Distinct grey levels in a PNG (8-bit RGB/RGBA, any filter): 1 means blank."""
    data = open(path, "rb").read()
    pos, idat, w, h, ctype = 8, b"", 0, 0, 2
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            w, h, _, ctype = struct.unpack(">IIBB", body[:10])
        elif kind == b"IDAT":
            idat += body
        pos += 12 + n
    raw = zlib.decompress(idat)
    bpp = {2: 3, 6: 4, 0: 1}.get(ctype, 3)
    stride = w * bpp
    levels, prev = set(), bytearray(stride)
    for y in range(h):
        f = raw[y * (stride + 1)]
        line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if f == 1: line[i] = (line[i] + a) & 255
            elif f == 2: line[i] = (line[i] + b) & 255
            elif f == 3: line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        for i in range(0, stride, bpp * 7):
            levels.add(line[i] // 8)
    return len(levels), w, h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("wad"); ap.add_argument("out")
    ap.add_argument("x", type=float); ap.add_argument("y", type=float); ap.add_argument("z", type=float); ap.add_argument("yaw", type=float)
    ap.add_argument("--frames", type=int, default=300)
    ap.add_argument("--map", default="MAP01")  # building interiors use their own map name (DDS....)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    shot = os.path.join(out, "view.png")
    for p in (shot, os.path.join(out, "view.log")):
        if os.path.exists(p):
            os.remove(p)
    with open(os.path.join(out, "view.cfg"), "w", newline="\n") as f:
        f.write(f'wait 35; netevent dfxwalk; wait 90; netevent dfxyaw {a.yaw:.0f}; netevent dfxat {a.x:.0f} {a.y:.0f} {a.z:.0f}; wait 70; screenshot "{shot.replace(chr(92), "/")}"; '
                f'wait 525; quit\n')
    with open(os.path.join(out, "view.ini"), "w", newline="\n") as f:
        f.write("[GlobalSettings]\nqueryiwad=false\nvid_fullscreen=false\nwin_maximized=false\n")
    cmd = [sys.executable, QUIET, "--timeout", "45", "--cwd", out, "--", UZDOOM, "-iwad", IWAD, "-file", os.path.abspath(a.wad),
           os.path.join(HERE, "exact_view"), "-config", os.path.join(out, "view.ini"), "-nomonsters", "-skill", "3", "-stdout",
           "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+screenblocks", "12",
           "+crosshair", "0", "+screenshot_type", "png", "+show_messages", "0", "+logfile", "view.log", "+map", a.map, "+exec", "view.cfg"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    log = open(os.path.join(out, "view.log"), errors="replace").read() if os.path.exists(os.path.join(out, "view.log")) else res.stdout
    lines = log.splitlines()
    started = any(l.strip().startswith(a.map) for l in lines)
    errors = [l for l in lines if ("rror" in l or "FatalError" in l) and "DOOM2" not in l][:6]
    frame = [l for l in lines if "DFXFRAME" in l]
    for l in lines:
        if "DFXWALK" in l:
            print(l.strip())
    print(f"exit {res.returncode}; map started: {started}; errors: {errors or 'none'}")
    print(frame[-1] if frame else "no frame times")
    if os.path.exists(shot):
        spread, w, h = png_spread(shot)
        print(f"screenshot {shot} {w}x{h}, {spread} grey levels ({'BLANK' if spread <= 2 else 'not blank'})")
    else:
        print("no screenshot")


if __name__ == "__main__":
    main()
