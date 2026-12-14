// The one place where Doom applies Daggerfall's rules to Daggerfall's character sheet (owner, 2026-11-27, Q&A item 45:
// "daggerfall transfer its character sheet to Doom and allow Doom to apply the rules based on that character sheet";
// architecture.md, "Character sheet and rules").
//
// In:  the character sheet Daggerfall sends over the bridge (bridge/doomerfall_bridge.h DFB_SHEET_*), read through
//      Actor.DD_SheetStat / DD_SheetSkill / DD_SheetSkillBase / DD_SheetValue. Each reads -1 without a Daggerfall
//      character, and then every rule here reads "no change", so stock Doom and plain WADs are unchanged.
// Out: rule values and factors. The systems that act on them (DoomerfallAttributes.zs, DoomerfallJump.zs and the gun
//      skill perks DoomerfallAutomatics.zs, DoomerfallExplosives.zs, DoomerfallShotguns.zs, DoomerfallEnergy.zs,
//      DoomerfallPistols.zs, DoomerfallRifles.zs) hold
//      no rule numbers of their own.
//
// A new perk or attribute adds its formula here, reading the sheet value it depends on, and its system asks for it.
// Daggerfall's own moddable formulas (FormulaHelper, for example the climbing chances) stay in Daggerfall, which sends
// their results in the sheet, so formula mods keep working.
class DoomerfallRules : StaticEventHandler
{
	// Character sheet: DFB_SHEET_VALID, DFCareer.Stats, DFCareer.Skills (bridge/doomerfall_bridge.h).
	const SheetValid = 2;
	const StatStrength = 0;
	const StatIntelligence = 1;
	const StatAgility = 3;
	const StatPersonality = 5;
	const StatSpeed = 6;
	const StatLuck = 7;
	const SkillJumping = 3;
	const SkillShotguns = 4;
	const SkillAutomatics = 5;
	const SkillExplosives = 6;
	const SkillPistols = 7;
	const SkillRifles = 8;
	const SkillEnergy = 9;

	// ---- Sheet reads ----

	// Whether the sheet describes Daggerfall's current, fully loaded character.
	clearscope static bool HasCharacter() { return Actor.DD_SheetValue(SheetValid) == 1; }

	// A live attribute capped at 100, or -1 without a Daggerfall character.
	clearscope static int Stat(int stat)
	{
		int v = Actor.DD_SheetStat(stat);
		return v < 0 ? -1 : min(v, 100);
	}

	// ---- Attributes (owner, 2026-11-26; manual.md "Attributes"). Each takes Stat(): 0..100, or -1 (no change). ----

