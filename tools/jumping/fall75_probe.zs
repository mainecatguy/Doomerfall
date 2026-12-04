// Paired probe for the Jumping 75 perk, no fall damage (test only; tools/jumping/run_fall75_test.py packs it into its
// own pk3). In town, with DoomerfallJump's test skill at 75 and then 74, drops the player from the same deadly height:
// one where Doom's fall curve at either skill gives at least 50 HP more than the player's full health. 75 goes first,
// because the drop at 74 kills. Lines: "FALL75TEST drop ...", "FALL75TEST done".
class DoomerfallFall75Test : StaticEventHandler
{
	const Settle = 70;
	const Overkill = 50;

	int phase, t, damage, hpBefore;
	double topZ, height;
	bool active, finished;

	override void WorldLoaded(WorldEvent e) { active = !finished; }

	override void WorldThingDamaged(WorldEvent e)
	{
		if (active && e.Thing && e.Thing.player && e.DamageType == 'Falling') damage += e.Damage;
	}

	bool Grounded(PlayerPawn mo) { return mo.pos.z <= mo.floorz || mo.bOnMobj; }

	double Safe(PlayerPawn mo) { return DoomerfallRules.SafeFall(DoomerfallRules.JumpHeight(mo.JumpZ, mo.GetGravity())); }

	override void WorldTick()
	{
		if (!active || finished) return;
		let p = players[consoleplayer];
		let mo = p.mo;
		let j = DoomerfallJump(StaticEventHandler.Find("DoomerfallJump"));
		if (!mo || !j) return;
		if (phase == 0)
		{
			if (j.rules && j.skill >= 0 && ++t > 140) { phase = 1; t = 0; Console.Printf("FALL75TEST start real Jumping=%d", j.skill); }
			return;
		}
		t++;
		int lv = phase <= 2 ? 75 : 74;
		if (phase == 1 || phase == 3) // settle at this skill, then drop
		{
			j.testSkill = lv;
			mo.vel.xy = (0, 0);
			if (t == 1) mo.GiveBody(1000);
			if (t < Settle || !Grounded(mo)) return;
			// The safe fall at 75 is the higher of the two, so one height is deadly at both.
			if (phase == 1) height = Safe(mo) + (p.health + Overkill) / DoomerfallRules.FallHPPerMetre * DoomerfallRules.UnitsPerMetre;
			double room = mo.ceilingz - mo.pos.z - mo.height - 8;
			if (room < height) { Console.Printf("FALL75TEST no room: %.0f of %.0f", room, height); finished = true; return; }
			damage = 0; hpBefore = p.health;
			mo.SetOrigin(mo.pos + (0, 0, height), false);
			mo.vel = (0, 0, 0);
			topZ = mo.pos.z;
			phase++; t = 0;
			return;
		}
		if (t < 3 || (p.health > 0 && !Grounded(mo))) return;
		if (t < Settle && p.health > 0) return; // a death is reported at once
		double fell = topZ - mo.pos.z;
		double safe = Safe(mo);
		Console.Printf("FALL75TEST drop level=%d fell=%.1f safe=%.1f curve=%d falldamage=%d hp=%d->%d dead=%d", lv, fell, safe,
			DoomerfallRules.FallDamage(fell, safe), damage, hpBefore, p.health, p.health <= 0);
		if (phase == 4) { Console.Printf("FALL75TEST done"); finished = true; return; }
		phase = 3; t = 0;
	}
}
