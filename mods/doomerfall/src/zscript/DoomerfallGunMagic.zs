// Damage enchantments on guns (goal gunenchantments 01, owner design 2026-11-27). Daggerfall owns the enchantments
// and the rules' inputs; Doom owns the live pools, which spend in combat and are saved with Doom's game.
//
// Daggerfall sends each damage enchantment ("Cast When Strikes" with a damage spell) of the gun Doom holds as gun state
// lines (DoomerfallGuns.zs dfg_state), slot k = 0..7:
//   DoomerfallGunMagicBase<k>   the spell's base roll, min | max << 12
//   DoomerfallGunMagicPlus<k>   the per-level roll, min | max << 12
//   DoomerfallGunMagicInfo<k>   level multiplier (player level / the spell's levels per step) | element << 8 | 1 << 16
//   DoomerfallGunMagicPool<k>   the live pool in 1/100 points, plus 1 (so an empty pool is still a line); Doom's own
// They are the held gun's state: they leave with it when it is put away and come back with it (DoomerfallGuns.Stash).
// A refresh (dfg_equip flag 5) replaces the first three while the gun stays in hand (a level up, a broken gun).
//
// The rule: a pool holds 90 x the spell's average damage and refills from empty to full in 15 s. Each direct hit on a
// monster by the held gun's shot (bullet or pellet puff, projectile impact, BFG tracer, melee puff; not explosions,
// not burn or any perk's follow-up damage, which have no shot as inflictor) rolls the spell as Daggerfall does for the
// player, times 3, and deals that much of what is left in the pool as extra damage of the spell's element. That is
// 1/30 of a full pool on average. The bonus skips Daggerfall's damage bonus, armor and other multipliers
// (DMG_DD_DEALT, DMG_NO_ENHANCE, DMG_NO_ARMOR); a monster's damage factor for the element applies. Intelligence and
// Personality (DoomerfallRules.GunEnchantFactor) multiply the damage dealt, last; the pool still spends the unscaled
// bonus, so they never change what an enchantment costs or how fast its pool drains or wears the gun.
// Spent points go to Daggerfall about once a second as gun state lines with request 0, DoomerfallGunSpent<k>, and
// Daggerfall wears the gun by them. Nothing here runs unless Daggerfall gave the player these lines.
class DoomerfallGunMagic : Inventory
{
	Default
	{
		Inventory.MaxAmount 0x7fffffff;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
	}
	States { Spawn: TNT1 A -1; Stop; }
}
class DoomerfallGunMagicBase0 : DoomerfallGunMagic {}
class DoomerfallGunMagicBase1 : DoomerfallGunMagic {}
class DoomerfallGunMagicBase2 : DoomerfallGunMagic {}
class DoomerfallGunMagicBase3 : DoomerfallGunMagic {}
class DoomerfallGunMagicBase4 : DoomerfallGunMagic {}
class DoomerfallGunMagicBase5 : DoomerfallGunMagic {}
class DoomerfallGunMagicBase6 : DoomerfallGunMagic {}
class DoomerfallGunMagicBase7 : DoomerfallGunMagic {}
class DoomerfallGunMagicPlus0 : DoomerfallGunMagic {}
class DoomerfallGunMagicPlus1 : DoomerfallGunMagic {}
class DoomerfallGunMagicPlus2 : DoomerfallGunMagic {}
class DoomerfallGunMagicPlus3 : DoomerfallGunMagic {}
class DoomerfallGunMagicPlus4 : DoomerfallGunMagic {}
class DoomerfallGunMagicPlus5 : DoomerfallGunMagic {}
class DoomerfallGunMagicPlus6 : DoomerfallGunMagic {}
class DoomerfallGunMagicPlus7 : DoomerfallGunMagic {}
class DoomerfallGunMagicInfo0 : DoomerfallGunMagic {}
class DoomerfallGunMagicInfo1 : DoomerfallGunMagic {}
class DoomerfallGunMagicInfo2 : DoomerfallGunMagic {}
class DoomerfallGunMagicInfo3 : DoomerfallGunMagic {}
class DoomerfallGunMagicInfo4 : DoomerfallGunMagic {}
class DoomerfallGunMagicInfo5 : DoomerfallGunMagic {}
class DoomerfallGunMagicInfo6 : DoomerfallGunMagic {}
class DoomerfallGunMagicInfo7 : DoomerfallGunMagic {}
class DoomerfallGunMagicPool0 : DoomerfallGunMagic {}
class DoomerfallGunMagicPool1 : DoomerfallGunMagic {}
class DoomerfallGunMagicPool2 : DoomerfallGunMagic {}
class DoomerfallGunMagicPool3 : DoomerfallGunMagic {}
class DoomerfallGunMagicPool4 : DoomerfallGunMagic {}
class DoomerfallGunMagicPool5 : DoomerfallGunMagic {}
class DoomerfallGunMagicPool6 : DoomerfallGunMagic {}
class DoomerfallGunMagicPool7 : DoomerfallGunMagic {}

