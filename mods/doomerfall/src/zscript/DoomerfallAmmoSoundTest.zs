// Test only (card "Each ammo sounds different"): +set dd_ammosound_test <tier> plays every shell and bullet gun's shot
// as if that ammo tier (0 Regular to 9 Daedric) were loaded, with or without Daggerfall. Used by
// tools/ammosounds/sound_test.py.
class DoomerfallAmmoSoundTest play
{
	static int Tier()
	{
		let c = CVar.FindCVar("dd_ammosound_test");
		if (!c || c.GetString() == "") return -1;
		int t = c.GetString().ToInt();
		return t >= 0 && t < DoomerfallAmmoTiers.TIERCOUNT ? t : -1;
	}
}
