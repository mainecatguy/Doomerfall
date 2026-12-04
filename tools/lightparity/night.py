"""Outdoor nights: paired screenshots of Daggerfall Unity's camera and Doom's at the same spot, by day and at night,
in a town (Gothway Garden) and in the wilderness south of it, with Daggerfall's player torch (dd_lights.cpp,
DoomerfallCityLights.cs "torch ...").

usage: night.py stage [--from FOLDER] [--uzdoom-build NAME]
       night.py run NAME [--wild] [--steps "12:0 22:0 2:0"] [--hold 8] [--doom-args ...]
       night.py sheet NAME   (side-by-side sheet of a run's pairs, NAME-sheet.png)

stage  review\\lightparity-night\\dfu: this worktree's Daggerfall Unity build with the bridge DLL and settings of the
       --from play folder (default review\\batch26-stage, the verified play folder this branch starts from).
run    tools/daynight/paired.py --draw on that data with this worktree's UZDoom build: Daggerfall steps its clock,
       saves its camera at the end of each step, and Doom screenshots every 4 s with HUD and weapon hidden.
       Doom's HUD is hidden with togglehud, so the near ground (where the torch's pool is) shows. --no-drla leaves
       out the DRLA packages.
       --wild adds a harness that moves the player 6000 units south out of town first (as tools/outdoor_packs does).
Prints Daggerfall's torch lines next to Doom's DDLIGHTS torch lines, and the brightness table of brightness.py.
"""
import argparse
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "tools" / "daynight"))
argv, sys.argv = sys.argv, sys.argv[:1]
import paired  # noqa: E402
sys.argv = argv

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\lightparity-night")
FROM = Path(r"D:\dev\DoomDaggerfall-loop\review\batch26-stage")

WILD_ZS = """version "4.10"
class LightNightWild : EventHandler
{
	override void WorldTick()
	{
		if (!playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		players[0].cheats |= CF_GODMODE;
		if (level.MapName.Left(3) ~== "DDT" && level.maptime % (35 * 5) == 0 && CVar.FindCVar("dd_sync_df_phase").GetInt() == 3)
		{
			Console.Printf("LN leaving town from %.0f %.0f", p.pos.x, p.pos.y);
			p.SetOrigin((p.pos.x, p.pos.y - 6000, p.pos.z + 64), false);
			p.vel = (0, 0, 0);
		}
	}
}
"""


def setup(src, uzbuild):
    paired.REVIEW = REVIEW
    paired.DEMO = src
    paired.RUNTIME = src / "data" / "ddruntime.pk3"
    paired.CACHE = src / "data" / "cache"
    paired.CONVERTER = src / "data" / "converter" / "DungeonConverter.exe"
    paired.LAUNCHER = src / "doomerfall-launcher.exe"
    paired.UZDOOM_BUILD = uzbuild


def stage(src):
    dfu = REVIEW / "dfu"
    if dfu.exists():
        shutil.rmtree(dfu)
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", dfu, ignore=shutil.ignore_patterns("*.pdb"))
    plugins = dfu / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64" / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (dfu / "Portable.txt").write_text("")
    paired.install.isolate_registry(dfu)
    (dfu / "PortableAppdata").mkdir()
    for name in ("settings.ini", "KeyBinds.txt"):
        shutil.copy2(src / "dfu" / "PortableAppdata" / name, dfu / "PortableAppdata" / name)
    print("staged", dfu)


def run(name, wild, steps, hold, doom_args, no_drla=False):
    if no_drla:
        paired.DRLA = []
    extra = ["+togglehud"] + list(doom_args)  # screenblocks 12 alone leaves the status bar over the near ground
    if wild:
        harness = REVIEW / "run" / "lightnight_wild.pk3"
        harness.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(harness, "w") as z:
            z.writestr("zscript.txt", WILD_ZS)
            z.writestr("mapinfo.txt", 'GameInfo { AddEventHandlers = "LightNightWild" }\n')
        extra += ["-file", str(harness)]
    paired.run(name, steps, hold, 1, True, extra)
    runs = REVIEW / "run"
    for line in paired.read(runs / f"{name}-df.log").splitlines():
        if "torch" in line:
            print("df", line[:160])
    for line in paired.read(runs / f"log-{name}.txt").splitlines():
        if line.startswith("DDLIGHTS") or line.startswith("LN "):
            print("uz", line[:160])


def sheet(name):
    import brightness
    import sidebyside
    runs = REVIEW / "run"
    rows = brightness.compare(runs / f"{name}-dfshots", runs / f"{name}-shots", runs / f"{name}-df.log", 8)
    paths = []
    for n, _label, _a, _b, _c, _d, doom in rows:
        paths += [str(runs / f"{name}-dfshots" / f"step{n}.png"), str(runs / f"{name}-shots" / doom)]
    if paths:
        sys.argv = ["sidebyside", str(runs / f"{name}-sheet.png")] + paths
        sidebyside.main()
        print("sheet", runs / f"{name}-sheet.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["stage", "run", "sheet"])
    ap.add_argument("name", nargs="?", default="town")
    ap.add_argument("--from", dest="src", default=str(FROM))
    ap.add_argument("--uzdoom-build", default="uzdoom-outdoorpacks")
    ap.add_argument("--wild", action="store_true")
    ap.add_argument("--no-drla", action="store_true", help="leave out the DRLA packages")
    ap.add_argument("--steps", default="12:0 22:0 2:0")
    ap.add_argument("--hold", type=float, default=8)
    ap.add_argument("--doom-args", nargs=argparse.REMAINDER, default=[])
    a = ap.parse_args()
    setup(Path(a.src), a.uzdoom_build)
    if a.command == "stage":
        stage(Path(a.src))
    elif a.command == "run":
        run(a.name, a.wild, a.steps, a.hold, a.doom_args, a.no_drla)
    else:
        sheet(a.name)