	// Attribute rework (owner, 2026-11-27: gamedesign/decisions/20261127-attribute-rework-owner.md). The damage bonuses
	// are "increased": DoomerfallDamagePool adds their *Bp forms into the hit's one pool. The *Factor forms are the same
	// rule as a lone multiplier (1 + bp / 10000).
	clearscope static int StrengthMeleeBp(int v) { return v < 0 ? 0 : v * 100; }
	clearscope static int StrengthGunBp(int v) { return v < 0 ? 0 : clamp(v, 0, 100) * 40 - 2000; }
	clearscope static int AgilityGunBp(int v, bool rifleOrPistol) { return v < 0 ? 0 : (clamp(v, 0, 100) - 50) * (rifleOrPistol ? 40 : 20); }
	// Strength: melee damage +0% at 0 to +100% at 100.
	clearscope static double StrengthMeleeFactor(int v) { return v < 0 ? 1.0 : 1.0 + v / 100.0; }
	// Strength: shotguns, explosives and automatics -20% at 0, normal at 50, +20% at 100.
	clearscope static double StrengthGunFactor(int v) { return v < 0 ? 1.0 : 0.8 + clamp(v, 0, 100) * 0.004; }
	// Speed: movement -25% at 0, normal at 50, +25% at 100.
	clearscope static double SpeedFactor(int v) { return v < 0 ? 1.0 : 0.75 + v / 200.0; }
	// Agility: every firearm -10% at 0, normal at 50, +10% at 100; rifles and pistols (rifleOrPistol) get another
	// -10% to +10% on the same line, added to the first (so -20% to +20%).
	clearscope static double AgilityGunFactor(int v, bool rifleOrPistol)
	{
		return v < 0 ? 1.0 : 1.0 + (clamp(v, 0, 100) - 50) * (rifleOrPistol ? 0.004 : 0.002);
	}
	// Agility: reloads and weapon switches up to 40% faster (0 to 0.4 extra speed), linear from 0 at Agility 0. The old
	// chance to evade damage is gone (owner, 2026-11-27).
	const AgilityMaxHandling = 0.40;
	clearscope static double AgilityHandlingBonus(int v) { return v <= 0 ? 0.0 : AgilityMaxHandling * v / 100.0; }
	// Luck: a super crit of LuckCritFactor x the damage, 0% at 50 and below, +0.1% per point above (5% at 100).
	const LuckCritFactor = 5;
	clearscope static double LuckCritChance(int v) { return v <= 50 ? 0.0 : min(v - 50, 50) * 0.001; }
	// Luck (owner, 2026-11-27): each monster death drops ammo with a Luck / 2 percent chance (0% to 50%; above 100
	// counts as 100). roll is 0..1 (DoomerfallAmmoTiers hashes it from the monster's loot seed).
	clearscope static bool LuckAmmoDrop(int luck, double roll) { return luck > 0 && roll * 200 < min(luck, 100); }
	// Intelligence and Personality (owner, 2026-11-27: gamedesign/decisions/20261127-gun-enchantment-attributes-owner.md):
	// each scales the damage a gun enchantment deals, -25% at 0, normal at 50, +50% at 100 (two lines meeting at 50).
	// Each is a "more" modifier: they multiply with each other (x2.25 with both at 100) and with every other source, and
	// apply after all other calculations. They change only the damage dealt, never what the pool spends (no extra cost).
	clearscope static double EnchantAttrFactor(int v)
	{
		if (v < 0) return 1.0;
		v = clamp(v, 0, 100);
		return v <= 50 ? 0.75 + v * 0.005 : 1.0 + (v - 50) * 0.01;
	}
	clearscope static double GunEnchantFactor()
	{
		return EnchantAttrFactor(Stat(StatIntelligence)) * EnchantAttrFactor(Stat(StatPersonality));
	}
	// The Luck drop's ammo type (owner, 2026-11-27): the dungeon pickup mix without health, clips 30, shells 25,
	// rockets 10, cells 3, normalised over those four. Never tuned to the player's guns. roll is 0..1; returns 0 bullets,
	// 1 shells, 2 rockets, 3 cells.
	clearscope static int LuckAmmoType(double roll)
	{
		static const int weights[] = { 30, 25, 10, 3 };
		int total = 0;
		for (int i = 0; i < weights.Size(); i++) total += weights[i];
		double r = roll * total;
		for (int i = 0; i < weights.Size() - 1; i++)
		{
			if (r < weights[i]) return i;
			r -= weights[i];
		}
		return weights.Size() - 1;
	}

	// ---- Jumping skill and falling damage (work/backlog/skills-in-doom.md; the skillperks jumping card) ----
	// The Jumping value is the permanent (base) skill, which perks follow (DD_SheetSkillBase).

	// Jump height multiplier: +1% per point to +100% at 100, plus 25% from 25 on.
	clearscope static double JumpHeightFactor(int s)
	{
		s = clamp(s, 0, 100);
		return 1.0 + s / 100.0 + (s >= 25 ? 0.25 : 0.0);
	}
	// Extra jumps in mid-air: one at 50, two at 100.
	clearscope static int AirJumps(int s) { return s >= 100 ? 2 : s >= 50 ? 1 : 0; }
	// Jumping uses per jump, from the ground or in mid-air (owner, 2026-11-27, Q&A item 7): Daggerfall's rate,
	// PlayerEntity.FixedUpdate's TallySkill(Jumping, 1) once per jump.
	const JumpingUsesPerJump = 1;
	// The height of a jump from the ground, in map units, by Doom's own physics: each tic the player moves by their
	// vertical speed and then loses gravity from it (P_ZMovement, FallAndSink). jumpZ is PlayerPawn.JumpZ, gravity
	// the player's per-tic gravity (Actor.GetGravity: 1 on a normal map). JumpZ 8 rises 36 units (1.2 m).
	clearscope static double JumpHeight(double jumpZ, double gravity)
	{
		double v = jumpZ * 35 / TICRATE;
		if (v <= 0) return 0;
		if (gravity <= 0) return 1e9;
		double n = floor(v / gravity);
		return (n + 1) * v - gravity * n * (n + 1) / 2;
	}

