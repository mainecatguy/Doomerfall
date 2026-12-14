"""Material tint, paired run with both real games, minimized (card: materialtint 02). Based on tools/gun_icons/gun_icons.py.

usage: paired.py stage | run | check
stage: copies this worktree's UZDoom build (D:\\dev\\DoomDaggerfall-build\\materialtint) and Daggerfall Unity build into the
       review folder made by scripts/play/install.py.
run:   town DDT07154. paired_harness.zs spawns 14 DRLA guns in view. Doom's test flag -ddtintids gives each a lasting id,
       as a monster drop has (dd_tint_test.cpp), so they go through the drop path: Doom asks Daggerfall each one's material and shows it
       only once tinted. This script reads Doom's log, has the harness take up to three tinted guns and one Iron or Steel
       gun, draw every hotkey, walk into the dungeon (area change) and draw them again; then it saves, loads and draws
       them a third time. Daggerfall's -dfdoomitemstest writes each inventory picture to <review>/run/pictures.
       Checks: no floor gun of a tinted material is first shown untinted; Iron and Steel are shown untinted; each taken
       tinted gun gets its own inventory picture; no gun set converts again after the area change or the load.
       materialtint 04: the harness also spawns three each of AntiFreakJackal, Tristar Blaster, a nano gun and the Nano
       Shrapnel Plasma Shotgun, one gun every 15 tics (spawn index -> floor id by log order), takes a tinted copy of each,
       and after the load fires every hotkey (then again with AntiFreakJackal's dual-wield item, both hands). Checks:
       each tinted gun is drawn from its set and its firing frames (gun.txt in the port_ref folder) are drawn and not
       late; AntiFreakJackal's dual-wield firing frames are drawn; the Iron or Steel gun draws no tint set.
       Then Daggerfall's -dftinticonstest (DoomerfallTintIconsTest.cs) checks shop shelf, bought and quest reward gun icons.
check: DOOM.WAD E1M1 with no bridge, stock and with the DRLA set: no tint line, no fatal error; -norun exit code.
"""
import json
import re
import shutil
import struct
import subprocess
import sys
import time
import zipfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\materialtint-paired")
UZ_BUILD = Path(r"D:\dev\DoomDaggerfall-build\materialtint\uzdoom\Release")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
GROUP = 7154
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
NAMES = ["Iron", "Steel", "Silver", "Elven", "Dwarven", "Mithril", "Adamantium", "Ebony", "Orcish", "Daedric"]


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def lumps(path):
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def harness(runs):
    cache = REVIEW / "data" / "cache" / f"T{GROUP:05d}.ddt"
    door = next(l.split() for l in lumps(cache)["DDDOORS"].decode().splitlines() if l.startswith("1 187853213"))
    text = (HERE / "paired_harness.zs").read_text().replace("@DOOR@", ", ".join(door[3:8]))
    path = runs / "harness.pk3"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", text)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "MTHarness" }\n')
    return path


def stage():
    for f in ("uzdoom.exe",):
        shutil.copy2(UZ_BUILD / f, REVIEW / "uzdoom" / f)
    shutil.rmtree(REVIEW / "dfu-new", ignore_errors=True)
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    bridge = plugins / "doomerfall_bridge.dll"
    keep = bridge.read_bytes()
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", REVIEW / "dfu", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("*.pdb"))
    bridge.write_bytes(keep)  # install.py's bridge build, from this checkout
    print("staged", REVIEW)


