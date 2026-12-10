"""Builds the weapon heat review demo: copies the heat UZDoom build, builds doomerfall.pk3 and doomerfall-drla.pk3,
and writes one .bat per preset (the presets are the owner's open choices on work/backlog/weapon-heat-shimmer.md).
usage: python tools/heat/make_demo.py [--exe-dir BUILD\\Release] [--out REVIEW_DIR]"""
import argparse, os, shutil, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DRLA_GUNS = 'RLChaingun,RLPistol,RLShotgun,RLCombatShotgun,RLDoubleShotgun,RLBattleRifle,RLMinigun,RLRocketLauncher,' \
            'RLPlasmaRifle,RLBFG9000'
STOCK_GUNS = 'Chaingun,Pistol,Shotgun,RocketLauncher,PlasmaRifle,BFG9000'
HOTTER = ('+set dd_heat_max_shotgun 200 +set dd_heat_max_rifle 200 +set dd_heat_max_precision 200 '
          '+set dd_heat_max_explosive 250 +set dd_heat_max_automatic 300')
# name: (what it shows, extra arguments)
PRESETS = [
    ('1-hard-cap', 'Max heat is a hard cap (heat levels out at max). Cooling as fast as heating.',
     '+set dd_heat_cap 1 +set dd_heat_cool 1'),
    ('2-climb-past-max', 'Max heat is the heat after 15 s; heat keeps climbing past it (to about 1.6x). Cooling as '
     'fast as heating, which is slower here (15 s time constant).', '+set dd_heat_cap 0 +set dd_heat_cool 1'),
    ('3-cool-2x-slower', 'Hard cap. Cooling 2x slower than heating once you stop firing.',
     '+set dd_heat_cap 1 +set dd_heat_cool 2'),
    ('4-cool-3x-slower', 'Hard cap. Cooling 3x slower than heating once you stop firing.',
     '+set dd_heat_cap 1 +set dd_heat_cool 3'),
    ('5-climb-cool-2x-slower', 'Climbs past max, and cooling 2x slower.', '+set dd_heat_cap 0 +set dd_heat_cool 2'),
    ('6-hotter-max-heat', 'Hard cap, with the hotter max heat table (shotguns and rifles 200, explosives 250, '
     'automatics 300).', '+set dd_heat_cap 1 +set dd_heat_cool 1 ' + HOTTER),
    ('7-stronger-shimmer', 'Hard cap, ripples 1.5x the card\'s shift (look option).',
     '+set dd_heat_cap 1 +set dd_heat_shift_scale 1.5'),
]


def bat(path, comment, args, drla=True, guns=DRLA_GUNS):
    files = ('"%MODS%\\DoomRL_Arsenal_1.1.5.pk3" "%MODS%\\DoomRL_Monsters_Beta_7.3.pk3" "%MODS%\\drlax_1.2b.pk3" '
             if drla else '') + '"%HERE%doomerfall.pk3"' + (' "%HERE%doomerfall-drla.pk3"' if drla else '')
    lines = ['@echo off',
             'rem Weapon heat preset: ' + comment,
             'rem Test build: guns given, god mode, reserve ammo kept full, heat readout at the top left.',
             'set "HERE=%~dp0"',
             'set "IWAD=D:\\dev\\DoomDaggerfall\\GameResources\\wads\\DOOM.WAD"',
             'set "MODS=D:\\dev\\DoomDaggerfall\\GameMods"',
             'start "" /D "%HERE%run" "%HERE%uzdoom\\uzdoom.exe" -iwad "%IWAD%" -noautoload -file ' + files +
             ' -config "%HERE%run\\heat.ini" -skill 3 -nomonsters +set dd_heat_test "' + guns + '"'
             ' +set dd_heat_test_readout 1 ' + args + ' +map E1M1']
    with open(path, 'w', newline='\r\n') as f:
        f.write('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--exe-dir', default=r'D:\dev\DoomDaggerfall-build\uzdoom-heat\Release')
    ap.add_argument('--out', default=r'D:\dev\DoomDaggerfall-loop\review\weapon-heat')
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, 'run'), exist_ok=True)
    shutil.copytree(a.exe_dir, os.path.join(a.out, 'uzdoom'), dirs_exist_ok=True)
    build = os.path.join(REPO, 'scripts', 'doomerfall', 'build_pk3.py')
    subprocess.check_call([sys.executable, build, os.path.join(a.out, 'doomerfall.pk3')])
    subprocess.check_call([sys.executable, build, '--drla', os.path.join(a.out, 'doomerfall-drla.pk3')])
    for name, comment, args in PRESETS:
        bat(os.path.join(a.out, name + '.bat'), comment, args)
    bat(os.path.join(a.out, '8-stock-doom.bat'), 'Without DRLA (stock guns), hard cap.', '+set dd_heat_cap 1',
        drla=False, guns=STOCK_GUNS)
    bat(os.path.join(a.out, 'play.bat'), 'Same as 1-hard-cap.', PRESETS[0][2])
    print('demo in', a.out)


if __name__ == '__main__':
    main()
