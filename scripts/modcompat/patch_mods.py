"""Make Doomerfall's patched copies of the player's Schism and Walpurgis pk3s, so they load beside DRLA without changing it.

Usage: patch_mods.py [--mods DIR] [--wads DIR] [--out DIR]
  --mods  folder holding the mods (default D:\\dev\\DoomDaggerfall\\GameMods): Schism_097D.pk3, optionally
          Schism_097D_Patch.0.1_Public.pk3, +Walpurgis-JT-1.0-A.pk3, and the DRLA set (read only, to find clashes).
  --wads  folder with DOOM.WAD / DOOM2.WAD, whose sprite names new names must avoid (default ...\\GameResources\\wads).
  --out   output folder (default ../DoomDaggerfall-build/modcompat, outside the repo). Writes schism-dfc.pk3,
          schism-patch-dfc.pk3 (when the patch is present) and walpurgis-dfc.pk3.

The patched copies are made from each player's own mod files and never go into the repository. Recommended load
order, mods first and Doomerfall last: walpurgis-dfc, schism-dfc, schism-patch-dfc, DRLA Arsenal, DRLA Monsters,
DRLA X, Doomerfall's pk3s, modcompat.pk3 (scripts/modcompat/build_pk3.py). See mods/modcompat/README.md for what
each change is for. In short, both mods lose what would change a DRLA game, and keep their weapons:
  - KEYCONF: no player class list, weapon slots or default key binds.
  - MAPINFO: no GameInfo block (player classes, status bar, event handlers, backpack, gib factor) and no skills.
  - MENUDEF: no main, class, episode, skill or options menu, and no default menu style.
  - SBARINFO, the GAMEINFO startup lump and the title map (Walpurgis's TITLEMAP would replace Doom's title) are dropped.
  - Actors: no 'replaces' of classes from outside the mod and no editor numbers, so DRLA's and Doom's items and
    monsters stay as they are. Walpurgis loses Inventory.RestrictedTo, so DoomerfallPlayer can hold its weapons.
  - Class names both Schism and Walpurgis define are renamed in Walpurgis (DFCW_<name>), so Schism's spells keep theirs.
  - Sprite names whose art differs from DRLA's (both mods) or Schism's (Walpurgis) are renamed, so every mod draws its
    own art in any load order.
  - Lumps (graphics, flats, sound files, fonts), TEXTURES entries, brightmaps, lights and models on names stock Doom or
    DRLA have are left out, and SNDINFO lines for their sound names; Walpurgis also loses lumps Schism has. TERRAIN and
    ANIMDEFS are dropped. A final check fails the run if anything still overrides a stock or DRLA lump, sprite or sound.
  - Schism's compiled ACS keeps every script, but its automatic ones (OPEN, ENTER, ...) are made closed scripts.
  - Schism ships Acs/LFSHITEM (the Lifeshield Sphere's scripts) as uncompiled source, which UZDoom rejects as an
    invalid ACS module on every map; it is replaced by the same scripts compiled (lfshitem_acs.py).
  - doomerfall_noencounter.txt lists the mod's classes, which Doomerfall's encounter pool leaves out.
"""
import argparse
import hashlib
import pathlib
import re
import struct
import sys
import zipfile

import lfshitem_acs

REPO = pathlib.Path(__file__).resolve().parents[2]
SCHISM, SCHISM_PATCH, WALP = "Schism_097D.pk3", "Schism_097D_Patch.0.1_Public.pk3", "+Walpurgis-JT-1.0-A.pk3"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
MEDIA = (".png", ".ogg", ".wav", ".flac", ".mp3", ".lmp", ".wad", ".o", ".jpg", ".jpeg", ".tga", ".md3", ".dmd", ".fon1", ".fon2",
         ".mid", ".mus", ".it", ".xm", ".mod", ".s3m", ".obj", ".iqm", ".pcx", ".bmp", ".dat", ".raw", ".voc", ".spr")
MEDIA_DIRS = ("sprites/", "sounds/", "music/", "graphics/", "textures/", "patches/", "flats/", "models/", "hires/", "maps/",
              "brightmaps/", "fonts/", "acs/", "voxels/", "colormaps/")
