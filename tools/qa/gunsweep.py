"""Gun sweep: the QA bot, in god mode, fires every gun at a test monster and reports what is broken. No model.

usage: python tools/qa/gunsweep.py [--quick] [--guns A,B,...] [--target CLASS] [--per SECONDS] [--no-enchant] [--no-walk]

It uses qa.py's own commands (start --dungeon, god, equip, spawn, attack, damage, errors), in a paired session at
Privateer's Hold. Each gun: equip it, spawn the test monster (stock BaronOfHell, 1000 HP, no DRLA replacement) in front of
the player, fight it for up to --per seconds, then remove it. First, unless --no-enchant, the gun Daggerfall handed over
(the starter pistol) is fired after Daggerfall's -dfgunenchanttest enchants it with Wizard's Fire and Ice Bolt.

Findings (crash, VM abort or script error, a gun that never damages, no ammo used, switch failure, the bot dying) go to
<session>/reports/gunsweep-<time>.md with how to reproduce each, plus a .json of every gun's numbers. A crash restarts the
session (up to 10 times) and the sweep goes on with the next gun. Before the guns (unless --no-walk) the bot walks one
route through the dungeon's doors (WALK) and a failed walk is a finding too.

--quick: stock guns plus a few DRLA guns, a daytime check of a few minutes. The full sweep (every loaded gun) is overnight
only (2AM to 7AM); see test-procedures.md. Regression use: run it on the staged build of a batch that touches weapons or
damage, with DDQA_PLAY pointing at that build's play folder.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import qa  # noqa: E402

STOCK = ["Fist", "Chainsaw", "Pistol", "Shotgun", "SuperShotgun", "Chaingun", "RocketLauncher", "PlasmaRifle", "BFG9000"]
QUICK_DRLA = ["RLPistol", "RLShotgun", "RLCombatShotgun", "RLChaingun", "RLBattleRifle", "RLRocketLauncher", "RLPlasmaRifle",
              "RLAssaultRifle", "RLMinigun", "RLLaserRifle"]
MELEE = {"Fist", "Chainsaw", "RLFist", "RLChainsaw"}
HOME = None  # [x, y, z, angle] where each session starts; every gun's test begins there.


def set_home():
    global HOME
    p = qa.command(["pos"])
    HOME = [p["x"], p["y"], "nan", p["angle"]] if p.get("ok") else None


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def start(enchant=False):
    """enchant: Daggerfall's -dfgunenchanttest enchants the gun it handed over. Only for that one gun's session: qa's equip
    skips Daggerfall's gun handover, so the enchantment would stay on every gun equipped after it."""
    os.environ["DDQA_SECONDS"] = os.environ.get("DDQA_SECONDS", "3000")
    (qa.SESSION / "run" / "gunenchant.log").unlink(missing_ok=True)  # An old run's ENCHANTED line must not count.
    os.environ["DDQA_DFU_ARGS"] = f"-dfgunenchanttest {qa.SESSION / 'run' / 'gunenchant.log'}" if enchant else ""
    qa.DFU_EXTRA = os.environ["DDQA_DFU_ARGS"].split()
    out = subprocess.run([sys.executable, str(HERE / "qa.py"), "start", "--dungeon"], capture_output=True, text=True, timeout=240).stdout
    last = out.strip().splitlines()[-1] if out.strip() else "{}"
    try:
        got = json.loads(last)
    except ValueError:
        got = {"ok": False, "error": last}
    if got.get("ok"):
        qa.command(["god"])
        time.sleep(1)
        set_home()
    return got


WALK = ("1016", "95", "1152", "30")  # Privateer's Hold: a route through doors (x y z seconds), stuck at (780, 741) on 2026-12-04.