	// Falling damage (owner, 2026-11-27, Q&A item 6, gamedesign/decisions/20261127-qa-batch1-owner.md): a fall up
	// to 3 times the player's jump height (doubled from 1.5, owner 2026-12-06) is free, so the safe height grows with
	// Jumping as the jump does. Every metre past it costs 5 HP, Daggerfall's rate (PlayerHealth.ApplyPlayerFallDamage).
	// With Doom's default JumpZ (8) and gravity the safe fall is 3.6 m at Jumping 0, 5.2 m at 25 and 6.2 m at 50.
	// Jumping 75 perk (owner, 2026-12-03, gamedesign/decisions/20261203-jumping-75-no-fall-damage-owner.md): from
	// 75 falls do no damage at all; the curve is for the skill below it. s is the permanent (base) skill.
	const NoFallDamageJumping = 75;
	clearscope static bool NoFallDamage(int s) { return s >= NoFallDamageJumping; }
	const UnitsPerMetre = 30.0;    // Doom maps are Daggerfall's layout at 75%, and Daggerfall has 40 units per metre
	const SafeFallJumps = 3.0;     // the safe fall, in jump heights (owner 2026-12-06: doubled from 1.5)
	const FallHPPerMetre = 5.0;    // HP per metre past the safe fall
	clearscope static double SafeFall(double jumpHeight) { return SafeFallJumps * jumpHeight; }
	clearscope static int FallDamage(double units, double safeUnits)
	{
		double past = (units - safeUnits) / UnitsPerMetre;
		return past > 0 ? int(FallHPPerMetre * past) : 0;
	}

