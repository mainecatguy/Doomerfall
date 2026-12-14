// How the loaded ammo changes a shot (card ammotypes/01): how many bullets it fires, the damage of each, and the
// spread, for the shells and bullets cards to build their ammo on. Part of the ammo and material code, which is to
// become its own Doom mod (work/backlog/ammo-and-materials-mod.md), so it reads only the loaded ammo
// (DoomerfallAmmoTiers) and the engine's shot hook.
//
// The engine makes each player shot a DDShot (StateProvider.DD_Shot, stateprovider.zs): what the gun asked for, then
// the Shotguns skill's extra pellets and narrower spread, then Inventory.ModifyShot on each of the player's items. The
// item here passes the shot to the effect of the ammo loaded in the held gun, if that ammo has one.
//
// An ammo's effect is a class of its own derived from DoomerfallAmmoEffect, naming its ammo type and tier; it is found
// by its class, so a card adds an ammo by adding a class, without touching this file or another card's. No ammo has
// one yet: every shot fires as it did.
class DoomerfallAmmoEffect abstract play
{
	// The ammo this effect belongs to: type 0 bullets, 1 shells, 2 rockets, 3 cells (DoomerfallAmmoTiers.KindOf), and
	// its material tier (0 Regular to 9 Daedric, DoomerfallAmmoTiers.TIERCOUNT).
	abstract int AmmoType();
	abstract int Tier();

	// Changes one shot of a gun loaded with this ammo. Pellets, damage and spreads start as the gun's after the skill.
	virtual void Shoot(DDShot shot) {}

	// The factor on a hit this effect could not change (a projectile, its explosion, a rail, a fixed-pattern shot), which
	// does not fire as this ammo: it puts back the material's general bonus in place of the ammo's own total.
	virtual double Unreached() { return 1; }

	// What its bullets do when they hit (DoomerfallAmmoHits.zs, card ammotypes/04): enemies passed into, burn and bleed as
	// a share of the hit's damage, and fragments.
	virtual int Pierce() { return 0; }
	virtual double BurnShare() { return 0; }
	virtual double BleedShare() { return 0; }
	virtual int Fragments() { return 0; }
}

class DoomerfallAmmoShots : StaticEventHandler
{
	Array<DoomerfallAmmoEffect> effects; // By type * TIERCOUNT + tier; null for an ammo without an effect.

	// Finds every effect class once (each must be concrete). An effect for no valid ammo, such as the test's, is skipped.
	void FindEffects()
	{
		effects.Resize(4 * DoomerfallAmmoTiers.TIERCOUNT);
		for (int i = 0; i < effects.Size(); i++) effects[i] = null;
		for (int i = 0; i < AllClasses.Size(); i++)
		{
			let cls = (class<DoomerfallAmmoEffect>)(AllClasses[i]);
			if (!cls || cls == "DoomerfallAmmoEffect") continue;
			let e = DoomerfallAmmoEffect(new(cls));
			int type = e.AmmoType(), tier = e.Tier();
			if (type < 0 || type >= 4 || tier < 0 || tier >= DoomerfallAmmoTiers.TIERCOUNT) continue;
			effects[type * DoomerfallAmmoTiers.TIERCOUNT + tier] = e;
			DDLog.Debug(String.Format("ammo shots: %s is the effect of type %d tier %d", cls.GetClassName(), type, tier));
		}
	}

	static DoomerfallAmmoShots Get()
	{
		return DoomerfallAmmoShots(StaticEventHandler.Find("DoomerfallAmmoShots"));
	}

	// The reserve ammo type a gun fires (0 bullets to 3 cells), or -1: its second ammo when it has a magazine, else its
	// first.
	static int GunAmmoType(Weapon w)
	{
		if (!w) return -1;
		int k = DoomerfallAmmoTiers.KindOf(w.AmmoType2);
		return k >= 0 ? k : DoomerfallAmmoTiers.KindOf(w.AmmoType1);
	}

	// The effect of the ammo Daggerfall says is loaded in this gun, or null.
	static DoomerfallAmmoEffect Loaded(Weapon w)
	{
		let h = Get();
		let tiers = DoomerfallAmmoTiers.Get();
		if (!h || !tiers || tiers.loadedTier < 0 || h.effects.Size() == 0) return null;
		int type = GunAmmoType(w);
		if (type < 0 || type != tiers.loadedType) return null;
		return h.effects[type * DoomerfallAmmoTiers.TIERCOUNT + tiers.loadedTier];
	}

	// The effect firing from this gun: the loaded ammo's, or the test hook's (dd_ammoshot_test).
	static DoomerfallAmmoEffect Active(Weapon w)
	{
		let e = Loaded(w);
		return e ? e : DoomerfallAmmoShotTest.Effect();
	}

	// Unreached of the ammo loaded in this gun, 1 without an effect.
	static double UnreachedBy(Weapon w)
	{
		let e = Loaded(w);
		return e ? e.Unreached() : 1.;
	}

	// The shot item goes on each player only in a bridge session, where Daggerfall sends the loaded ammo.
	override void WorldTick()
	{
		let tiers = DoomerfallAmmoTiers.Get();
		bool on = (tiers && tiers.rules) || DoomerfallAmmoShotTest.On(); // test hook: dd_ammoshot_test
		if (!on) return;
		if (effects.Size() == 0) FindEffects();
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			let mo = playeringame[i] ? players[i].mo : null;
			if (mo && mo.health > 0 && !mo.FindInventory("DoomerfallAmmoShot")) mo.GiveInventory("DoomerfallAmmoShot", 1);
			if (mo && mo.health > 0 && !mo.FindInventory("DoomerfallPowderPause")) mo.GiveInventory("DoomerfallPowderPause", 1); // DoomerfallAmmoBullets.zs
			if (mo && mo.health > 0 && !mo.FindInventory("DoomerfallAmmoHitRecord")) mo.GiveInventory("DoomerfallAmmoHitRecord", 1); // DoomerfallAmmoHits.zs
		}
	}
}

// On the player: hands each shot of the held gun to its loaded ammo's effect.
class DoomerfallAmmoShot : Inventory
{
	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
	}

	override void ModifyShot(DDShot shot)
	{
		let e = DoomerfallAmmoShots.Active(shot.weap); // or the test hook's: dd_ammoshot_test (DoomerfallAmmoShotTest.zs)
		if (e) e.Shoot(shot);
	}
}
