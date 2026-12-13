"""A contact sheet of anim_shots.py's screenshots, each cropped to the ring at the middle of the screen, in shot order
left to right, top to bottom. Needs only numpy (no PIL): reads and writes 8-bit RGB/RGBA PNGs itself.

    python -I tools/lockpick/contact_sheet.py <shots dir> <out.png> [--cols 8] [--crop 0.36] [--tile 200]
"""
import argparse, os, struct, zlib
import numpy as np


def read_png(path):
    d = open(path, "rb").read()
    pos, idat, w = 8, b"", 0
    while pos < len(d):
        size, kind = struct.unpack_from(">I4s", d, pos)
        body = d[pos + 8:pos + 8 + size]
        if kind == b"IHDR":
            w, h, depth, ctype = struct.unpack_from(">IIBB", body)
            assert depth == 8 and ctype in (2, 6), "only 8-bit RGB/RGBA"
            bpp = 3 if ctype == 2 else 4
        elif kind == b"IDAT":
            idat += body
        pos += 12 + size
    raw = np.frombuffer(zlib.decompress(idat), np.uint8).reshape(h, 1 + w * bpp)
    out = np.zeros((h, w * bpp), np.int32)
    prev = np.zeros(w * bpp, np.int32)
    for y in range(h):
        f, line = raw[y, 0], raw[y, 1:].astype(np.int32)
        if f == 0:
            cur = line
        elif f == 2:
            cur = (line + prev) & 255
        else:
            cur = np.zeros_like(line)
            for x in range(w * bpp):
                a = cur[x - bpp] if x >= bpp else 0
                b = prev[x]
                c = prev[x - bpp] if x >= bpp else 0
                if f == 1:
                    p = a
                elif f == 3:
                    p = (a + b) >> 1
                else:
                    pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                    p = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                cur[x] = (line[x] + p) & 255
        out[y] = cur
        prev = cur
    return out.reshape(h, w, bpp)[:, :, :3].astype(np.uint8)


def write_png(path, img):
    h, w, _ = img.shape
    raw = b"".join(b"\0" + img[y].tobytes() for y in range(h))
    chunk = lambda k, b: struct.pack(">I", len(b)) + k + b + struct.pack(">I", zlib.crc32(k + b) & 0xffffffff)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
                           chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shots")
    ap.add_argument("out")
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--crop", type=float, default=0.36, help="crop square side as a share of the screen height")
    ap.add_argument("--tile", type=int, default=200)
    ap.add_argument("--pick", help="only these shots, 1-based, comma separated")
    a = ap.parse_args()
    files = sorted((f for f in os.listdir(a.shots) if f.endswith(".png")), key=lambda f: os.path.getmtime(os.path.join(a.shots, f)))
    if a.pick:
        files = [files[int(i) - 1] for i in a.pick.split(",")]
    t, gap = a.tile, 4
    rows = (len(files) + a.cols - 1) // a.cols
    sheet = np.full((rows * (t + gap), a.cols * (t + gap), 3), 40, np.uint8)
    for i, f in enumerate(files):
        im = read_png(os.path.join(a.shots, f))
        s = int(im.shape[0] * a.crop)
        cy, cx = im.shape[0] // 2, im.shape[1] // 2
        crop = im[cy - s // 2:cy - s // 2 + s, cx - s // 2:cx - s // 2 + s]
        idx = (np.arange(t) * s // t)
        y, x = (i // a.cols) * (t + gap), (i % a.cols) * (t + gap)
        sheet[y:y + t, x:x + t] = crop[idx][:, idx]
    write_png(a.out, sheet)
    print("sheet", a.out, len(files), "shots:", ", ".join(files[:2]), "...")


if __name__ == "__main__":
    main()
