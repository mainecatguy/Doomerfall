// Which gun fired a shot (owner, 2026-11-27), for Doomerfall's gun perks, gun magic, kick and skill XP. The tagging
// itself is the game-neutral ProjectileTagger (ProjectileTag.zs): every projectile the player fires, and everything it
// spawns, carries a tag naming the gun, the gun's material and the ammo. This file only adds what Doomerfall needs on
// top, through ProjectileTagRules:
//   - nothing is tagged without a Daggerfall character, so a Doom-only game is unchanged;
//   - a kick's hit counts as the fist firing (DoomerfallKick.zs);
//   - the tag also records the gun's weapon type and skill (DoomerfallWeaponCategory) and the Automatics burst
//     (DoomerfallAutomatics), and the materials come from Daggerfall (the held gun's DoomerfallGunMaterial line and
//     the loaded ammo tier, DoomerfallAmmoTiers).
// Doom only: Daggerfall never sees the tag.
class DoomerfallShotTag : ProjectileTag
{
	int category, second;   // DoomerfallWeaponCategory.Both of the gun when it fired
	int skill;              // DoomerfallWeaponCategory.SkillSlotOf of the gun when it fired (-1: none)
	bool autoBurst;         // Automatics: the shot was one of a burst's first shots (DoomerfallAutomatics)
	bool burstSet;          // Automatics has decided autoBurst (at the spawn event, or at a point-blank hit before it)
	int autoBand;           // Automatics: the gun's fire-rate band as it fired (DoomerfallAutomaticBands), set with autoBurst
	// Daggerfall's damage bonus (dfb_df_state.damage_bonus_bp, in 1/10000ths) for the gun and loaded ammo that fired the
	// shot, as Daggerfall published it at that moment. The engine applies this one, not the live bonus, to the shot's
	// hits and to everything it spawns (DD_BridgeDamageBonus, dd_bridge.cpp, reads both fields by name), so switching
	// guns or ammo while it flies changes nothing. Ints, not a bool: the engine reads them with IntVar.
	int bonusBp, bonusKept;
	double unreached;       // the factor of the ammo that fired it on shots it cannot change (DoomerfallAmmoEffect.Unreached)

	clearscope static DoomerfallShotTag Of(Actor a)
	{
		return DoomerfallShotTag(ProjectileTag.Of(a));
	}

	override void CopyFrom(ProjectileTag t)
	{
		Super.CopyFrom(t);
		let d = DoomerfallShotTag(t);
		if (!d) return;
		category = d.category;
		second = d.second;
		skill = d.skill;
		autoBurst = d.autoBurst;
		burstSet = d.burstSet;
		autoBand = d.autoBand;
		bonusBp = d.bonusBp;
		bonusKept = d.bonusKept;
		unreached = d.unreached;
	}
}

class DoomerfallShotRules : ProjectileTagRules
{
	// Daggerfall's material names (WeaponMaterialTypes), and the ammo tiers' (DoomerfallAmmoTiers, tier 0 first).
	static const String GunMaterials[] = { "Iron", "Steel", "Silver", "Elven", "Dwarven", "Mithril", "Adamantium", "Ebony", "Orcish", "Daedric" };
	static const String AmmoMaterials[] = { "Regular", "Steel", "Silver", "Moonstone", "Dwemer", "Adamantium", "Orichalcum", "Mithril", "Ebony", "Daedric" };

	int logged;

	override class<ProjectileTag> TagClass() { return "DoomerfallShotTag"; }

	override bool Enabled() { return DoomerfallShots.Active(); }

	override bool Firing(PlayerInfo p)
	{
		return Super.Firing(p) || (p.ReadyWeapon && DoomerfallKicker.Acting(p)); // a kick's hit: the fist stands in as the held weapon
	}

