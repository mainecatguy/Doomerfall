"""Assembles the current playable Doomerfall from this checkout. Saves and settings in its run folder are kept.

Usage: install.py [target folder] [--build-dir DIR] [--keep-data] [--expanded-inventory ZIP-OR-FOLDER]
Builds UZDoom, the bridge, and the launcher, and copies this checkout's Daggerfall Unity build, which must already be
built. Then it builds the converter and item sprite tool from this checkout and makes every data file with them, so
the maps, the town cache, and the sprites always match the code. --keep-data skips the data step.
Everything generated stays outside the repository: tool builds and scratch maps go under the build folder.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LOOP = Path(r"D:\dev\DoomDaggerfall-loop")
SOUND_DLLS = Path(r"D:\dev\DoomDaggerfall-build\uzdoom-launcher\Release")
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
ARENA2 = GAME / "DAGGER" / "ARENA2"
DUNGEON = "Privateer's Hold"
TOWN_GROUPS = [7154]  # Converted ahead of time. Other places convert on first visit into the same cache.
OVERWORLD_START = ["--start-tile", "26592,36608", "--start-angle", "180"]  # As in the earlier play data.

PLAY = r'''@echo off
rem Doomerfall: choose New Game in Doom's menu. Doom's Use (E) picks up what you look at (crouch to Steal), talks, opens shops and containers, and opens doors; health and ammo pick up by touch. Q is Info (inspect what you look at), I opens the inventory, K opens fast travel, J opens the quest journal, P opens the character sheet, Backspace opens the spellbook, Y shows where you are, the time and your health, T opens the transport menu (foot, horse, cart, ship), Z opens the rest window. N is Find NPC: pick one of your quests' NPCs (or type part of a name) and it points to their building.
rem Rebind them in Options, Customize Controls, Doomerfall Controls.
rem @TRY@
set "HERE=%~dp0"
set "DATA=%HERE%data"
set "DF=@DAGGER@"
if not exist "%HERE%run\saves" mkdir "%HERE%run\saves"
set BINDS=
if not exist "%HERE%run\uzdoom.ini" set BINDS=--uzdoom-arg +bind --uzdoom-arg q --uzdoom-arg "netevent df_info" --uzdoom-arg +bind --uzdoom-arg i --uzdoom-arg "netevent df_inventory" --uzdoom-arg +bind --uzdoom-arg k --uzdoom-arg "netevent df_fast_travel" --uzdoom-arg +bind --uzdoom-arg j --uzdoom-arg "netevent df_journal" --uzdoom-arg +bind --uzdoom-arg z --uzdoom-arg "netevent df_rest" --uzdoom-arg +bind --uzdoom-arg p --uzdoom-arg "netevent df_character" --uzdoom-arg +bind --uzdoom-arg backspace --uzdoom-arg "netevent df_spellbook" --uzdoom-arg +bind --uzdoom-arg y --uzdoom-arg "netevent df_status" --uzdoom-arg +bind --uzdoom-arg t --uzdoom-arg "netevent df_transport" --uzdoom-arg +bind --uzdoom-arg u --uzdoom-arg "netevent df_skills" --uzdoom-arg +bind --uzdoom-arg x --uzdoom-arg "netevent df_cast"
start "" "%HERE%doomerfall-launcher.exe" --nodraw --uzdoom "%HERE%uzdoom\uzdoom.exe" --dfu "%HERE%dfu\DaggerfallUnity.exe" --iwad "@IWAD@" @MODS_FIRST@--mod "@MODS@\DoomRL_Arsenal_1.1.5.pk3" --mod "@MODS@\DoomRL_Monsters_Beta_7.3.pk3" --mod "@MODS@\drlax_1.2b.pk3" --mod "%DATA%\ddruntime.pk3" --mod "%DATA%\overworld.pk3" --mod "%DATA%\privateershold.wad" --mod "%DATA%\privateershold_mesh.pk3" --mod "%DATA%\privateershold_doors.pk3" --mod "%HERE%dfitems.pk3" --mod "%HERE%doomerfall.pk3" --mod "%HERE%doomerfall-drla.pk3"@MODS_LAST@ --uzdoom-cwd "%HERE%run" --log "%HERE%run\launcher.log" --uzdoom-arg -dfflow --uzdoom-arg -config --uzdoom-arg "%HERE%run\uzdoom.ini" --uzdoom-arg -savedir --uzdoom-arg "%HERE%run\saves" --uzdoom-arg -dfbridgelog --uzdoom-arg "%HERE%run\uz.log" --uzdoom-arg -ddtowncache --uzdoom-arg "%DATA%\cache" --uzdoom-arg -ddconverter --uzdoom-arg "%DATA%\converter\DungeonConverter.exe" --uzdoom-arg -ddarena2 --uzdoom-arg "%DF%\ARENA2" --uzdoom-arg +wipetype --uzdoom-arg 0 --uzdoom-arg +i_pauseinbackground --uzdoom-arg 0 --uzdoom-arg +i_soundinbackground --uzdoom-arg 1 --uzdoom-arg +dd_dev --uzdoom-arg 1 --dfu-arg -dfflow --dfu-arg "%DF%" --dfu-arg -dfbridgelog --dfu-arg "%HERE%run\df.log" --dfu-arg -screen-fullscreen --dfu-arg 0 --dfu-arg -screen-width --dfu-arg 1280 --dfu-arg -screen-height --dfu-arg 800 %BINDS%
'''

# What to try, for the owner. One line each, written into play.bat as rem lines.
TRY = [
    "What to try in this build ({commit}). If a key does nothing, bind it in Options, Customize Controls, Doomerfall Controls.",
    " 1. Every Daggerfall weapon or shield in loot, shops, quest rewards and starting gear is now a Doom gun of the same material, with its name and enchantments, and Silver or better is drawn in its material's colour; arrows become bullets. Visit a weaponsmith's shelves.",
    " 2. Shop ammo comes in lots: weapon smiths and armourers carry one rare material, general stores about 200 of each basic kind. Ammo costs three times as much (9 gold a bullet, 27 a shell, 90 a rocket or cell).",
    " 3. Closed shops and locked houses stay shut by Daggerfall's hours. Pick the lock (place 1 to 5 marks with Use or Fire; Escape quits) or cast Open.",
    " 4. Soul Trap a Doom monster and kill it: its soul fills an empty soul gem the item maker accepts. A worn, empty Azura's Star fills from any kill.",
    " 5. Touch spells hit what is in punch reach. Paralyze, Silence, Pacify and Charm are stopped by walls and closed doors.",
    " 6. Civil War armies attack you on sight or sound and still fight each other. Quest targets stay out of other monsters' fights.",
    " 7. Corpses decay after 3 game days; what they dropped stays. Monster drops and piles you drop survive leaving and loading.",
    " 8. Monsters placed in dungeons mostly face the nearest door they can see. Supply crate piles are gone from dungeons.",
    " 9. The world repeats: the same quest giver at the same place and minute offers the same quest, and the same container or enemy holds the same loot, also after a load.",
    "10. The BFG 9000 is uncommon in shops, quest rewards and dungeon loot.",
    "11. Fast travel to a big town you never visited waits for Doom to build it. Use works on witches at covens.",
    "12. Loading a save closes open Daggerfall windows and keeps your magicka exact. Doom starts fullscreen or windowed as last set in Options. Saves made inside a dungeon in an older build may not load.",
    "13. Guns heat up and shimmer as you fire (still being tuned). You can fall twice as far before it hurts, and footsteps follow the ground.",
]


def try_lines():
    """The TRY lines with the checkout's branch and commit, read from git."""
    git = ["git", "-C", str(REPO)]
    branch = subprocess.check_output(git + ["rev-parse", "--abbrev-ref", "HEAD"], text=True).strip()
    commit = subprocess.check_output(git + ["rev-parse", "--short", "HEAD"], text=True).strip()
    return [TRY[0].format(commit=f"{branch} at {commit}")] + TRY[1:]