	// ---- Gun skill perks (work/backlog/skills-in-doom.md and the perks cards), from the live skill, so a drained or
	// fortified skill counts, as the gun's skill choice does (DoomerfallWeaponCategory.SkillSlotOf). Get(rule) is a
	// rule's value, 0 meaning off; damage and other bonuses are in 1/10000ths (bp). ----
	enum ERule
	{
		// Automatics
		AutoDamageBp,        // damage bonus, +0% to +60% by skill
		AutoBurstBp,         // 25: burst fire, this much more damage ...
		AutoBurstShots,      // ... on the first this many shots of a burst ...
		AutoBurstUnused,     // always 0: was the burst's time reset, replaced by letting go of the trigger (owner, 2026-12-13);
		                     // kept so later rules keep their test sheet slots
		AutoShotsPerAmmo,    // one ammo per this many shots: 2 at 50, 4 at 100; 1 or 0 is normal use
		AutoSunderBp,        // 75: each hit makes the enemy take this much more damage from all sources (1%; 2% at 100) ...
		AutoSunderMaxBp,     // ... permanently, up to this much (15%; 30% at 100, the total, not added to 75's)
		// Explosives
		ExplDamageBp,        // damage bonus, +0% to +60% by skill
		ExplSelfCutBp,       // the player's own splash damage is cut by this much: 95% at 25, 99% at 75
		ExplDirectBp,        // 50: +50% damage to the enemy a shot hits directly (impact only, not splash)
		ExplChainBp,         // 100: an enemy the explosives kill explodes for this much (25%) of its maximum health ...
		ExplChainRadius,     // ... in this radius (128, a Doom rocket's, with Doom's falloff; owner, Q&A items 12-13)
		// Shotguns
		ShotDamageBp,        // damage bonus, +0% to +75% by skill
		ShotReloadBp,        // 100: reloads take this much less time (35%; owner, 2026-12-02: 25 gives spread instead)
		ShotPelletBp,        // this many more pellets per shot: +50% at 50, +100% at 100
		ShotKnockBp,         // 75: knockback strength, 10000 = the 75 perk's, 2x at 100
		ShotSlamDamage,      // most extra damage an enemy knocked into a wall takes: 200 at 75, 400 at 100
		ShotCollideDamage,   // most damage a knocked enemy and what it hits each take (open, so 0)
		// Energy Weapons
		EnergyDamageBp,      // damage bonus, +0% to +50% by skill
		EnergySplashBp,      // 25: a hit that is not an explosion also deals this much of its damage (a wide gun's: EnergySplashShareBp) ...
		EnergySplashRadius,  // ... to every other enemy within this many map units
		EnergySpeedBp,       // the guns' projectiles fly this much faster: 15% at each of 25, 50, 75 and 100
		EnergyBurnBp,        // a direct hit sets the enemy burning for this much of its damage over 3 s
		EnergyConvertBp,     // 50+: a direct hit first takes this much of the enemy's burn out of its pool ...
		EnergyBurstBp,       // ... and this share of what it took explodes (the rest is direct damage to the hit enemy) ...
		EnergyBurstRadius,   // ... hitting every enemy within this many map units for that amount (EnergyBlastBurnBp)
		// Pistols. Fast and slow pistols are DRLA's Scout definition: the gun's Scout damage multiplier (DoomerfallPistols
		// ScoutOf), fast at PistScaleFast and slow at PistScaleSlow; each fire-rate multiplier goes linearly between them.
		PistSprayFastBp,     // 25: damage multiplier for the fastest pistols (x2.5) ...
		PistSpraySlowBp,     // ... and for the slowest (x1.5)
		PistDeadeyeFastBp,   // 75: Deadeye multiplier for the fastest pistols (x1.5) ...
		PistDeadeyeSlowBp,   // ... and for the slowest (x3); multiplies with the 25 one, not the pool
		PistScaleFast,       // the Scout multiplier that counts as the fastest pistol (3) ...
		PistScaleSlow,       // ... and as the slowest (8)
		PistReloadBp,        // reloads take this much less time: 20% at 25, 40% at 50, 60% at 75
		PistCarry,           // 50: 1, a killing hit's leftover damage carries on to the next enemy behind
		PistPool,            // 50: bonus damage pool spent by each pistol shot ...
		PistPoolRefillMs,    // ... refilling from empty in this long
		PistFragments,       // 100: each pistol hit bursts into this many fragments behind the enemy ...
		PistFragmentBp,      // ... each dealing this much of the hit's damage ...
		PistFragmentTurnCdeg,// ... locking on to an enemy within this many 1/100ths of a degree of its path
		// More Automatics (skillperks 09; gamedesign/decisions/20261127-automatics-tuning-owner.md). Added after the
		// Pistols rules so the test harnesses' sheet slots (155 + rule) keep their places. A gun's band is its own base
		// tics between shots (DoomerfallAutomaticBands: 4+ slow, 3 middle, 1-2 fast).
		AutoFreeEvery,       // 25-49: every this many-th shot spends no ammo (3); 0 from 50, so it never stacks with AutoShotsPerAmmo
		AutoSlowDamage,      // 50: slow band, each bullet gets this much base damage (25) ...
		AutoSlowPen,         // ... and passes through this many more enemies (1)
		AutoMidDamage,       // 50: middle band, the same two (7 ...
		AutoMidPen,          // ... and 1)
		AutoFastExtraBp,     // 50: fast band, each shot's chance of one extra free bullet (10%)
		AutoSuppressBp,      // 75: each hit slows the enemy's movement by this much more (5%) ...
		AutoSuppressMaxBp,   // ... up to this much (40%) ...
		AutoSuppressFadeMs,  // ... fading evenly to nothing over this long after the last hit (5 s)
		// Rifles (owner, 2026-11-26 and 2026-11-28; DoomerfallRifles.zs)
		RifleDamageBp,       // damage bonus, +0% to +60% by skill
		RifleFlat,           // 25: flat damage per hit (30), before every percentage
		RifleReloadBp,       // reloads take this much less time: 20% at 25, 40% at 50
		RifleCrippleMaxBp,   // 25: hits cripple, adding damage / max HP, up to this much (75%)
		RifleCripplePoolBp,  // ... plus this much (10%) on the next hit ...
		RifleCripplePoolMs,  // ... refilling this long after it is used
		RiflePen,            // 50: more enemies a shot passes through (1)
		RiflePoolFlat,       // 50: a full bonus pool's flat damage (100) ...
		RiflePoolBp,         // ... its share of the hit's damage (100% more) ...
		RiflePoolCap,        // ... and the most both together add (500); all scale with how full it is
		RiflePoolRefillMs,   // ... refilling from empty in this long (2 s)
		RifleCrippleTakenBp, // 75: damage taken per cripple, 20000 = 2% more per 1% cripple
		RifleOverpenBp,      // 100: no penetration limit; each enemy after the first beyond the hit takes this share (75%)
		// More Shotguns, after the rest so the test harnesses' sheet slots keep their places.
		ShotSpreadBp,        // 25: the guns' pellet spread is this much narrower (20%; owner, 2026-12-02)
		RuleCount
	};

