version "4.10"

// Fire-rate probe for the Shotguns knockback (tools/shotguns/firerate_probe.py). Not part of the game.
// No Daggerfall character, so every perk rule is off and the guns run at their base speed. For each listed class that
// exists and reads as a shotgun (DoomerfallWeaponCategory, either of its two skills):
//   1. select it and fill its reserve;
//   2. a magazine gun: empty the magazine and reload it (a pull on an empty magazine sends DRLA's Fire to Reload),
//      logging the tics until the gun is ready again; what the reload loaded is the magazine (DRLA's clip items have
//      room for bulk mods, so their maximum is not the magazine);
//   3. fire whenever the gun is ready, never refilling the magazine, logging the tics from each shot until it is ready
//      again (its fire interval: the shot plus any pump), until the magazine is empty (4 shots for a gun without one).
//      If DRLA's autoreload refilled the magazine inside the last cycle, that cycle holds a reload (refill=1).
//   RATE <class> mag=<shots per magazine> cycles=<c1,c2,...> reload=<tics> refill=<0|1> clip=<loaded> use=<per shot>
class FireRateProbe : EventHandler
{
	Array<String> guns;
	int gun, phase, wait, fireTic, shots, reloadStart, clipFull, clipBefore, reload, readyTics;
	bool refill;
	String cycles;
	Weapon held, last;

	override void OnRegister()
	{
		static const String g[] = {
			"Shotgun", "SuperShotgun",
			"RLShotgun", "RLCombatShotgun", "RLDoubleShotgun", "RLAssaultShotgun", "RLPlasmaShotgun", "RLSuperShotgun",
			"RLHuntingShotgun", "RLHellsReign", "RLJudgeOfTheDead", "RLFragShotgun", "RLGrammatonClericBeretta",
			"RLJackhammer", "RLMarathonShotguns", "RLMIRVLauncher", "RLMysteriousMagnum", "RLQuadShotgun", "RLSteelBeast",
			"RLConquerorShotgun", "RLMegatonShotgun",
			"RLHeavyShotgun", "RLHeavyCombatShotgun", "RLHeavyDoubleShotgun", "RLHeavyAssaultShotgun",
			"RLHeavyHuntingShotgun", "RLHeavyPlasmaShotgun", "RLHeavySuperShotgun",
			"RLShrapnelCannon", "RLShredderShotgun", "RLTacticalShotgun",
			"RLPlasmaticShrapnelShotgun", "RLPlasmaticShrapnelCombatShotgun", "RLPlasmaticShrapnelDoubleShotgun",
			"RLPlasmaticShrapnelAssaultShotgun", "RLPlasmaticShrapnelHuntingShotgun", "RLPlasmaticShrapnelPlasmaShotgun",
			"RLPlasmaticShrapnelSuperShotgun",
			"RLAutoDoubleShotgun", "RLAutoshotgun", "RLFocusedDoubleShotgun", "RLLaserShotgun", "RLNuclearPlasmaShotgun",
			"RLPlasmaShotgunMkII",
			"RLNanoShrapnelShotgun", "RLNanoShrapnelCombatShotgun", "RLNanoShrapnelDoubleShotgun",
			"RLNanoShrapnelAssaultShotgun", "RLNanoShrapnelPlasmaShotgun", "RLNanoShrapnelSuperShotgun",
			"RLStormPistol", "RLStormBlaster", "RLStormCombatPistol", "RLStormHandcannon", "RLStormMarksmanPistol",
			"RLStormNuclearPlasmaPistol" };
		for (int i = 0; i < g.Size(); i++) { class<Actor> k = g[i]; if (k) guns.Push(g[i]); else Console.Printf("RATEPROBE absent %s", g[i]); }
	}

	void Fill(PlayerInfo p, Weapon w)
	{
		if (w.AmmoType2) { p.mo.GiveInventory(w.AmmoType2, 1); let r = p.mo.FindInventory(w.AmmoType2); if (r) r.Amount = r.MaxAmount; }
		else if (w.AmmoType1) { p.mo.GiveInventory(w.AmmoType1, 1); let m = p.mo.FindInventory(w.AmmoType1); if (m) m.Amount = m.MaxAmount; }
	}