def run(args, **kw):
    subprocess.check_call([str(a) for a in args], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, **kw)


def build(source, out, target):
    run(["cmake", "-S", REPO / source, "-B", out, "-G", "Visual Studio 18 2026", "-A", "x64"])
    run(["cmake", "--build", out, "--config", "Release", "--target", target, "--parallel", "6"])
    return out / "Release"


def replace_tree(source, destination):
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(source, destination)
    return destination


def isolate_registry(dfu):
    # Unity picks its registry key from the product name, so this copy must not share the owner's Daggerfall settings.
    managers = dfu / "DaggerfallUnity_Data" / "globalgamemanagers"
    data = managers.read_bytes()
    stock, private = b"\x10\0\0\0Daggerfall Unity", b"\x10\0\0\0Doomerfall Local"
    if stock in data:
        managers.write_bytes(data.replace(stock, private))
    elif private not in data:
        raise SystemExit("could not isolate the Daggerfall registry key")


def install_expanded_inventory(dfu, build_dir, source=None):
    """Expanded Inventory's pictures. Its code is part of the Daggerfall Unity build; the pictures are edits of
    Daggerfall's art, so they come from the owner's download (by default in GameMods), never from the repository.
    source may be a folder of PNGs, a folder holding the download, or the download (.zip or .dfmod) itself."""
    source = Path(source) if source else GAME.parent / "GameMods" / "ExpandedInventory"
    textures = source / "Textures" if source.is_dir() else source
    if source.is_dir() and any(source.glob("INVE00I0.png")):
        textures = source
    if not textures.is_dir():
        zips = [source] if source.is_file() else sorted(source.glob("*.zip")) + sorted(source.glob("*.dfmod"))
        if not zips:
            print("Expanded Inventory: no download in", source, "- Daggerfall's own inventory window will be used")
            return
        out = build_dir / "expanded-inventory"
        run([sys.executable, REPO / "tools" / "expanded_inventory" / "extract.py", zips[-1], out, "--no-decompile"])
        textures = out / "textures"
    target = dfu / "DaggerfallUnity_Data" / "StreamingAssets" / "ExpandedInventory"
    target.mkdir(parents=True, exist_ok=True)
    for png in textures.glob("*.png"):
        shutil.copy2(png, target / png.name)
    print("Expanded Inventory: pictures from", textures)


