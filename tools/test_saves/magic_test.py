"""Magic Test save: every spell the player can get, the spellmaker, maxed magic skills, gold, and awake monsters.

  python tools/test_saves/magic_test.py [--game DIR] [--saves DIR] [--base ZDS] [--work DIR]

Regenerates "Magic Test" in the owner's save folder (default D:\\dev\\DoomDaggerfall-loop\\play\\run\\saves), replacing
the previous magictest*.zds and nothing else. See README.md next to this file.

How (the Gun Test's bake, gun_test.py, with three additions):
- The script edits the base save's Daggerfall half into a plain save: the six magic skills at 100, Intelligence and
  Willpower 100, the spell point multiplier at 3x Intelligence, 500,000 gold, named "Magic Tester".
- Daggerfall runs with -dftestsavemagic (DoomerfallTestSaveMagic.cs, test only): once the save has loaded it fills the
  spellbook from the game's own tables (every spell the Mages Guild sells, and one spellmaker spell for every effect
  Doomerfall can cast), makes the player a Mages Guild member, fills magicka, and logs each spell.
- Doom runs with the bake mod (magic_bake.zs, test only, never in the save): it walks the player out of Privateer's
  Hold and into the Gothway Garden Mages Guild through Doom's own doors (Daggerfall follows, as in play), then places
  the awake monsters. Then Doom saves, loads the bundle back as the Load menu does, and the script checks it.
"""
import argparse
import json
import re
import shutil
import struct
import sys
import time
import zipfile
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gun_test as g  # noqa: E402  (the shared bake: install, staging, session, base save)

PREFIX = "magictest"  # every generated file starts with this; nothing else in the save folder is touched
FILE = "magictest"
TITLE = "Magic Test"
MAGIC_SKILLS = ["Destruction", "Restoration", "Illusion", "Alteration", "Thaumaturgy", "Mysticism"]
GOLD = 500000
GUILD_SPACE = "8325824"  # the Gothway Garden Mages Guild, next to Privateer's Hold (work/notes/20261201-161356-questsbasic.md)
TOWN_DDT = "T07154.ddt"
ROLES = ["pack", "pack", "pack", "pack", "leader", "boss", "titan", "quest"]


def ddt_lumps(path):
    """The lumps of a converted town (.ddt), as tools/quest_foes/quest_foes.py reads them."""
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def bake_mod(game, out):
    """The bake mod with the install's door data: Privateer's Hold's exit and the guild's town door."""
    data = game / "data"
    doors = [l.split() for l in ddt_lumps(data / "cache" / TOWN_DDT)["DDDOORS"].decode().splitlines() if l.strip()]
    guild = next(d for d in doors if d[0] == "0" and d[1] == GUILD_SPACE and d[2] == "0")
    with zipfile.ZipFile(data / "privateershold_doors.pk3") as z:
        dexit = next(l.split()[1:6] for l in z.read("DDDUNGN").decode().splitlines() if l.startswith("exit"))
    text = (Path(__file__).parent / "magic_bake.zs").read_text()
    text = text.replace("@DEXIT@", ", ".join(dexit)).replace("@GUILD@", ", ".join(guild[3:8])).replace("@GUILD_ID@", GUILD_SPACE)
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("zscript.txt", text)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "MTBake" }\n')
    return out


def plain_save(files, folder, save_name):
    folder.mkdir(parents=True)
    for name, data in files.items():
        if not name.startswith("Doomerfall"):  # as gun_test: a plain save leaves Doomerfall's ledgers out
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(data)
    info = json.loads(files["SaveInfo.txt"])
    info["saveName"] = save_name
    info["characterName"] = "Magic Tester"
    (folder / "SaveInfo.txt").write_text(json.dumps(info, indent=4))
    data = json.loads(files["SaveData.txt"])
    player = data["playerData"]["playerEntity"]
    player["name"] = "Magic Tester"
    for s in MAGIC_SKILLS:
        player["skills"][s] = 100
    player["stats"]["Intelligence"] = 100
    player["stats"]["Willpower"] = 100
    player["careerTemplate"]["SpellPointMultiplier"] = "Times_3_00"  # the highest a class can have
    player["careerTemplate"]["SpellPointMultiplierValue"] = 3.0
    player["careerTemplate"]["NoRegenSpellPoints"] = False
    player["careerTemplate"]["SpellAbsorption"] = ""
    player["goldPieces"] = GOLD
    (folder / "SaveData.txt").write_text(json.dumps(data, indent=4))


