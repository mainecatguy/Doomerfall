"""Climb speed demo: plays Daggerfall's side of the bridge with one Speed value and runs UZDoom on the climb test room.

usage: python speed_demo.py <demo folder> <speed 0-100>   (play.bat in the demo folder runs this)
       python tools/climb/speed_demo.py --make <demo folder> <uzdoom Release folder> <doomerfall_bridge.dll>

The sheet has every attribute 50 but Speed, and climb chances of 100 (no slips). The room is not a generated
Daggerfall map, so the demo pk3 tells the mod "rules on" the way the engine does on a Daggerfall map.
--make builds the demo folder: UZDoom, the bridge DLL, doomerfall.pk3, the test room, the demo pk3, the fake peer.
"""
import os
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
IWAD = r'D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD'
DEMO_ZS = '''// Climb speed demo (demo only): Daggerfall's rules on in the test room, as on a generated Daggerfall map.
class ClimbSpeedDemo : StaticEventHandler
{
	override void WorldTick() { if (level.maptime % 35 == 5) EventHandler.SendNetworkEvent("dfi_rules:1"); }
}
'''


def make(demo, release, dll):
    repo = os.path.dirname(os.path.dirname(HERE))
    os.makedirs(demo, exist_ok=True)
    if os.path.exists(os.path.join(demo, 'uzdoom')):
        shutil.rmtree(os.path.join(demo, 'uzdoom'))
    shutil.copytree(release, os.path.join(demo, 'uzdoom'), ignore=shutil.ignore_patterns('*.pdb', '*.lib', '*.exp', '*.ini', 'saves'))
    shutil.copy(dll, os.path.join(demo, 'doomerfall_bridge.dll'))
    subprocess.run([sys.executable, os.path.join(repo, 'scripts', 'doomerfall', 'build_pk3.py'), os.path.join(demo, 'doomerfall.pk3')], check=True)
    subprocess.run([sys.executable, os.path.join(HERE, 'build_test.py'), os.path.join(demo, 'build')], check=True)
    shutil.copy(os.path.join(demo, 'build', 'climbtest.wad'), demo)
    shutil.rmtree(os.path.join(demo, 'build'))
    with zipfile.ZipFile(os.path.join(demo, 'speed_demo.pk3'), 'w') as z:
        z.writestr('zscript.txt', 'version "4.14"\n' + DEMO_ZS)
        z.writestr('mapinfo.txt', 'gameinfo { AddEventHandlers = "ClimbSpeedDemo" }\n')
    # The fake peer, in the repo's layout so its imports work.
    for rel in (('tools', 'automatics', 'automatics_test.py'), ('bridge', 'test', 'save_handshake_test.py')):
        os.makedirs(os.path.join(demo, 'peer', *rel[:-1]), exist_ok=True)
        shutil.copy(os.path.join(repo, *rel), os.path.join(demo, 'peer', *rel))
    shutil.copy(os.path.abspath(__file__), os.path.join(demo, 'speed_demo.py'))
    os.makedirs(os.path.join(demo, 'run'), exist_ok=True)
    print('wrote', demo)


def play(demo, speed):
    sys.path.insert(0, os.path.join(demo, 'peer', 'tools', 'automatics'))
    import automatics_test as at
    sheet = {}
    for base in (16, 24):  # DFB_SHEET_STATS_BASE, DFB_SHEET_STATS_LIVE
        for i in range(8):
            sheet[base + i] = 50
        sheet[base + 6] = speed
    for i in range(4):
        sheet[150 + i] = 100  # DFB_SHEET_CLIMB_CHANCE
    at.RULES = {'off': {}, 'demo': sheet}
    peer = at.Peer(os.path.join(demo, 'doomerfall_bridge.dll'))
    peer.sheet('demo')
    run = os.path.join(demo, 'run')
    p = subprocess.Popen([os.path.join(demo, 'uzdoom', 'uzdoom.exe'), '-iwad', IWAD, '-noautoload', '-file',
                          os.path.join(demo, 'doomerfall.pk3'), os.path.join(demo, 'climbtest.wad'), os.path.join(demo, 'speed_demo.pk3'),
                          '-config', os.path.join(run, 'uzdoom.ini'), '-dfbridge', peer.id, '-dfbridgelog', os.path.join(run, 'bridge.log'),
                          '-skill', '3', '+vid_fullscreen', '0', '+map', 'CLIMB01'], cwd=run)
    try:
        while p.poll() is None:
            peer.pump()
            at.time.sleep(0.01)
    finally:
        peer.close()


if __name__ == '__main__':
    if sys.argv[1] == '--make':
        make(*sys.argv[2:5])
    else:
        play(sys.argv[1], max(0, min(100, int(sys.argv[2]))))
