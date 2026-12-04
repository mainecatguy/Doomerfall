"""Shotguns spread demo: plays UZDoom with a stand-in Daggerfall character whose Shotguns skill you choose, in a flat
room facing a wall, holding every shotgun. Shoot the wall at skill 0 and at 25 and compare the bullet marks.

usage (from the demo folder made by --make):
  python spread_demo.py <skill> [drla]
  python spread_demo.py --make <out folder> <uzdoom Release dir> <doomerfall_bridge.dll>
"""
import ctypes as C, shutil, struct, subprocess, sys, time, uuid, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
IWAD = Path(r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD")
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
SHEET_INTS, SHEET_FORMAT_VERSION = 203, 13
HARNESS = """version "4.10"
class SpreadDemo : EventHandler
{
	override void WorldTick()
	{
		static const String g[] = { "Shotgun", "SuperShotgun", "RLShotgun", "RLDoubleShotgun", "RLAssaultShotgun", "RLPlasmaShotgun" };
		let mo = players[consoleplayer].mo;
		if (!mo || level.maptime != 10) return;
		for (int i = 0; i < g.Size(); i++) { class<Inventory> k = g[i]; if (k) mo.GiveInventory(k, 1); }
		mo.GiveInventory("Shell", 1000); mo.GiveInventory("Cell", 1000);
		Console.MidPrint(null, String.Format("Shotguns skill %d: shoot the far wall (number keys switch guns)", Actor.DD_SheetSkill(4)));
	}
}
"""


def arena():
    """One flat 2048x2048 room, the player in the middle facing a wall 1000 units away."""
    corners = [(-1024, 1024), (1024, 1024), (1024, -1024), (-1024, -1024)]
    text = 'namespace="zdoom";\n' + "".join(f"vertex{{x={x}.0;y={y}.0;}}\n" for x, y in corners)
    text += "".join(f"linedef{{v1={i};v2={(i + 1) % 4};sidefront=0;blocking=true;}}\n" for i in range(4))
    text += 'sidedef{sector=0;texturemiddle="STARTAN3";}\n'
    text += 'sector{heightfloor=0;heightceiling=256;texturefloor="FLOOR4_8";textureceiling="CEIL3_5";lightlevel=192;}\n'
    text += "thing{x=0.0;y=0.0;angle=0;type=1;skill1=true;skill2=true;skill3=true;skill4=true;skill5=true;single=true;}\n"
    body, directory = b"", b""
    for lump, data in (("SPREADMAP", b""), ("TEXTMAP", text.encode()), ("ENDMAP", b"")):
        directory += struct.pack("<ii8s", 12 + len(body), len(data), lump.encode())
        body += data
    return struct.pack("<4sii", b"PWAD", 3, 12 + len(body)) + body + directory


def make(out, uz, dll):
    out.mkdir(parents=True, exist_ok=True)
    (out / "uzdoom").mkdir(exist_ok=True)
    for f in [uz / "uzdoom.exe", *uz.glob("*.pk3"), *uz.glob("*.dll")]:
        shutil.copy2(f, out / "uzdoom" / f.name)
    for d in ("fm_banks", "soundfonts"):
        if (uz / d).is_dir():
            shutil.copytree(uz / d, out / "uzdoom" / d, dirs_exist_ok=True)
    shutil.copy2(dll, out / "doomerfall_bridge.dll")
    repo = HERE.parents[1]
    shutil.copy2(__file__, out / "spread_demo.py")
    shutil.copy2(repo / "bridge" / "test" / "save_handshake_test.py", out / "save_handshake_test.py")
    subprocess.run([sys.executable, str(repo / "scripts" / "doomerfall" / "build_pk3.py"), str(out / "doomerfall.pk3")], check=True)
    with zipfile.ZipFile(out / "spreaddemo.pk3", "w") as z:
        z.writestr("zscript.txt", HARNESS)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "SpreadDemo" }\n')
        z.writestr("maps/spreadmap.wad", arena())
    print("ok", out)


def play(skill, drla):
    sys.path.insert(0, str(HERE))
    from save_handshake_test import Event, DfState
    b = C.CDLL(str(HERE / "doomerfall_bridge.dll"))
    sid = "dfspread" + uuid.uuid4().hex[:12]
    host, s = C.c_void_p(), C.c_void_p()
    b.dfb_create(sid.encode(), C.byref(host))
    b.dfb_attach(sid.encode(), 1, C.byref(s))
    v = [0] * SHEET_INTS
    v[0], v[1], v[2], v[159] = SHEET_FORMAT_VERSION, 1, 1, 1
    v[16:32] = [50] * 16
    v[32 + 4] = v[67 + 4] = skill  # Shotguns, live and base; Energy Weapons 0
    data = struct.pack(f"<{SHEET_INTS}i", *v)
    b.dfb_bulk_write(s, 0, data, len(data), C.byref(C.c_uint32()))
    state = DfState(df_phase=3, hp_current=100, hp_max=100, hp_flags=1)
    files = ([MODS / n for n in DRLA] if drla else []) + [HERE / "doomerfall.pk3", HERE / "spreaddemo.pk3"]
    exe = HERE / "uzdoom" / "uzdoom.exe"
    p = subprocess.Popen([str(exe), "-iwad", str(IWAD), "-file", *map(str, files), "-config", str(HERE / "demo.ini"),
                          "-nomonsters", "-skill", "3", "+map", "SPREADMAP", "-dfbridge", sid], cwd=HERE)
    event = Event()
    while p.poll() is None:
        while b.dfb_receive(s, C.byref(event)) == 1:
            pass
        state.heartbeat += 1
        b.dfb_publish_state(s, C.byref(state), C.sizeof(DfState))
        b.dfb_flush(s)
        time.sleep(0.01)
    b.dfb_close(s)
    b.dfb_close(host)


if __name__ == "__main__":
    if sys.argv[1] == "--make":
        make(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
    else:
        play(int(sys.argv[1]), "drla" in sys.argv[2:])