	int Clip(PlayerInfo p) { return (held && held.AmmoType1) ? p.mo.CountInv(held.AmmoType1) : 0; }

	void Next(PlayerInfo p, String why)
	{
		if (why != "") Console.Printf("RATEPROBE skip %s %s", guns[gun], why);
		last = held;
		gun++;
		phase = 0;
	}

	override void WorldTick()
	{
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		if (!mo || level.maptime < 20 || phase == 99) return;
		mo.health = mo.player.health = 100; // stray splash never ends the run
		bool ready = (p.WeaponState & WF_WEAPONREADY) != 0;
		switch (phase)
		{
		case 0: // select the next gun
		{
			if (gun >= guns.Size()) { Console.Printf("RATEPROBE done"); phase = 99; return; }
			class<Weapon> k = guns[gun];
			mo.GiveInventory(k, 1);
			held = Weapon(mo.FindInventory(k));
			if (!held) { Next(p, "notgiven"); break; }
			p.PendingWeapon = held;
			phase = 1; wait = 0;
			break;
		}
		case 1: // ready: classify, fill, empty the magazine
			if (p.ReadyWeapon == held && ready)
			{
				if (last && last != held) { mo.TakeInventory(last.GetClass(), 1); last = null; }
				int first, second;
				[first, second] = DoomerfallWeaponCategory.Both(held);
				if (first != DoomerfallWeaponCategory.Shotgun && second != DoomerfallWeaponCategory.Shotgun)
				{
					Console.Printf("RATEPROBE notshotgun %s first=%s second=%s", guns[gun], DoomerfallWeaponCategory.Label(first), DoomerfallWeaponCategory.Label(second));
					Next(p, "");
					break;
				}
				Fill(p, held);
				Console.Printf("RATEPROBE gun %s first=%s second=%s use=%d mag=%d", guns[gun], DoomerfallWeaponCategory.Label(first),
					DoomerfallWeaponCategory.Label(second), held.AmmoUse1, held.AmmoType2 ? 1 : 0);
				shots = 0; fireTic = -1; cycles = ""; wait = 0; reload = 0; refill = false; clipFull = 1;
				if (held.AmmoType2)
				{
					let m = mo.FindInventory(held.AmmoType1);
					if (m) m.Amount = 0;
					phase = 3; reloadStart = -1; readyTics = 0;
				}
				else phase = 2;
			}
			else if (++wait > 350) Next(p, "noselect");
			break;
		case 3: // reload the empty magazine
			if (reloadStart < 0)
			{
				if (!ready) break;
				reloadStart = level.maptime;
				mo.FireWeapon(null);
				break;
			}
			readyTics = ready ? readyTics + 1 : 0;
			if (readyTics >= 2 && Clip(p) >= max(1, held.AmmoUse1))
			{
				reload = level.maptime - reloadStart - 1; // ready since the tic before
				clipFull = Clip(p);
				phase = 2;
			}
			else if (level.maptime - reloadStart > 600) Next(p, "stuckreload");
			break;
		case 2: // fire when ready until the magazine is empty
			if (fireTic >= 0 && ready && level.maptime > fireTic)
			{
				cycles.AppendFormat("%s%d", cycles == "" ? "" : ",", level.maptime - fireTic);
				fireTic = -1;
				if (!held.AmmoType2) { if (shots >= 4) { Report(); Next(p, ""); } break; }
				refill = Clip(p) >= clipBefore; // a shot always lowers it, unless the gun reloaded inside the cycle
				if (refill || Clip(p) < max(1, held.AmmoUse1) || shots >= 60) { Report(); Next(p, ""); break; }
			}
			if (fireTic < 0 && ready)
			{
				if (!held.AmmoType2) Fill(p, held);
				clipBefore = Clip(p);
				mo.FireWeapon(null);
				fireTic = level.maptime; shots++;
			}
			else if (fireTic >= 0 && level.maptime - fireTic > 400) Next(p, "stuckfire");
			break;
		}
	}

	void Report()
	{
		int perMag = held.AmmoType2 ? shots : 1;
		Console.Printf("RATE %s mag=%d cycles=%s reload=%d refill=%d clip=%d use=%d magazine=%d", guns[gun], perMag, cycles, reload, refill, clipFull, held.AmmoUse1, held.AmmoType2 != null);
	}
}
