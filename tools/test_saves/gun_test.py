"""Gun Test saves: every gun Doomerfall supports, in every material, with ammo of every type in every tier.

  python tools/test_saves/gun_test.py [--game DIR] [--saves DIR] [--base ZDS] [--guns-per-part N] [--skills 0,25,50,75,100]
                                      [--only SKILL:PART] [--plan]

Regenerates the Gun Test in the owner's save folder (default D:\\dev\\DoomDaggerfall-loop\\play\\run\\saves), replacing
the previous guntest-*.zds files and nothing else. See README.md next to this file.

How: the guns come from Daggerfall Unity's weapon table (Assets/Resources/Doomerfall/WeaponValues.txt, the set the play
mods load), the ammo types and tiers from DoomerfallAmmo.cs and DoomerfallAmmoTiers.cs, so new guns and tiers appear by
themselves. For each part and skill level the script edits the Daggerfall half of a base Doomerfall save (a plain save:
no Doom half), then "bakes" it: a paired session on a private copy of the game loads it (Daggerfall's Load window, as a
player loading a plain save), places the training dummy, and has Doom save it with the console's save command, so the
bundle is in today's format with both halves. The same session then loads the finished bundle from Doom's side and
checks it (inventory, ammo, skills, dummy). Results and logs: <work>\\report.txt and <work>\\<part>\\.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LOOP = Path(r"D:\dev\DoomDaggerfall-loop")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
DFU_SCRIPTS = REPO / "daggerfall-unity-master" / "Assets" / "Scripts" / "Doomerfall"
WEAPON_TABLE = REPO / "daggerfall-unity-master" / "Assets" / "Resources" / "Doomerfall" / "WeaponValues.txt"
# Whole words: DRLA has a "Midas_Statue_Fatality". The DRLA set prints "Script error" lines in its menus at every start; a
# script error that matters stops the load, which the waits catch.
FATAL = re.compile(r"Fatal|FATAL|VM execution aborted")
PREFIX = "guntest-"  # every generated file starts with this; nothing else in the save folder is touched
MATERIALS = ["Iron", "Steel", "Silver", "Elven", "Dwarven", "Mithril", "Adamantium", "Ebony", "Orcish", "Daedric"]  # WeaponMaterialTypes 0-9
GUN_SKILLS = ["Pistols", "Rifles", "Automatics", "Shotguns", "Explosives", "EnergyWeapons", "Melee"]  # DFCareer.Skills 4-10, as saved
HAULING_SAVED_NAME = "Centaurian"  # DFCareer.Skills.Hauling = 11 keeps the old field name in saves
AMMO_ROUNDS = [600, 200, 100, 600]  # per stack and tier: bullets, shells, rockets, cells (Doom's own maximum takes what fits)
GOLD = 100000
PROBE_INVENTORY = False
DUMMY = "BaronOfHell"  # stock, no DRLA replacement (as tools/qa/gunsweep.py): 1000 HP
ROLE_LABEL = {"pistol": "Pistols", "smg": "SMGs", "shotgun": "Shotguns", "rifle": "Rifles", "heavy": "Heavy", "launcher": "Launchers",
              "energy": "Energy", "superweapon": "Superweapons", "chainsaw": "Chainsaws", "greatsword": "Melee", "melee": "Melee"}


# ---------------------------------------------------------------- tables

def guns(weapon_set):
    """(pickup class, role, weapon class) for every weapon of the set but fists, in file order (DoomerfallWeaponValues.InSet)."""
    out = []
    for line in WEAPON_TABLE.read_text().splitlines():
        f = line.split()
        if len(f) >= 9 and f[0] == "weapon" and f[2].lower() == weapon_set.lower() and f[4] != "unarmed":
            out.append((f[8].split(",")[0], f[4], f[1]))
    return out


def ammo_tables():
    """Ammo types (template, name, base weight, base price) and tiers (name, material, price x, weight x) from the C# tables."""
    types = [(int(t), n, float(w), int(p)) for t, n, w, p in re.findall(
        r'template = (\d+), doomClass = "\w+", name = "([^"]+)", lowerName = "[^"]+", baseWeightKg = ([\d.]+)f, basePrice = (\d+)',
        (DFU_SCRIPTS / "DoomerfallAmmo.cs").read_text())]
    tiers = [(n, MATERIALS.index(m), int(p), float(w)) for n, m, p, w in re.findall(
        r'T\("(\w+)",\s*WeaponMaterialTypes\.(\w+),\s*[\d.]+,\s*(\d+),\s*([\d.]+)f', (DFU_SCRIPTS / "DoomerfallAmmoTiers.cs").read_text())]
    if len(types) < 4 or len(tiers) < 2:
        sys.exit(f"could not read the ammo tables ({len(types)} types, {len(tiers)} tiers): DoomerfallAmmo*.cs changed shape")
    return types, tiers


