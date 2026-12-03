"""Entry zone planner test: plans 400 fake dungeons with and without an entry zone (entry_harness.zs) and checks that
zone placements keep at most entry_points_share of their points (or stay empty), bosses and titans stay out, Move never
lands in the zone, and the army's total is unchanged (less than one cheapest monster stays unbought). Also: a quest
placement in the zone plans exactly as outside it (400 dungeons), and tiny dungeons with every placement in the zone
keep the cap with the rest unbought (100 dungeons).

usage: python tools/encounter_planner/run_entry_test.py <uzdoom.exe> <workdir> [--drla]
Runs through quiet_run.py with a private config; logs go to workdir/entry[-drla].log.
"""
import os
import re
import subprocess
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
MODS = r"D:\dev\DoomDaggerfall\GameMods"
DRLA = ['DoomRL_Arsenal_1.1.5.pk3', 'DoomRL_Monsters_Beta_7.3.pk3', 'drlax_1.2b.pk3']
BAD = re.compile(r'Script error, "(doomerfall|entry)\.pk3|doomerfall\.pk3:zscript/\S+, line \d+|entry\.pk3:\S+, line \d+|\bFatal error|VM execution aborted', re.I)


def main():
    exe, work = sys.argv[1], sys.argv[2]
    drla = '--drla' in sys.argv
    os.makedirs(work, exist_ok=True)
    mod = os.path.join(work, 'doomerfall.pk3')
    subprocess.run([sys.executable, os.path.join(REPO, 'scripts', 'doomerfall', 'build_pk3.py'), mod], check=True, capture_output=True)
    harness = os.path.join(work, 'entry.pk3')
    with zipfile.ZipFile(harness, 'w') as z:
        z.write(os.path.join(HERE, 'entry_harness.zs'), 'zscript.txt')
        z.writestr('mapinfo.txt', 'GameInfo\n{\n\tAddEventHandlers = "DoomerfallEntryHarness"\n}\n')
    files = ([os.path.join(MODS, f) for f in DRLA] if drla else []) + [mod, harness]
    name = 'entry-drla' if drla else 'entry'
    log = os.path.join(work, name + '.log')
    cmd = [sys.executable, QUIET, '--timeout', '60', '--', exe, '-iwad', IWAD, '-file', *files, '-config', os.path.join(work, name + '.ini'),
           '-stdout', '+i_pauseinbackground', '0', '+vid_activeinbackground', '1', '+vid_lowerinbackground', '0', '-skill', '3',
           '+map', 'MAP01']
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    text = r.stdout + r.stderr
    with open(log, 'w', encoding='utf-8') as f:
        f.write(text)
    if BAD.search(text) or 'ENTRY done' not in text:
        m = BAD.search(text)
        sys.exit(f'FAIL: run did not finish ({m.group(0) if m else "no ENTRY done"}); see {log}')
    rows = [dict(kv.split('=', 1) for kv in l.split()[2:]) for l in text.splitlines() if l.startswith('ENTRY dungeon')]
    fails = []
    zone = empty = total = 0
    worst = 0
    for d in rows:
        n = {k: int(v) for k, v in d.items() if re.fullmatch(r'-?\d+', v)}
        zone += n['zone']; empty += n['empty']; total += n['n']
        if n['zonebad'] or n['emptybad'] or n['bossin'] or n['movedin']:
            fails.append(f"idx {d['idx']}: zonebad {n['zonebad']} emptybad {n['emptybad']} bossin {n['bossin']} movedin {n['movedin']}")
        if n['after'] + n['carry'] != n['before']:
            fails.append(f"idx {d['idx']}: points lost: before {n['before']} after {n['after']} carry {n['carry']}")
        if n['carry'] < 0 or (n['carry'] >= n['cheapest'] and n['cheapest'] > 0):
            fails.append(f"idx {d['idx']}: unbought {n['carry']} not below the cheapest monster {n['cheapest']}")
        if n['dropped'] != n['basedropped']:
            fails.append(f"idx {d['idx']}: dropped {n['dropped']} vs {n['basedropped']} without a zone")
        worst = max(worst, abs(n['after'] - n['base']))
    print(f'{name}: {len(rows)} dungeons, {total} placements, {zone} in entry zones ({empty} left empty); '
          f'largest army difference from the same dungeon without a zone: {worst} centipoints')
    if len(rows) != 400:
        fails.append(f'{len(rows)} dungeons reported, expected 400')
    # A quest placement in the zone plans exactly as outside it (owner, 2026-12-02: quest foes are never cut).
    quests = [dict(kv.split('=', 1) for kv in l.split()[2:]) for l in text.splitlines() if l.startswith('ENTRY quest')]
    for d in quests:
        if d['role'] == 'entry' or d['same'] != '1' or d['whole'] != '1' or int(d['mooks']) < 1:
            fails.append(f"quest idx {d['idx']}: role {d['role']} mooks {d['mooks']} same plan {d['same']} same pack {d['whole']}")
    print(f'{name}: {len(quests)} dungeons with a quest placement in the entry zone, '
          f'{sum(int(d["mooks"]) for d in quests)} quest mooks, roles {sorted(set(d["role"] for d in quests))}')
    if len(quests) != 400:
        fails.append(f'{len(quests)} quest dungeons reported, expected 400')
    # Tiny dungeons (every placement in the zone): the cap holds and the rest stays unbought, so the army is smaller.
    tiny = [{k: int(v) for k, v in (kv.split('=', 1) for kv in l.split()[2:])} for l in text.splitlines() if l.startswith('ENTRY tiny')]
    for n in tiny:
        # Independent of the planner's per-placement figures: everything is in the zone, so at most share of it stays.
        if n['capbad'] or n['after'] + n['carry'] != n['before'] or n['after'] * 1000 > n['before'] * n['share'] or n['dropped'] != n['basedropped'] or n['after'] >= n['before'] > 0:
            fails.append(f"tiny idx {n['idx']}: {n}")
    print(f'{name}: {len(tiny)} tiny dungeons (1-5 placements, all in the zone): army {sum(n["after"] for n in tiny)} of '
          f'{sum(n["before"] for n in tiny)} centipoints kept')
    if len(tiny) != 100:
        fails.append(f'{len(tiny)} tiny dungeons reported, expected 100')
    for f in fails[:20]:
        print('FAIL', f)
    print('PASS' if not fails else f'FAIL ({len(fails)})')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
