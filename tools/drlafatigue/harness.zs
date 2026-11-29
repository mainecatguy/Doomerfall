version "4.14"

// Fist fatigue test (drlafatigue.py). Starts the fist's own Fire and Altfire states, as the buttons would: 60 punches, 20
// uppercuts (with DRLA's combo item) and 20 kicks, then 20 s idle, then 10 kicks, then after 12 s (Daggerfall has
// loaded its save by then) kicks until the run ends. Logs the RLStamina it sees, which the mod should keep full.
class FFHarness : StaticEventHandler
{
	int wait, phase, done, loadedAt, ticks;

	// DRLA's classes are DECORATE, so they are looked up by name at run time.
	static class<Inventory> Item(Name n) { class<Inventory> c = n; return c; }

	bool Move(PlayerPawn mo, Weapon fist, bool alt, bool combo)
	{
		let p = mo.player;
		if (p.ReadyWeapon != fist || !(p.WeaponState & WF_WEAPONREADY)) return false;
		if (combo) mo.GiveInventory(Item("RLFistComboTwo"), 1);
		State s = fist.FindState('Fire');
		if (alt) s = fist.FindState('Altfire');
		p.SetPsprite(PSP_WEAPON, s);
		return true;
	}

	override void WorldTick()
	{
		ticks++;
		if (Actor.DD_SheetStat(0) < 0 || !playeringame[consoleplayer]) return;
		let mo = players[consoleplayer].mo;
		if (!mo || mo.health <= 0) return;
		let fist = Weapon(mo.FindInventory(Item("RLFist")));
		if (!fist) return;
		if (++wait < 35 * 6) return;
		if (mo.player.ReadyWeapon != fist && mo.player.PendingWeapon != fist) mo.player.PendingWeapon = fist;

		let st = Item("RLStamina");
		if (ticks % 350 == 0) Console.Printf("FFH tic %d maptime %d phase %d done %d RLStamina %d", ticks, level.maptime, phase, done, mo.CountInv(st));

		// Daggerfall saves and loads around the 10 extra kicks; 12 s after the last, it has loaded and left little fatigue.
		if (phase == 4 && done == 10 && !loadedAt) loadedAt = ticks;
		if (phase == 4 && loadedAt && ticks - loadedAt > 35 * 12) { phase = 5; done = 0; }
		if (phase == 0) { if (Move(mo, fist, false, false) && ++done == 60) Next(mo, st); }
		else if (phase == 1) { if (Move(mo, fist, false, true) && ++done == 20) Next(mo, st); }
		else if (phase == 2) { if (Move(mo, fist, true, false) && ++done == 20) Next(mo, st); }
		else if (phase == 3) { if (++done >= 35 * 20) Next(mo, st); }
		else if (phase == 4) { if (done < 10 && Move(mo, fist, true, false) && ++done == 10) Console.Printf("FFH 10 more kicks started"); }
		else if (Move(mo, fist, true, false))
		{
			Console.Printf("FFH kick %d after load, maptime %d ms %d RLStamina %d", ++done, level.maptime, MSTime(), mo.CountInv(st));
		}
	}

	void Next(PlayerPawn mo, class<Inventory> st)
	{
		Console.Printf("FFH phase %d done (%d), maptime %d RLStamina %d", phase, done, level.maptime, mo.CountInv(st));
		phase++;
		done = 0;
	}
}
