version "4.14"

// Test only, loaded by tools/rifle_tag/rifle_paired.py as its own pk3 (never part of doomerfall.pk3). In a paired launch
// with DRLA, once Daggerfall's character sheet is in, the player fires each gun below through its own states at a fresh
// held-still Cyberdemon until it has dealt PhaseHp damage (or PhaseTics pass). Console lines:
//   RIFLEP phase <class> hp=<damage this gun dealt, by the overkill rule the mod uses> uses=<SkillSlotOf> shots=<tics fired>
//   RIFLEP done
// Daggerfall's own log ("skillxp: ... uses of skill S, tally T") then shows what was tallied.
class RiflePaired : EventHandler
{
	static const String guns[] = { "DoomerfallBoltActionRifle", "RLMarksmanRifle", "RLGaussRifle", "RLShotgun", "RLChaingun" };
	const GunCount = 5;
	const SheetValid = 2;    // DFB_SHEET_VALID
	const PhaseHp = 800;     // over three uses of 250
	const PhaseTics = 35 * 30;
	const FlushTics = 35 * 3; // longer than DoomerfallSkillXp's flush

	int gun, timer, rest, ready, hp, slot;
	bool done;
	Actor target;

	override void WorldThingDamaged(WorldEvent e)
	{
		// Every hit the player lands on a monster, whichever handler order: the same count DoomerfallSkillXp makes.
		if (!e.DamageSource || !e.DamageSource.player || !e.Thing || !e.Thing.bIsMonster || e.Damage <= 0) return;
		hp += e.Damage + min(0, e.Thing.health);
	}

	override void WorldTick()
	{
		let p = players[consoleplayer];
		if (done || !p.mo || Actor.DD_SheetValue(SheetValid) != 1) return;
		if (ready < 35 * 3) { ready++; return; }
		if (rest > 0)
		{
			if (--rest) return;
			// Damage in flight has landed and been reported.
			Console.Printf("RIFLEP phase %s hp=%d uses=%d shots=%d", guns[gun], hp, slot, timer);
			hp = 0;
			timer = 0;
			if (target) target.Destroy(); // a fresh enemy each phase, so the per-enemy cap never bites
			target = null;
			if (++gun == GunCount)
			{
				done = true;
				Console.Printf("RIFLEP done");
			}
			return;
		}
		class<Weapon> c = guns[gun];
		if (!c)
		{
			Console.Printf("RIFLEP absent %s", guns[gun]);
			done = true;
			return;
		}
		let w = Weapon(p.mo.FindInventory(c));
		if (!w)
		{
			p.mo.GiveInventory(c, 1);
			w = Weapon(p.mo.FindInventory(c));
			if (!w) return;
		}
		if (w.AmmoType1) p.mo.GiveInventory(w.AmmoType1, 999);
		if (w.AmmoType2) p.mo.GiveInventory(w.AmmoType2, 999);
		if (p.ReadyWeapon != w)
		{
			if (p.PendingWeapon != w) p.PendingWeapon = w;
			return;
		}
		if (p.PendingWeapon != WP_NOCHANGE) return;
		slot = DoomerfallWeaponCategory.SkillSlotOf(w);
		if (!target)
		{
			target = Actor.Spawn("Cyberdemon", p.mo.Vec3Angle(220, p.mo.angle), NO_REPLACE);
			if (!target) return;
			target.bNoPain = true;
			hp = 0;
		}
		target.tics = -1; // held in its current frame: it neither moves nor attacks, and still takes damage
		target.vel = (0, 0, 0);
		p.mo.A_Face(target, 0, 0, 0, 0, FAF_MIDDLE);
		// Tap the trigger (two tics down, two up), so semi-automatic guns fire again; the engine's own held-trigger check
		// fires through FireWeapon and the gun's states.
		if ((timer++ & 3) < 2 || slot == 5) p.cmd.buttons |= BT_ATTACK; // an automatic's trigger is held
		else p.cmd.buttons &= ~BT_ATTACK;
		p.mo.CheckWeaponFire();
		if (hp >= PhaseHp || timer >= PhaseTics)
		{
			p.cmd.buttons &= ~BT_ATTACK;
			rest = FlushTics;
		}
	}
}