class Run:
    def __init__(self):
        self.runs = REVIEW / "run"
        shutil.rmtree(self.runs, ignore_errors=True)
        (self.runs / "saves").mkdir(parents=True)
        (self.runs / "qa").mkdir()
        self.pictures = self.runs / "pictures"
        self.console, self.uz_log, self.df_log = self.runs / "log-mt.txt", self.runs / "uz.log", self.runs / "df.log"
        self.seq = 0
        uz = ["-noactivate", "-config", str(self.runs / "mt.ini"), "-savedir", str(self.runs / "saves"), "-dfbridgelog", str(self.uz_log),
              "-nosound", "-noautoload", "-skill", "3", "-ddqa", str(self.runs / "qa"), "-ddtintids",
              "-ddtowncache", str(REVIEW / "data" / "cache"), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"),
              "-ddarena2", str(GAME / "DAGGER" / "ARENA2"), "+logfile", "mt", "+vid_fullscreen", "0", "+wipetype", "0",
              "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", f"DDT{GROUP:05d}"]
        df = ["-dfbridgelog", str(self.df_log), "-dfsynctest", str(GAME / "DAGGER"), "-dfdoomitemstest", str(self.pictures), "-dftinticonstest", str(self.runs / "icons"),
              "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
        command = [sys.executable, QUIET, "--timeout", "480", "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
                   "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"),
                   "--iwad", str(GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(self.runs), "--log", str(self.runs / "launcher.log")]
        for mod in [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3", harness(self.runs)]:
            command += ["--mod", str(mod)]
        for a in uz:
            command += ["--uzdoom-arg", a]
        for a in df:
            command += ["--dfu-arg", a]
        self.proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def log(self):
        return read(self.console)

    def wait(self, test, seconds, what):
        end = time.time() + seconds
        while time.time() < end and self.proc.poll() is None:
            body = self.log()
            if test(body):
                return True
            if any(k in body for k in FATAL) or re.search(r"[1-9]\d* errors?, \d+ warnings? while compiling", body):
                print("FATAL in the log")
                return False
            time.sleep(0.2)
        print("not seen:", what)
        return False

    def con(self, text):
        self.seq += 1
        with open(self.runs / "qa" / "inbox.txt", "a", newline="\n") as f:
            f.write(f"c{self.seq} con {text}\n")
        time.sleep(0.3)

    def close(self):
        if self.proc.poll() is None:
            subprocess.call(["taskkill", "/F", "/T", "/PID", str(self.proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.proc.wait()


def floor_guns(body):
    """id -> {cls, material (Daggerfall), shown (first-shown text), order ok}"""
    guns = {}
    for line in body.splitlines():
        m = re.search(r"tint: floor gun ([0-9a-f]{16}) is material (-?\d+)", line)
        if m:
            guns.setdefault(m.group(1), {})["material"] = int(m.group(2))
        m = re.search(r"tint: floor gun ([0-9a-f]{16}) (\S+) first shown (\S+)", line)
        if m:
            g = guns.setdefault(m.group(1), {})
            g["cls"], g["shown"] = m.group(2), m.group(3)
            g["shown_before_answer"] = "material" not in g
    return guns


def converting(body):
    return re.findall(r"tint: converting (\S+) (.+?) \(", body)


SPECIAL = ["RLAntiFreakJackalPickup", "RLTristarBlasterPickup", "RLNanoManufactureAmmoPistolPickup", "RLNanoShrapnelPlasmaShotgunPickup"]
REF = Path(r"D:\dev\DoomDaggerfall-build\tint-port\ref")  # port_ref.py output: gun.txt lists each frame's kind


def spawn_ids(body):
    """spawn index -> floor id. The harness spawns one gun every 15 tics, so each material answer follows its MTSPAWN."""
    ids, current, mapped = {}, None, set()
    for line in body.splitlines():
        m = re.search(r"MTSPAWN (\d+) ", line)
        if m:
            current = int(m.group(1))
        m = re.search(r"tint: floor gun ([0-9a-f]{16}) is material", line)
        if m and current is not None and current not in ids and m.group(1) not in mapped:
            ids[current] = m.group(1)
            mapped.add(m.group(1))
    return ids


def firing_frames(weapon):
    path = REF / weapon / "gun.txt"
    return {l.split()[1] for l in read(path).splitlines() if l.startswith("frame ") and l.split()[6] == "firing"}


def hand_frames(body):
    """weapon class -> frames drawn in hand (harness MTWEAPON / MTPSP lines)."""
    seen, weapon = {}, None
    for line in body.splitlines():
        m = re.search(r"MTWEAPON (\S+)", line)
        if m:
            weapon = m.group(1)
        m = re.search(r"MTPSP -?\d+ (\S+)", line)
        if m and weapon:
            seen.setdefault(weapon, set()).add(m.group(1))
    return seen


def run():
    r = Run()
    results = []

    def report(ok, text):
        results.append(ok)
        print("PASS" if ok else "FAIL", text)

    try:
        if not r.wait(lambda b: b.count("MTSPAWN ") >= 26, 170, "guns spawned"):
            return
        spawned = dict(re.findall(r"MTSPAWN (\d+) (\S+)", r.log()))
        r.wait(lambda b: len([g for g in floor_guns(b).values() if "shown" in g]) >= 26, 20, "every gun shown")
        time.sleep(1)
        guns = floor_guns(r.log())
        for gid, g in sorted(guns.items(), key=lambda kv: kv[1].get("cls", "")):
            mat = g.get("material")
            print(f"  floor gun {gid} {g.get('cls')}: Daggerfall material {NAMES[mat] if mat is not None and 0 <= mat < 10 else mat}, first shown {g.get('shown')}")
        tinted = [g for g in guns.values() if g.get("material", -1) >= 2]
        plain = [g for g in guns.values() if g.get("material", -1) in (0, 1)]
        report(all(not g.get("shown_before_answer") for g in guns.values()), "no floor gun is shown before Daggerfall names its material")
        report(bool(tinted) and all(g.get("shown") == NAMES[g["material"]] for g in tinted), f"{len(tinted)} tinted floor guns, each first shown in its material")
        report(all(g.get("shown") == "untinted" for g in plain), f"{len(plain)} Iron or Steel floor guns shown untinted")
        index = {gid: i for i, gid in spawn_ids(r.log()).items()}  # floor id -> spawn index
        for gid, g in guns.items():
            g["gid"] = gid
        # The card's special cases first (one tinted copy each), then up to two more tinted guns and one Iron or Steel gun.
        chosen, seen_mats = [], set()
        for cls in SPECIAL:
            g = next((g for g in tinted if g.get("cls") == cls and g["gid"] in index), None)
            if not g:  # Daggerfall rolled Iron or Steel for every copy: take one anyway, for the stand-in pass below
                g = next((g for g in plain if g.get("cls") == cls and g["gid"] in index), None)
                print("no tinted copy of", cls, "this run (material is Daggerfall's roll); taking", g and NAMES[g["material"]], "for the stand-in pass")
            if g:
                chosen.append(g)
        for g in sorted(tinted, key=lambda g: g["cls"] != "RLStormUziPickup"):
            if len(chosen) < len([c for c in chosen if c["cls"] in SPECIAL]) + 2 and g["cls"] not in SPECIAL and g["material"] not in seen_mats and g["gid"] in index:
                chosen.append(g)
                seen_mats.add(g["material"])
        chosen += [g for g in plain if g["gid"] in index and g["cls"] not in SPECIAL and g["cls"] not in [c["cls"] for c in chosen]][:1]
        print("taking:", [(g["cls"], NAMES[g["material"]]) for g in chosen])
        for g in chosen:
            r.con(f"netevent mt_take:{index[g['gid']]}")
        r.con("netevent mt_go")
        if not r.wait(lambda b: "MTAREA" in b, 120, "takes and hotkeys done"):
            return
        before_area = converting(r.log())
        if not r.wait(lambda b: "MTSAVE" in b or "MTDONE" in b, 120, "inside the dungeon, hotkeys pressed"):
            return
        body = r.log()
        after_area = converting(body)[len(before_area):]
        report("MTINSIDE" in body and not [c for c in after_area if c in before_area], f"no set converts again after the area change ({len(after_area)} converting lines after it: {after_area})")
        saved = body.count("Game saved")
        r.con("save mt check")
        if not r.wait(lambda b: b.count("Game saved") > saved, 30, "Game saved"):
            return
        time.sleep(1)
        mark = len(r.log())
        r.con("load mt")
        if not r.wait(lambda b: "both games resumed" in b[mark:], 60, "both games resumed"):
            return
        time.sleep(3)
        for k in range(1, 10):
            r.con(f"netevent dd_hotkey:{k}:0")
            time.sleep(1.5)
        time.sleep(2)
        body = r.log()
        after_load = re.findall(r"tint: converting (\S+) (.+?) \(", body[mark:])
        known = converting(body[:mark])
        report(not [c for c in after_load if c in known], f"no set converts again after the load ({len(after_load)} converting lines after it: {after_load})")
        # Firing (materialtint 04): draw each hotkey and fire; then again with AntiFreakJackal's dual-wield item, firing
        # both hands. The harness logs every frame drawn in hand.
        # Pass 1 fires every hotkey in Daggerfall's own materials. Pass 2 is a Doom-side stand-in: after each draw it sets
        # the held-gun material token to Daedric (as the review demo does), gives AntiFreakJackal's dual-wield item and
        # fires both hands, so the special-case guns are seen tinted and firing even when Daggerfall rolled them Iron.
        def fire(standin):
            for k in range(1, 10):
                r.con(f"netevent dd_hotkey:{k}:0")
                time.sleep(1.5)
                if standin:
                    r.con("take DoomerfallGunMaterial 16")
                    r.con("give DoomerfallGunMaterial 10")
                    time.sleep(0.3)
                r.con("+attack")
                if standin:
                    r.con("+altattack")
                time.sleep(1.5)
                r.con("-attack")
                r.con("-altattack")
                time.sleep(0.7)

        def check_fired(text, g, mat, label):
            weapon = g["cls"][:-len("Pickup")] if g["cls"].endswith("Pickup") else g["cls"]
            seen = hand_frames(text).get(weapon, set())
            shot = sorted(seen & firing_frames(weapon))
            late = re.findall(rf"tint: late frame (\S+) for {weapon} {mat}\b", text)
            # The line names the ammo too: "tint: RLPistol Daedric, Regular ammo first drawn in hand".
            first = rf"tint: {weapon} {mat}(, [^\n]*)? first drawn in hand"
            report(bool(re.search(first, text) or re.search(first, r.log()[:fire_mark])), f"{label}{weapon} ({mat}) drawn in hand from its {mat} set")
            report(bool(shot) and not [f for f in shot if f in late], f"{label}{weapon} ({mat}) firing frames drawn tinted: {shot}; late frames {late}")
            if weapon == "RLAntiFreakJackal" and label:
                report(bool({"AFJ2B0", "AFJ2C0"} & seen), f"{label}AntiFreakJackal dual-wield firing frames drawn: {sorted({'AFJ2B0', 'AFJ2C0'} & seen)}")

        fire_mark = len(r.log())
        r.con("sv_infiniteammo 1")
        fire(False)
        time.sleep(1)
        mark2 = len(r.log())
        pass1 = r.log()[fire_mark:mark2]
        # A key holds one gun: a gun taken while its key was full stays in the bag and no hotkey draws it.
        drawn = hand_frames(pass1)
        tinted_drawn = 0
        for g in chosen:
            weapon = g["cls"][:-len("Pickup")] if g["cls"].endswith("Pickup") else g["cls"]
            if weapon not in drawn:
                print(f"NOT CHECKED in hand: {weapon} ({NAMES[g['material']]}), no hotkey drew it (its key was full)")
                continue
            tinted_drawn += g["material"] >= 2
            if g["material"] < 2:
                report(not re.search(rf"tint: {weapon} (?!own look)[^\n]* first drawn in hand", r.log()[:mark2]), f"{weapon} ({NAMES[g['material']]}) in hand: untinted (no tint set drawn)")
            else:
                check_fired(pass1, g, NAMES[g["material"]], "")
        report(tinted_drawn > 0, f"{tinted_drawn} gun(s) in Daggerfall's own tinted material drawn by hotkey")
        r.con("give RLAntiFreakJackalDemonArtifacts")
        fire(True)
        time.sleep(1)
        # Pistol-slot guns (AntiFreakJackal, the nano pistol) stay in Daggerfall's inventory when key 2 already holds the
        # starter pistol, so no hotkey draws them: give and draw them through Doom's console for this stand-in pass.
        reached = hand_frames(r.log()[mark2:])
        for cls in SPECIAL:
            weapon = cls[:-len("Pickup")]
            if weapon not in reached:
                r.con(f"give {weapon}")
                r.con(f"use {weapon}")
                time.sleep(1.5)
                r.con("take DoomerfallGunMaterial 16")
                r.con("give DoomerfallGunMaterial 10")
                time.sleep(0.3)
                r.con("+attack")
                r.con("+altattack")
                time.sleep(2)
                r.con("-attack")
                r.con("-altattack")
                time.sleep(0.7)
        time.sleep(1)
        pass2 = r.log()[mark2:]
        for g in chosen:
            if g["cls"] in SPECIAL:
                check_fired(pass2, g, "Daedric", "stand-in Daedric: ")
        body = r.log()
        df = read(r.df_log)
        for g in chosen:
            if g["material"] >= 2:
                key = f'{g["cls"]}|{g["material"] + 1}'
                report(f'inventory picture for "{key}"' in df and (r.pictures / (key.replace("|", "_") + ".png")).exists(), f"inventory picture for {key} ({NAMES[g['material']]})")
        (r.runs / "icons" / "go").write_text("")
        result = r.runs / "icons" / "result.txt"
        end = time.time() + 40
        while time.time() < end and "TIDONE" not in read(result):
            time.sleep(0.5)
        for line in read(result).splitlines():
            print("  df", line)
            if line.startswith(("PASS ", "FAIL ")):
                results.append(line.startswith("PASS "))
        report("TIDONE" in read(result), "shop and quest reward icon test finished")
        df = read(r.df_log)
        draws = re.findall(r'draw "([^"]+)" with state', df)
        print("Daggerfall drew:", draws)
        waits = re.findall(r"tint: waited ([\d.]+) ms for (\S+) (\S+)", body)
        print("held-gun waits:", waits)
    finally:
        r.close()
        body = r.log()
        for line in body.splitlines():
            if line.startswith(("MT", "tint:")) or "Script error" in line or any(k in line for k in FATAL):
                print("uz", line[:200])
        print("RESULT", "PASS" if results and all(results) else "FAIL", f"({sum(results)}/{len(results)} checks)")


def check():
    runs = REVIEW / "run-check"
    runs.mkdir(parents=True, exist_ok=True)
    for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        log = runs / f"log-check-{label}.txt"
        log.unlink(missing_ok=True)
        command = [sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-noactivate", "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                   "-config", str(runs / f"check-{label}.ini"), "-nosound", "-noautoload", "-skill", "3", *(["-file", *mods] if mods else []), "+logfile", f"check-{label}",
                   "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0",
                   "+map", "E1M1", "+wait 70;give all;wait 35;use RLStormUzi;wait 35;use RLBFG9000;wait 35;use PlasmaRifle;wait 35;quit"]
        code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        lines = read(log).splitlines()
        print(label, "exit", code, "| lines", len(lines), "| tint lines", sum("tint:" in l for l in lines),
              "| script errors", sum("Script error" in l for l in lines), "| fatal", sum(any(k in l for k in FATAL) for l in lines),
              "| E1M1 entered", any("E1M1" in l for l in lines))
    code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                            "-norun", "-nosound", "-stdout"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("-norun exit", code, "(1337 is 57 after the wrapper)")


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[2] == "--review":  # run/check on another assembled kit (bugfix 30)
        REVIEW = Path(sys.argv[3])
    {"stage": stage, "run": run, "check": check}[sys.argv[1]]()
