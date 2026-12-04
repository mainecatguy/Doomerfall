"""Hands-on demo of the Energy Weapons burn explosions (owner, 2026-12-04): E1M1 with the DRLA set (or stock with
--stock), a fake Daggerfall character whose Energy Weapons skill is 75 (change it with the console command
`netevent endemo:<skill>`, for example endemo:50, endemo:100 or endemo:25), and a tight pack of imps ahead.

usage: python explosion_demo.py <uzdoom.exe> <doomerfall_bridge.dll> <doomerfall.pk3> <work folder> [--stock]

The perks come from the real rules (DoomerfallRules.zs) for the skill on the sheet; nothing is hand-fed. You get the
Plasma Rifle, the BFG9000 and cells (DRLA: its plasma rifle and BFG too). Every conversion is logged to
<work>/demo.out ("energy: convert ..."). Close the window to end.
"""
import ctypes as C, re, struct, subprocess, sys, time, uuid, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (HERE, HERE.parents[1] / "bridge" / "test"):
    sys.path.insert(0, str(p))
from save_handshake_test import Event, DfState  # noqa: E402

IWAD = Path(r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD")
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
SHEET_INTS, SHEET_FORMAT_VERSION = 210, 14
SKILLS_BASE, SKILLS_LIVE, SKILL_ENERGY = 32, 67, 9

HANDLER = '''version "4.10"
class EnergyExplosionDemo : EventHandler
{
	bool placed;
	override void WorldTick()
	{
		let mo = players[consoleplayer].mo;
		if (placed || !mo || level.maptime < 10) return;
		placed = true;
		for (int i = 0; i < 30; i++)
			Actor.Spawn("DoomImp", mo.Vec3Offset(300 + (i % 6) * 44, -110 + (i / 6) * 44, 0));
		static const String guns[] = { "PlasmaRifle", "BFG9000", "RLPlasmaRifle", "RLBFG9000" };
		for (int i = 0; i < guns.Size(); i++) { class<Actor> k = guns[i]; if (k) mo.GiveInventory(guns[i], 1); }
		mo.GiveInventory("Cell", 600);
		mo.GiveInventory("Megasphere", 1);
	}

	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name.Left(7) == "endemo:") Console.Printf("ENDEMO want %d", e.Name.Mid(7).ToInt());
	}
}
'''


class Peer:
    def __init__(self, dll):
        self.b = C.CDLL(str(dll))
        self.id = "dfexd" + uuid.uuid4().hex[:12]
        self.host, self.s = C.c_void_p(), C.c_void_p()
        for rc in (self.b.dfb_create(self.id.encode(), C.byref(self.host)), self.b.dfb_attach(self.id.encode(), 1, C.byref(self.s))):
            if rc != 0:
                sys.exit(f"bridge setup failed: {rc}")
        self.state = DfState(df_phase=3, hp_current=100, hp_max=100, hp_flags=1)

    def sheet(self, skill):
        v = [0] * SHEET_INTS
        v[0], v[1], v[2] = SHEET_FORMAT_VERSION, 1, 1
        v[16:32] = [50] * 16  # every attribute 50: no attribute bonus
        v[SKILLS_BASE + SKILL_ENERGY] = v[SKILLS_LIVE + SKILL_ENERGY] = skill
        data = struct.pack(f"<{SHEET_INTS}i", *v)
        version = C.c_uint32()
        self.b.dfb_bulk_write(self.s, 0, data, len(data), C.byref(version))
        print(f"Energy Weapons skill {skill}", flush=True)

    def pump(self):
        event = Event()
        while self.b.dfb_receive(self.s, C.byref(event)) == 1:
            pass
        self.state.heartbeat += 1
        self.b.dfb_publish_state(self.s, C.byref(self.state), C.sizeof(DfState))
        self.b.dfb_flush(self.s)

    def close(self):
        self.b.dfb_close(self.s)
        self.b.dfb_close(self.host)


def main():
    exe, dll, mod, work = map(Path, sys.argv[1:5])
    stock = "--stock" in sys.argv
    work.mkdir(parents=True, exist_ok=True)
    demo = work / "explosiondemo.pk3"
    with zipfile.ZipFile(demo, "w") as z:
        z.writestr("zscript.txt", HANDLER)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "EnergyExplosionDemo" }\n')
    peer = Peer(dll)
    peer.sheet(75)
    files = ([] if stock else [MODS / n for n in DRLA]) + [mod, demo]
    args = [str(exe), "-iwad", str(IWAD), "-file", *map(str, files), "-config", str(work / "demo.ini"), "-stdout",
            "+set", "dd_perklog", "1", "+vid_fullscreen", "0", "+map", "E1M1", "-dfbridge", peer.id]
    out = work / "demo.out"
    seen = 0
    try:
        with open(out, "wb") as f, open(out, "rb") as r:
            p = subprocess.Popen(args, cwd=work, stdout=f, stderr=subprocess.STDOUT)
            while p.poll() is None:
                peer.pump()
                time.sleep(0.01)
                r.seek(seen)
                chunk = r.read()
                cut = chunk.rfind(b"\n") + 1
                seen += cut
                wants = re.findall(rb"ENDEMO want (-?\d+)", chunk[:cut])
                if wants:
                    peer.sheet(max(0, min(100, int(wants[-1]))))
    finally:
        peer.close()


if __name__ == "__main__":
    main()