def walk_check():
    """Walks the bot along WALK with qa.py goto (Use pressed when stuck). Returns (row, findings); the caller teleports home."""
    out = subprocess.run([sys.executable, str(HERE / "qa.py"), "goto", *WALK], capture_output=True, text=True, timeout=int(WALK[3]) + 60).stdout
    try:
        got = json.loads(out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        got = {"ok": False, "error": out.strip()[-200:] or "no reply"}
    last = got.get("last") or {}
    row = {"gun": f"walk to {' '.join(WALK[:3])}", "result": got.get("result") or last.get("result") or got.get("error"),
           "uses": got.get("uses", 0), "at": [last.get("x"), last.get("y"), last.get("z")] if last else None}
    bad = [] if got.get("ok") else [f"the bot could not walk to {' '.join(WALK[:3])}: {row['result']} at {row['at']} after "
                                    f"{row['uses']} Use presses (waypoint {got.get('failed_at')}: {got.get('at')})"]
    return row, bad


def spawn_target(cls):
    """Turns and tries a few spots until the monster fits in front of the player and is in sight."""
    for dist in (256, 192, 128):
        got = qa.command(["spawn", cls, str(dist)])
        if got.get("ok"):
            seen = [a for a in qa.command(["actors", "600", "20"]).get("actors", []) if a["ref"] == got["ref"]]
            if seen and seen[0]["los"]:
                return got
            qa.command(["kill", got["ref"]])
    return None


def wait_gun(name, seconds=4.0):
    end = time.time() + seconds
    while time.time() < end:
        p = qa.command(["pos"])
        if p.get("gun") == name:
            return p
        time.sleep(0.2)
    return qa.command(["pos"])


def test_gun(gun, target, per, label=None, equip=True):
    """One gun against one fresh test monster. Returns its row; findings are added by the caller."""
    row = {"gun": label or gun}
    if equip:
        e = qa.command(["equip", gun])
        if not e.get("ok"):
            return {**row, "result": "equip_failed", "error": e.get("error")}
    p = wait_gun(gun) if equip else qa.command(["pos"])
    row["up"] = p.get("gun")
    if equip and p.get("gun") != gun:
        return {**row, "result": "no_switch"}
    if HOME:  # Setup: back to the start spot and facing, so knockback or a turn toward a wall cannot leave no room.
        qa.command(["teleport", *[str(v) for v in HOME]])
    t = spawn_target(target)
    if not t:
        return {**row, "result": "no_target"}
    qa.command(["damage", "reset"])
    r = qa.fight(t["ref"], per)
    row.update({k: r.get(k) for k in ("result", "dmg", "hits", "max_hit", "target_hp", "other_dmg", "kills", "fire_tics", "ammo_used", "tics", "error")})
    row["types"] = qa.command(["damage", "reset"]).get("guns", {}).get(row["up"] or "", {}).get("types", "")
    if r.get("result") != "killed":
        qa.command(["kill", t["ref"]])
    if equip:
        qa.command(["equip", gun])  # Refill for the next gun's sake (some guns share ammo).
    return row


def judge(row):
    """What looks broken in one gun's row, as finding strings."""
    out, res = [], row.get("result")
    if res in ("equip_failed", "no_switch"):
        out.append(f"could not equip or switch to it ({res}, gun up: {row.get('up')}, {row.get('error') or ''})")
    elif res == "no_target":
        out.append("no spot for the test monster in front of the player (setup, not the gun)")
    elif res == "died":
        out.append("the bot died in god mode")
    elif str(row.get("error", "")).startswith("fatal") or res == "no reply":
        out.append(f"no reply to the attack ({row.get('error') or res})")
    else:
        hp = row.get("target_hp") or [0, 0]
        if not row.get("dmg") and hp[0] > hp[1]:
            out.append(f"the target lost {hp[0] - hp[1]} HP but no hit was credited to the player (the damage's source is not the player)")
        elif not row.get("dmg") and not row.get("other_dmg"):
            out.append(f"dealt no damage in {row.get('tics')} tics ({row.get('fire_tics')} tics on the trigger, result {res})")
        if (row.get("fire_tics") or 0) > 35 and not row.get("ammo_used") and row["gun"].split(" ")[0] not in MELEE and not row.get("dmg"):
            out.append("used no ammo while firing (did it fire at all?)")
        # Explosions deal Fire on their own (rockets: "Fire" only), so Fire counts as magic only beside another type,
        # as an enchantment adds it to a bullet gun ("Bullet Fire Ice").
        types = (row.get("types") or "").split()
        magic = [t for t in types if t in ("Ice", "Electric", "Poison", "Magic", "Frost", "Shock") or (t == "Fire" and len(types) > 1)]
        if magic and "enchanted" not in row["gun"]:
            out.append(f"magic damage ({' '.join(magic)}) from a gun with no enchantment")
        if res == "gun_changed":
            out.append("the game switched away from the gun during the fight (ammo ran out or the gun was taken)")
    return out


def main():
    target = arg("--target", "BaronOfHell")
    per = float(arg("--per", "6"))
    t0 = time.time()
    rows, findings, restarts = [], [], 0
    if "--no-enchant" not in sys.argv:
        s = start(enchant=True)
        if not s.get("ok"):
            sys.exit(f"session did not start: {s}")
        first = qa.command(["pos"]).get("gun")
        log = qa.SESSION / "run" / "gunenchant.log"
        end = time.time() + 30
        while time.time() < end and not (log.exists() and "ENCHANTED" in log.read_text(errors="replace")):
            time.sleep(1)
        enchanted = log.exists() and "ENCHANTED" in log.read_text(errors="replace")
        label = f"{first} (enchanted by Daggerfall)"
        row = test_gun(first, target, per, label=label, equip=False) if enchanted else {"gun": label, "result": "not_enchanted"}
        bad = judge(row) if enchanted else ["Daggerfall's -dfgunenchanttest did not enchant the gun in 30 s"]
        if enchanted and "Fire" not in (row.get("types") or ""):
            bad.append(f"no Fire damage from the Wizard's Fire enchantment (damage types seen: {row.get('types') or 'none'})")
        bad += [f"log: {e}" for e in qa.errors()[:20]] + ([f"crash: {qa.fatal()}"] if qa.fatal() else [])
        rows.append(row)
        print(json.dumps(row), flush=True)
        findings += [{"gun": label, "what": b, "repro": "python tools/qa/gunsweep.py --guns NONE"} for b in bad]
    s = start()
    if not s.get("ok"):
        sys.exit(f"session did not start: {s}")
    held = qa.command(["guns", "held"]).get("guns", [])
    if arg("--guns"):
        guns = arg("--guns").split(",")
    else:
        loaded = set(qa.command(["guns", "*", "2000"]).get("guns", []))
        drla = sorted(g for g in loaded if g.startswith("RL"))
        # Stock guns by name: guns leaves them out with DRLA loaded (DRLA guns derive from them, no slot).
        guns = STOCK + ([g for g in QUICK_DRLA if g in loaded] if "--quick" in sys.argv else drla)
    print(json.dumps({"guns": len(guns), "held_at_start": held, "up_at_start": qa.command(["pos"]).get("gun")}), flush=True)
    if "--no-walk" not in sys.argv:  # Walking and doors: one known route, then back home for the guns.
        row, bad = walk_check()
        rows.append(row)
        findings += [{"gun": row["gun"], "what": b, "repro": f"python tools/qa/qa.py start --dungeon, then python tools/qa/qa.py goto {' '.join(WALK)}"} for b in bad]
        print(json.dumps(row), flush=True)
        if HOME:
            qa.command(["teleport", *[str(v) for v in HOME]])

    seen, all_errs = None, []  # Log problem lines are read after every gun, so each names its gun and a restart loses none.
    for gun in guns:
        if gun == "NONE":
            continue
        row = test_gun(gun, target, per)
        fatal = qa.fatal()
        if fatal:
            row["result"] = "crash"
            row["error"] = fatal
        after = qa.command(["pos"], 3)
        dead = not fatal and after.get("ok") and after.get("health", 1) <= 0
        if dead:  # Daggerfall owns HP: a hit Doom's god mode lets through (1,000,000+) still kills the player.
            row["result"] = "bot_died"
        rows.append(row)
        bad = [f"crash: {fatal}"] if fatal else judge(row)
        if dead:
            bad.append(f"the bot died in god mode with this gun up (health {after.get('health')}; see uz.log 'hp: sent event')")
        errs, seen = qa.new_errors(seen)  # Counted per log file, so one log's new lines never hide another's.
        bad += [f"log: {e}" for e in errs[:20]]
        all_errs += [f"{gun}: {e}" for e in errs]
        if not fatal and not after.get("ok"):
            bad.append("the game stopped answering after this gun (paused by a menu?)")
            row["result"] = "no reply"
        findings += [{"gun": gun, "what": b, "repro": f"python tools/qa/gunsweep.py --no-enchant --guns {gun}"} for b in bad]
        print(json.dumps(row), flush=True)
        if fatal or row.get("result") in ("no reply", "bot_died"):
            qa.quit_session()
            if restarts >= 10:
                findings.append({"gun": gun, "what": "stopped after 10 restarts", "repro": ""})
                break
            restarts += 1
            seen = None  # start clears the logs; None means "since the new start reached the level".
            time.sleep(3)
            if not start().get("ok"):
                findings.append({"gun": gun, "what": "the session would not restart", "repro": ""})
                break

    errs = all_errs
    qa.quit_session()
    minutes = round((time.time() - t0) / 60, 1)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    (qa.SESSION / "reports").mkdir(exist_ok=True)  # qa.py start empties qa/, so reports live beside it.
    out = qa.SESSION / "reports" / f"gunsweep-{stamp}"
    out.with_suffix(".json").write_text(json.dumps({"minutes": minutes, "rows": rows, "findings": findings, "errors": errs}, indent=1))
    ngun = len([r for r in rows if not r["gun"].startswith("walk ")])
    md = [f"# Gun sweep {stamp}", "", f"{ngun} guns, {minutes} min, target {target}, {per} s each, {restarts} restarts. Play folder {qa.PLAY}.", "",
          "## Findings", ""] + ([f"- **{f['gun']}**: {f['what']}. Reproduce: `{f['repro']}`" for f in findings] or ["None."]) + \
         ["", "## Every gun", "", "| gun | result | dmg | hits | max hit | other dmg | ammo used | tics |", "|---|---|---|---|---|---|---|---|"] + \
         [f"| {r['gun']} | {r.get('result')} | {r.get('dmg')} | {r.get('hits')} | {r.get('max_hit')} | {r.get('other_dmg')} | {r.get('ammo_used')} | {r.get('tics')} |" for r in rows]
    out.with_suffix(".md").write_text("\n".join(md) + "\n")
    print(json.dumps({"ok": True, "guns": ngun, "findings": len(findings), "minutes": minutes, "report": str(out.with_suffix(".md"))}))


if __name__ == "__main__":
    main()
