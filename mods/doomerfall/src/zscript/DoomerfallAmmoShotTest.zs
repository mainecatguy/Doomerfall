// Test only (card ammotypes/01): a test ammo for the shot hook (DoomerfallAmmoShots.zs), on when the game is started
// with +set dd_ammoshot_test "<pellets> <damage> <spread width> <spread height>". It changes every shot of any gun,
// with or without Daggerfall, when no loaded ammo has an effect. Each field is one change to the shot as the gun and
// the Shotguns skill made it: "x2" multiplies, "+1.5" or "-1" adds, "=5" sets, "." leaves it. Spreads are degrees.
// Pellets round to the nearest whole bullet, at least 1. Example: "x0.5 x2.4 -2 -2". Used by tools/ammotypes/shot_test.py.
class DoomerfallAmmoShotTest : DoomerfallAmmoEffect
{
	override int AmmoType() { return -1; } // no real ammo: DoomerfallAmmoShots never registers it
	override int Tier() { return -1; }

	static bool On()
	{
		let c = CVar.FindCVar("dd_ammoshot_test");
		return c && c.GetString() != "";
	}

	// "load <type> <tier>" instead loads that real ammo's effect (card ammotypes/02's shells test), with no Daggerfall.
	static DoomerfallAmmoEffect Effect()
	{
		if (!On()) return null;
		Array<String> f;
		CVar.FindCVar("dd_ammoshot_test").GetString().Split(f, " ", TOK_SKIPEMPTY);
		if (f.Size() < 3 || f[0] != "load") return new("DoomerfallAmmoShotTest");
		let h = DoomerfallAmmoShots.Get();
		int k = f[1].ToInt() * DoomerfallAmmoTiers.TIERCOUNT + f[2].ToInt();
		return (h && k >= 0 && k < h.effects.Size()) ? h.effects[k] : null;
	}

	static double Apply(String op, double v)
	{
		if (op == "" || op == ".") return v;
		String c = op.Left(1);
		double n = op.Mid(1).ToDouble();
		if (c == "x") return v * n;
		if (c == "=") return n;
		return v + op.ToDouble(); // "+1.5" or "-1"
	}

	override void Shoot(DDShot shot)
	{
		Array<String> f;
		CVar.FindCVar("dd_ammoshot_test").GetString().Split(f, " ", TOK_SKIPEMPTY);
		while (f.Size() < 4) f.Push(".");
		String before = String.Format("pellets %d damage %.2f spread %.3f x %.3f", shot.pellets, shot.damage, shot.spreadXY, shot.spreadZ);
		shot.pellets = max(1, int(round(Apply(f[0], shot.pellets))));
		shot.damage = max(0., Apply(f[1], shot.damage));
		shot.spreadXY = Apply(f[2], shot.spreadXY);
		shot.spreadZ = Apply(f[3], shot.spreadZ);
		DDLog.Debug(String.Format("AMMOSHOT %s kind %d gun pellets %d damage %.2f spread %.3f x %.3f | skill %s | ammo pellets %d damage %.2f spread %.3f x %.3f",
			shot.weap ? shot.weap.GetClassName() : 'None', shot.kind, shot.gunPellets, shot.gunDamage, shot.gunSpreadXY, shot.gunSpreadZ,
			before, shot.pellets, shot.damage, shot.spreadXY, shot.spreadZ));
	}
}