	override void Describe(ProjectileTag tag, Weapon w)
	{
		Super.Describe(tag, w);
		int mat = tag.shooter.CountInv("DoomerfallGunMaterial") - 1; // the held gun's line: material + 1
		tag.gunMaterial = 'None';
		if (mat >= 0 && mat < GunMaterials.Size()) tag.gunMaterial = GunMaterials[mat];
		let tiers = DoomerfallAmmoTiers.Get();
		int tier = tiers ? tiers.loadedTier : -1;
		tag.ammoMaterial = 'None';
		if (tier >= 0 && tier < AmmoMaterials.Size()) tag.ammoMaterial = AmmoMaterials[tier];
		let d = DoomerfallShotTag(tag);
		if (!d) return;
		int first, second;
		[first, second] = DoomerfallWeaponCategory.Both(w);
		d.category = first;
		d.second = second;
		d.skill = DoomerfallWeaponCategory.SkillSlotOf(w);
		d.bonusBp = Actor.DD_DamageBonusBp(); // the held gun's and its loaded ammo's, as the shot leaves
		d.bonusKept = 1;
		d.unreached = DoomerfallAmmoShots.UnreachedBy(w);
	}

	override void Tagged(Actor m, ProjectileTag tag, String how)
	{
		let d = DoomerfallShotTag(tag);
		DoomerfallShots.Log(String.Format("tag %s gun %s skill %d gen %d tic %d by %s%s", m.GetClassName(),
			tag.gun ? tag.gun.GetClassName() : 'None', d ? d.skill : -1, tag.generation, level.maptime, how, tag.carrier ? " carrier" : ""));
		if (!tag.carrier && tag.generation == 0)
			DoomerfallShots.Log(String.Format("fired %s gunmat %s ammo %s ammomat %s bonus %d bp", m.GetClassName(), tag.gunMaterial,
				tag.ammoType ? tag.ammoType.GetClassName() : 'None', tag.ammoMaterial, d ? d.bonusBp : 0));
	}
}

// The calls Doomerfall's systems make, unchanged from before the tagging became its own class.
class DoomerfallShots play
{
	const SheetValid = 2; // DFB_SHEET_VALID (bridge/doomerfall_bridge.h)

	static void Log(String msg)
	{
		let h = ProjectileTagger.Get();
		let r = h ? DoomerfallShotRules(h.Rules()) : null;
		let all = CVar.FindCVar("dd_perklog");
		if (!r || (r.logged >= 200 && !(all && all.GetBool()))) return;
		r.logged++;
		DDLog.Debug(String.Format("shots: %s", msg));
	}

	// The gun behind damage this player deals through this inflictor (ProjectileTagger.Find), and its skill: the
	// shot's, or for a bullet's puff the held gun's.
	static bool Find(Actor player, Actor inflictor, out class<Weapon> gun, out int skill, out DoomerfallShotTag tag)
	{
		ProjectileTag t;
		bool found = ProjectileTagger.Find(player, inflictor, gun, t);
		tag = DoomerfallShotTag(t);
		skill = -1;
		if (!found) return false;
		if (tag) skill = tag.skill;
		else if (!t) skill = DoomerfallWeaponCategory.SkillSlotOf(player.player.ReadyWeapon);
		return true;
	}

	// Daggerfall's damage bonus on a hit through this inflictor, in 1/10000ths: the one its shot kept when it was fired
	// (DoomerfallShotTag.bonusBp), or the live one for an untagged inflictor. The engine's DD_BridgeDamageBonus does the same.
	clearscope static int BonusBp(Actor inflictor)
	{
		let t = DoomerfallShotTag.Of(inflictor);
		return t && t.bonusKept ? max(t.bonusBp, -10000) : Actor.DD_DamageBonusBp();
	}

	static bool Active()
	{
		return Actor.DD_SheetValue(SheetValid) == 1;
	}

	// The tag of a newly spawned actor, tagging it first if a rule fits (ProjectileTagger.Tag).
	static DoomerfallShotTag Tag(Actor m)
	{
		return DoomerfallShotTag(ProjectileTagger.Tag(m));
	}
}
