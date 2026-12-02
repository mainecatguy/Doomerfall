"""Measures each DRLA energy gun's cone of fire from its DECORATE (todo: energysplash 01).

usage: python tools/energy/derive_cone.py [--drla DIR] [--write | --check] [--table FILE]

Owner (2026-11-27, Q&A item 85): an Energy Weapons gun whose cone of fire is wider than 5 degrees splashes 10% of each
hit instead of 20% (DoomerfallEnergy.zs, DoomerfallRules.EnergySplashShareBp). The cone is a property of the gun, so
this script reads it from the gun's own data:

  energy gun   a DRLA weapon with its own Fire state whose ammo descends from Cell, or that is on
               DoomerfallWeaponCategory's list of self-charging energy guns (the rule that makes a gun Energy Weapons).
  fire path    the states the gun goes through with the trigger held, no mods, no perks and ammo loaded
               (derive_rifles.trace_fire, the walk the rifle tag uses).
  cone         on that path, the largest angle any shot may leave the aim at, either side of it:
                 A_FireCustomMissile / A_FireProjectile   the angle argument (a number, or the bound of random/frandom)
                 A_FireBullets                            spread_xy (DRLA's hitscan guns; a pellet's spread)
                 A_RailAttack                             spread_xy
                 and for each projectile the gun fires, an A_BFGSpray in its states: the rays fan over its angle
                 argument (90 by default), so they leave the ball's line by up to half of that (45).
               This is the "spread" DECORATE gives (the half-angle); the full cone is twice it.
  wide         the full cone (twice the spread) is wider than WIDE_DEG (owner, 2026-12-01: "a gun spreading 5
               degrees to each side (10 in total) gets 10%").

The stock Doom guns are not in DRLA's files: STOCK below gives them by hand (the BFG9000's rays fan over 90 degrees,
UZDoom wadsrc/static/zscript/actors/doom/weaponbfg.zs A_BFGSpray; the Plasma Rifle fires straight).

--write puts the wide guns into mods/doomerfall/src/zscript/DoomerfallEnergyCone.zs between the GENERATED markers.
--check fails if that list differs from what DRLA's files give now. --table writes every energy gun with its attacks and
cone as Markdown.
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'rifle_tag'))
import derive_rifles as dr  # noqa: E402

REPO = dr.REPO
CONE_FILE = os.path.join(REPO, 'mods', 'doomerfall', 'src', 'zscript', 'DoomerfallEnergyCone.zs')
WIDE_DEG = 5.0  # owner: "If the cone of fire on the weapon is greater than 5 degrees ... then it gets 10%"


def is_wide(spread):
    """Whether a gun spreading `spread` degrees either side of the aim has a full cone wider than WIDE_DEG."""
    return spread is not None and 2 * spread > WIDE_DEG
STOCK = [('PlasmaRifle', 0.0, 'A_FirePlasma: one bolt straight ahead'),
         ('BFG9000', 45.0, 'ball explodes (no splash); A_BFGSpray rays fan over 90 degrees')]
ATTACK = re.compile(r'\b(A_FireCustomMissile|A_FireProjectile|A_FireBullets|A_RailAttack|A_FireBFG|A_FirePlasma|A_SpawnItemEx)\s*\(', re.I)
SPRAY = re.compile(r'\bA_BFGSpray\s*\(', re.I)


def args_of(text, start):
    """The comma-separated arguments of the call whose '(' is at text[start - 1]."""
    out, depth, cur, i = [], 1, '', start
    while i < len(text) and depth:
        c = text[i]
        if c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if not depth:
                break
        if c == ',' and depth == 1:
            out.append(cur.strip())
            cur = ''
        else:
            cur += c
        i += 1
    out.append(cur.strip())
    return out


def bound(expr):
    """The largest absolute angle an angle expression can give, or None if it is not a plain number or random range."""
    if expr is None or expr == '':
        return 0.0
    e = expr.strip()
    rnd = re.findall(r'f?random\s*(?:\[\w*\])?\s*\(\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*\)', e, re.I)
    rest = re.sub(r'f?random\s*(?:\[\w*\])?\s*\([^()]*\)', '0', e, flags=re.I)
    if re.search(r'[A-Za-z_]', rest):
        return None
    try:
        base = abs(float(eval(rest, {'__builtins__': {}})))  # numbers and + - * / only (checked above)
    except Exception:
        return None
    return base + max((max(abs(float(a)), abs(float(b))) for a, b in rnd), default=0.0)


def spray_half(actors, proj):
    """Half the fan angle of an A_BFGSpray the projectile class (or its parents) makes, or None."""
    best = None
    for n in dr.ancestors(actors, proj):
        a = actors.get(n)
        if not a:
            continue
        for m in SPRAY.finditer(a.body):
            args = args_of(a.body, m.end())
            angle = bound(args[3]) if len(args) > 3 and args[3] else 90.0
            if angle is not None:
                best = max(best or 0.0, angle / 2)
    return best


def attacks(actors, gun):
    """The attacks on the gun's held-fire path: a list of (call, projectile or '', xy bound or None, note)."""
    found = []
    seen = set()

    def visit(owner, line):
        for m in ATTACK.finditer(line):
            name = m.group(1)
            args = args_of(line, m.end())
            key = (name.lower(), tuple(args))
            if key in seen:
                continue
            seen.add(key)
            low = name.lower()
            proj, xy, note = '', None, ''
            if low in ('a_firecustommissile', 'a_fireprojectile'):
                proj = args[0].strip('"')
                xy = bound(args[1] if len(args) > 1 else '0')
            elif low == 'a_firebullets':
                xy = bound(args[0] if args else '0')
                num = args[2] if len(args) > 2 else '1'
                note = f'{num} bullet(s)'
            elif low == 'a_railattack':
                xy = bound(args[8] if len(args) > 8 else '0')
                note = 'rail (pierces)'
            elif low == 'a_firebfg':
                proj, xy = 'BFGBall', 0.0
            elif low == 'a_fireplasma':
                proj, xy = 'PlasmaBall', 0.0
            elif low == 'a_spawnitemex':
                proj = args[0].strip('"')
                if not is_projectile(actors, proj):
                    continue  # pickups, recoil and casing effects: not shots
                ang = args[7] if len(args) > 7 else '0'
                flags = args[8] if len(args) > 8 else ''
                # With SXF_ABSOLUTEANGLE, an angle of "angle" is the player's own: straight along the aim.
                xy = 0.0 if 'absoluteangle' in flags.lower() and ang.strip().lower() == 'angle' else bound(ang)
                note = 'spawned projectile'
            if proj:
                half = spray_half(actors, proj)
                if half is not None:
                    note = f'{proj} sprays rays {half * 2:g} degrees wide'
                    xy = max(xy, half) if xy is not None else None
            found.append((name, proj, xy, note))

    ammo = {x.lower() for x in (dr.prop(actors, gun, k) for k in ('weapon.ammotype', 'weapon.ammotype1', 'weapon.ammotype2')) if x}
    dr.trace_fire(actors, gun, ammo, visit=visit)
    if not found:  # a gun that only fires on release (charge guns)
        dr.trace_fire(actors, gun, ammo, held=False, visit=visit)
    if not found:
        # The walk could not follow the gun (a magazine count that picks one of many Fire states, say): read every attack
        # in the gun's own states instead. That includes its modded fire states, so it can only overstate the cone.
        for line in gun.body.splitlines():
            visit(gun, line)
        found = [(c, p, x, (n + '; ' if n else '') + 'every state read') for c, p, x, n in found]
    return found