def install_mod_compat(target):
    """Schism and Walpurgis, when both are in GameMods: Doomerfall's patched copies of them, made from the owner's own
    files by scripts/modcompat/patch_mods.py, load before DRLA, and modcompat.pk3 loads last. Load order: Walpurgis,
    Schism, Schism's patch, DRLA Arsenal, DRLA Monsters, DRLA X, Doomerfall's pk3s, modcompat.pk3.
    Returns the play.bat --mod text that goes before DRLA and after doomerfall-drla.pk3."""
    mods = GAME.parent / "GameMods"
    if not ((mods / "Schism_097D.pk3").exists() and (mods / "+Walpurgis-JT-1.0-A.pk3").exists()):
        print("Schism and Walpurgis: not both in", mods, "- DRLA only")
        return "", ""
    out = target / "modcompat"
    run([sys.executable, REPO / "scripts" / "modcompat" / "patch_mods.py", "--mods", mods, "--wads", GAME / "wads", "--out", out])
    run([sys.executable, REPO / "scripts" / "modcompat" / "build_pk3.py", target / "modcompat.pk3"])
    names = [n for n in ("walpurgis-dfc.pk3", "schism-dfc.pk3", "schism-patch-dfc.pk3") if (out / n).exists()]
    return "".join('--mod "%HERE%modcompat\\' + n + '" ' for n in names), ' --mod "%HERE%modcompat.pk3"'