def spells_logged(text):
    """(source, name, target, effects, castable) for each spell line of DoomerfallTestSaveMagic's log."""
    out = []
    for m in re.finditer(r"testsave magic: spell (\w+) \| (.*?) \| (\w+) \| ([^|]*) \| cost (\d+) \| (.*)", text):
        out.append((m.group(1), m.group(2), m.group(3), m.group(4), m.group(6).startswith("castable")))
    return out


def bake(game, base, work):
    lines = []
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    data_args = g.install_args(game)
    bake_dir = g.stage_game(game, work)
    folder = bake_dir / "dfu" / "PortableAppdata" / "Saves" / "SAVE900"
    plain_save(g.base_files(base), folder, "MagicTest")
    run = work / "run"
    magic_log = run / "testsave-magic.txt"
    mod = bake_mod(game, work / "magic_bake.pk3")
    s = g.Session(bake_dir, data_args, run, "MagicTest", extra_uz=["-file", str(mod)], extra_dfu=["-dftestsavemagic", str(magic_log)])
    started = time.time()
    try:
        if not s.wait(lambda: "plain load: both games running" in g.read(s.df_log) and "flags 0 done" in g.read(s.df_log), 150):
            return False, None, lines + [f"FAIL: the plain save did not load ({s.fatal() or 'timeout'})"]
        lines.append(f"plain save loaded in {time.time() - started:.0f} s")
        if not s.wait(lambda: "testsave magic: ready" in g.read(magic_log) or "testsave magic: error" in g.read(magic_log), 60):
            return False, None, lines + [f"FAIL: the spellbook was not filled ({s.fatal() or 'timeout'})"]
        ready = re.search(r"testsave magic: (ready.*|error.*)", g.read(magic_log)).group(1)
        lines.append("Daggerfall: " + ready)
        if ready.startswith("error"):
            return False, None, lines + ["FAIL: the test component failed"]
        # The bake mod walks out of the dungeon and into the guild. A walk-in greeting holds Doom paused; close it.
        end, pos = time.time() + 150, {}
        while time.time() < end and s.proc.poll() is None:
            pos = s.ask("pos", 5)
            if str(pos.get("map", "")).upper().startswith("DDS") and pos.get("df_phase") == 3:
                break
            if not pos:
                s.ask("con dd_qa_closeui", 2)
            if s.fatal():
                break
        if not str(pos.get("map", "")).upper().startswith("DDS"):
            return False, None, lines + [f"FAIL: did not reach the Mages Guild (last pos {pos}, {s.fatal() or 'timeout'})"]
        lines.append(f"in the Mages Guild (Doom map {pos['map']}) after {time.time() - started:.0f} s")
        time.sleep(4)
        s.ask("con dd_qa_closeui", 2)
        mark = len(g.read(s.console)) if s.console.exists() else 0
        s.ask("con netevent mtbake_spawn")
        # The monsters are awake and may hurt each other, so the save follows within a second of their roles.
        s.wait(lambda: len(re.findall(r"MTBAKE \w+ \w+ boss", g.read(s.console)[mark:])) >= len(ROLES), 10)
        roles = re.findall(r"MTBAKE (\w+) (\w+) boss (\d) rank (\d)", g.read(s.console)[mark:])
        lines.append(f"placed {len(roles)} monsters: " + "; ".join(f"{r} {c} (boss flag {b}, spell-immune {k})" for r, c, b, k in roles))
        if [r for r, *_ in roles] != ROLES:
            return False, None, lines + [f"FAIL: want the roles {ROLES}"]
        before = g.read(s.console).lower().count("game saved")
        s.ask(f'con save {FILE} "{TITLE}"')
        if not s.wait(lambda: g.read(s.console).lower().count("game saved") > before, 60):
            return False, None, lines + [f"FAIL: Doom did not save ({s.fatal() or 'timeout'})"]
        bundle = run / "saves" / f"{FILE}.zds"
        lines.append(f"saved {bundle.name}, {bundle.stat().st_size // 1024} KB")
        mark_df, mark_con = len(g.read(s.df_log)), len(g.read(s.console))
        s.ask(f"con load {FILE}")
        if not s.wait(lambda: "both games resumed" in g.read(s.console)[mark_con:], 90):
            return False, bundle, lines + [f"FAIL: the bundle did not load back ({s.fatal() or 'timeout'})"]
        loaded_monsters = s.ask("actors 2000 60 monster")  # at once, before the awake monsters can change the count
        time.sleep(3)
        s.ask("con dd_qa_closeui", 2)
        lines += check(bundle, spells_logged(g.read(magic_log)), loaded_monsters, len(ROLES), s.ask("pos"),
                       g.read(s.uz_log) + g.read(s.console)[mark_con:], g.read(s.df_log)[mark_df:])
        ok = not any(l.startswith("FAIL") or "  FAIL" in l for l in lines)
    finally:
        s.close()
    if ok:
        lines += fresh_load(bake_dir, data_args, work / "fresh", bundle, len(ROLES))
    return not any(l.startswith("FAIL") or "  FAIL" in l for l in lines), bundle, lines


