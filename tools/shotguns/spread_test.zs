version "4.10"

// Harness for tools/shotguns/spread_test.py (Shotguns 25: narrower spread; Shotguns 100: faster reload). Not part of the
// game. The fake Daggerfall peer sends a character with the Shotguns skill the script chose, and Doom's own rules
// (DoomerfallRules) turn it into the perks. The player stands in the middle of a flat square room facing a wall
// 1000 units away; for each gun it fires SHOTS shots, logging where every pellet went:
//   SPREAD pel <gun> <shot> <yaw> <pitch>   a hitscan pellet's puff on the wall, or a projectile pellet's flight
//                                            direction on its first tic, in degrees off the aim
//   SPREAD cycle <gun> <shot> <tics>        tics from the shot until the gun was ready again
//   SPREAD reload <gun> <tics>              a reload from an empty magazine (guns with one)
class SpreadTest : EventHandler
{
	const SHOTS = 12;
	Array<String> guns;
	int gun, phase, wait, shot, fireTic;
	Weapon heldGun;
	Array<Actor> missiles;
	Array<int> missileShot;

	override void OnRegister()
	{
		static const String g[] = { "Shotgun", "SuperShotgun", "RLShotgun", "RLDoubleShotgun", "RLPlasmaShotgun" };
		for (int i = 0; i < g.Size(); i++) { class<Actor> k = g[i]; if (k) guns.Push(g[i]); }
	}

	PlayerPawn Me() { return players[consoleplayer].mo; }

	// The shooter's eye (where LineAttack starts): the player's attack height.
	Vector3 Eye()
	{
		let mo = Me();
		return mo.pos + (0, 0, mo.Height * 0.5 - mo.FloorClip + mo.AttackZOffset * mo.player.crouchFactor);
	}

	void LogDir(Vector3 d, String what)
	{
		let mo = Me();
		double yaw = Actor.DeltaAngle(mo.angle, VectorAngle(d.X, d.Y));
		double pitch = -VectorAngle(d.XY.Length(), d.Z);
		Console.Printf("SPREAD %s %s %d %.4f %.4f", what, guns[gun], shot, yaw, pitch);
	}

	override void WorldThingSpawned(WorldEvent e)
	{
		let a = e.Thing;
		let mo = Me();
		if (!a || !mo || phase != 4 || fireTic < 0) return;
		if (a.bMissile && a.target == mo) { missiles.Push(a); missileShot.Push(shot); return; }
		Name n = a.GetClassName();
		if (n == 'BulletPuff' || n == 'RLBulletPuff') LogDir(a.pos - Eye(), "pel");
	}

	void Fill(PlayerInfo p, Weapon w)
	{
		if (w.AmmoType2) { p.mo.GiveInventory(w.AmmoType2, 1); let r = p.mo.FindInventory(w.AmmoType2); if (r) r.Amount = r.MaxAmount; }
		if (w.AmmoType1) { p.mo.GiveInventory(w.AmmoType1, 1); let m = p.mo.FindInventory(w.AmmoType1); if (m) m.Amount = w.AmmoType2 ? m.MaxAmount : 50; }
	}

	override void WorldTick()
	{
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		for (int i = 0; i < missiles.Size(); i++) // projectile pellets: their flight direction, one tic after the shot
		{
			if (missiles[i] && missiles[i].vel.Length() > 0) { int s = shot; shot = missileShot[i]; LogDir(missiles[i].vel, "pel"); shot = s; missiles[i].Destroy(); }
		}
		missiles.Clear();
		missileShot.Clear();
		if (!mo || level.maptime < 20 || phase == 99) return;
		if (Actor.DD_SheetValue(2) != 1) { if (++wait > 350) { Console.Printf("SPREAD nosheet"); Console.Printf("SPREAD done"); phase = 99; } return; }
		p.attackdown = false;
		switch (phase)
		{
		case 0:
			Console.Printf("SPREAD skill %d", Actor.DD_SheetSkill(DoomerfallRules.SkillShotguns));
			phase = 2;
			break;
		case 2: // select the gun
		{
			if (gun >= guns.Size()) { Console.Printf("SPREAD done"); phase = 99; break; }
			class<Weapon> k = guns[gun];
			mo.GiveInventory(k, 1);
			heldGun = Weapon(mo.FindInventory(k));
			p.PendingWeapon = heldGun;
			phase = 3; wait = 0;
			break;
		}
		case 3:
			if (p.ReadyWeapon == heldGun && (p.WeaponState & WF_WEAPONREADY))
			{
				Fill(p, heldGun);
				mo.SetOrigin((0, 0, 0), false); mo.vel = (0, 0, 0); mo.angle = 0; mo.pitch = 0;
				Console.Printf("SPREAD gun %s slot=%d", guns[gun], DoomerfallWeaponCategory.SkillSlotOf(heldGun));
				shot = 0; fireTic = -1; phase = 4;
			}
			else if (++wait > 175) { Console.Printf("SPREAD noselect %s", guns[gun]); gun++; phase = 2; }
			break;
		case 4: // SHOTS shots, each once the gun is ready
			if (fireTic >= 0 && (p.WeaponState & WF_WEAPONREADY))
			{
				Console.Printf("SPREAD cycle %s %d %d", guns[gun], shot, level.maptime - fireTic);
				fireTic = -1;
				if (shot >= SHOTS) { phase = 6; break; }
			}
			if (fireTic < 0 && (p.WeaponState & WF_WEAPONREADY))
			{
				Fill(p, heldGun);
				mo.angle = 0; mo.pitch = 0;
				shot++;
				fireTic = level.maptime;
				mo.FireWeapon(null);
			}
			else if (fireTic >= 0 && level.maptime - fireTic > 300) { Console.Printf("SPREAD stuck %s", guns[gun]); phase = 8; }
			break;
		case 6: // a reload from an empty magazine (guns with one)
			if (!heldGun.AmmoType2) { phase = 8; break; }
			if (fireTic < 0)
			{
				let m = mo.FindInventory(heldGun.AmmoType1);
				if (m) m.Amount = 0;
				mo.FireWeapon(null); // an empty magazine sends DRLA's Fire to its Reload
				fireTic = level.maptime;
			}
			else if (level.maptime > fireTic && (p.WeaponState & WF_WEAPONREADY))
			{
				Console.Printf("SPREAD reload %s %d", guns[gun], level.maptime - fireTic);
				phase = 8;
			}
			else if (level.maptime - fireTic > 300) { Console.Printf("SPREAD stuck reload %s", guns[gun]); phase = 8; }
			break;
		case 8:
			gun++; phase = 2;
			break;
		}
	}
}