def is_projectile(actors, name):
    for n in dr.ancestors(actors, name):
        if n == 'fastprojectile':
            return True
        a = actors.get(n)
        if a and (re.search(r'^\s*projectile\b', a.body, re.I | re.M) or ('+', 'missile') in a.flags):
            return True
    return False


def energy_guns(actors):
    energy = dr.energy_list()
    out = []
    for key, a in sorted(actors.items()):
        anc = dr.ancestors(actors, a.name)
        if 'weapon' not in anc and 'rlweapon' not in anc:
            continue
        if 'fire' not in a.labels or dr.find_label(actors, a, 'Fire')[0] is None:
            continue
        if ('+', 'meleeweapon') in a.flags or 'melee' in dr.tokens(a):
            continue
        ammo = [dr.prop(actors, a, k) for k in ('weapon.ammotype', 'weapon.ammotype1', 'weapon.ammotype2')]
        if 'Cell' in {dr.stock_base(actors, x) for x in ammo if x} or key in energy:
            out.append(a)
    return out


def derive(drla):
    actors = dr.load_actors(drla)
    rows = []
    for gun in energy_guns(actors):
        att = attacks(actors, gun)
        known = [x for _, _, x, _ in att if x is not None]
        unknown = any(x is None for _, _, x, _ in att)
        cone = max(known) if known else None
        rows.append((gun.name, gun.path, att, cone, unknown))
    return rows