def fresh_load(bake_dir, data_args, run, bundle, saved_count):
    """Loads the finished bundle in a new session with only the install's own mods (no bake mod, no test flag), as the
    owner's play.bat would, and checks it. The session first loads the plain save (the only way the test session starts
    a game), then the bundle through Doom's console load."""
    lines = []
    if run.exists():
        shutil.rmtree(run)
    s = g.Session(bake_dir, data_args, run, "MagicTest")
    try:
        if not s.wait(lambda: "plain load: both games running" in g.read(s.df_log) and "flags 0 done" in g.read(s.df_log), 150):
            return [f"FAIL: fresh session: the game did not start ({s.fatal() or 'timeout'})"]
        time.sleep(3)
        shutil.copy2(bundle, run / "saves" / bundle.name)
        mark_con = len(g.read(s.console))
        s.ask(f"con load {bundle.stem}")
        if not s.wait(lambda: "both games resumed" in g.read(s.console)[mark_con:], 90):
            return [f"FAIL: fresh session: the save did not load ({s.fatal() or 'timeout'})"]
        monsters = s.ask("actors 2000 60 monster").get("actors", [])
        time.sleep(2)
        s.ask("con dd_qa_closeui", 2)
        pos = s.ask("pos")
        bad = [l for l in (g.read(s.uz_log) + g.read(s.console)[mark_con:]).splitlines() if re.search(r"desync|FAILED|load failed|mismatch|Unknown class|unknown actor", l, re.I)]
        lines.append(f"fresh session without the bake mod: loaded into {pos.get('map')}, {len(monsters)} monsters (saved {saved_count}), "
                     f"desync or failure lines {len(bad)}"
                     + ("" if len(monsters) == saved_count and str(pos.get("map", "")).upper().startswith("DDS") and not bad else f"  FAIL: {bad[:3]}"))
        s.ask(f'con screenshot "{(run / "loaded.png").as_posix()}"')
        time.sleep(2)
        return lines
    finally:
        s.close()