CLASS = re.compile(r"(?im)^[ \t]*(?:actor|class)[ \t]+([A-Za-z_]\w*)(?=\s*(?:[:{]|replaces\b|\d|native\b|abstract\b|//|/\*|$))")
HEADER_REPLACES = re.compile(r"(?im)^([ \t]*(?:actor|class)[ \t]+\w+(?:[ \t]*:[ \t]*\w+)?)[ \t]+replaces[ \t]+(\w+)")
HEADER_EDNUM = re.compile(r"(?im)^([ \t]*actor[ \t]+\w+(?:[ \t]*:[ \t]*\w+)?(?:[ \t]+replaces[ \t]+\w+)?)[ \t]+\d+\b")
RESTRICTED = re.compile(r"(?i)Inventory\.RestrictedTo[ \t]+[^\r\n}]*")
KEYCONF_DROP = re.compile(r"(?im)^[ \t]*(clearplayerclasses|addplayerclass|setslot|addslotdefault|addslot|clearslots|weaponsection|defaultbind)\b.*$")
MENU_DROP = r'(?:listmenu|optionmenu)\s+"?(?:mainmenu|playerclassmenu|episodemenu|skillmenu|optionsmenu)"?|defaultlistmenu|defaultoptionmenu'
SPRITE_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
FRAME_NAME = re.compile(r"^[A-Z0-9_\-]{4}[A-Z\[\]\\^][0-9A-G](?:[A-Z\[\]\\^][0-9A-G])?$")  # sprite frame lump names
BY_PATH = ("sprites/", "acs/", "maps/", "filter/", "brightmaps/", "models/")  # not checked against stock lump names
# The engine's own Heretic, Hexen, Strife and Chex classes. Their sprites are missing in a Doom game, so the encounter
# pool skips them; the mods ship some of those sprites (Demon1, FireDemon, HereticImp...), so they are listed too.
ENGINE_OTHER = {m.group(1).lower() for d in ("heretic", "hexen", "strife", "raven", "chex")
                for f in (REPO / "UZDoom" / "wadsrc" / "static" / "zscript" / "actors" / d).rglob("*.zs")
                for m in re.finditer(r"(?im)^[ \t]*class[ \t]+(\w+)", f.read_text(errors="replace"))}
# Every engine class, lower case; main() adds both mods' classes. A quoted name in this set is never a sprite rename.
CLASS_NAMES = {m.group(1).lower() for f in (REPO / "UZDoom" / "wadsrc" / "static" / "zscript").rglob("*.zs")
               for m in re.finditer(r"(?im)^[ \t]*class[ \t]+(\w+)", f.read_text(errors="replace"))}


def short(name):
    return name.rsplit("/", 1)[-1].split(".")[0][:8].upper()


def is_text(name, data):
    low = name.lower()
    if low.startswith(MEDIA_DIRS) or low.startswith("filter/") and "/maps/" in low or low.endswith(MEDIA) or low.endswith("/"):
        return False
    return b"\0" not in data[:4096]


def actor_file(name, text):
    low = name.lower()
    return any(k in low for k in ("decorate", "zscript", "actors/", ".dec", ".zs", ".zc")) or bool(CLASS.search(text))


def mapinfo_file(name):
    base = name.lower().rsplit("/", 1)[-1].split(".")[0]
    return base in ("mapinfo", "zmapinfo") and not name.lower().startswith("filter/")


def remove_blocks(text, head, keep=None):
    """Removes top-level 'head ... { ... }' blocks (head is a regex; keep(match) True spares one). Skips comments and strings."""
    head_re = re.compile(r"(?i)(?<![\w.])(?:%s)" % head)
    out, i, n, depth = [], 0, len(text), 0
    keep_from = 0
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            j = text.find("\n", i); i = n if j < 0 else j; continue
        if text.startswith("/*", i):
            j = text.find("*/", i + 2); i = n if j < 0 else j + 2; continue
        if c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            i = j + 1; continue
        if c == "{": depth += 1
        elif c == "}": depth = max(0, depth - 1)
        elif depth == 0:
            m = head_re.match(text, i)
            if m:
                brace = text.find("{", m.end())
                between = text[m.end():brace] if brace >= 0 else ""
                if brace >= 0 and between.strip() == "" and not (keep and keep(m)):
                    j, d = brace, 0
                    while j < n:
                        ch = text[j]
                        if text.startswith("//", j):
                            k = text.find("\n", j); j = n if k < 0 else k; continue
                        if text.startswith("/*", j):
                            k = text.find("*/", j + 2); j = n if k < 0 else k + 2; continue
                        if ch == '"':
                            k = j + 1
                            while k < n and text[k] != '"':
                                k += 2 if text[k] == "\\" else 1
                            j = k + 1; continue
                        if ch == "{": d += 1
                        elif ch == "}":
                            d -= 1
                            if d == 0: break
                        j += 1
                    out.append(text[keep_from:i]); out.append("// (removed by Doomerfall's mod patcher)\n")
                    i = keep_from = j + 1
                    continue
        i += 1
    out.append(text[keep_from:])
    return "".join(out)


