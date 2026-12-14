// Each ammo sounds different (card "Each ammo sounds different", lane ammosounds): the loaded shells or bullets change
// the held gun's own shot sound, on every shot. Part of the ammo and material code (DoomerfallAmmoShots.zs).
//
// The engine tells the player's items when the held gun fires (Inventory.GunFired: bullets, projectiles and rails).
// The item here then asks the engine to play the shooter's sounds of that tic with the ammo's volume, pitch, bass and
// treble (Actor.DD_ShotSound, dd_shotsound.cpp). DRLA plays a gun's shot, its far copy and any extra layer in the same
// tic as the shot; reloads, pumps and spin-ups are in other tics and stay as they are. No sound is loaded or copied: the
// engine changes how the gun's own sound plays.
//
// The owner's numbers (set by ear in F14's sound lab, work/notes/20261213-ammo-sounds-owner-numbers.md), the same for
// every gun. Volumes over 100% are held at 100% (work/backlog/loud-ammo-over-100-volume.md).
//
// Bass and treble: the engine can only turn parts of a sound down, so more bass is the rest of the sound turned down
// (dd_shotsound.cpp). A boost is held to MAXBOOST dB so the shot is not clearly quieter than Regular; cuts play in full.
class DoomerfallAmmoSounds play
{
	const MAXBOOST = 2.0; // dB: the most the rest of a shot is turned down to raise its bass or treble

	// Tier 0 Regular to 9 Daedric (DoomerfallAmmoTiers); type 0 bullets, 1 shells. Returns false for Regular and for
	// ammo with no sound of its own (rockets, cells).
	static bool, double, double, double, double Sound(int type, int tier)
	{
		if (type != 0 && type != 1) return false, 1, 1, 0, 0;
		double vol = 1, pitch = 1, bass = 0, treble = 0;
		switch (tier)
		{
		case 1: pitch = 0.97; break;                                // Steel
		case 2: pitch = 1.04; break;                                // Silver
		case 3: vol = 0.60; pitch = 1.15; bass = -6; break;         // Moonstone
		case 4: pitch = 0.87; bass = 3; break;                      // Dwemer (130% held at 100%)
		case 5: pitch = 1.05; treble = 3; break;                    // Adamantium
		case 6: pitch = 0.76; break;                                // Orichalcum (120% held at 100%)
		case 7: vol = 0.50; pitch = 1.05; bass = -6; break;         // Mithril
		case 8:                                                     // Ebony
			if (type == 1) { pitch = 0.88; bass = 6; }              // Ebony Sand, shells (130% held at 100%)
			else { pitch = 0.69; bass = 9; }                        // Ebony Black Powder, bullets (160% held at 100%)
			break;
		case 9: pitch = 0.81; bass = 6; break;                      // Daedric (140% held at 100%)
		default: return false, 1, 1, 0, 0;                          // Regular
		}
		return true, vol, pitch, min(bass, MAXBOOST), min(treble, MAXBOOST);
	}
}

class DoomerfallAmmoSoundGiver : StaticEventHandler
{
	// The sound item goes on each player in a bridge session, where Daggerfall sends the loaded ammo, or in the test.
	override void WorldTick()
	{
		let tiers = DoomerfallAmmoTiers.Get();
		if (!(tiers && tiers.rules) && DoomerfallAmmoSoundTest.Tier() < 0) return; // test hook: dd_ammosound_test
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			let mo = playeringame[i] ? players[i].mo : null;
			if (mo && mo.health > 0 && !mo.FindInventory("DoomerfallAmmoSound")) mo.GiveInventory("DoomerfallAmmoSound", 1);
		}
	}
}

// On the player: gives each shot of the held shell or bullet gun its loaded ammo's sound.
class DoomerfallAmmoSound : Inventory
{
	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
	}

	override void GunFired(Weapon weap, class<Actor> missile)
	{
		if (!owner || (missile && (class<Inventory>)(missile))) return; // DRLA drops a modpack with a projectile call
		int type = DoomerfallAmmoShots.GunAmmoType(weap);
		let tiers = DoomerfallAmmoTiers.Get();
		int tier = tiers && tiers.loadedTier >= 0 && tiers.loadedType == type ? tiers.loadedTier : 0;
		int test = DoomerfallAmmoSoundTest.Tier(); // test hook: dd_ammosound_test
		if (test >= 0) tier = test;
		bool changed; double vol, pitch, bass, treble;
		[changed, vol, pitch, bass, treble] = DoomerfallAmmoSounds.Sound(type, tier);
		if (changed) owner.DD_ShotSound(vol, pitch, bass, treble);
	}
}
