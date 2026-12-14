"""Lists every DRLA / DRLAX gun that takes shells or bullets, with the calls that fire it (card ammotypes/01).

Reads the extracted mods (GameMods/ExtractedData, read-only) and prints one block per gun: its ammo, and each distinct
firing call in its states (A_FireBullets with spread and count, A_FireCustomMissile / A_FireProjectile with the
projectile class, A_RailAttack, and any other call whose name starts with A_Fire). The barrel count is not in DRLA's
code (it fires all barrels in one call); the notes judge it from the gun and its pellet counts.

    python tools/ammotypes/drla_guns.py [--root D:/dev/DoomDaggerfall/GameMods/ExtractedData] [--tsv]
"""
import argparse
import os
import re
import sys

PACKS = ["DoomRL_Arsenal_1.1.5", "DRLAX_1.2b"]
HEADER = re.compile(r'^\s*(?:actor|class)\s+"?([A-Za-z0-9_]+)"?\s*(?::\s*"?([A-Za-z0-9_]+)"?)?', re.I | re.M)
AMMO = re.compile(r'Weapon\.AmmoType([12]?)\s+"?([A-Za-z0-9_]+)"?', re.I)
FRAMES = re.compile(r'^\s*"?[A-Za-z0-9_#-]{4}"?\s+"?([A-Za-z\[\]\\]+)"?\s+-?\d+')
FIRE = re.compile(r'\b(A_Fire[A-Za-z]*|A_RailAttack|A_CustomBullets|A_CustomRailgun)\s*\(([^\n]*)\)', re.I)


def blocks(text):
    """(name, parent, body) for each actor or class in a file, split at the headers."""
    heads = list(HEADER.finditer(text))
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        yield m.group(1), m.group(2), text[m.end():end]


def strip_comments(text):
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    return re.sub(r'//[^\n]*', '', text)


def load(root):
    actors = {}
    for pack in PACKS:
        base = os.path.join(root, pack)
        for dirpath, _, files in os.walk(base):
            for f in files:
                if not f.lower().endswith(('.txt', '.dec', '.zs', '.zsc')) and '.' in f:
                    continue
                try:
                    with open(os.path.join(dirpath, f), encoding='latin-1') as fh:
                        text = strip_comments(fh.read())
                except OSError:
                    continue
                if 'actor' not in text.lower() and 'class' not in text.lower():
                    continue
                for name, parent, body in blocks(text):
                    actors.setdefault(name.lower(), (name, parent, body, os.path.relpath(os.path.join(dirpath, f), root)))
    return actors


def chain(actors, name):
    seen = []
    while name and name.lower() in actors and name.lower() not in seen:
        seen.append(name.lower())
        name = actors[name.lower()][1]
    if name:
        seen.append(name.lower())
    return seen


def kind(actors, cls):
    c = chain(actors, cls)
    if 'shell' in c:
        return 'shells'
    if 'clip' in c:
        return 'bullets'
    return None


def ammo_of(actors, name):
    """The gun's reserve ammo (AmmoType2 if it has a magazine, else AmmoType / AmmoType1), searched up its parents."""
    found = {}
    for a in chain(actors, name):
        if a not in actors:
            continue
        for slot, cls in AMMO.findall(actors[a][2]):
            found.setdefault(slot or '1', cls)
    for slot in ('2', '1'):
        if slot in found and kind(actors, found[slot]):
            return kind(actors, found[slot]), found
    return None, found


def brief(calls):
    """Distinct A_FireBullets (spread x, spread y, count), missile classes, and other firing calls."""
    bullets, missiles, other = set(), {}, set()
    for sig, n in calls.items():
        fn, argstr = sig.split('(', 1)
        reps = ''
        if ' *' in argstr:
            argstr, reps = argstr.rsplit(' *', 1)
            reps = ' *' + reps
        args = [a.strip() for a in re.split(r',(?![^()]*\))', argstr[:-1])]
        if fn.lower() == 'a_firebullets' and len(args) >= 3:
            bullets.add('%sx%s n%s%s' % (args[0], args[1], args[2], reps))
        elif fn.lower() in ('a_firecustommissile', 'a_fireprojectile'):
            cls = args[0].strip('"')
            missiles[cls] = missiles.get(cls, 0) + n
        else:
            other.add(fn)
    parts = []
    if bullets:
        parts.append('bullets ' + '; '.join(sorted(bullets)))
    if missiles:
        parts.append('missiles ' + ', '.join('%s x%d' % kv for kv in sorted(missiles.items())))
    if other:
        parts.append('other ' + ', '.join(sorted(other)))
    return ' || '.join(parts) or 'no firing call found'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=r'D:\dev\DoomDaggerfall\GameMods\ExtractedData')
    ap.add_argument('--tsv', action='store_true')
    ap.add_argument('--brief', action='store_true', help='one line per gun: bullet spreads and counts, missile classes')
    args = ap.parse_args()
    actors = load(args.root)
    guns = []
    for key, (name, parent, body, path) in actors.items():
        if 'weapon' not in chain(actors, name) or not re.search(r'\bstates\b', body, re.I):
            continue
        k, found = ammo_of(actors, name)
        if not k:
            continue
        calls = {}
        for line in body.splitlines():
            m = FIRE.search(line)
            if not m:
                continue
            # A state line "TNT1 AAAAAAA 0 A_FireBullets(...)" runs the call once per frame letter.
            f = FRAMES.match(line)
            reps = len(f.group(1)) if f and m.start() > f.end() else 1
            sig = '%s(%s)%s' % (m.group(1), re.sub(r'\s+', ' ', m.group(2).strip()), ' *%d' % reps if reps > 1 else '')
            calls[sig] = calls.get(sig, 0) + 1
        guns.append((k, name, path, found, calls))
    guns.sort(key=lambda g: (g[0], g[1].lower()))
    for k, name, path, found, calls in guns:
        if args.tsv:
            print('\t'.join([k, name, path, ' | '.join('%dx %s' % (n, s) for s, n in calls.items())]))
            continue
        if args.brief:
            print('%s [%s] %s: %s' % (name, k, found.get('2', found.get('1')), brief(calls)))
            continue
        print('%s  [%s]  %s  ammo %s' % (name, k, path, ', '.join('%s=%s' % kv for kv in sorted(found.items()))))
        for s, n in sorted(calls.items()):
            print('    %3dx %s' % (n, s))
    print('%d guns' % len(guns), file=sys.stderr)


if __name__ == '__main__':
    main()
