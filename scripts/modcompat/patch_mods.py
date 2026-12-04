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
  - doomerfall_noencounter.txt lists the mod's classes, which Doomerfall's encounter pool leaves out.
"""
import argparse
import hashlib
import pathlib
import re
import struct
import sys
import zipfile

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


def remove_blocks(text, head):
    """Removes top-level 'head ... { ... }' blocks (head is a regex) and nothing else. Skips comments and strings."""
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
                if brace >= 0 and between.strip() == "":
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
                out.setdefault(s[:4], {})[s] = hashlib.md5(z.read(n)).hexdigest()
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
        re.compile(r'(?i)(?<=")(%s)(?=")' % alt),
        re.compile(r"(?i)(?<=\bframe)(?:index)?([ \t]+\"?)(%s)(?=[\s\"A-Z])" % alt),
    ]


def apply_sprites(text, subs, renames):
    if not subs: return text
    up = {k.upper(): v for k, v in renames.items()}
    for k, rx in enumerate(subs):
        if k == 3:
            text = rx.sub(lambda m: m.group(0)[:len(m.group(0)) - len(m.group(2))] + up[m.group(2).upper()], text)
        else:
            text = rx.sub(lambda m: up[m.group(1).upper()], text)
    return text


def patch_group(group, classes, out_names, *, walp, renames_cls, renames_spr, stats):
    subs = sprite_subs(renames_spr)
    cls_rx = re.compile(r"(?i)\b(%s)\b" % "|".join(map(re.escape, sorted(renames_cls, key=len, reverse=True)))) if renames_cls else None
    up_spr = {k.upper(): v for k, v in renames_spr.items()}
    for (src, entries), out in zip(group, out_names):
        own = set()  # the classes this pk3 defines, for its encounter list
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            for name, info, data in entries:
                low, base = name.lower(), name.lower().rsplit("/", 1)[-1].split(".")[0]
                if base in ("sbarinfo", "gameinfo") and "/" not in name or low.startswith("maps/titlema"):
                    stats["dropped"].append(name); continue
                if low.startswith("sprites/") and short(name)[:4] in up_spr:
                    s = short(name)
                    folder, file = name.rsplit("/", 1)
                    z.writestr(folder + "/" + up_spr[s[:4]] + file[4:], data, zipfile.ZIP_STORED)
                    stats["sprites"] += 1; continue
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
            own = {("dfcw_" + c) if c in renames_cls else c for c in own}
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
    schism_clash = clashes(schism_spr, drla_spr)
    walp_clash = sorted(set(clashes(walp_spr, drla_spr)) | set(clashes(walp_spr, schism_spr)))
    schism_new = new_prefixes(schism_clash, "ZS", used)
    used |= set(schism_new.values())
    walp_new = new_prefixes(walp_clash, "ZW", used)
    print("sprite prefixes renamed: Schism", len(schism_new), "Walpurgis", len(walp_new))

    print("reading actors")
    schism, schism_cls = read_group(schism_files)
    walp, walp_cls = read_group([a.mods / WALP])
    shared = sorted(schism_cls & walp_cls)
    print("class names both define (renamed in Walpurgis):", shared)

    for label, group, cls, outs, is_walp, rcls, rspr in (
            ("Schism", schism, schism_cls, [a.out / "schism-dfc.pk3", a.out / "schism-patch-dfc.pk3"][:len(schism_files)], False, set(), schism_new),
            ("Walpurgis", walp, walp_cls, [a.out / "walpurgis-dfc.pk3"], True, set(shared), walp_new)):
        stats = {"dropped": [], "sprites": 0, "replaces": 0, "ednums": 0, "restricted": 0, "class_refs": 0, "files": 0}
        patch_group(group, cls, outs, walp=is_walp, renames_cls=rcls, renames_spr=rspr, stats=stats)
        print(" ", label, stats)


if __name__ == "__main__":
    main()
