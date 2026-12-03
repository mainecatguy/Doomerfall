"""Mockup of the hotkey row (card hud 02) in the whole HUD at 1920x1080.

Composites the proposed row onto a real 1920x1080 HUD screenshot. Everything drawn comes from the game data at run
time: the slot tile is cut from Daggerfall's inventory picture as the hotkey menu cuts it (DoomerfallHotkeyPopup.cs),
the numbers are Doom's small font (STCFN*), the items are DRLA pickup sprites.

python tools/hud_hotkeys/mockup.py <hud screenshot.png> <out.png>
"""
import struct
import sys
from pathlib import Path

from PIL import Image

ARENA2 = Path(r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2")
DOOM_WAD = Path(r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD")
DRLA = Path(r"D:\dev\DoomDaggerfall\GameMods\ExtractedData\DoomRL_Arsenal_1.1.5\sprites\weapons\normal")

# Layout, in pixels of a 1920x1080 screen (the HUD's design space). The weapon picture's box starts at x 1165
# (DoomerfallHud.zs DrawWeapon) and the vital numbers end at 450, so the row sits in that gap, inside the card's
# x 458-1294, y 954-1058.
SLOT_W, SLOT_H = 64, 49          # Daggerfall's 50x38 item slot at 1.28x
GAP = 6
ROW_LEFT = 464
TILE_TOP = 1003
NUMBER_Y = 985                   # centre line of the number above each tile
FONT_SCALE = 3                   # the HUD's whole-step font scale at 1080 lines
TILE_ALPHA = 0.7                 # see-through backing

# 1..9, 0. None = no binding on any of that number's squares. HAND marks the item now in hand.
ITEMS = ["pistol/PISGX0", "shotgun/PKSGX0", "battlerifle/UACRX0", "combatshotgun/CSHOX0", "chaingun/PKCGX0",
         "rocketlauncher/RLAUX0", "plasmarifle/PLSRX0", None, "BFG9000/BFGGX0", None]
HAND = 2


def read_img(name):
    data = (ARENA2 / name).read_bytes()
    assert len(data) == 64000, name
    pal = (ARENA2 / "ART_PAL.COL").read_bytes()[8:]
    im = Image.frombytes("P", (320, 200), data)
    im.putpalette(pal)
    return im.convert("RGBA")


def wad_lumps():
    data = DOOM_WAD.read_bytes()
    count, offset = struct.unpack_from("<ii", data, 4)
    lumps = {}
    for i in range(count):
        pos, size, name = struct.unpack_from("<ii8s", data, offset + i * 16)
        lumps.setdefault(name.rstrip(b"\0").decode(), data[pos:pos + size])
    return lumps


def doom_patch(lump, playpal):
    w, h, _, _ = struct.unpack_from("<hhhh", lump, 0)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for x in range(w):
        pos = struct.unpack_from("<i", lump, 8 + x * 4)[0]
        while lump[pos] != 0xFF:
            top, length = lump[pos], lump[pos + 1]
            for i in range(length):
                c = lump[pos + 3 + i] * 3
                px[x, top + i] = (playpal[c], playpal[c + 1], playpal[c + 2], 255)
            pos += length + 4
    return im


def tint(glyph, colour):
    """Doom's text colours map the font's brightness onto a colour ramp; a brightness multiply is close enough here."""
    r, g, b = colour
    out = glyph.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            pr, pg, pb, a = px[x, y]
            if a:
                v = max(pr, pg, pb) / 255
                px[x, y] = (int(r * v), int(g * v), int(b * v), a)
    return out


def main(shot, out):
    hud = Image.open(shot).convert("RGBA")
    assert hud.size == (1920, 1080), hud.size

    slot_rect = (172, 48, 172 + 50, 48 + 38)          # first slot of the player's item list (DoomerfallHotkeyPopup.cs)
    tile = read_img("INVE00I0.IMG").crop(slot_rect).resize((SLOT_W, SLOT_H), Image.NEAREST)
    gold = read_img("INVE01I0.IMG").crop(slot_rect).resize((SLOT_W, SLOT_H), Image.NEAREST)
    for t in (tile, gold):
        t.putalpha(int(255 * TILE_ALPHA))

    lumps = wad_lumps()
    playpal = lumps["PLAYPAL"][:768]
    digits = {d: doom_patch(lumps["STCFN%03d" % (48 + d)], playpal) for d in range(10)}

    layer = Image.new("RGBA", hud.size, (0, 0, 0, 0))
    for i, item in enumerate(ITEMS):
        x = ROW_LEFT + i * (SLOT_W + GAP)
        in_hand = i == HAND
        layer.alpha_composite(gold if in_hand else tile, (x, TILE_TOP))
        if item:
            art = Image.open(DRLA / (item + ".png")).convert("RGBA")
            art = art.crop(art.getbbox())
            fit = min((SLOT_W - 6) / art.width, (SLOT_H - 6) / art.height)
            art = art.resize((max(1, round(art.width * fit)), max(1, round(art.height * fit))), Image.NEAREST)
            layer.alpha_composite(art, (x + (SLOT_W - art.width) // 2, TILE_TOP + (SLOT_H - art.height) // 2))
        number = (i + 1) % 10
        glyph = digits[number]
        glyph = tint(glyph, (255, 200, 60) if in_hand else (230, 230, 230))
        glyph = glyph.resize((glyph.width * FONT_SCALE, glyph.height * FONT_SCALE), Image.NEAREST)
        layer.alpha_composite(glyph, (x + (SLOT_W - glyph.width) // 2, NUMBER_Y - glyph.height // 2))
    # A number with no binding keeps its tile and number, with no item in it (card: "stays blank").
    hud.alpha_composite(layer)
    hud.convert("RGB").save(out)

    # A 2x close-up of the bottom of the screen, for judging the row's pixels.
    hud.crop((0, 900, 1920, 1080)).resize((3840, 360), Image.NEAREST).convert("RGB").save(
        str(Path(out).with_name(Path(out).stem + "-zoom.png")))
    right = ROW_LEFT + len(ITEMS) * SLOT_W + (len(ITEMS) - 1) * GAP
    print(f"row x {ROW_LEFT}-{right}, y {NUMBER_Y - 7 * FONT_SCALE // 2}-{TILE_TOP + SLOT_H}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
