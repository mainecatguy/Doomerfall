// Quest targets stay out of monster fights (owner, 2026-12-10: "make it so quest targets don't participate in or take
// damage from other enemies"). dd_monsters.cpp gives this item to every quest foe's leader (the kill-quest target) and
// never rigs that leader into a Civil War army or a local war room.
//
// Hits between the leader and another hostile monster are cancelled either way. P_DamageMobj then skips its pain and
// retaliation code, so neither side switches its target to the other: the
// leader never joins the fight, and the fighters never turn on it. The player, the player's friendly monsters, and
// the world (crushers, slime) hurt it as before, and it fights the player as before.
// Not covered: DMG_FORCED damage (a telefrag, a script's forced kill), which skips every modifier.
class DoomerfallQuestShield : Inventory
{
	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
	}

	// Another hostile monster: not the leader, not a player, not the player's friend.
	bool Enemy(Actor other)
	{
		return other && other != owner && !other.player && other.bIsMonster && !other.bFriendly;
	}

	// passive: the leader is hit and `source` hit it. Not passive: the leader hits `source` (the engine passes the
	// victim in that slot).
	// -1, not 0: P_DamageMobj treats a negative result as "cancelled, with all its effects". At 0 it still calls
	// ReactToDamage, which wakes the victim and turns it on the attacker when the shot forces pain (a CAUSEPAIN or
	// FORCEPAIN inflictor, or an ALLOWPAIN victim).
	override void ModifyDamage(int damage, Name damageType, out int newdamage, bool passive, Actor inflictor, Actor source, int flags, double angle)
	{
		if (damage > 0 && Enemy(source)) newdamage = -1;
	}

	// Damage that skips the passive modifiers (DMG_NO_PROTECT) still passes monster armor.
	override void AbsorbDamage(int damage, Name damageType, out int newdamage, Actor inflictor, Actor source, int flags)
	{
		if (damage > 0 && Enemy(source)) newdamage = -1;
	}
}
