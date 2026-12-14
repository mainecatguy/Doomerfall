"""Card ammotypes 08: fire every bullet gun with Black Powder and log how it behaves (DoomerfallPowderPause).

Two sets: base Doom (DOOM.WAD + the Doomerfall mod) and DRLA (play_drlax.bat's set + the mod). In each, the harness
finds every weapon class whose ammo the mod counts as bullets (DoomerfallAmmoShots.GunAmmoType 0) and, for its Fire
and (if it has one) AltFire button:
  - holds the trigger 105 tics with Regular Bullets (for comparison),
  - holds it 140 tics with Black Powder,
  - taps it 3 times with Black Powder (one tic down, then wait for the gun's ready frame + 10 tics, at most 105 tics).
Every shot (tic, pellets), every POWDER pause line and the weapon frame each tic (letter, '*' when ready) are logged.
A run that dies or stalls is restarted at the next gun; the crash is recorded.

usage: python quiet_run.py --timeout 5400 -- python tools/ammobullets/powder_review.py <uzdoom.exe> <work folder>
Writes <work>/review.txt (a table) and <work>/<set>-<n>.out (raw logs).
"""
import re, subprocess, sys, time, zipfile, json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "ammotypes"))
import shot_test  # noqa: E402

IWAD, MODS, DRLA, MOD, BAD = shot_test.IWAD, shot_test.MODS, shot_test.DRLA, shot_test.MOD, shot_test.BAD
# DRLA prints a harmless 'Script error, "translation" line 1' at load; only real failures count.
CRASH = re.compile(r"\bFatal error|VM execution aborted|Unhandled exception|EXCEPTION_|e3review\.pk3:zscript\S*, line \d+", re.I)