def wide(rows):
    names = [n for n, c, _ in STOCK if is_wide(c)]
    names += [r[0] for r in rows if is_wide(r[3])]
    return sorted(names, key=str.lower)


def render(names):
    body = ''.join('\t\t\t"%s",\n' % n for n in names)
    return ('\t\t// GENERATED by tools/energy/derive_cone.py --write. Do not edit by hand.\n'
            '\t\tstatic const String wide[] = {\n' + body + '\t\t\t""\n\t\t};\n'
            '\t\t// END GENERATED\n')


def write_table(rows, path):
    lines = [f'| Gun | File | Attacks on the held-fire path | Spread either side (deg) | Full cone (deg) | Splash per hit |',
             '|---|---|---|---:|---:|---|']
    for n, c, _ in STOCK:
        lines.append(f'| {n} (stock Doom) | UZDoom | by hand | {c:g} | {2 * c:g} | {"10%" if is_wide(c) else "20%"} |')
    for name, src, att, cone, unknown in rows:
        parts = []
        for c, p, x, note in att:
            s = f'{c}({p}) {"?" if x is None else f"{x:g}"}{" " + note if note else ""}'
            if s not in parts:
                parts.append(s)
        desc = '; '.join(parts) or 'no attack found'
        share = '?' if cone is None else ('10%' if is_wide(cone) else '20%')
        cs = '?' if cone is None else f'{cone:g}'
        full = '?' if cone is None else f'{2 * cone:g}'
        if unknown and cone is not None:
            cs += ' (+?)'
        lines.append(f'| {name} | {src.replace(os.sep, "/")} | {desc} | {cs} | {full} | {share} |')
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--drla', default=dr.DEFAULT_DRLA)
    g = ap.add_mutually_exclusive_group()
    g.add_argument('--write', action='store_true')
    g.add_argument('--check', action='store_true')
    ap.add_argument('--table')
    args = ap.parse_args()
    rows = derive(args.drla)
    for name, _, att, cone, unknown in rows:
        flag = 'WIDE' if is_wide(cone) else ('????' if cone is None else 'narrow')
        print(f'{flag:6} {name} {cone}{" (some attacks unreadable)" if unknown else ""}')
    if args.table:
        write_table(rows, args.table)
    names = wide(rows)
    print(f'{len(names)} wide guns of {len(rows)} DRLA energy guns + {len(STOCK)} stock')
    block = render(names)
    with open(CONE_FILE, encoding='utf-8') as f:
        text = f.read()
    m = re.search(r'\t\t// GENERATED.*?// END GENERATED\n', text, re.S)
    if not m:
        sys.exit('no GENERATED block in ' + CONE_FILE)
    if args.write:
        with open(CONE_FILE, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text[:m.start()] + block + text[m.end():])
        print('wrote', CONE_FILE)
    elif args.check:
        ok = m.group(0) == block
        print('CHECK', 'PASS' if ok else 'FAIL')
        return 0 if ok else 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