def make_data(build_dir, target):
    """Every data file from this checkout's converter. Built in a staging folder, then swapped in whole."""
    stage, scratch = build_dir / "play-data", build_dir / "play-scratch"
    for folder in (stage, scratch):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
    converter = stage / "converter"
    run(["dotnet", "build", REPO / "tools" / "dungeon_converter" / "DungeonConverter.csproj", "-c", "Release", "-v", "q", "-o", converter,
         f"-p:DungeonConverterBuildRoot={build_dir / 'play-converter'}\\"])
    exe = converter / "DungeonConverter.exe"
    arena2 = ["--arena2", ARENA2]
    print("data: shared runtime package")
    run([exe, "--runtime-assets", "--out", stage / "ddruntime.pk3", *arena2,  # with Daggerfall Unity's smooth HUD font
         "--dfu-fonts", REPO / "daggerfall-unity-master" / "Assets" / "Resources" / "Fonts"])
    print("data:", DUNGEON)
    dungeon = scratch / "dungeon"
    run([exe, DUNGEON, "--out", dungeon, "--exact-shape", *arena2])  # The map, its doors, and its pickups.
    run([exe, DUNGEON, "--export-mesh", "--runtime-dungeon", "--out", dungeon, *arena2])
    slug = "".join(c for c in DUNGEON if c.isalnum()).lower()
    for suffix in (".wad", "_mesh.pk3", "_doors.pk3"):
        shutil.copy2(dungeon / (slug + suffix), stage / (slug + suffix))
    # Grid collision for play-grid.bat, the fallback; the models, doors and actions are the same packages.
    grid = scratch / "dungeon-grid"
    run([exe, DUNGEON, "--out", grid, "--grid-shape", *arena2])
    (stage / "grid").mkdir()
    shutil.copy2(grid / (slug + ".wad"), stage / "grid" / (slug + ".wad"))
    print("data: overworld")
    world = scratch / "world"
    run([exe, "--world", "--out", world, *arena2])
    run([sys.executable, REPO / "tools" / "overworld" / "gen_overworld.py", "--out", stage / "overworld.pk3", "--world-dir", world,
         "--ground-from", stage / "ddruntime.pk3", *OVERWORLD_START])
    # Exact-shape towns are the default (play.bat, play-dev.bat); play-grid.bat has its own cache of grid towns, so
    # neither shape reuses the other's maps (cache files do not record the shape).
    cache, cache_grid = stage / "cache", stage / "cache-grid"
    cache.mkdir()
    cache_grid.mkdir()
    for group in TOWN_GROUPS:
        print("data: town", group)
        run([exe, "--group", group, "--ddt", cache / f"T{group:05d}.ddt", "--out", scratch / f"town{group}", *arena2])
        run([exe, "--group", group, "--grid-shape", "--ddt", cache_grid / f"T{group:05d}.ddt", "--out", scratch / f"town{group}-grid", *arena2])
    print("data: item sprites")
    templates = REPO / "daggerfall-unity-master" / "Assets" / "StreamingAssets" / "ItemTemplates.txt"
    if not templates.exists():
        templates = next((REPO / "daggerfall-unity-master" / "Assets").rglob("ItemTemplates.txt"))
    run(["dotnet", "run", "-c", "Release", "-v", "q", "--project", REPO / "tools" / "item_gallery" / "ItemGallery.csproj",
         f"-p:ItemGalleryBuildRoot={build_dir / 'play-item-gallery'}\\", "--",
         ARENA2, templates, REPO / "mods" / "daggerfall_items", stage / "dfitems.pk3", scratch / "dfitems-manifest.tsv"])
    shutil.move(str(stage / "dfitems.pk3"), str(target / "dfitems.pk3"))
    replace_tree(stage, target / "data")  # Cached towns must come from the same converter as the packaged data.