def check(bundle, logged, actors, saved_count, pos, uz_text, df_after):
    out = []
    with zipfile.ZipFile(bundle) as z:
        data = json.loads(z.read("doomerfall/daggerfall/SaveData.txt"))
        title = json.loads(z.read("info.json")).get("Title")
    pd = data["playerData"]
    player = pd["playerEntity"]
    book = [s["Name"] for s in player["spellbook"]]
    want = [name for _, name, _, _, _ in logged]
    shop = sum(1 for src, *_ in logged if src == "shop")
    maker = sum(1 for src, *_ in logged if src == "maker")
    castable = sum(1 for *_, c in logged if c)
    out.append(f"bundle spellbook {len(book)} spells (want {len(want)}: {shop} shop, {maker} spellmaker; {castable} castable from Doom)"
               + ("" if sorted(book) == sorted(want) and want else "  FAIL: the spellbook differs"))
    skills = {s: player["skills"][s] for s in MAGIC_SKILLS}
    out.append(f"bundle magic skills {skills}" + ("" if set(skills.values()) == {100} else "  FAIL: wrong skills"))
    stats = player["stats"]
    out.append(f"bundle Intelligence {stats['Intelligence']}, Willpower {stats['Willpower']}, spell points x{player['careerTemplate']['SpellPointMultiplierValue']}, "
               f"magicka {player['currentMagicka']}, gold {player['goldPieces']}"
               + ("" if player["goldPieces"] == GOLD and stats["Intelligence"] == 100 and player["currentMagicka"] >= 300 else "  FAIL: stats, magicka or gold"))
    # Saved as [{"Key": FactionFile.GuildGroups, "Value": membership}]; MagesGuild = 10.
    mages = next((m["Value"] for m in pd.get("guildMemberships") or [] if m.get("Key") in (10, "MagesGuild")), None)
    out.append(f"bundle Mages Guild membership {json.dumps(mages)[:120]}" + ("" if mages else "  FAIL: not a member"))
    out.append(f"bundle title \"{title}\", inside building {pd['playerPosition'].get('insideBuilding')}"
               + ("" if pd["playerPosition"].get("insideBuilding") else "  FAIL: not inside the guild"))
    monsters = actors.get("actors", [])
    out.append(f"after load: Doom map {pos.get('map')}, {len(monsters)} monsters within 2000 units (saved {saved_count}): " + ", ".join(m["class"] for m in monsters)
               + ("" if len(monsters) == saved_count == len(ROLES) else f"  FAIL: want {len(ROLES)} saved and loaded"))
    bad = [l for l in uz_text.splitlines() if re.search(r"desync|FAILED|load failed|mismatch", l, re.I)]
    out.append(f"desync or failure lines: {len(bad)}" + (f"  FAIL: {bad[:3]}" if bad else ""))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", type=Path, default=g.LOOP / "play", help="the install whose builds and mods make the save")
    ap.add_argument("--saves", type=Path, help="where the finished save goes (default <game>\\run\\saves)")
    ap.add_argument("--base", type=Path, default=g.LOOP / "review" / "test-saves" / "base.zds",
                    help="a Doomerfall save in Privateer's Hold to start from (only its Daggerfall half is used)")
    ap.add_argument("--work", type=Path, default=g.LOOP / "review" / "test-saves" / "work-magic")
    a = ap.parse_args()
    game, base, work = a.game.resolve(), a.base.resolve(), a.work.resolve()
    saves_dir = (a.saves or game / "run" / "saves").resolve()
    report = [f"Magic Test regenerated {time.strftime('%Y-%m-%d %H:%M')} from {game}, base {base}, into {saves_dir}"]
    ok, bundle, lines = bake(game, base, work)
    report += lines
    if ok:
        saves_dir.mkdir(parents=True, exist_ok=True)
        before = sorted(p.name for p in saves_dir.iterdir())
        for old in saves_dir.glob(PREFIX + "*.zds"):
            old.unlink()
        shutil.copy2(bundle, saves_dir / bundle.name)
        after = sorted(p.name for p in saves_dir.iterdir())
        report += [f"save folder before ({len(before)}): {before}", f"save folder after ({len(after)}): {after}"]
        same = [n for n in before if not n.startswith(PREFIX)] == [n for n in after if not n.startswith(PREFIX)]
        report.append("other saves untouched: " + ("yes" if same else "NO"))
        ok = same
    else:
        report.append("The save failed: the save folder was not changed.")
    report.append("RESULT: " + ("PASS" if ok else "FAIL"))
    (work / "report.txt").write_text("\n".join(report) + "\n")
    print("\n".join(report))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