def remove_lines(text, word):
    return re.sub(r"(?im)^[ \t]*%s[ \t]*(//[^\r\n]*)?(?=\r?$)" % word, "// (removed by Doomerfall's mod patcher)", text)


def read_group(paths):
    """[(path, [(name, info, data)])] and the classes the group defines (lower case)."""
    group, classes = [], set()
    for p in paths:
        z = zipfile.ZipFile(p)
        entries = [(i.filename, i, z.read(i)) for i in z.infolist() if not i.is_dir()]
        group.append((p, entries))
        for name, _, data in entries:
            if is_text(name, data):
                text = data.decode("latin-1")
                if actor_file(name, text):
                    classes.update(m.group(1).lower() for m in CLASS.finditer(text))
    return group, classes


def sprites_of(paths):
    """{prefix: {lump: md5}} for the sprites in these pk3s or wads."""
    out = {}
    for p in paths:
        if p.suffix.lower() == ".wad":
            data = p.read_bytes()
            count, ofs = struct.unpack_from("<4xII", data)
            inside = False
            for k in range(count):
                pos, size, raw = struct.unpack_from("<II8s", data, ofs + 16 * k)
                name = raw.split(b"\0")[0].decode("latin-1").upper()
                if name in ("S_START", "SS_START"): inside = True
                elif name in ("S_END", "SS_END"): inside = False
                elif inside and size:
                    out.setdefault(name[:4], {})[name] = hashlib.md5(data[pos:pos + size]).hexdigest()
            continue
        z = zipfile.ZipFile(p)
        for n in z.namelist():
            if n.lower().startswith("sprites/") and not n.endswith("/"):
                s = short(n)
                h, seen = hashlib.md5(z.read(n)).hexdigest(), out.setdefault(s[:4], {}).get(s)
                out[s[:4]][s] = h if not seen or h in seen.split("|") else "|".join(sorted(set(seen.split("|")) | {h}))  # copies in two folders
    return out


def clashes(mine, theirs):
    """Prefixes where a lump both define has different art."""
    return sorted(p for p in set(mine) & set(theirs) if any(mine[p][s] != theirs[p][s] for s in set(mine[p]) & set(theirs[p])))


def new_prefixes(old, lead, used):
    names, pool = {}, (lead + a + b for a in SPRITE_CHARS for b in SPRITE_CHARS)
    for p in old:
        names[p] = next(x for x in pool if x not in used)
    return names


def sprite_subs(renames):
    """Text rewrites for renamed sprite prefixes: state lines, full lump names, quoted prefixes, GLDEFS/MODELDEF frames."""
    if not renames: return []
    alt = "|".join(sorted(renames, key=len, reverse=True))
    frame = r'[A-Z\[\]\\^#]'
    return [
        re.compile(r'(?i)(?<![\w"/.$])(%s)(?=[ \t]+"?%s+"?[ \t]+(?:-?\d|random|\())' % (alt, frame)),
        re.compile(r"(?i)(?<![\w])(%s)(?=%s[0-9](?:%s[0-9])?(?![\w]))" % (alt, r"[A-Z\[\]\\^0-9]", r"[A-Z\[\]\\^0-9]")),
        re.compile(r'(?<=")(%s)(?=")' % alt.upper()),  # upper case only, and never a class name (see _apply_sprites)
        re.compile(r"(?i)(?<=\bframe)(?:index)?([ \t]+\"?)(%s)(?=[\s\"A-Z])" % alt),
    ]


