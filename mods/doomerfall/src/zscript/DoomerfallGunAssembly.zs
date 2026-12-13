// A DRLA assembly (goal bugfix b9) turns the gun in the player's hands into another gun class inside Doom: the weapon's
// own Assemble<Name> state gives the new weapon and takes the old one in the same tic. Daggerfall holds the gun's record
// (material, enchantments, condition, name), so it must hear that the gun it handed over is now this other gun, or the
// assembled gun is lost on the next swap. This reports it as dfg_out:assembled (DFB_KIND_GUN_ASSEMBLED, dd_items.cpp).
//
// Doom holds at most one gun (DoomerfallGuns.zs). The gun Daggerfall's last swap left is remembered; when, between
// swaps, that gun is gone and exactly one other gun is there, Doom made it from the old one. Inactive until Daggerfall
// sends a gun event, so stock UZDoom and standard WADs never reach it. Static, so a map change keeps what it knows.
class DoomerfallGunAssembly : StaticEventHandler
{
	bool active;
	String held; // weapon class name of the gun Doom holds, "" for none

	// DoomerfallGuns calls this after every swap Daggerfall asked for: what Doom holds now is Daggerfall's doing.
	static void Sync(PlayerPawn mo)
	{
		let h = DoomerfallGunAssembly(StaticEventHandler.Find("DoomerfallGunAssembly"));
		if (!h || !mo) return;
		h.active = true;
		int count;
		Weapon w;
		[count, w] = OnlyGun(mo);
		if (count == 0) h.held = "";
		else if (count == 1) h.held = w.GetClassName();
	}

	// How many guns (weapons with a world pickup) the player carries, and the last one found.
	static int, Weapon OnlyGun(Actor mo)
	{
		int count = 0;
		Weapon found = null;
		for (Inventory i = mo.Inv; i; i = i.Inv)
		{
			let w = Weapon(i);
			if (w && DoomerfallGuns.PickupFor(w) != "") { count++; found = w; }
		}
		return count, found;
	}

	override void WorldTick()
	{
		if (!active || consoleplayer < 0) return;
		let mo = players[consoleplayer].mo;
		if (!mo || mo.health <= 0) return;
		int count;
		Weapon w;
		[count, w] = OnlyGun(mo);
		if (count == 0) { held = ""; return; }
		if (count > 1) return; // not one gun: nothing to tell
		String now = w.GetClassName();
		if (now == held) return;
		String was = held;
		held = now;
		if (was == "") return; // a gun Daggerfall did not hand over; its next swap says what it is
		String pickup = DoomerfallGuns.PickupFor(w);
		DDLog.Debug(String.Format("dfg assembled: %s became %s (%s)", was, now, pickup));
		DoomerfallGuns.Tell("assembled", 0, 0, pickup);
	}
}