def grid_play(play):
    """play.bat with the old grid dungeon collision instead of exact shape (tools/dungeon_converter/ExactShape.cs): the
    converter reads DD_GRID_SHAPE, dungeons convert into their own cache, and Privateer's Hold uses its grid map."""
    for old, new in (('set "HERE=%~dp0"', 'set "HERE=%~dp0"\nset "DD_GRID_SHAPE=1"'),
                     ('"%DATA%\\cache"', '"%DATA%\\cache-grid"'),
                     ('"%DATA%\\privateershold.wad"', '"%DATA%\\grid\\privateershold.wad"')):
        if old not in play:
            raise SystemExit("play-grid.bat: template changed, missing " + old)
        play = play.replace(old, new, 1)
    return play.replace("rem Doomerfall:", "rem Doomerfall with the old grid dungeon collision (fallback).\nrem Doomerfall:", 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", nargs="?", type=Path, default=LOOP / "play")
    ap.add_argument("--build-dir", type=Path, default=REPO.parent / "DoomDaggerfall-build", help="native builds, tool builds, and scratch data")
    ap.add_argument("--keep-data", action="store_true", help="keep the target's data and sprites instead of rebuilding them")
    ap.add_argument("--expanded-inventory", type=Path, help="Expanded Inventory's download (.zip), or a folder of its pictures; default GameMods\\ExpandedInventory")
    args = ap.parse_args()
    target, build_dir = args.target.resolve(), args.build_dir.resolve()

    bridge = build("bridge", build_dir / "bridge", "doomerfall_bridge")
    launcher = build("launcher", build_dir / "launcher", "doomerfall-launcher")
    target.mkdir(parents=True, exist_ok=True)

    uzdoom = replace_tree(build("UZDoom", build_dir / "uzdoom", "zdoom"), target / "uzdoom")  # Always rebuilt, so it matches this checkout's bridge.
    (uzdoom / "check.ini").unlink(missing_ok=True)
    for dll in ("sndfile.dll", "soft_oal.dll"):
        shutil.copy2(SOUND_DLLS / dll, uzdoom / dll)

    dfu = replace_tree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", target / "dfu")
    plugins = dfu / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(bridge / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (dfu / "Portable.txt").write_text("")
    isolate_registry(dfu)
    install_expanded_inventory(dfu, build_dir, args.expanded_inventory)

    if not args.keep_data:
        make_data(build_dir, target)
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(target / "doomerfall.pk3")])
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), "--drla", str(target / "doomerfall-drla.pk3")])  # DRLA is always loaded here.
    shutil.copy2(launcher / "doomerfall-launcher.exe", target / "doomerfall-launcher.exe")
    shutil.copy2(REPO / "credits.txt", target / "credits.txt")  # Every distribution carries the credits (rifles 02).
    first, last = install_mod_compat(target)

    play = PLAY.replace("@DAGGER@", str(GAME / "DAGGER")).replace("@IWAD@", str(GAME / "wads" / "DOOM2.WAD")).replace("@MODS@", str(GAME.parent / "GameMods"))
    play = play.replace("@TRY@", "\nrem ".join(try_lines())).replace("@MODS_FIRST@", first).replace("@MODS_LAST@", last)
    (target / "play.bat").write_text(play, newline="\r\n")
    # Dev mode: half of all dungeons start discovered on the travel map (DoomerfallDevTravel.cs).
    dev = play.replace("--dfu-arg -dfflow", "--dfu-arg -dfdevtravel --dfu-arg -dfflow", 1)
    (target / "play-dev.bat").write_text(dev, newline="\r\n")
    (target / "play-grid.bat").write_text(grid_play(play), newline="\r\n")
    (target / "play-exact.bat").unlink(missing_ok=True)  # Gone: play.bat is exact shape now.
    print("installed", target)


if __name__ == "__main__":
    main()