def apply_sprites(text, subs, renames):
    if not subs: return text
    # File paths ("brightmaps/doom/ARMRA0.png", any quoted text with a '/') are left alone: only files under sprites/
    # are renamed, so a rewritten path would point at nothing.
    paths = []
    def hide(m):
        paths.append(m.group(0)); return "\x01%d\x01" % (len(paths) - 1)
    text = re.sub(r'"[^"\r\n]*/[^"\r\n]*"|(?<![\w"])[\w.\-]+(?:/[\w.\-]+)+\.[A-Za-z0-9]{2,4}\b', hide, text)
    text = _apply_sprites(text, subs, renames)
    return re.sub(r"\x01(\d+)\x01", lambda m: paths[int(m.group(1))], text)


def _apply_sprites(text, subs, renames):
    up = {k.upper(): v for k, v in renames.items()}
    for k, rx in enumerate(subs):
        if k == 3:
            text = rx.sub(lambda m: m.group(0)[:len(m.group(0)) - len(m.group(2))] + up[m.group(2).upper()], text)
        elif k == 2:  # "CLIP" may be a sprite or the Clip class: a class name stays
            text = rx.sub(lambda m: m.group(0) if m.group(1).lower() in CLASS_NAMES else up[m.group(1).upper()], text)
        else:
            text = rx.sub(lambda m: up[m.group(1).upper()], text)
    return text


