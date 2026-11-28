// How slow each shotgun really fires, for the Shotguns knockback (DoomerfallShotguns.zs). Owner, 2026-11-27 (Q&A items
// 15-16, gamedesign/decisions/20261127-qa-batch3-owner.md): slower guns knock harder, measured by the gun's true fire
// rate from base values only (no skill reload bonus, no fire-rate bonus), and being slower counts a little more than in
// proportion (raised to 1.2).
//
//   true rate     magazine / (magazine x fire interval + reload) shots per tic
//   knock factor  (Double Shotgun's true rate / the gun's true rate) ^ 1.2: 1 for the Double Shotgun, more for a slower
//                 gun, less for a faster one
//
// The numbers are each gun's base timing in tics, measured in UZDoom with no perks by tools/shotguns/firerate_probe.py
// (rerun it if DRLA changes): fire interval = a shot until the gun is ready again (with any pump); magazine = shots per
// full magazine (1 with none); reload = the empty magazine's reload until ready (0 with none). A gun not listed uses the
// nearest listed class it derives from, else the stock Shotgun's.
class DoomerfallShotgunRates
{
	const Exponent = 1.2;

	// The knock factor of a gun (see above).
	clearscope static double KnockFactor(class<Weapon> gun)
	{
		double rate = 0;
		for (class<Object> c = gun; c && rate <= 0; c = c.GetParentClass()) rate = TrueRate(c.GetClassName());
		if (rate <= 0) rate = TrueRate('Shotgun');
		double ref = TrueRate('RLDoubleShotgun');
		return rate > 0 && ref > 0 ? (ref / rate) ** Exponent : 1.;
	}

	// True shots per tic of a listed class, 0 if not listed.
	clearscope static double TrueRate(Name gun)
	{
		int interval, mag, reload;
		[interval, mag, reload] = Timing(gun);
		return mag > 0 ? mag / double(max(1, mag * interval + reload)) : 0.;
	}

	// Base fire interval (tics), shots per magazine and reload (tics) of a listed class; magazine 0 if not listed.
	clearscope static int, int, int Timing(Name gun)
	{
		static const String names[] = {
			// GENERATED-NAMES
			"Shotgun", "RLDoubleShotgun"
		};
		static const int timing[] = { // interval, magazine, reload
			// GENERATED-TIMING
			37, 1, 0,   35, 1, 35
		};
		for (int i = 0; i < names.Size(); i++)
			if (gun == Name(names[i])) return timing[i * 3], timing[i * 3 + 1], timing[i * 3 + 2];
		return 0, 0, 0;
	}
}
