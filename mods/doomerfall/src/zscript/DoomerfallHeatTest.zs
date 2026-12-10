// Test only: the weapon heat demo presets (review folder .bat files, tools/heat/). With dd_heat_test set to a list of
// weapon classes ("RLChaingun,RLPistol"), the player gets them, god mode, and reserve ammo kept full (the magazine
// still empties and reloads, so fire rates stay real). dd_heat_test_readout draws the held gun's heat on screen and
// logs it each second. Does nothing when dd_heat_test is empty.
class DoomerfallHeatTest : EventHandler
{
	override void PlayerEntered(PlayerEvent e)
	{
		String list = CVar.GetCVar("dd_heat_test").GetString();
		let mo = players[e.PlayerNumber].mo;
		if (list.Length() == 0 || !mo)
			return;
		Array<String> names;
		list.Split(names, ",");
		for (int i = names.Size() - 1; i >= 0; i--)
		{
			class<Weapon> wc = names[i];
			if (!wc)
			{
				DDLog.Debug("heat test: no weapon class " .. names[i]);
				continue;
			}
			mo.GiveInventory(wc, 1);
			let w = Weapon(mo.FindInventory(wc));
			if (w && i == 0)
				players[e.PlayerNumber].PendingWeapon = w;
		}
		players[e.PlayerNumber].cheats |= CF_GODMODE;
	}

	override void WorldTick()
	{
		if (CVar.GetCVar("dd_heat_test").GetString().Length() == 0)
			return;
		let mo = players[consoleplayer].mo;
		if (!mo)
			return;
		MeasureRate(players[consoleplayer].ReadyWeapon); // before the refill below
		for (let item = mo.Inv; item; item = item.Inv)
		{
			let w = Weapon(item);
			if (!w)
				continue;
			// Reserve ammo: the second ammo for magazine guns, else the only one.
			let reserve = w.Ammo2 ? w.Ammo2 : w.Ammo1;
			if (reserve)
				reserve.Amount = max(reserve.Amount, reserve.MaxAmount);
		}
		if (CVar.GetCVar("dd_heat_test_readout").GetBool() && level.maptime % TICRATE == 0)
		{
			let h = DoomerfallHeat(StaticEventHandler.Find("DoomerfallHeat"));
			let w = players[consoleplayer].ReadyWeapon;
			if (h && w)
				DDLog.Debug(String.Format("heat test: t %d %s heat %.1f max %.0f", level.maptime / TICRATE, w.GetClassName(), h.HeldHeat(), h.HeldMax()));
		}
	}

	// Measured sustained ammo rate (tools/heat/run.py --calibrate): ammo used by the held gun from its first shot to its
	// last, logged when the gun changes.
	Weapon mRateGun;
	int mRateAmmo, mRateFirst, mRateLast, mRateUsed, mRateGap;

	void MeasureRate(Weapon w)
	{
		if (w != mRateGun)
		{
			if (mRateGun && mRateUsed > 0)
				DDLog.Debug(String.Format("heat rate: %s used %d first %d last %d gap %d", mRateGun.GetClassName(), mRateUsed, mRateFirst, mRateLast, mRateGap));
			mRateGun = w;
			mRateAmmo = DoomerfallHeat.AmmoCount(w);
			mRateUsed = 0;
			mRateGap = 0;
			return;
		}
		int ammo = DoomerfallHeat.AmmoCount(w);
		if (ammo >= 0 && ammo < mRateAmmo)
		{
			if (mRateUsed == 0)
				mRateFirst = level.maptime;
			else
				mRateGap = max(mRateGap, level.maptime - mRateLast);
			mRateUsed += mRateAmmo - ammo;
			mRateLast = level.maptime;
		}
		mRateAmmo = ammo;
	}

	override void RenderOverlay(RenderEvent e)
	{
		if (!CVar.GetCVar("dd_heat_test_readout").GetBool())
			return;
		let h = DoomerfallHeat(StaticEventHandler.Find("DoomerfallHeat"));
		let w = players[consoleplayer].ReadyWeapon;
		if (!h || !w)
			return;
		double heat = h.HeldHeat();
		String text = String.Format("%s  heat %.0f / %.0f  (%.0f%% visible)", w.GetTag(), heat, h.HeldMax(), DoomerfallHeat.Visible(heat) * 100);
		Screen.DrawText(SmallFont, Font.CR_ORANGE, 8 * CleanXfac_1, 8 * CleanYfac_1, text, DTA_CleanNoMove_1, true);
	}
}