def silence_acs(data):
    """Compiled ACS library with every automatic script (OPEN, ENTER, RESPAWN, DEATH, DISCONNECT, ...) made closed,
    so nothing runs unless a weapon or key calls it. Script numbers, names and code are unchanged."""
    d = bytearray(data)
    end = len(d)
    if d[:4] == b"ACS\0":
        p = struct.unpack_from("<I", d, 4)[0]
        if bytes(d[p - 4:p]) not in (b"ACSE", b"ACSe"): return bytes(d), 0
        kind, i, end = bytes(d[p - 4:p]), struct.unpack_from("<I", d, p - 8)[0], p - 8
    elif d[:4] in (b"ACSE", b"ACSe"):
        kind, i = bytes(d[:4]), struct.unpack_from("<I", d, 4)[0]
    else:
        return bytes(d), 0
    changed = 0
    while i + 8 <= end:
        cid, size = bytes(d[i:i + 4]), struct.unpack_from("<I", d, i + 4)[0]
        if cid == b"SPTR":
            ent = 12 if kind == b"ACSE" else 8
            for j in range(size // ent):
                at = i + 8 + j * ent + 2
                if ent == 8 and d[at]: d[at] = 0; changed += 1
                elif ent == 12 and struct.unpack_from("<H", d, at)[0]: struct.pack_into("<H", d, at, 0); changed += 1
        i += 8 + size
    return bytes(d), changed


SND_KEYS = ("$alias", "$random", "$limit", "$volume", "$pitchshift", "$attenuation", "$rolloff", "$singular", "$pitchset")


def sound_name(line):
    """The logical sound a SNDINFO line defines or changes, lower case, or None."""
    t = line.split("//")[0].split()
    if not t or t[0] in ("{", "}"): return None
    if t[0].startswith("$"):
        return t[1].lower() if t[0].lower() in SND_KEYS and len(t) > 1 else None
    return t[0].lower()


def strip_sounds(text, stock):
    """Drops SNDINFO lines (and $random blocks) for sounds that stock Doom or DRLA define, so theirs play in any order."""
    out, skip, n = [], False, 0
    for line in text.splitlines(True):
        if skip:
            if "}" in line: skip = False
            continue
        s = sound_name(line)
        if s and s in stock:
            n += 1
            skip = "{" in line and "}" not in line
            continue
        out.append(line)
    return "".join(out), n


def patch_group(group, classes, out_names, *, walp, renames_cls, renames_spr, stats, stock_lumps, stock_sounds):
    subs = sprite_subs(renames_spr)
    tex_head = r'(?:sprite|graphic|texture|walltexture|flat|patch)\s+"?([^",\s]+)"?\s*,\s*-?\d+\s*,\s*-?\d+[^{\n]*'
    keep_tex = lambda m: short(m.group(1)) not in stock_lumps or short(m.group(1))[:4] in {k.upper() for k in renames_spr}
    keep_cls = lambda m: m.group(1).lower() in classes
    cls_rx = re.compile(r"(?i)\b(%s)\b" % "|".join(map(re.escape, sorted(renames_cls, key=len, reverse=True)))) if renames_cls else None
    up_spr = {k.upper(): v for k, v in renames_spr.items()}
    for (src, entries), out in zip(group, out_names):
        own = set()  # the classes this pk3 defines, for its encounter list
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            for name, info, data in entries:
                low, base = name.lower(), name.lower().rsplit("/", 1)[-1].split(".")[0]
                if base in ("sbarinfo", "gameinfo") and "/" not in name or low.startswith("maps/titlema") or base in ("terrain", "animdefs"):
                    stats["dropped"].append(name); continue
                if low.startswith("sprites/") and short(name)[:4] in up_spr and not FRAME_NAME.match(short(name)):
                    # Not a sprite frame (an icon like ARTIHRAD, used by full name): keep the name, unless stock has it.
                    if short(name) in stock_lumps: stats["stock_lumps"] += 1; continue
                    z.writestr(info, data, zipfile.ZIP_STORED); continue
                if low.startswith("sprites/") and short(name)[:4] in up_spr:
                    s = short(name)
                    folder, file = name.rsplit("/", 1)
                    z.writestr(folder + "/" + up_spr[s[:4]] + file[4:], data, zipfile.ZIP_STORED)
                    stats["sprites"] += 1; continue
                # brightmaps/ and models/ files are reached by path, never by lump name, so they cannot override anything.
                media = not low.startswith(BY_PATH) and not is_text(name, data)
                if media and short(name) in stock_lumps or low.startswith(("fonts/", "hires/")) and short(name) in stock_lumps:
                    stats["stock_lumps"] += 1; continue  # a stock Doom or DRLA graphic, flat, sound or font: theirs wins
                if low == "acs/lfshitem" and lfshitem_acs.matches(data):
                    data = lfshitem_acs.build(); stats["acs_compiled"] += 1  # Schism ships it uncompiled
                if low.startswith("acs/") and not is_text(name, data):
                    data, k = silence_acs(data); stats["acs_auto_off"] += k
                if not is_text(name, data):
                    z.writestr(info, data, zipfile.ZIP_STORED if low.endswith(MEDIA) or low.startswith(MEDIA_DIRS) else zipfile.ZIP_DEFLATED)
                    continue
                text = new = data.decode("latin-1")
                if base == "keyconf":
                    new = KEYCONF_DROP.sub(lambda m: "// (removed by Doomerfall's mod patcher) " + m.group(0).strip(), new)
                elif mapinfo_file(name):
                    new = remove_blocks(new, r'gameinfo\b|skill\s+\w+|map\s+titlemap\b(?:\s+lookup)?(?:\s+"[^"\n]*")?')
                    new = remove_lines(new, "clearskills")
                elif base == "menudef":
                    new = remove_blocks(new, MENU_DROP)
                elif base in ("gldefs", "doomdefs", "doommonsters", "doomwalls") or low.startswith("glstuff/"):
                    new = remove_blocks(new, r'object\s+"?(\w+)"?', keep_cls)  # lights on stock or DRLA actors
                    new = remove_blocks(new, r'brightmap\s+(?:sprite|texture|flat)\s+"?([^"\s{]+)"?', keep_tex)
                elif base == "modeldef" or base.startswith("modeldef"):
                    new = remove_blocks(new, r'model\s+"?(\w+)"?', keep_cls)
                elif base == "decaldef":
                    new = re.sub(r"(?im)^[ \t]*generator[ \t]+(\w+)[^\r\n]*", lambda m: m.group(0) if m.group(1).lower() in classes else "", new)
                elif base == "textures":
                    new = remove_blocks(new, tex_head, keep_tex)
                elif base == "sndinfo":
                    new, k = strip_sounds(new, stock_sounds); stats["sounds"] += k
                if actor_file(name, text) and "language" not in low:
                    own.update(m.group(1).lower() for m in CLASS.finditer(text))

                    def strip_replaces(m):
                        if m.group(2).lower() in classes: return m.group(0)
                        stats["replaces"] += 1
                        return m.group(1)
                    new = HEADER_REPLACES.sub(strip_replaces, new)
                    new, k = HEADER_EDNUM.subn(r"\1", new); stats["ednums"] += k
                    if walp:
                        new, k = RESTRICTED.subn("", new); stats["restricted"] += k
                if cls_rx and "language" not in low:
                    new, k = cls_rx.subn(lambda m: "DFCW_" + m.group(1), new); stats["class_refs"] += k
                new = apply_sprites(new, subs, renames_spr)
                if new != text: stats["files"] += 1
                z.writestr(info, new.encode("latin-1"))
            own = {("dfcw_" + c) if c in renames_cls else c for c in own} | ENGINE_OTHER
            z.writestr("doomerfall_noencounter.txt", "# Classes from " + pathlib.Path(src).name + ", left out of Doomerfall's encounter pool.\n" + "\n".join(sorted(own)) + "\n")
        print("wrote", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mods", type=pathlib.Path, default=pathlib.Path(r"D:\dev\DoomDaggerfall\GameMods"))
    ap.add_argument("--wads", type=pathlib.Path, default=pathlib.Path(r"D:\dev\DoomDaggerfall\GameResources\wads"))
    ap.add_argument("--out", type=pathlib.Path, default=REPO.parent / "DoomDaggerfall-build" / "modcompat")
    a = ap.parse_args()
    need = [a.mods / SCHISM, a.mods / WALP] + [a.mods / f for f in DRLA]
    missing = [p.name for p in need if not p.exists()]
    if missing: sys.exit("missing in %s: %s" % (a.mods, ", ".join(missing)))
    a.out.mkdir(parents=True, exist_ok=True)
    schism_files = [a.mods / SCHISM] + ([a.mods / SCHISM_PATCH] if (a.mods / SCHISM_PATCH).exists() else [])

    print("reading sprites")
    drla_spr, schism_spr, walp_spr = sprites_of([a.mods / f for f in DRLA]), sprites_of(schism_files), sprites_of([a.mods / WALP])
    used = set()
    for p in list(a.mods.glob("*.pk3")) + list(a.wads.glob("DOOM*.WAD")) + [REPO / "mods" / "doomerfall" / "src"]:
        if p.is_dir():
            used |= {short(str(f))[:4] for f in p.rglob("*") if "sprites" in f.parts}
        else:
            used |= set(sprites_of([p]))
    # What a DRLA game shows: the IWADs' sprites, with DRLA's on top. Any mod sprite that differs from it is renamed.
    iwads = [p for p in (a.wads / "DOOM.WAD", a.wads / "DOOM2.WAD") if p.exists()]
    stock_spr = {}
    for src in [sprites_of([w]) for w in iwads] + [drla_spr]:
        for p, lumps in src.items(): stock_spr.setdefault(p, {}).update(lumps)
    stock_lumps, stock_sounds = stock_names(iwads, [a.mods / f for f in DRLA])
    schism_clash = sorted(set().union(*(clashes(sprites_of([f]), stock_spr) for f in schism_files)))  # per file: each copy must be clean
    walp_clash = sorted(set(clashes(walp_spr, stock_spr)) | set(clashes(walp_spr, schism_spr)))
    schism_new = new_prefixes(schism_clash, "ZS", used)
    used |= set(schism_new.values())
    walp_new = new_prefixes(walp_clash, "ZW", used)
    print("sprite prefixes renamed: Schism", len(schism_new), "Walpurgis", len(walp_new))

    print("reading actors")
    schism, schism_cls = read_group(schism_files)
    walp, walp_cls = read_group([a.mods / WALP])
    shared = sorted(schism_cls & walp_cls)
    CLASS_NAMES.update(schism_cls, walp_cls)
    print("class names both define (renamed in Walpurgis):", shared)
    # Where Schism and Walpurgis share a graphic, flat, sound file or font (not sprites, which are renamed), Schism's
    # wins (owner): Walpurgis's copy is left out, so the load order does not matter.
    schism_media = {short(n) for _, entries in schism for n, _, d in entries
                    if not n.lower().startswith(BY_PATH) and not is_text(n, d)} - {""}

    for label, group, cls, outs, is_walp, rcls, rspr, lumps in (
            ("Schism", schism, schism_cls, [a.out / "schism-dfc.pk3", a.out / "schism-patch-dfc.pk3"][:len(schism_files)], False, set(), schism_new, stock_lumps),
            ("Walpurgis", walp, walp_cls, [a.out / "walpurgis-dfc.pk3"], True, set(shared), walp_new, stock_lumps | schism_media)):
        stats = {"dropped": [], "sprites": 0, "replaces": 0, "ednums": 0, "restricted": 0, "class_refs": 0, "files": 0,
                 "stock_lumps": 0, "acs_auto_off": 0, "acs_compiled": 0, "sounds": 0}
        patch_group(group, cls, outs, walp=is_walp, renames_cls=rcls, renames_spr=rspr, stats=stats, stock_lumps=lumps, stock_sounds=stock_sounds)
        print(" ", label, stats)
    bad = verify([a.out / n for n in ("walpurgis-dfc.pk3", "schism-dfc.pk3", "schism-patch-dfc.pk3")], stock_spr, stock_lumps, stock_sounds)
    print("check: stock Doom or DRLA lumps, sprites or sounds still overridden:", len(bad))
    for b in bad[:20]: print("   ", b)
    if bad: sys.exit(1)


def stock_names(iwads, drla):
    """Lump and texture names (upper case) and logical sound names (lower case) a DRLA game already has."""
    lumps, sounds = set(), set()
    for w in iwads:
        data = w.read_bytes()
        count, ofs = struct.unpack_from("<4xII", data)
        for k in range(count):
            pos, size, raw = struct.unpack_from("<II8s", data, ofs + 16 * k)
            name = raw.split(b"\0")[0].decode("latin-1").upper()
            lumps.add(name)
            if name in ("TEXTURE1", "TEXTURE2"):
                n = struct.unpack_from("<I", data, pos)[0]
                for t in range(n):
                    o = struct.unpack_from("<I", data, pos + 4 + 4 * t)[0]
                    lumps.add(data[pos + o:pos + o + 8].split(b"\0")[0].decode("latin-1").upper())
    texts = [p.read_text(errors="replace") for p in (REPO / "UZDoom" / "wadsrc" / "static").rglob("sndinfo*.txt")]
    for p in drla:
        z = zipfile.ZipFile(p)
        for n in z.namelist():
            data = z.read(n) if not n.endswith("/") else b""
            if n.lower().rsplit("/", 1)[-1].split(".")[0] == "sndinfo":
                texts.append(data.decode("latin-1"))
            elif data and not n.lower().startswith(("sprites/", "acs/", "maps/")) and not is_text(n, data):
                lumps.add(short(n))
    for t in texts:
        for line in t.splitlines():
            s = sound_name(line)
            if s and not line.split()[0].lower().startswith(("$limit", "$volume", "$pitch", "$atten", "$rolloff", "$singular")): sounds.add(s)
    lumps -= {"", "S_START", "S_END", "F_START", "F_END", "P_START", "P_END", "SS_START", "SS_END", "FF_START", "FF_END"}
    return lumps, sounds


def verify(outs, stock_spr, stock_lumps, stock_sounds):
    """Every way a patched copy could still change what a DRLA game shows or plays. Empty when none."""
    bad = []
    for o in [p for p in outs if p.exists()]:
        z = zipfile.ZipFile(o)
        for n in z.namelist():
            if n.endswith("/"): continue
            low, s, data = n.lower(), short(n), z.read(n)
            base = low.rsplit("/", 1)[-1].split(".")[0]
            if low.startswith("sprites/"):
                if s in stock_spr.get(s[:4], {}) and stock_spr[s[:4]][s] != hashlib.md5(data).hexdigest(): bad.append(f"{o.name}: sprite {n}")
            elif not low.startswith(BY_PATH) and not is_text(n, data):
                if s in stock_lumps: bad.append(f"{o.name}: lump {n}")
            elif base == "sndinfo":
                bad += [f"{o.name}: sound {sound_name(l)} in {n}" for l in data.decode("latin-1").splitlines() if sound_name(l) in stock_sounds]
            elif base in ("terrain", "animdefs"):
                bad.append(f"{o.name}: {n}")
            if low.startswith("acs/") and not is_text(n, data) and silence_acs(data)[1]:
                bad.append(f"{o.name}: automatic ACS scripts in {n}")
    return bad


if __name__ == "__main__":
    main()