	// Energy Weapons 25 splash share for one gun (owner, 2026-11-27, Q&A item 85): a gun whose whole cone of fire is wider
	// than 5 degrees (DoomerfallEnergyCone.Wide, measured by tools/energy/derive_cone.py: BFG rays, Blasters, energy
	// shotguns; owner 2026-12-01) splashes EnergySplashWideBp of each hit instead of EnergySplashBp. 0 while splash is off.
	const EnergySplashWideBp = 1000;
	// Energy Weapons 50+ (owner, 2026-12-04): every enemy an explosion catches also starts burning for this much of the
	// explosion's damage.
	const EnergyBlastBurnBp = 4000;
	clearscope static int EnergySplashShareBp(bool wideCone)
	{
		int bp = Get(EnergySplashBp);
		return wideCone ? min(bp, EnergySplashWideBp) : bp;
	}

	// Set only by test harnesses under tools/ (a hand-picked rule set in place of the character's), and used only when
	// the game was started with +set dd_ruletest 1.
	bool testRules;
	int testRule[RuleCount];

	// A perk rule's value for the current character, or 0 (off) without one.
	clearscope static int Get(int rule)
	{
		let h = dd_ruletest ? DoomerfallRules(StaticEventHandler.Find("DoomerfallRules")) : null;
		if (h && h.testRules) return rule >= 0 && rule < RuleCount ? h.testRule[rule] : 0;
		int skill = Actor.DD_SheetSkill(SkillOf(rule));
		return skill < 0 ? 0 : Compute(rule, skill);
	}

	clearscope static int SkillOf(int rule)
	{
		if (rule <= AutoSunderMaxBp) return SkillAutomatics;
		if (rule <= ExplChainRadius) return SkillExplosives;
		if (rule <= ShotCollideDamage) return SkillShotguns;
		if (rule <= EnergyBurstRadius) return SkillEnergy;
		if (rule <= PistFragmentTurnCdeg) return SkillPistols;
		if (rule <= AutoSuppressFadeMs) return SkillAutomatics;
		if (rule <= RifleOverpenBp) return SkillRifles;
		return SkillShotguns;
	}

