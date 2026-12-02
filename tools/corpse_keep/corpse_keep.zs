// Kill step for tools/corpse_keep/corpse_keep.py, appended to ledger2.zs. Five ways to die, in turn: an exact kill
// (Death), an overkill past the gib health (XDeath), fire, a real rocket explosion beside the monster, and DRLA's acid.
// CKill.Tally prints, per way, how many died and how many still lie there as corpses before the player leaves, so a
// corpse the mod itself removes is told apart from one the location record loses.
class CKBook : Thinker
{
	Array<Actor> victims;
	Array<int> way;
	Array<String> cls;

	static CKBook Get()
	{
		let it = ThinkerIterator.Create("CKBook");
		let b = CKBook(it.Next());
		if (!b) b = new("CKBook");
		return b;
	}
}

class CKill play
{
	static String WayName(int w) { return w == 0 ? "exact" : w == 1 ? "overkill" : w == 2 ? "fire" : w == 3 ? "rocket" : "acid"; }

	static void Kill(Actor mo, PlayerPawn p, int n)
	{
		int w = n % 5;
		let book = CKBook.Get();
		if (book.victims.Find(mo) == book.victims.Size()) { book.victims.Push(mo); book.way.Push(w); book.cls.Push(mo.GetClassName()); }
		switch (w)
		{
		case 0: mo.DamageMobj(p, p, mo.health, 'None', DMG_FORCED | DMG_THRUSTLESS); break;
		case 1: mo.DamageMobj(p, p, mo.health + mo.SpawnHealth() + 10, 'None', DMG_FORCED | DMG_THRUSTLESS); break;
		case 2: mo.DamageMobj(p, p, mo.health, 'Fire', DMG_FORCED | DMG_THRUSTLESS); break;
		case 3:
			if (mo.health > 1) mo.DamageMobj(p, p, mo.health - 1, 'None', DMG_FORCED | DMG_THRUSTLESS | DMG_NO_PAIN);
			{
				let boom = Actor.Spawn("Rocket", mo.pos + (0, 0, mo.height / 2));
				if (boom) { boom.target = p; boom.ExplodeMissile(null, null); }
			}
			break;
		default: mo.DamageMobj(p, p, mo.health, 'Acid', DMG_FORCED | DMG_THRUSTLESS); break;
		}
	}

	static void Tally()
	{
		let book = CKBook.Get();
		for (int w = 0; w < 5; w++)
		{
			int died = 0, lying = 0, gone = 0, alive = 0;
			String goneList = "";
			for (int i = 0; i < book.victims.Size(); i++)
			{
				if (book.way[i] != w) continue;
				died++;
				Actor mo = book.victims[i];
				if (!mo) { gone++; if (goneList.Length() < 160) goneList.AppendFormat(" %s", book.cls[i]); }
				else if (mo.health > 0) alive++;
				else lying++;
			}
			Console.Printf("CKWAY %s: hit %d, corpses lying %d, removed by their own death states %d, alive again %d%s", WayName(w), died, lying, gone, alive, gone ? " (" .. goneList .. " )" : "");
		}
		int labels = 0;
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health <= 0 && !mo.player && mo.DamageTypeReceived != 'None') labels++;
		Console.Printf("CKTYPED %d corpses died by a typed damage", labels);
	}
}
