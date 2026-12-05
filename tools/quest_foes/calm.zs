version "4.14"

// Calmed foe test (quest_foes.py run NAME --quest QUEST --calm [--prompt]). Once inside, hurts the monsters near the
// quest marker so the quest's foe is 'injured' and the quest calms it ('restrain foe'). Then checks the calmed pack
// (mod's DoomerfallCalm item): its label, that it stays put with no target, that gunfire (a hitscan with a gun held and
// a rocket) does it no harm, and that punches (the fist held, melee hitscans) kill each member, which Daggerfall counts.
class QFCalm : StaticEventHandler
{
	const START = 35 * 25;
	const WAITCALM = 35 * 40;
	int phase, timer, shots, punches, frames, outside;
	State lastState;
	Array<Actor> calm;
	Array<double> spot;

	static Actor Leader(Array<Actor> list)
	{
		for (int i = 0; i < list.Size(); i++) if (list[i] && list[i].health > 0) return list[i];
		return null;
	}

	void Find()
	{
		calm.Clear();
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health > 0 && mo.FindInventory("DoomerfallCalm")) calm.Push(mo);
	}

	int Alive() { int n = 0; for (int i = 0; i < calm.Size(); i++) if (calm[i] && calm[i].health > 0) n++; return n; }

	void Face(PlayerPawn p, Actor mo, double dist)
	{
		vector2 d = (p.pos.xy - mo.pos.xy);
		double len = max(1, d.Length());
		p.SetOrigin((mo.pos.xy + d / len * dist, mo.pos.z), false);
		p.vel = (0, 0, 0);
		p.angle = p.AngleTo(mo);
		p.pitch = 0;
	}

	void Select(PlayerPawn p, class<Weapon> cls)
	{
		if (!p.FindInventory(cls)) p.GiveInventory(cls, 1);
		let w = Weapon(p.FindInventory(cls));
		p.player.ReadyWeapon = w;
		p.player.PendingWeapon = WP_NOCHANGE;
	}

	override void WorldTick()
	{
		if (!playeringame[0] || !players[0].mo || phase > 9) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		bool inside = level.MapName.Left(3) ~== "DDS";
		timer++;
		switch (phase)
		{
		case 0:
			if (!inside || timer < START) break;
			let it = ThinkerIterator.Create("Actor");
			Actor mo;
			while (mo = Actor(it.Next()))
				if (mo.bISMONSTER && mo.health > 1 && p.Distance3D(mo) < 400) mo.DamageMobj(p, p, 1, 'None', DMG_FORCED | DMG_NO_PAIN);
			Console.Printf("QFCALM hurt the monsters nearby");
			phase = 1; timer = 0;
			break;
		case 1: // Wait for the quest to calm its foe.
			p.angle += 2;
			Find();
			if (calm.Size() == 0) { if (timer > WAITCALM) { Console.Printf("QFCALM FAIL nothing calmed"); Console.Printf("QFDONE calm"); phase = 10; } break; }
			Console.Printf("QFCALM calmed %d, label \"%s\", class %s", calm.Size(), calm[0].GetTag(), calm[0].GetClassName());
			spot.Clear();
			for (int i = 0; i < calm.Size(); i++) { spot.Push(calm[i].pos.x); spot.Push(calm[i].pos.y); }
			phase = 2; timer = 0;
			break;
		case 2: // Stands still with nothing to hunt, playing its idle frames.
			if (calm[0] && calm[0].CurState != lastState) { frames++; lastState = calm[0].CurState; if (!calm[0].InStateSequence(calm[0].CurState, calm[0].SpawnState)) outside++; }
			if (timer < 35 * 5) break;
			{
				double moved = 0; int hunting = 0;
				for (int i = 0; i < calm.Size(); i++)
				{
					if (!calm[i]) continue;
					moved = max(moved, (calm[i].pos.xy - (spot[i * 2], spot[i * 2 + 1])).Length());
					if (calm[i].target) hunting++;
				}
				Console.Printf("QFCALM after 5 s: most moved %.1f, with a target %d, solid %d, idle frame changes %d (outside Spawn %d)", moved, hunting, calm[0].bSolid, frames, outside);
				// Pass-through: the player can stand where the calmed monster stands.
				let mo = Leader(calm);
				if (mo) Console.Printf("QFCALM player fits on the calmed monster: %d", p.CheckPosition(mo.pos.xy));
				// Other monsters and splash: no harm.
				if (mo)
				{
					int before = mo.health;
					Actor other = null;
					let it = ThinkerIterator.Create("Actor");
					Actor o;
					while (o = Actor(it.Next())) if (o.bISMONSTER && o.health > 0 && !o.FindInventory("DoomerfallCalm")) { other = o; break; }
					if (!other) other = Actor.Spawn("ZombieMan", mo.pos + (2000, 0, 0));
					mo.DamageMobj(other, other, 40, 'Hitscan');
					mo.DamageMobj(null, null, 40, 'None', DMG_EXPLOSION);
					Console.Printf("QFCALM monster hit and splash: health %d before, %d after (other %s)", before, mo.health, other ? other.GetClassName() : 'none');
				}
			}
			Select(p, "Pistol");
			phase = 3; timer = 0;
			break;
		case 3: // Gunfire: hitscans with a gun held, and a rocket.
		{
			let mo = Leader(calm);
			if (!mo) { phase = 5; break; }
			int before = mo.health;
			Face(p, mo, 160);
			for (int i = 0; i < 10; i++) p.LineAttack(p.angle, 2048, p.AimLineAttack(p.angle, 2048), 40, 'Hitscan', "BulletPuff");
			let rocket = p.SpawnPlayerMissile("Rocket");
			Console.Printf("QFCALM gunfire with %s: health %d before, %d after 10 shots", p.player.ReadyWeapon ? p.player.ReadyWeapon.GetClassName() : 'none', before, mo.health);
			phase = 4; timer = 0;
			spot.Clear(); spot.Push(before);
			break;
		}
		case 4:
		{
			if (timer < 35 * 2) break;
			let mo = Leader(calm);
			Console.Printf("QFCALM after a rocket: health %d (was %d), state is Spawn %d, target %d", mo ? mo.health : -1, spot[0], mo && mo.InStateSequence(mo.CurState, mo.SpawnState), mo && mo.target);
			class<Weapon> fist = (class<Weapon>)(Actor.GetReplacement("Fist"));
			Select(p, fist);
			phase = 5; timer = 0;
			break;
		}
		case 5: // Punch every calmed member to death.
		{
			if (timer % 6 != 0) break;
			let mo = Leader(calm);
			if (!mo)
			{
				Console.Printf("QFCALM all %d dead after %d punches", calm.Size(), punches);
				phase = 6; timer = 0;
				break;
			}
			Face(p, mo, mo.radius + p.radius + 8);
			class<Actor> puff = "RLComboFistPuff";
			if (!puff) puff = "BulletPuff";
			p.LineAttack(p.angle, 80, p.AimLineAttack(p.angle, 80), 60, 'Melee', puff, LAF_ISMELEEATTACK);
			punches++;
			if (punches % 10 == 1) Console.Printf("QFCALM punch %d with %s: %s health %d, alive %d", punches, p.player.ReadyWeapon ? p.player.ReadyWeapon.GetClassName() : 'none', mo.GetClassName(), mo.health, Alive());
			if (timer > 35 * 60) { Console.Printf("QFCALM FAIL punches did not kill"); phase = 6; timer = 0; }
			break;
		}
		case 6: // Time for Daggerfall to count the kill and the quest to react.
			if (timer < 35 * 15) break;
			Console.Printf("QFDONE calm");
			phase = 10;
			break;
		}
	}
}
