"""The loaded ammo on Doom's own guns (work/notes/20261214-ammohook.md): Pistol, Chaingun, Shotgun, Super Shotgun and
Chex Quest's versions of them, which fire with A_FirePistol, A_FireCGun, A_FireShotgun and A_FireShotgun2 instead of
A_FireBullets.

1. Unchanged: DOOM.WAD E1M1 (DOOM2.WAD MAP01 for the Super Shotguns, as below) without the Doomerfall mod. Each gun is held, then tapped, with vertspread off and on, in the
   engine under test and in a copy of it with Doom's own weapon scripts as first vendored (86d054c8). Every puff, blood
   spot, damage, weapon and flash frame, refire count and ammo count, and the random numbers drawn after each gun, must
   match.
2. Bullets, with the mod and no Daggerfall: each bullet gun held for HOLD tics with each bullet ammo that has an effect
   (loaded as Daggerfall would) at a target 64 units away, with a second one behind it. Counts the shot hook's calls,
   the hits and their damage, the time between shots, and what reaches the second target or burns.
3. Shells: 2 pulls of each shotgun with each shell that has an effect, all at the near target.
4. Black Powder on the Chaingun on Nightmare uses one round a shot.
With --before=<uzdoom.exe>, parts 2 and 3 also run there, only to print the numbers.

usage: python quiet_run.py --timeout 1800 -- python tools/ammobullets/doom_guns_test.py <uzdoom.exe> <work folder> [--before=<uzdoom.exe>]
"""
import re, shutil, subprocess, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "ammobullets"))
import bullets_test  # noqa: E402

MOD, BAD = bullets_test.MOD, bullets_test.BAD
VENDORED = "86d054c8"
DOOM_SCRIPTS = [f"zscript/actors/doom/weapon{w}.zs" for w in ("pistol", "chaingun", "shotgun", "ssg")]
BULLET_GUNS = ["Pistol", "Chaingun", "MiniZorcher", "RapidZorcher"]
SHELL_GUNS = ["Shotgun", "SuperShotgun", "LargeZorcher", "SuperLargeZorcher"]
HOLD = 210
# The Super Shotgun and its Chex version need DOOM2.WAD: DOOM.WAD has no pictures for them, so they cannot be given there.
DOOM2 = bullets_test.IWAD.parent / "DOOM2.WAD"
SETS = [("doom", bullets_test.IWAD, "E1M1", [g for g in BULLET_GUNS + SHELL_GUNS if "Super" not in g]),
        ("doom2", DOOM2, "MAP01", [g for g in SHELL_GUNS if "Super" in g])]

TARGET = """
class DGTarget : Actor
{
	Default { Health 1000000; Radius 24; Height 56; Mass 100000; +SHOOTABLE +SOLID +NODAMAGETHRUST }
	States { Spawn: TROO A -1; Stop; }
}
class DGPresser : Inventory
{
	bool holding;
	override void DD_AroundWeapon(bool after)
	{
		if (!after && holding && owner && owner.player) owner.player.cmd.buttons |= BT_ATTACK;
	}
}
"""

# Part 1. Nothing from the Doomerfall mod.
STOCK = """version "4.10"
class DGStock : EventHandler
{
	int g, tic0; bool on;
	Actor near;
	static int Layer(PlayerInfo p, int id) { let s = p.FindPSprite(id); return s && s.CurState ? s.CurState.Frame * 1000 + s.Tics : -1; }
	override void WorldThingSpawned(WorldEvent e)
	{
		let a = e.Thing;
		if (on && a && (a is "BulletPuff" || a is "Blood")) Console.Printf("DG spawn %d %s %.6f %.6f %.6f", level.maptime, a.GetClassName(), a.pos.X, a.pos.Y, a.pos.Z);
	}
	override void WorldThingDamaged(WorldEvent e) { if (e.Thing == near) Console.Printf("DG damage %d %d", level.maptime, e.Damage); }
	override void WorldTick()
	{
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		static const String Guns[] = { %GUNS% };
		if (!mo || level.maptime < 15 || g > Guns.Size()) return;
		if (level.maptime == 15)
		{
			mo.GiveInventory("DGPresser", 1);
			near = Actor.Spawn("DGTarget", mo.Vec3Angle(160, mo.angle + 4), NO_REPLACE); // part of the spread misses it
			tic0 = 15;
		}
		if (g == Guns.Size()) { Console.Printf("DG done"); g++; return; }
		let presser = DGPresser(mo.FindInventory("DGPresser"));
		let w = Weapon(mo.FindInventory(Guns[g]));
		if (!w) { mo.GiveInventory(Guns[g], 1); w = Weapon(mo.FindInventory(Guns[g])); }
		if (!on)
		{
			presser.holding = false;
			mo.GiveInventory(w.AmmoType1, 100);
			if (p.ReadyWeapon != w) { p.PendingWeapon = w; return; }
			if (!(p.WeaponState & WF_WEAPONREADY) || level.maptime - tic0 < 60) return;
			on = true; tic0 = level.maptime;
			Console.Printf("DG gun %s vertspread %d", Guns[g], mo.GetCVar("vertspread"));
			return;
		}
		int t = level.maptime - tic0;
		presser.holding = t < 120 || t == 200 || t == 280; // held, then two taps from rest
		Console.Printf("DG tic %d gun %d flash %d refire %d ammo %d light %d", level.maptime, Layer(p, PSP_WEAPON), Layer(p, PSP_FLASH), p.refire, w.Ammo1.Amount, p.extralight);
		if (t < 350) return;
		Console.Printf("DG rng %d %d %d %d", random[GunShot](0, 65535), random[FireSG2](0, 65535), random[cabullet](0, 65535), random(0, 65535));
		on = false; tic0 = level.maptime; g++;
	}
}
"""