// Static, so a save made before this handler existed still runs it (a loaded save restores only the level handlers it
// held); its own state is only the unreported spent points, and the pools live in the player's inventory.
class DoomerfallGunMagicPools : StaticEventHandler
{
	const Slots = 8;
	const PoolFactor = 90;       // a full pool is 90 x the spell's average damage
	const HitFactor = 3;         // each hit rolls the spell x 3 (1/30 of a full pool on average)
	const RefillTics = 15 * 35;  // empty to full in 15 s
	const ReportTics = 35;

	int spent[Slots];            // whole bonus points not yet reported to Daggerfall
	int logged;

	// A gun state line Doom keeps with the held gun (DoomerfallGuns.Stash, Drop) besides the gun's own per-class items.
	clearscope static bool IsState(String name) { return name.Left(18) == "DoomerfallGunMagic"; }

	static Inventory Find(Actor mo, String kind, int k)
	{
		class<Inventory> c = "DoomerfallGunMagic" .. kind .. k;
		return c ? mo.FindInventory(c) : null;
	}

	static int Lo(int v) { return v & 0xfff; }
	static int Hi(int v) { return (v >> 12) & 0xfff; }

	// The slot's full pool in 1/100 points, or 0 when the slot holds no enchantment.
	static int MaxPool(Actor mo, int k)
	{
		let info = Find(mo, "Info", k), b = Find(mo, "Base", k), p = Find(mo, "Plus", k);
		if (!info || !b || !(info.Amount & 0x10000)) return 0;
		int mult = info.Amount & 0xff;
		int pa = p ? p.Amount : 0;
		// 90 x average = 45 x (min + max) of each roll, in 1/100 points.
		return 100 * PoolFactor * (Lo(b.Amount) + Hi(b.Amount) + mult * (Lo(pa) + Hi(pa))) / 2;
	}

	static Name ElementType(int element)
	{
		switch (element)
		{
			case 1: return 'Fire';     // Thermal (owner, 2026-11-26)
			case 2: return 'Ice';
			case 4: return 'Poison';
			case 8: return 'Electric';
			case 16: return 'Magic';
		}
		return 'None';
	}

	void Log(String msg)
	{
		let all = CVar.FindCVar("dd_perklog");
		if (logged >= 400 && !(all && all.GetBool())) return;
		logged++;
		DDLog.Debug(String.Format("gunmagic: %s", msg));
	}

	// A load or New Game (no next map: not a map change): points spent in the game being left are not reported.
	override void WorldUnloaded(WorldEvent e)
	{
		if (e.NextMap != "") return;
		int dropped = 0;
		for (int k = 0; k < Slots; k++) { dropped += spent[k]; spent[k] = 0; }
		DDLog.Debug(String.Format("gunmagic: a load or New Game dropped %d unreported points", dropped));
	}