def ammo_template(type_index, types, tier):
    return types[type_index][0] if tier == 0 else 9200 + type_index * 10 + tier  # DoomerfallAmmoTiers.Template


def split(gun_list, per_part, small=8):
    """Parts by weapon role, in ROLE_LABEL order, so each save has one theme. A role with more than per_part gun classes is
    cut into even chunks; roles with fewer than `small` guns share one part. Returns (label, guns). Deterministic: the
    table's order within a role."""
    order = list(ROLE_LABEL)
    roles = {}
    for g in gun_list:
        roles.setdefault(g[1], []).append(g)
    parts, leftovers = [], []
    for role in sorted(roles, key=lambda r: order.index(r) if r in order else len(order)):
        group = roles[role]
        if len(group) < small:
            leftovers += group
            continue
        count = -(-len(group) // per_part)
        size = -(-len(group) // count)
        for i in range(count):
            label = ROLE_LABEL.get(role, role.title()) + (f" {i + 1} of {count}" if count > 1 else "")
            parts.append((label, group[i * size:(i + 1) * size]))
    if leftovers:
        labels = []
        for _, role, _ in leftovers:
            if ROLE_LABEL.get(role, role.title()) not in labels:
                labels.append(ROLE_LABEL.get(role, role.title()))
        parts.append((" and ".join(labels), leftovers))
    return parts


# ---------------------------------------------------------------- the game install

def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def install_args(game):
    """The iwad, mods and Daggerfall folder the install's play.bat uses, so the saves match the owner's mod set."""
    text = (game / "play.bat").read_text()
    env = {}
    for name, value in re.findall(r'^set "(\w+)=([^"]*)"', text, re.M):
        env[name] = value.replace("%~dp0", str(game) + "\\")
    expand = lambda s: re.sub(r"%(\w+)%", lambda m: env.get(m.group(1), m.group(0)), s)
    for name in list(env):
        env[name] = expand(env[name])
    launch = next(l for l in text.splitlines() if "doomerfall-launcher.exe" in l and l.startswith("start"))
    mods = [expand(m) for m in re.findall(r'--mod "([^"]+)"', launch)]
    iwad = expand(re.search(r'--iwad "([^"]+)"', launch).group(1))
    dagger = env.get("DF") or re.search(r'--dfu-arg -dfflow --dfu-arg "([^"]+)"', launch).group(1)
    return iwad, mods, expand(dagger)


def stage_game(game, work):
    """A private copy of the executables (Daggerfall's portable saves and settings live inside dfu)."""
    bake = work / "game"
    if bake.exists():
        shutil.rmtree(bake)
    bake.mkdir(parents=True)
    shutil.copytree(game / "dfu", bake / "dfu")
    shutil.copytree(game / "uzdoom", bake / "uzdoom")
    shutil.copy2(game / "doomerfall-launcher.exe", bake)
    saves = bake / "dfu" / "PortableAppdata" / "Saves"
    if saves.exists():
        shutil.rmtree(saves)
    saves.mkdir(parents=True)
    return bake


# ---------------------------------------------------------------- one save

def base_files(base):
    """Daggerfall's files of a Doomerfall bundle (its Doom half is left out: a plain save)."""
    prefix = "doomerfall/daggerfall/"
    with zipfile.ZipFile(base) as z:
        files = {e[len(prefix):]: z.read(e) for e in z.namelist() if e.startswith(prefix) and len(e) > len(prefix)}
        files["Screenshot.jpg"] = z.read("savepic.png")  # the Load window reads one; PNG bytes load fine
    return files


def plain_save(files, folder, save_name, part, skill, types, tiers):
    """Writes the plain Daggerfall save for one part and skill level. Returns what it put in."""
    folder.mkdir(parents=True)
    for name, data in files.items():
        if not name.startswith("Doomerfall"):  # Doomerfall's own ledgers describe the base's world; a plain save leaves them out
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(data)
    info = json.loads(files["SaveInfo.txt"])
    info["saveName"] = save_name
    info["characterName"] = "Gun Tester"
    (folder / "SaveInfo.txt").write_text(json.dumps(info, indent=4))

    data = json.loads(files["SaveData.txt"])
    player = data["playerData"]["playerEntity"]
    player["name"] = "Gun Tester"
    items = player["items"]
    gun_template = next(i for i in items if (i.get("className") or "").endswith("DoomerfallDoomItem") and "|gun|" in i["shortName"])
    ammo_item = next(i for i in items if (i.get("className") or "").endswith("DoomerfallAmmoItem"))
    keep = [i for i in items if not (i.get("className") or "").endswith(("DoomerfallDoomItem", "DoomerfallAmmoItem"))]
    uid = 0x7E000000  # fixed, so a part is the same every time
    added_guns, added_ammo = [], []
    for pickup, _, _ in part:
        for material, _ in enumerate(MATERIALS):
            item = dict(gun_template)
            # Weight and value are set by Daggerfall on load (DoomerfallWeaponValues.Apply in DoomerfallDoomItems.OnLoad).
            item.update(uid=uid, shortName=f"{pickup}|gun|", nativeMaterialValue=material, stackCount=1, legacyMagic=None, customMagic=None)
            keep.append(item)
            added_guns.append((pickup, material))
            uid += 1
    for t, (template, name, weight, price) in enumerate(types):
        for k, (tier_name, material, price_x, weight_x) in enumerate(tiers):
            item = dict(ammo_item)
            item.update(uid=uid, groupIndex=ammo_template(t, types, k), shortName=name if k == 0 else f"{tier_name} {name}",
                        stackCount=AMMO_ROUNDS[t] if t < len(AMMO_ROUNDS) else 200, weightInKg=round(weight * weight_x, 4),
                        value1=price * price_x, nativeMaterialValue=material)
            keep.append(item)
            added_ammo.append((t, k))
            uid += 1
    player["items"] = keep
    player["equipTable"] = [e if e in {i["uid"] for i in keep} else 0 for e in player["equipTable"]]
    for s in GUN_SKILLS:
        player["skills"][s] = skill
    player["skills"][HAULING_SAVED_NAME] = 100  # Hauling 100: the most a character can carry (the kit still weighs more)
    player["stats"]["Strength"] = 100
    player["goldPieces"] = GOLD
    (folder / "SaveData.txt").write_text(json.dumps(data, indent=4))
    return added_guns, added_ammo


# ---------------------------------------------------------------- the bake

class Session:
    def __init__(self, bake, data_args, run, save_name, extra_uz=(), extra_dfu=()):
        iwad, mods, dagger = data_args
        self.run = run
        (run / "saves").mkdir(parents=True)
        (run / "qa").mkdir()
        self.uz_log, self.df_log, self.console, self.launcher = run / "uz.log", run / "df.log", run / "log-console.txt", run / "launcher.log"
        data = Path(mods[0]).parent  # replaced below by the install's data folder
        data = next((Path(m).parent for m in mods if Path(m).name == "ddruntime.pk3"), data)
        uz = ["-config", str(run / "test.ini"), "-savedir", str(run / "saves"), "-dfbridgelog", str(self.uz_log), "-dfflow",
              "-dfplainloadtest", "once", "-dfuitest", "0", "-ddqa", str(run / "qa"), "-ddtowncache", str(data / "cache"),
              "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(Path(dagger) / "ARENA2"),
              "+logfile", "console", "+vid_fullscreen", "0", "+wipetype", "0",
              "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
        dfu = ["-dfbridgelog", str(self.df_log), "-dfflow", dagger, "-dfplainloadtest", save_name, "-dfmute",
               "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800"] + list(extra_dfu)
        uz += list(extra_uz)
        command = [sys.executable, QUIET, "--timeout", "240", "--", str(bake / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
                   "--uzdoom", str(bake / "uzdoom" / "uzdoom.exe"), "--dfu", str(bake / "dfu" / "DaggerfallUnity.exe"), "--iwad", iwad,
                   "--uzdoom-cwd", str(run), "--log", str(self.launcher)]
        for m in mods:
            command += ["--mod", m]
        for a in uz:
            command += ["--uzdoom-arg", a]
        for a in dfu:
            command += ["--dfu-arg", a]
        self.seq = 0
        self.proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def close(self):
        if self.proc.poll() is None:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.proc.pid)], capture_output=True)

    def fatal(self):
        console = [l for l in read(self.console).splitlines() if FATAL.search(l)]
        return next(iter(console + [l for l in read(self.launcher).splitlines() if "error:" in l]), None)

    def wait(self, test, seconds):
        end = time.time() + seconds
        while time.time() < end and self.proc.poll() is None:
            if test():
                return True
            if self.fatal() or "error:" in read(self.launcher):
                return False
            time.sleep(0.2)
        return False

    def ask(self, text, seconds=15):
        self.seq += 1
        cid = f"g{self.seq}"
        with open(self.run / "qa" / "inbox.txt", "a", newline="\n") as f:
            f.write(f"{cid} {text}\n")
        end = time.time() + seconds
        while time.time() < end:
            for raw in read(self.run / "qa" / "outbox.jsonl").splitlines():
                try:
                    obj = json.loads(raw)
                except ValueError:
                    continue
                if obj.get("id") == cid:
                    return obj
            time.sleep(0.1)
        return {}


def bake_one(bake, data_args, work, files, key, part, skill, title, types, tiers):
    """Builds, bakes and checks one save. Returns (ok, the bundle path, report lines)."""
    save_name = f"GunTest-{key}"
    folder = bake / "dfu" / "PortableAppdata" / "Saves" / "SAVE900"  # Daggerfall reads SAVE<number> folders; one at a time
    if folder.exists():
        shutil.rmtree(folder)
    guns_in, ammo_in = plain_save(files, folder, save_name, part, skill, types, tiers)
    run = work / key
    if run.exists():
        shutil.rmtree(run)
    lines = [f"{key}: \"{title}\": {len(guns_in)} guns, {len(ammo_in)} ammo stacks, gun skills {skill}"]
    s = Session(bake, data_args, run, save_name)
    started = time.time()
    try:
        if not s.wait(lambda: "plain load: both games running" in read(s.df_log) and "flags 0 done" in read(s.df_log), 150):
            return False, None, lines + [f"  FAIL: the plain save did not load ({s.fatal() or 'timeout'})"]
        lines.append(f"  plain save loaded in {time.time() - started:.0f} s")
        time.sleep(3)  # both games settle, as run_plain_load.py
        dummy = {}
        for dist in (320, 256, 192, 128, 96):
            dummy = s.ask(f"spawn {DUMMY} {dist}")
            if dummy.get("ok"):
                break
        if not dummy.get("ok"):
            lines.append(f"  FAIL: no room for the training dummy ({dummy})")
            return False, None, lines
        lines.append(f"  training dummy {DUMMY} placed {dist} units ahead, ref {dummy.get('ref')}")
        file = f"{PREFIX}{key}"
        before = read(s.console).lower().count("game saved")
        s.ask(f'con save {file} "{title}"')
        if not s.wait(lambda: read(s.console).lower().count("game saved") > before, 60):
            return False, None, lines + [f"  FAIL: Doom did not save ({s.fatal() or 'timeout'})"]
        bundle = run / "saves" / f"{file}.zds"
        lines.append(f"  saved {bundle.name}, {bundle.stat().st_size // 1024} KB")
        # The check: load the finished bundle from Doom's side, as the load menu does.
        mark_df, mark_con = len(read(s.df_log)), len(read(s.console))
        s.ask(f"con load {file}")
        if not s.wait(lambda: "both games resumed" in read(s.console)[mark_con:], 90):
            return False, bundle, lines + [f"  FAIL: the bundle did not load back ({s.fatal() or 'timeout'})"]
        time.sleep(3)
        if PROBE_INVENTORY:  # --probe-inventory: how long Daggerfall's inventory takes to open over this many items
            mark_uz, t0 = len(read(s.uz_log)), time.time()
            s.ask("con netevent df_inventory")
            opened = s.wait(lambda: "opened menu" in read(s.uz_log)[mark_uz:], 120)
            lines.append(f"  inventory window: {'opened' if opened else 'NOT opened'} after {time.time() - t0:.1f} s")
            time.sleep(5)
            s.ask(f'con screenshot "{(run / "inventory.png").as_posix()}"')
            time.sleep(2)
        lines += check(read(s.df_log)[mark_df:], read(s.uz_log) + read(s.console)[mark_con:], s.ask("actors 1200 200"),
                       bundle, part, skill, guns_in, ammo_in, types, tiers)
        return not any("FAIL" in l for l in lines), bundle, lines
    finally:
        s.close()


def check(df_after, uz_text, actors, bundle, part, skill, guns_in, ammo_in, types, tiers):
    """Reads the loaded game's logs and the bundle back. Every line starting with FAIL fails the save."""
    out = []
    m = re.search(r"doomitems: after load the inventory holds (\d+) Doom items:(.*?) carried ([\d.]+) kg", df_after)
    if not m:
        return ["  FAIL: no inventory line after the load"]
    seen = re.findall(r' "(\w+)" [\d.]+ kg named "[^"]*" material (\w+) value', m.group(2))
    guns_seen = sorted((c, MATERIALS.index(mat)) for c, mat in seen if mat != "none")
    want = sorted(guns_in)
    out.append(f"  after load Daggerfall holds {len(guns_seen)} guns (want {len(want)}), carried {m.group(3)} kg"
               + ("" if guns_seen == want else "  FAIL: the guns differ"))
    ammo_line = re.search(r"ammo: after load Daggerfall holds(.*)", df_after)
    out.append(f"  ammo after load:{ammo_line.group(1)[:300] if ammo_line else ' FAIL: no ammo line'}")
    with zipfile.ZipFile(bundle) as z:
        data = json.loads(z.read("doomerfall/daggerfall/SaveData.txt"))
        title = json.loads(z.read("info.json")).get("Title")
    player = data["playerData"]["playerEntity"]
    ammo_saved = sorted((i["groupIndex"], i["stackCount"]) for i in player["items"] if (i.get("className") or "").endswith("DoomerfallAmmoItem"))
    ammo_want = sorted((ammo_template(t, types, k), AMMO_ROUNDS[t]) for t, k in ammo_in)
    out.append(f"  bundle holds {len(ammo_saved)} ammo stacks (want {len(ammo_want)})" + ("" if ammo_saved == ammo_want else "  FAIL: the ammo differs"))
    gun_saved = sorted(bundle_guns(bundle))
    out.append(f"  bundle holds {len(gun_saved)} guns" + ("" if gun_saved == want else "  FAIL: the bundle's guns differ"))
    skills = {s: player["skills"][s] for s in GUN_SKILLS}
    out.append(f"  bundle gun skills {skills}" + ("" if set(skills.values()) == {skill} else "  FAIL: wrong skills"))
    out.append(f"  bundle title \"{title}\", Strength {player['stats']['Strength']}, gold {player['goldPieces']}")
    dummies = [a for a in actors.get("actors", []) if a.get("class") == DUMMY]
    out.append(f"  training dummy after load: {len(dummies)} {DUMMY} within 1200 units" + ("" if dummies else "  FAIL: no dummy"))
    bad = [l for l in uz_text.splitlines() if re.search(r"desync|FAILED|load failed|mismatch", l, re.I)]
    out.append(f"  desync or failure lines: {len(bad)}" + (f"  FAIL: {bad[:3]}" if bad else ""))
    return out


def bundle_guns(bundle):
    """(pickup class, material) of every gun in a finished bundle's Daggerfall half."""
    with zipfile.ZipFile(bundle) as z:
        items = json.loads(z.read("doomerfall/daggerfall/SaveData.txt"))["playerData"]["playerEntity"]["items"]
    return [(i["shortName"].split("|")[0], i["nativeMaterialValue"]) for i in items
            if (i.get("className") or "").endswith("DoomerfallDoomItem") and "|gun|" in i["shortName"]]


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", type=Path, default=LOOP / "play", help="the install whose builds and mods make the saves")
    ap.add_argument("--saves", type=Path, help="where the finished saves go (default <game>\\run\\saves)")
    ap.add_argument("--base", type=Path, default=LOOP / "review" / "test-saves" / "base.zds",
                    help="a Doomerfall save to start from (only its Daggerfall half is used)")
    ap.add_argument("--work", type=Path, default=LOOP / "review" / "test-saves" / "work")
    ap.add_argument("--guns-per-part", type=int, default=30)
    ap.add_argument("--skills", default="0,25,50,75,100")
    ap.add_argument("--set", default="DRLA", help="the weapon set of WeaponValues.txt the play mods load")
    ap.add_argument("--only", action="append", default=[], help="SKILL:PART (1-based), for a quick try; implies no replacing")
    ap.add_argument("--plan", action="store_true", help="print the split and stop")
    ap.add_argument("--probe-inventory", action="store_true", help="also time opening the inventory window (sizing the split)")
    a = ap.parse_args()
    global PROBE_INVENTORY
    PROBE_INVENTORY = a.probe_inventory
    a.game, a.base, a.work = a.game.resolve(), a.base.resolve(), a.work.resolve()
    saves_dir = (a.saves or a.game / "run" / "saves").resolve()
    gun_list = guns(a.set)
    types, tiers = ammo_tables()
    parts = split(gun_list, a.guns_per_part)
    skills = [int(x) for x in a.skills.split(",")]
    plan = []
    for skill in skills:
        for n, (label, part) in enumerate(parts, 1):
            if a.only and f"{skill}:{n}" not in a.only:
                continue
            key = f"s{skill:03d}-p{n:02d}"
            title = f"Gun Test {skill} - {label}"
            plan.append((key, part, skill, title))
    print(f"{len(gun_list)} {a.set} guns x {len(MATERIALS)} materials = {len(gun_list) * len(MATERIALS)}, in {len(parts)} parts "
          f"of at most {a.guns_per_part}; {len(types)} ammo types x {len(tiers)} tiers; skills {skills}")
    for key, part, skill, title in plan:
        if skill == skills[0]:
            print(f"  {PREFIX}{key}.zds  \"{title}\"  {', '.join(p for p, _, _ in part)}")
    if a.plan:
        return 0

    work = a.work
    work.mkdir(parents=True, exist_ok=True)
    report = [f"Gun Test regenerated {time.strftime('%Y-%m-%d %H:%M')} from {a.game}, base {a.base}, into {saves_dir}"]
    data_args = install_args(a.game)
    bake = stage_game(a.game, work)
    files = base_files(a.base)
    results = []
    for key, part, skill, title in plan:
        ok, bundle, lines = bake_one(bake, data_args, work, files, key, part, skill, title, types, tiers)
        print("\n".join(lines), flush=True)
        report += lines
        results.append((ok, bundle))
        (work / "report.txt").write_text("\n".join(report) + "\n")
    all_ok = all(ok for ok, _ in results)
    if all_ok:
        saves_dir.mkdir(parents=True, exist_ok=True)
        before = sorted(p.name for p in saves_dir.iterdir())
        if not a.only:
            for old in saves_dir.glob(PREFIX + "*.zds"):
                old.unlink()
        for _, bundle in results:
            shutil.copy2(bundle, saves_dir / bundle.name)
        after = sorted(p.name for p in saves_dir.iterdir())
        report += ["", f"save folder before ({len(before)}): {before}", f"save folder after ({len(after)}): {after}"]
        others_before = [n for n in before if not n.startswith(PREFIX)]
        others_after = [n for n in after if not n.startswith(PREFIX)]
        report.append("other saves untouched: " + ("yes" if others_before == others_after else "NO"))
    else:
        report.append("Some saves failed: the save folder was not changed.")
    if not a.only and all_ok:  # exactly once across all parts, per skill level
        for skill in skills:
            got = sorted(g for (key, part, s, _), (_, bundle) in zip(plan, results) if s == skill for g in bundle_guns(bundle))
            want = sorted((p, m) for p, _, _ in gun_list for m in range(len(MATERIALS)))
            report.append(f"skill {skill}: every gun in every material exactly once across the parts: {'yes' if got == want else 'NO'} ({len(got)})")
    report.append("RESULT: " + ("PASS" if all_ok else "FAIL"))
    (work / "report.txt").write_text("\n".join(report) + "\n")
    print("\n".join(report[-8:]))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