# Parts 2 and 3.
AMMO = """version "4.10"
class DGAmmo : EventHandler
{
	int k, tic0; bool on;
	Actor near, far;
	override void WorldThingDamaged(WorldEvent e)
	{
		if (!on || (e.Thing != near && e.Thing != far)) return;
		Console.Printf("DG hit %d %s %s %s %d", level.maptime, e.Thing == near ? "near" : "far", e.Inflictor && e.Inflictor.bIsPuff ? "puff" : "other", e.DamageType, e.Damage);
	}
	override void WorldTick()
	{
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		static const String Guns[] = { %GUNS% };
		static const int Types[] = { %TYPES% };
		static const int Tiers[] = { %TIERS% };
		if (!mo || level.maptime < 15 || k > Guns.Size()) return;
		if (level.maptime == 15)
		{
			DoomerfallAmmoShots.Get().FindEffects(); // as a bridge session does on its first tick
			mo.GiveInventory("DGSpy", 1); // first, so last in the list: it sees the shot after the ammo changed it
			mo.GiveInventory("DoomerfallAmmoShot", 1);
			mo.GiveInventory("DoomerfallPowderPause", 1);
			mo.GiveInventory("DoomerfallAmmoHitRecord", 1);
			mo.GiveInventory("DGPresser", 1); // last, so first in the list: it presses before the pause hides
			mo.GiveInventory("DoomerfallDamagePool", 1);
			near = Actor.Spawn("DGTarget", mo.Vec3Angle(64, mo.angle), NO_REPLACE);
			far = Actor.Spawn("DGTarget", mo.Vec3Angle(150, mo.angle), NO_REPLACE);
			tic0 = 15;
		}
		if (k == Guns.Size()) { Console.Printf("DG done"); k++; return; }
		let presser = DGPresser(mo.FindInventory("DGPresser"));
		let w = Weapon(mo.FindInventory(Guns[k]));
		if (!w) { mo.GiveInventory(Guns[k], 1); w = Weapon(mo.FindInventory(Guns[k])); }
		if (!on)
		{
			presser.holding = false;
			let a = mo.FindInventory(w.AmmoType1);
			if (a) a.Amount = a.MaxAmount;
			if (p.ReadyWeapon != w) { p.PendingWeapon = w; return; }
			// The 120 tics after the trigger (below) let burning and bleeding end.
			if (!(p.WeaponState & WF_WEAPONREADY) || level.maptime - tic0 < 35) return;
			let t = DoomerfallAmmoTiers.Get();
			t.loadedType = Types[k]; t.loadedTier = Tiers[k];
			mo.angle = mo.AngleTo(near); mo.pitch = 0;
			on = true; tic0 = level.maptime;
			Console.Printf("DG begin %s %d %d ammo %d", Guns[k], Types[k], Tiers[k], w.Ammo1.Amount);
			return;
		}
		int t = level.maptime - tic0;
		presser.holding = Types[k] == 0 ? t < %HOLD% : t < 70; // two pulls of a shotgun
		if (t < (Types[k] == 0 ? %HOLD% : 70) + 120) return;
		Console.Printf("DG end ammo %d", w.Ammo1.Amount);
		on = false; tic0 = level.maptime; k++;
	}
}
class DGSpy : Inventory
{
	override void ModifyShot(DDShot s)
	{
		Console.Printf("DG shot %d kind %d pellets %d extra %d damage %.2f", level.maptime, s.kind, s.pellets, s.extra, s.damage);
	}
}
"""


def pack(work, name, code, handler):
    path = work / f"{name}.pk3"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", code + TARGET)
        z.writestr("mapinfo.txt", f'gameinfo {{ addeventhandlers = "{handler}" }}\n')
    return path