HARNESS = r"""version "4.10"
class E3Review : EventHandler
{
	Array<String> guns, mods;
	int g, btn, ph, step, tic0, taps, waitTic;
	bool started, everReady;
	String frames; int lastLetter, run; bool lastReady;

	static void Load(int tier) { let t = DoomerfallAmmoTiers.Get(); t.loadedType = 0; t.loadedTier = tier; }

	void ListGuns()
	{
		for (int i = 0; i < AllActorClasses.Size(); i++)
		{
			let c = AllActorClasses[i];
			if (!(c is "Weapon") || c.IsAbstract()) continue;
			String n = c.GetClassName();
			if (n.Left(2) ~== "E3") continue;
			let d = GetDefaultByType((class<Weapon>)(c));
			if (!d.FindState("Fire")) continue;
			int k = DoomerfallAmmoTiers.KindOf(d.AmmoType2);
			if (k < 0) k = DoomerfallAmmoTiers.KindOf(d.AmmoType1);
			if (k != 0) continue;
			if (Actor.GetReplacement(c) != c) continue; // replaced (Doom's Chaingun under DRLA): never seen in play
			guns.Push(n); mods.Push("");
			// DRLA mod packs on an advanced or exotic gun are a token on the player (<gun><Pack>Mod); on a basic gun
			// they turn it into another class (RLHighPowerPistol...), which is listed on its own.
			static const String Packs[] = { "PowerMod", "BulkMod", "AgilityMod", "TechnicalMod", "FirestormMod", "SniperMod", "NanoMod" };
			for (int j = 0; j < Packs.Size(); j++)
			{
				class<Inventory> t = n .. Packs[j];
				if (t) { guns.Push(n); mods.Push(n .. Packs[j]); }
			}
		}
		Console.Printf("E3 count %d", guns.Size());
		for (int i = 0; i < guns.Size(); i++)
		{
			let d = GetDefaultByType((class<Weapon>)(guns[i]));
			Console.Printf("E3 list %d %s%s alt %d ammo1 %s ammo2 %s powered %d", i, guns[i], mods[i] == "" ? "" : "+" .. mods[i], d.FindState("AltFire") != null,
				d.AmmoType1 ? d.AmmoType1.GetClassName() : 'None', d.AmmoType2 ? d.AmmoType2.GetClassName() : 'None', d.bPOWERED_UP);
		}
	}

	void Fill(PlayerPawn mo, Weapon w)
	{
		if (!w) return;
		if (w.AmmoType1) { mo.GiveInventory(w.AmmoType1, 1); let m = mo.FindInventory(w.AmmoType1); if (m) m.Amount = m.MaxAmount; }
		if (w.AmmoType2) { mo.GiveInventory(w.AmmoType2, 1); let m = mo.FindInventory(w.AmmoType2); if (m) m.Amount = m.MaxAmount; }
	}

	int Ammo(PlayerPawn mo, Weapon w)
	{
		if (!w) return -1;
		return (w.AmmoType1 ? mo.CountInv(w.AmmoType1) : 0) + (w.AmmoType2 ? mo.CountInv(w.AmmoType2) : 0);
	}

	void Trace(PlayerInfo p)
	{
		let ps = p.GetPSprite(PSP_WEAPON);
		int letter = (ps && ps.CurState) ? ps.CurState.Frame : -1;
		bool ready = (p.WeaponState & WF_WEAPONREADY) != 0;
		if (letter == lastLetter && ready == lastReady) { run++; return; }
		Flush();
		lastLetter = letter; lastReady = ready; run = 1;
	}
	void Flush()
	{
		if (run > 0) frames = frames .. String.Format("%c%s%d ", lastLetter >= 0 ? 65 + lastLetter : 63, lastReady ? "*" : "", run);
		run = 0;
	}

	override void WorldTick()
	{
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		if (!mo || level.maptime < 15) return;
		if (level.maptime == 15)
		{
			DoomerfallAmmoShots.Get().FindEffects();
			mo.GiveInventory("E3Spy", 1);
			mo.GiveInventory("DoomerfallAmmoShot", 1);
			mo.GiveInventory("DoomerfallPowderPause", 1);
			mo.GiveInventory("E3Presser", 1);
			mo.GiveInventory("DoomerfallDamagePool", 1);
			String have = "";
			for (let it = mo.Inv; it; it = it.Inv) if (it is "Weapon") have = have .. " " .. it.GetClassName();
			Console.Printf("E3 startweapons%s", have); // what a player of this set actually starts with
			ListGuns();
			g = CVar.FindCVar("e3_start").GetInt();
			ph = 0; step = 0; tic0 = level.maptime;
			return;
		}
		let presser = E3Presser(mo.FindInventory("E3Presser"));
		if (g >= guns.Size()) { presser.buttons = 0; if (step != 99) Console.Printf("E3 done"); step = 99; return; }
		class<Weapon> k = guns[g];
		let w = Weapon(mo.FindInventory(k));
		if (!w) { mo.GiveInventory(k, 1); w = Weapon(mo.FindInventory(k)); if (!w) { Console.Printf("E3 skip %d %s cannot give", g, guns[g]); g++; return; } }
		bool hasAlt = w.FindState("AltFire") != null;
		int button = btn == 0 ? BT_ATTACK : BT_ALTATTACK;
		bool ready = (p.WeaponState & WF_WEAPONREADY) && p.PendingWeapon == WP_NOCHANGE && p.ReadyWeapon == w;
		static const int Tier[] = { 0, 8, 8 };
		static const String Name[] = { "regularhold", "powderhold", "powdertap" };
		if (step == 0)
		{
			// Select, fill, wait for ready.
			presser.buttons = 0;
			if (p.ReadyWeapon != w && p.PendingWeapon != w) p.PendingWeapon = w;
			Fill(mo, w);
			Load(Tier[ph]);
			if (level.maptime - tic0 == 1)
			{
				// Only this config's mod pack token.
				for (int j = 0; j < mods.Size(); j++) if (mods[j] != "" && mods[j] != mods[g]) mo.TakeInventory(mods[j], 999);
				if (mods[g] != "") mo.GiveInventory(mods[g], 1);
				everReady = false;
			}
			if (ready) everReady = true;
			// DRLA's dual-wield guns fire from an overlay and never show the engine's ready flag: start them once selected.
			bool selected = p.ReadyWeapon == w && p.PendingWeapon == WP_NOCHANGE && level.maptime - tic0 > 70;
			if ((ready || (selected && !everReady)) && level.maptime - tic0 > 35)
			{
				if (!ready) Console.Printf("E3 noreadyflag %d", g);
				Console.Printf("E3 begin %d %s%s %s %s tic %d ammo %d", g, guns[g], mods[g] == "" ? "" : "+" .. mods[g], btn == 0 ? "fire" : "alt", Name[ph], level.maptime, Ammo(mo, w));
				step = 1; tic0 = level.maptime; taps = 0; waitTic = 0;
				frames = ""; lastLetter = -2; run = 0;
			}
			else if (level.maptime - tic0 > 350)
			{
				Console.Printf("E3 stuck %d %s %s %s never ready (holding %s)", g, guns[g], btn == 0 ? "fire" : "alt", Name[ph], p.ReadyWeapon ? p.ReadyWeapon.GetClassName() : 'None');
				Next(hasAlt);
			}
			return;
		}
		Trace(p);
		bool over = false;
		if (ph < 2)
		{
			presser.buttons = button;
			over = level.maptime - tic0 >= (ph == 0 ? 105 : 140);
		}
		else
		{
			// Taps: one tic down, then wait for the ready frame and 10 tics more.
			if (waitTic == 0) { presser.buttons = button; waitTic = level.maptime; taps++; }
			else
			{
				presser.buttons = 0;
				bool r = (p.WeaponState & WF_WEAPONREADY) != 0 || (!everReady && level.maptime - waitTic > 35);
				if ((r && level.maptime - waitTic > 10 && level.maptime > waitTic + 1) || level.maptime - waitTic > 105)
				{
					if (!r) Console.Printf("E3 tapnotready %d tap %d", g, taps);
					waitTic = 0;
					over = taps >= 3;
				}
			}
		}
		if (over)
		{
			presser.buttons = 0;
			Flush();
			Console.Printf("E3 end %d tic %d ammo %d holding %s", g, level.maptime, Ammo(mo, p.ReadyWeapon), p.ReadyWeapon ? p.ReadyWeapon.GetClassName() : 'None');
			Console.Printf("E3 frames %d %s", g, frames);
			Next(hasAlt);
		}
	}

	void Next(bool hasAlt)
	{
		step = 0; tic0 = level.maptime; ph++;
		if (ph > 2) { ph = 0; btn++; }
		if (btn > 1 || (btn == 1 && !hasAlt)) { btn = 0; g++; }
	}
}

// Holds the buttons down while the gun ticks (before Black Powder's pause looks at it).
class E3Presser : Inventory
{
	int buttons;
	override void DD_AroundWeapon(bool after)
	{
		if (after || !owner || !owner.player) return;
		if (buttons) owner.player.cmd.buttons |= buttons;
		// DRLA's dual-wield guns read the buttons from ACS (DRLALIB_Player.acs) as these tokens, outside the weapon's
		// tick, so Black Powder's pause does not hide them there either.
		Synth("RLSynthFireLeft", buttons & BT_ATTACK);
		Synth("RLSynthFireRight", buttons & BT_ALTATTACK);
	}
	void Synth(String token, bool on)
	{
		class<Inventory> t = token;
		if (!t) return;
		if (on) owner.SetInventory(t, 1);
		else if (owner.CountInv(t) && buttons == 0) owner.SetInventory(t, 0);
	}
}

class E3Spy : Inventory
{
	override void ModifyShot(DDShot s)
	{
		bool held = s.pellets + s.extra <= 0 && s.kind != DDShot.Projectile;
		Console.Printf("E3 shot %d %s kind %d pellets %d %s", level.maptime, s.weap ? s.weap.GetClassName() : 'None', s.kind, s.pellets + s.extra, held ? "heldback" : "");
	}
}
"""


