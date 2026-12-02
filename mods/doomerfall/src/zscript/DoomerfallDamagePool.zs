// The player's hit damage, in one place (gamedesign.md "Damage modifiers", owner 2026-11-27): percentage bonuses are
// "increased" unless a rule says otherwise, and all add into one pool that multiplies the damage once; "more" bonuses
// multiply separately. The table of every bonus and how it was classified: work/notes/20261201-181452.md.
//
// One hit by the player on something else, in order:
//   engine (P_DamageMobj, before any ModifyDamage): Doom's DamageMultiply, then Daggerfall's damage bonus (ammo and gun
//     material, and backstab on unaware enemies; decided as multipliers, gamedesign/damage.md), giving D;
//   here, once:  (D + flat) x (1 + increased) x more, rounded once (the fraction up with its chance), then + after:
//     flat       bonus damage that counts as the shot's own (Automatics 50 bands, Rifles 25's +30), already raised by
//                the engine's factors above by the part that adds it;
//     increased  Strength, Agility, the gun skill's damage (Automatics, Explosives, Shotguns, Energy Weapons, Rifles),
//                Automatics 25 burst, Explosives 50 direct hit;
//     more       Pistols 25 and 75 (decided to multiply with each other), Luck's 5x super crit (its own 5x);
//     after      Pistols 50 bonus pool, always just its own amount;
//   then the target's own modifiers as before (passive ModifyDamage: Rifles' pool and cripple, decided "more";
//   Automatics' sunder; DRLA armor and powerups; damage factors).
// Doom's and DRLA's own items (PowerDamage and the like) keep multiplying in the engine's ModifyDamage chain as they
// always have: they are not Doomerfall rules.
//
// The parts are DoomerfallHitPart items on the player (the attributes item and each gun skill's perk item). AddHit
// adds a part's bonuses for the hit; Dealt tells it the result (for its log and anything it carries on, such as
// penetration). Given with the attributes item (DoomerfallAttributes), so only while Daggerfall has a character.
class DoomerfallHitPart : Inventory abstract
{
	virtual void AddHit(DoomerfallDamagePool pool, int damage, Actor inflictor, Actor victim, int flags) {}
	virtual void Dealt(int damage, int dealt, Actor victim) {}
}

class DoomerfallDamagePool : Inventory
{
	// The hit being added up.
	double flat, more;
	int increasedBp, after;
	bool changed;

	// The player's parts, found again at most once a tic (an item given or taken mid-tic waits for the next one).
	transient Array<DoomerfallHitPart> parts;
	transient int partsTic;
	int logged;

	Default
	{
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
		Inventory.MaxAmount 1;
	}

	void AddFlat(double x) { if (x != 0) { flat += x; changed = true; } }
	void AddIncreased(int bp) { if (bp != 0) { increasedBp += bp; changed = true; } }
	void AddMore(double factor) { if (factor != 1) { more *= factor; changed = true; } }
	void AddAfter(int x) { if (x != 0) { after += x; changed = true; } }

	// The pool's one formula. The increased pool never goes below -100%.
	static double Combine(double damage, double flat, int increasedBp, double more)
	{
		return (damage + flat) * max(0.0, 1 + increasedBp / 10000.) * more;
	}

	void FindParts()
	{
		if (partsTic == level.totaltime && parts.Size() > 0) return;
		partsTic = level.totaltime;
		parts.Clear();
		for (let i = owner.Inv; i; i = i.Inv)
		{
			let p = DoomerfallHitPart(i);
			if (p) parts.Push(p);
		}
	}

	// Offensive only: on the offensive call P_DamageMobj passes the target as "source".
	override void ModifyDamage(int damage, Name damageType, out int newdamage, bool passive, Actor inflictor, Actor source, int flags, double angle)
	{
		if (passive || damage <= 0 || !owner || !owner.player || source == owner) return;
		FindParts();
		flat = 0;
		more = 1;
		increasedBp = after = 0;
		changed = false;
		for (int i = 0; i < parts.Size(); i++) if (parts[i] && parts[i].owner == owner) parts[i].AddHit(self, damage, inflictor, source, flags);
		int dealt = damage;
		if (changed)
		{
			double x = Combine(damage, flat, increasedBp, more);
			dealt = int(x);
			if (frandom[DoomerfallDamagePool](0, 1) < x - dealt) dealt++;
			dealt = max(1, dealt) + after;
			newdamage = dealt;
		}
		for (int i = 0; i < parts.Size(); i++) if (parts[i] && parts[i].owner == owner) parts[i].Dealt(damage, dealt, source);
		if (!changed) return;
		let all = CVar.FindCVar("dd_perklog");
		if (logged >= 200 && !(all && all.GetBool())) return; // debug log, capped unless dd_perklog is on (tests)
		logged++;
		DDLog.Debug(String.Format("damage pool: hit %s: %d +%.2f x%.4f x%.4f +%d = %d", source ? source.GetClassName() : 'None',
			damage, flat, max(0.0, 1 + increasedBp / 10000.), more, after, dealt));
	}
}