	override void WorldTick()
	{
		if (consoleplayer < 0 || !players[consoleplayer].mo) return;
		let mo = players[consoleplayer].mo;
		if (!Find(mo, "Info", 0)) { ReportSpent(); return; } // the fast path: the held gun has no damage enchantment
		for (int k = 0; k < Slots; k++)
		{
			int full = MaxPool(mo, k);
			let pool = Find(mo, "Pool", k);
			if (full <= 0) { if (pool) mo.TakeInventory((class<Inventory>)(pool.GetClass()), 0x7fffffff); continue; }
			if (!pool)
			{
				// A new enchantment starts full.
				class<Inventory> c = "DoomerfallGunMagicPool" .. k;
				mo.GiveInventory(c, 1);
				pool = mo.FindInventory(c);
				if (!pool) continue;
				pool.Amount = full + 1;
				Log(String.Format("slot %d new pool %d", k, full / 100));
				continue;
			}
			int have = pool.Amount - 1;
			if (have < full) pool.Amount = min(full, have + max(1, full / RefillTics)) + 1;
			else if (have > full) pool.Amount = full + 1; // the level or the enchantment changed
		}
		ReportSpent();
	}

	void ReportSpent()
	{
		if (level.maptime % ReportTics) return;
		for (int k = 0; k < Slots; k++)
		{
			if (spent[k] <= 0) continue;
			EventHandler.SendNetworkEvent(String.Format("dfg_out:state:0:%d:DoomerfallGunSpent%d", spent[k], k));
			spent[k] = 0;
		}
	}

	override void WorldThingDamaged(WorldEvent e)
	{
		let victim = e.Thing;
		let src = e.DamageSource;
		if (e.Damage <= 0 || !victim || victim.player || !victim.bIsMonster || !src || !src.player || src.player.mo != src) return;
		if (!Find(src, "Info", 0) || (e.DamageFlags & DMG_EXPLOSION)) return;
		let w = src.player.ReadyWeapon;
		if (!w || DoomerfallGuns.PickupFor(w) == "") return; // the fist is not the enchanted gun
		class<Weapon> gun;
		int skill;
		DoomerfallShotTag tag;
		if (!DoomerfallShots.Find(src, e.Inflictor, gun, skill, tag) || gun != w.GetClass()) return;
		if (tag && tag.generation != 0) return; // a shot's explosion actor, shrapnel or other child is not a direct hit
		double attr = DoomerfallRules.GunEnchantFactor(); // Intelligence x Personality: what the bonus deals, not what it spends
		for (int k = 0; k < Slots; k++)
		{
			let pool = Find(src, "Pool", k);
			let info = Find(src, "Info", k), b = Find(src, "Base", k), p = Find(src, "Plus", k);
			if (!pool || !info || !b || !(info.Amount & 0x10000)) continue;
			int have = (pool.Amount - 1) / 100;
			if (have <= 0) continue;
			int pa = p ? p.Amount : 0;
			int roll = random[DoomerfallGunMagic](Lo(b.Amount), Hi(b.Amount)) + random[DoomerfallGunMagic](Lo(pa), Hi(pa)) * (info.Amount & 0xff);
			int bonus = min(HitFactor * roll, have);
			if (bonus <= 0) continue;
			pool.Amount -= bonus * 100;
			spent[k] += bonus;
			int scaled = int(bonus * attr + 0.5);
			int dealt = victim.health > 0 && scaled > 0 ? victim.DamageMobj(null, src, scaled, ElementType((info.Amount >> 8) & 0xff), DMG_THRUSTLESS | DMG_NO_ENHANCE | DMG_DD_DEALT | DMG_NO_ARMOR) : 0;
			Log(String.Format("hit %s slot %d roll %d bonus %d x%.4f = %d dealt %d pool %d/%d", victim.GetClassName(), k, roll, bonus, attr, scaled, dealt, (pool.Amount - 1) / 100, MaxPool(src, k) / 100));
		}
	}
}
