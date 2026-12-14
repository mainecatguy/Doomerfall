// A calmed quest foe ('restrain foe'; owner 2026-12-02 and 2026-12-04, card "Quests full 3",
// gamedesign/decisions/20261203-calmed-foes-owner.md). The engine gives this item to every living member of a pack
// Daggerfall calls calm (UZDoom/src/dd_calm.cpp calls Apply), and takes it back when Daggerfall no longer does (Release).
// While it is held the member:
// - stands still with its AI off and plays its normal idle animation: it walks through the frames of its Spawn state
//   itself, without their action functions (no A_Look), with no target and no velocity, so it never looks, chases or
//   attacks. Anything that moves it to another state (a punch's pain) is undone on its next tic.
// - can be walked through (not solid; still shootable, so a punch hits it).
// - takes no damage from anything except the player's punch: the fist (DRLA's RLFist replaces Fist) held by the player
//   who hit it, by one of its punch puffs (IsPunchPuff), not a kick, a projectile or a blast. Other monsters, splash and the world do nothing. A punch
//   hurts and kills as usual, and the kill is reported like any other.
// - is labelled "Calmed Spriggan (Punch to kill)" under the crosshair (its Tag; UZDoom/src/dd_look.cpp).
// Nothing gives this item off a bridge session, so plain Doom is unchanged.
class DoomerfallCalm : Inventory
{
	String oldTag;
	bool wasSolid;
	State shown;	// the idle frame this item last set; any other state means something woke the owner
	int wait;		// tics left on that frame

	Default
	{
		Inventory.MaxAmount 1;
		+Inventory.UNDROPPABLE
		+Inventory.UNTOSSABLE
		+Inventory.UNCLEARABLE
	}

	static void Apply(Actor mo, String name)
	{
		if (mo == null || mo.health <= 0 || mo.FindInventory("DoomerfallCalm")) return;
		String oldTag = mo.GetTag(DoomerfallItemName.NoTag);
		mo.GiveInventory("DoomerfallCalm", 1);
		let calm = DoomerfallCalm(mo.FindInventory("DoomerfallCalm"));
		if (calm == null) return;
		calm.oldTag = oldTag;
		calm.wasSolid = mo.bSolid;
		mo.bSolid = false;
		mo.SetTag(String.Format("Calmed %s (Punch to kill)", name));
		calm.Hold();
		DDLog.Debug(String.Format("calm: %s calmed as %s", mo.GetClassName(), name));
	}

	static void Release(Actor mo)
	{
		let calm = mo ? DoomerfallCalm(mo.FindInventory("DoomerfallCalm")) : null;
		if (calm == null) return;
		mo.SetTag(calm.oldTag == DoomerfallItemName.NoTag ? "" : calm.oldTag);
		if (mo.health > 0) mo.bSolid = calm.wasSolid;
		calm.Destroy();
		if (mo.health > 0 && mo.SpawnState) mo.SetState(mo.SpawnState);
		DDLog.Debug(String.Format("calm: %s released", mo.GetClassName()));
	}

	// Nothing to hunt, no movement, and the next idle frame when the current one has run its tics.
	void Hold()
	{
		if (owner == null || owner.health <= 0) return;
		owner.target = null;
		owner.lastHeard = null;
		owner.LastEnemy = null;
		owner.bJustHit = false;
		owner.vel.xy = (0, 0);
		if (shown == null || owner.CurState != shown) Show(owner.SpawnState);
		else if (wait > 0 && --wait == 0) Show(shown.NextState);
		owner.tics = -1;	// the engine never advances the state, so no action function runs
	}

	// Shows an idle frame: skips zero-tic frames, and starts the Spawn sequence again where it would leave the idle loop.
	void Show(State st)
	{
		for (int i = 0; i < 16 && st && st.Tics == 0; i++) st = st.NextState;
		if (st == null || !Idle(st))
		{
			st = owner.SpawnState;
			for (int i = 0; i < 16 && st && st.Tics == 0; i++) st = st.NextState;
		}
		if (st == null) return;
		if (owner.CurState != st) owner.SetState(st, true);
		shown = owner.CurState;
		wait = st.Tics > 0 ? st.Tics : 0;	// a -1 frame is a still idle pose
	}

	bool Idle(State st)
	{
		return !owner.InStateSequence(st, owner.SeeState) && !owner.InStateSequence(st, owner.MissileState)
			&& !owner.InStateSequence(st, owner.MeleeState) && !owner.InStateSequence(st, owner.FindState("Pain"))
			&& !owner.InStateSequence(st, owner.FindState("Death"));
	}

	override void DoEffect()
	{
		super.DoEffect();
		Hold();
	}

	override void ModifyDamage(int damage, Name damageType, out int newdamage, bool passive, Actor inflictor, Actor source, int flags, double angle)
	{
		if (passive && damage > 0 && !IsPunch(inflictor, source, flags)) newdamage = 0;
	}

	// Damage that skips the passive modifiers (DMG_NO_PROTECT) still passes monster armor.
	override void AbsorbDamage(int damage, Name damageType, out int newdamage, Actor inflictor, Actor source, int flags)
	{
		if (damage > 0 && !IsPunch(inflictor, source, flags)) newdamage = 0;
	}

	// The puffs of RLFist's punches (Fire: jabs, uppercuts, Gothic and Geo gauntlet punches; DRLA and DRLAX
	// actors/weapons/standard/Fist.txt). Its kicks (AltFire: RLKickPuff, RLNoGibKickPuff, RLSpartaKickPuff, and the
	// shockwave boots' missiles) are not punches. The puff names are in IsPunchPuff.

	static bool IsPunch(Actor inflictor, Actor source, int flags)
	{
		if (source == null || source.player == null || inflictor == null) return false;
		if (inflictor.bMissile || (flags & DMG_EXPLOSION) || inflictor is "DoomerfallKickPuff") return false; // our kick, not a punch
		let w = source.player.ReadyWeapon;
		class<Actor> fist = Actor.GetReplacement("Fist");
		if (w == null || fist == null || w.GetClass() != fist) return false;
		if (fist.GetClassName() == 'Fist') return true;	// plain Doom's fist has only the punch
		for (class<Actor> c = inflictor.GetClass(); c; c = (class<Actor>)(c.GetParentClass()))
			if (IsPunchPuff(c.GetClassName())) return true;
		return false;
	}

	static bool IsPunchPuff(Name n)
	{
		return n == 'RLComboFistPuff' || n == 'RLFistUpperCutPuff' || n == 'RLFistBerserkUpperCutPuff'
			|| n == 'RLGothicMeleePuff' || n == 'RLGeoMeleePuff';
	}
}