def harness(work):
    path = work / "e3review.pk3"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", HARNESS)
        z.writestr("cvarinfo.txt", "server int e3_start = 0;\n")
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "E3Review" }\n')
    return path


def run(exe, files, work, name, start, stall=60):
    out = work / f"{name}.out"
    args = [str(exe), "-iwad", str(IWAD), "-file", *map(str, files), "-config", str(work / "review.ini"), "-nosound",
            "-noautoload", "-noactivate", "-stdout", "-nomonsters", "-rngseed", "777", "+i_pauseinbackground", "0",
            "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "-width", "320",
            "-height", "200", "-skill", "3", "+set", "dd_debugmessages", "1", "+set", "e3_start", str(start),
            "+map", "E1M1"]
    with open(out, "wb") as f:
        p = subprocess.Popen(args, cwd=work, stdout=f, stderr=subprocess.STDOUT)
        last, size, why = time.monotonic(), -1, "stalled"
        try:
            while p.poll() is None:
                time.sleep(0.5)
                text = out.read_text(errors="replace")
                if len(text) != size:
                    size, last = len(text), time.monotonic()
                if "E3 done" in text:
                    why = "done"; time.sleep(0.5); break
                if CRASH.search(text):
                    why = "error"; time.sleep(1); break
                if time.monotonic() - last > stall:
                    break
            else:
                why = f"exited {p.returncode}"
        finally:
            if p.poll() is None:
                p.kill(); p.wait()
    return why, out.read_text(errors="replace").splitlines()