	// The rules themselves, from the skill's value.
	clearscope static int Compute(int rule, int skill)
	{
		int s = clamp(skill, 0, 100);
		int perk = s / 25; // 0..4: the perks reached at 25, 50, 75 and 100
		switch (rule)
		{
		case AutoDamageBp:       return 6000 * s / 100;
		case AutoBurstBp:        return skill >= 25 ? 3000 : 0;
		case AutoBurstShots:     return skill >= 25 ? 3 : 0;
		case AutoShotsPerAmmo:   return skill >= 100 ? 4 : skill >= 50 ? 2 : 1;
		case AutoSunderBp:       return skill >= 100 ? 200 : skill >= 75 ? 100 : 0;
		case AutoSunderMaxBp:    return skill >= 100 ? 3000 : skill >= 75 ? 1500 : 0;

		case ExplDamageBp:       return 6000 * s / 100;
		case ExplSelfCutBp:      return skill >= 75 ? 9900 : skill >= 25 ? 9500 : 0;
		case ExplDirectBp:       return skill >= 50 ? 5000 : 0; // owner, 2026-11-27 (Q&A item 11): +50%
		case ExplChainBp:        return skill >= 100 ? 2500 : 0;
		case ExplChainRadius:    return skill >= 100 ? 128 : 0;

		case ShotDamageBp:       return 7500 * s / 100;
		case ShotReloadBp:       return skill >= 100 ? 3500 : 0;
		case ShotPelletBp:       return skill >= 100 ? 10000 : skill >= 50 ? 5000 : 0;
		case ShotKnockBp:        return skill >= 100 ? 20000 : skill >= 75 ? 10000 : 0;
		case ShotSlamDamage:     return skill >= 100 ? 400 : skill >= 75 ? 200 : 0;
		case ShotCollideDamage:  return 0; // open: owner tentative 200 at 75, 400 at 100

		case EnergyDamageBp:     return 5000 * s / 100;
		case EnergySplashBp:     return skill >= 25 ? 2000 : 0;
		case EnergySplashRadius: return skill >= 25 ? 64 : 0;
		case EnergySpeedBp:      return 1500 * perk;
		case EnergyBurnBp:       return perk >= 4 ? 15000 : perk == 3 ? 12500 : perk == 2 ? 10000 : perk == 1 ? 5000 : 0;
		case EnergyConvertBp:    return perk >= 3 ? 4000 : perk == 2 ? 2000 : 0;
		case EnergyBurstBp:      return perk >= 4 ? 10000 : perk >= 2 ? 5000 : 0;
		case EnergyBurstRadius:  return perk >= 2 ? 85 : 0; // 2/3 of a rocket's 128

		case PistSprayFastBp:    return skill >= 25 ? 25000 : 0;
		case PistSpraySlowBp:    return skill >= 25 ? 15000 : 0;
		case PistDeadeyeFastBp:  return skill >= 75 ? 15000 : 0;
		case PistDeadeyeSlowBp:  return skill >= 75 ? 30000 : 0;
		case PistScaleFast:      return skill >= 25 ? 3 : 0;
		case PistScaleSlow:      return skill >= 25 ? 8 : 0;
		case PistReloadBp:       return 2000 * min(perk, 3);
		case PistCarry:          return skill >= 50 ? 1 : 0;
		case PistPool:           return skill >= 50 ? 100 : 0;
		case PistPoolRefillMs:   return skill >= 50 ? 500 : 0;
		case PistFragments:      return skill >= 100 ? 3 : 0;
		case PistFragmentBp:     return skill >= 100 ? 3300 : 0;
		case PistFragmentTurnCdeg: return skill >= 100 ? 250 : 0;

		case AutoFreeEvery:      return skill >= 25 && skill < 50 ? 3 : 0;
		case AutoSlowDamage:     return skill >= 50 ? 25 : 0;
		case AutoSlowPen:        return skill >= 50 ? 1 : 0;
		case AutoMidDamage:      return skill >= 50 ? 7 : 0;
		case AutoMidPen:         return skill >= 50 ? 1 : 0;
		case AutoFastExtraBp:    return skill >= 50 ? 1000 : 0;
		case AutoSuppressBp:     return skill >= 75 ? 500 : 0;
		case AutoSuppressMaxBp:  return skill >= 75 ? 4000 : 0;
		case AutoSuppressFadeMs: return skill >= 75 ? 5000 : 0;

		case RifleDamageBp:      return 6000 * s / 100;
		case RifleFlat:          return skill >= 25 ? 30 : 0;
		case RifleReloadBp:      return skill >= 50 ? 4000 : skill >= 25 ? 2000 : 0;
		case RifleCrippleMaxBp:  return skill >= 25 ? 7500 : 0;
		case RifleCripplePoolBp: return skill >= 25 ? 1000 : 0;
		case RifleCripplePoolMs: return skill >= 25 ? 2000 : 0;
		case RiflePen:           return skill >= 50 ? 1 : 0;
		case RiflePoolFlat:      return skill >= 50 ? 100 : 0;
		case RiflePoolBp:        return skill >= 50 ? 10000 : 0;
		case RiflePoolCap:       return skill >= 50 ? 500 : 0;
		case RiflePoolRefillMs:  return skill >= 50 ? 2000 : 0;
		case RifleCrippleTakenBp: return skill >= 75 ? 20000 : 0;
		case RifleOverpenBp:     return skill >= 100 ? 7500 : 0;

		case ShotSpreadBp:       return skill >= 25 ? 2000 : 0;
		}
		return 0;
	}
}