def stock_engine(exe, work):
    """The engine under test with Doom's own weapon scripts as first vendored."""
    d = work / "stock-engine"
    d.mkdir(exist_ok=True)
    for f in exe.parent.iterdir():
        if f.is_file() and f.name != "uzdoom.pk3":
            shutil.copy2(f, d / f.name)
    with zipfile.ZipFile(exe.parent / "uzdoom.pk3") as src, zipfile.ZipFile(d / "uzdoom.pk3", "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            data = src.read(item.filename)
            if item.filename in DOOM_SCRIPTS:
                data = subprocess.run(["git", "show", f"{VENDORED}:UZDoom/wadsrc/static/{item.filename}"], cwd=REPO,
                                      capture_output=True, check=True).stdout
            dst.writestr(item, data)
    return d / exe.name


ROWS = [(g, 0, t) for g in BULLET_GUNS for t in (0, 3, 4, 5, 6, 8, 9)] + [(g, 1, t) for g in SHELL_GUNS for t in (0, 1, 3, 4, 5, 6, 8, 9)]


def ammo_run(exe, work, name, rows, skill=3, iwad=bullets_test.IWAD, level="E1M1"):
    """[(gun, type, tier, {shots, hits, far, other, used})] in the order they ran, and any errors."""
    code = (AMMO.replace("%GUNS%", ", ".join(f'"{r[0]}"' for r in rows)).replace("%TYPES%", ", ".join(str(r[1]) for r in rows))
            .replace("%TIERS%", ", ".join(str(r[2]) for r in rows)).replace("%HOLD%", str(HOLD)))
    lines = bullets_test.run(exe, [MOD, pack(work, f"dgammo-{name}", code, "DGAmmo")], work, name, timeout=800, done="DG done", skill=skill, iwad=iwad, level=level)
    out, cur = [], None
    for l in lines:
        m = re.search(r"DG begin (\S+) (\d) (\d) ammo (\d+)", l)
        if m:
            cur = dict(shots=[], hits=[], pulls=[], far=0, other=0, start=int(m[4]), used=0)
            out.append((m[1], int(m[2]), int(m[3]), cur))
        m = re.search(r"DG shot (\d+) kind (\d) pellets (-?\d+) extra (-?\d+) damage (\S+)", l)
        if m and cur:
            cur["shots"].append((int(m[1]), int(m[2]), int(m[3]) + int(m[4]), float(m[5])))
        m = re.search(r"DG hit (\d+) (\S+) (\S+) (\S*) (\d+)", l)
        if m and cur:
            if m[2] == "far":
                cur["far"] += int(m[5])
            elif m[3] == "puff":
                cur["hits"].append((int(m[1]), int(m[5])))
            else:
                cur["other"] += int(m[5])
        m = re.search(r"SHELLPULL .* -> (\d+) bullets, (\d+) damage", l)
        if m and cur:
            cur["pulls"].append((int(m[1]), int(m[2])))
        m = re.search(r"DG end ammo (\d+)", l)
        if m and cur:
            cur["used"] = cur["start"] - int(m[1])
    errors = [l for l in lines if BAD.search(l)] + ([] if any("DG done" in l for l in lines) else ["did not finish"])
    return out, errors


def main():
    exe, work = Path(sys.argv[1]), Path(sys.argv[2])
    before = next((Path(a.split("=", 1)[1]) for a in sys.argv[3:] if a.startswith("--before=")), None)
    work.mkdir(parents=True, exist_ok=True)
    fails = 0

    def check(ok, what):
        nonlocal fails
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} {what}", flush=True)

    # 1. Unchanged without the mod.
    stock = stock_engine(exe, work)
    for setname, iwad, level, guns in SETS:
        for vert in (0, 1):
            h = pack(work, f"dgstock-{setname}", STOCK.replace("%GUNS%", ", ".join(f'"{g}"' for g in guns)), "DGStock")
            got = {}
            for which, e in (("new", exe), ("stock", stock)):
                name = f"unchanged-{setname}{vert}-{which}"
                # vertspread is the player's own setting, saved in the config: set it there.
                (work / f"{name}.ini").write_text(f"[Doom.Player]\nvertspread={'true' if vert else 'false'}\n")
                lines = bullets_test.run(e, [h], work, name, done="DG done", iwad=iwad, level=level)
                bad = [l for l in lines if BAD.search(l)]
                got[which] = [l for l in lines if l.startswith("DG ")]
                n = sum(l.startswith("DG spawn") for l in got[which])
                check(not bad and "DG done" in got[which] and n > 0 and any(f"vertspread {vert}" in l for l in got[which]),
                      f"{iwad.name} {level}, vertspread {vert}, {which}: ran, {n} puffs and blood spots, {len(got[which])} lines {bad[:2]}")
            diff = next(((a, b) for a, b in zip(got["new"], got["stock"]) if a != b), "")
            check(got["new"] == got["stock"], f"{iwad.name}, vertspread {vert}: everything the same as stock Doom {diff}")

    # 2 and 3, the runs side by side.
    engines = ([("before", before)] if before else []) + [("after", exe)]
    with ThreadPoolExecutor() as pool:
        jobs = {(which, setname): pool.submit(ammo_run, e, work, f"ammo-{setname}-{which}", [r for r in ROWS if r[0] in guns], 3, iwad, level)
                for which, e in engines for setname, iwad, level, guns in SETS}
    for which, _ in engines:
        got = [jobs[which, st[0]].result() for st in SETS]
        rows, errors = sum((g[0] for g in got), []), sum((g[1] for g in got), [])
        print(f"== {which}")
        if which == "after":
            check(not errors, f"every gun and ammo ran without an error {errors[:3]}")
        regular = {}
        for gun, kind, tier, r in rows:
            fired = [s for s in r["shots"] if s[2] > 0]
            tics = sorted({t for t, _ in r["hits"]})
            gap = (tics[-1] - tics[0]) / (len(tics) - 1) if len(tics) > 1 else 0
            total = sum(d for _, d in r["hits"])
            rounds = len(tics)
            if tier == 0:
                regular[gun] = gap
            print(f"    {gun:17} {'bullets' if kind == 0 else 'shells '} tier {tier}: rounds {rounds:3}, ammo used {r['used']:3}, hook calls {len(r['shots']):3} "
                  f"({len(r['shots']) - len(fired)} held back), hits a round {len(r['hits']) / max(1, rounds):6.2f}, damage a round {total / max(1, rounds):6.1f}, "
                  f"damages {sorted({d for _, d in r['hits']})[:9]}, {gap:5.2f} tics apart, behind {r['far']}, burn or bleed {r['other']}")
            if which != "after":
                continue
            name = f"{gun} tier {tier}"
            check(rounds > 1 and r["used"] == rounds * (2 if "Super" in gun else 1), f"{name}: ammo used fits the rounds fired")
            if kind == 0:
                each, hits = {3: (0.70, 2), 6: (0.37, 5), 8: (3.40, 1)}.get(tier, (1, 1))
                ok = {v for roll in (5, 10, 15) for v in (int(roll * each + 1e-6), int(-(-(roll * each - 1e-6) // 1)))}
                check(len(fired) == rounds and len(r["shots"]) - len(fired) <= rounds, f"{name}: each shot hooked once")
                check(len(r["hits"]) == hits * rounds and {d for _, d in r["hits"]} <= ok, f"{name}: {hits} hit(s) a round, each {each:.0%} of Doom's 5, 10 or 15")
                if tier == 8:
                    check(1.9 <= gap / regular[gun] <= 2.6, f"{name}: fires {gap / regular[gun]:.2f}x slower than Regular")
                else:
                    check(gap == regular[gun], f"{name}: Regular's rate of fire")
            else:
                barrels, pellets = (2, 20) if "Super" in gun else (1, 7)
                hits = {1: barrels, 3: 2 * pellets, 4: 2 * barrels, 5: max(barrels, (pellets + 1) // 2), 8: min(120, 10 * pellets)}.get(tier, pellets)
                check(len(r["shots"]) == rounds, f"{name}: each shot hooked once")
                if tier in (1, 3, 4, 5, 8):  # fired by DoomerfallShellPulls; a grain of Ebony Sand may carry 0 damage and log no hit
                    check([n for n, _ in r["pulls"]] == [hits] * rounds and sum(d for _, d in r["pulls"]) == total, f"{name}: {hits} bullets a pull, all their damage dealt")
                else:
                    check(len(r["hits"]) == hits * rounds, f"{name}: {hits} pellets a pull")
            pierces = tier in (5, 9) or (kind == 0 and tier in (4, 8))
            check((r["far"] > 0) == pierces, f"{name}: {'reaches' if pierces else 'does not reach'} the second target")
            burns = tier == 9 or (kind == 1 and tier == 6)
            check((r["other"] > 0) == burns, f"{name}: {'burns or bleeds' if burns else 'no burning or bleeding'}")
    # 4. Nightmare doubles ammo pickups; the round a held-back Black Powder shot gives back must stay one round.
    rows, errors = ammo_run(exe, work, "nightmare", [("Chaingun", 0, 8)], skill=5)
    r = rows[0][3] if rows else dict(hits=[], used=-1)
    rounds = len({t for t, _ in r["hits"]})
    check(not errors and rounds > 1 and r["used"] == rounds, f"Nightmare, Chaingun with Black Powder: {rounds} rounds fired, {r['used']} used {errors[:2]}")
    print(f"RESULT {'FAIL' if fails else 'PASS'}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