def review(exe, files, work, setname):
    # --start=N resumes a long set at config N
    start = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--start=")), 0)
    n, allLines, events = 0, [], []
    while True:
        why, lines = run(exe, files, work, f"{setname}-{start}-{n}", start)
        allLines += lines
        begun = [int(m[1]) for l in lines for m in [re.search(r"E3 begin (\d+)", l)] if m]
        if why == "done":
            break
        bad = [l for l in lines if CRASH.search(l)]
        at = begun[-1] if begun else start
        events.append(f"{setname}: run {n} {why} during gun {at}: {bad[:3]}")
        print("CRASH/STALL", events[-1], flush=True)
        start = max(at, start) + 1
        n += 1
        if n > 60:
            break
    return allLines, events


def analyse(lines):
    guns, cur, res = {}, None, []
    for l in lines:
        m = re.search(r"E3 list (\d+) (\S+) alt (\d)", l)
        if m:
            guns[int(m[1])] = (m[2], m[3] == "1")
        m = re.search(r"E3 begin (\d+) (\S+) (\S+) (\S+) tic (\d+) ammo (-?\d+)", l)
        if m:
            cur = dict(i=int(m[1]), gun=m[2], btn=m[3], mode=m[4], t0=int(m[5]), a0=int(m[6]), shots=[], held=0, cycles=[],
                       came=0, ends=[])
            res.append(cur)
            continue
        if not cur:
            continue
        m = re.search(r"E3 shot (\d+) (\S+) kind \d+ pellets (\d+) ?(\S*)", l)
        if m:
            if m[4] == "heldback":
                cur["held"] += 1
            else:
                cur["shots"].append(int(m[1]) - cur["t0"])
        m = re.search(r"POWDER cycle \S+ tic \d+ animation (\d+) tics \(([^)]*)\)", l)
        if m:
            cur["cycles"].append(int(m[1]))
            cur["came"] += "came round" in m[2]
        m = re.search(r"POWDER end \S+ tic \d+(.*)", l)
        if m:
            cur["ends"].append(m[1].strip() or "pause over")
        m = re.search(r"E3 end \d+ tic (\d+) ammo (-?\d+) holding (\S+)", l)
        if m:
            cur["used"] = cur["a0"] - int(m[2]); cur["holding"] = m[3]
        m = re.search(r"E3 frames \d+ (.*)", l)
        if m:
            cur["frames"] = m[1].strip()
        m = re.search(r"E3 (stuck|skip|tapnotready) .*", l)
        if m:
            cur.setdefault("notes", []).append(m[0])
    return guns, res


def main():
    exe, work = Path(sys.argv[1]), Path(sys.argv[2])
    work.mkdir(parents=True, exist_ok=True)
    h = harness(work)
    report = []
    only = [a for a in sys.argv[3:] if not a.startswith("--")]  # optional set names: doom, drla
    for setname, files in (("doom", [MOD, h]), ("drla", [MODS / n for n in DRLA] + [MOD, h])):
        if only and setname not in only:
            continue
        lines, events = review(exe, files, work, setname)
        guns, res = analyse(lines)
        (work / f"{setname}.json").write_text(json.dumps({"guns": guns, "res": res, "events": events}, indent=1))
        report.append(f"== {setname}: {len(guns)} bullet guns; crashes/stalls: {events}")
        for r in res:
            s = r["shots"]
            gaps = [b - a for a, b in zip(s, s[1:])]
            report.append(f"{r['i']:3} {r['gun']:28} {r['btn']:4} {r['mode']:12} shots {len(s):3} held {r['held']:2} used {r.get('used','?'):>4} "
                          f"gaps {gaps[:8]} cycles {r['cycles'][:6]} came {r['came']} ends {sorted(set(r['ends']))} hold {r.get('holding')} {r.get('notes','')}")
            if r["mode"] != "regularhold":
                report.append(f"      frames {r.get('frames','')[:300]}")
    (work / f"review-{'-'.join(only) or 'all'}.txt").write_text("\n".join(report))
    print("\n".join(report))


if __name__ == "__main__":
    sys.exit(main())
