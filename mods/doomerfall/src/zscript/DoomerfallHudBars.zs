// One of the HUD's three vital bars, as Daggerfall Unity draws and changes its own (HUDVitals.cs, VerticalProgress.cs,
// VerticalProgressSmoother.cs): Daggerfall's picture of the bar (DoomerfallHudArt.cs), cut from the top as the value
// drops. On a loss the picture drops at once and a dark bar behind it drains after it; on a gain a light bar shows the
// new value at once and the picture rises into it. Either waits half a second (a quarter if already changing) and then
// takes 0.4 seconds. A new maximum shows at once.
class DoomerfallVitalBar
{
	ui int value, most;
	ui double shown, trail;           // The picture's and the dark bar's amounts, 0 to 1.
	ui double shownFrom, trailFrom, target, timer;
	ui bool changing;

	ui void Advance(int now, int maximum, bool snap, double passed)
	{
		double full = maximum > 0 ? clamp(double(now) / maximum, 0, 1) : 0;
		if (snap || maximum != most)
		{
			shown = trail = target = full;
			changing = false;
		}
		else if (now != value)
		{
			double step = double(now - value) / max(1, maximum);
			if (step < 0) shown = clamp(shown + step, 0, 1);
			else trail = clamp(trail + step, 0, 1);
			timer = changing ? -0.25 : -0.5;
			changing = true;
			shownFrom = shown;
			trailFrom = trail;
			target = full;
		}
		value = now;
		most = maximum;
		if (!changing) return;
		timer += passed;
		if (timer < 0) return;
		double t = min(timer / 0.4, 1);
		shown = shownFrom + (target - shownFrom) * t;
		trail = trailFrom + (target - trailFrom) * t;
		if (t >= 1) changing = false;
	}

	ui static void Fill(Color colour, int x, int bottom, int w, int h, double amount)
	{
		int filled = int(h * amount + 0.5);
		if (filled > 0) Screen.Clear(x, bottom - filled, x + w, bottom, colour);
	}

	// which: 0 health (red), 1 fatigue (green), 2 magicka (blue). The colours behind are HUDVitals.cs's for each picture.
	ui void Draw(int which, int x, int bottom, int w, int h)
	{
		Color loss = which == 0 ? Color(255, 112, 0, 0) : which == 1 ? Color(255, 0, 56, 0) : Color(255, 0, 0, 112);
		Color gain = which == 0 ? Color(255, 255, 128, 128) : which == 1 ? Color(255, 153, 255, 153) : Color(255, 179, 179, 255);
		Fill(loss, x, bottom, w, h, trail);
		Fill(gain, x, bottom, w, h, most > 0 ? clamp(double(value) / most, 0, 1) : 0);
		int filled = int(h * shown + 0.5);
		TextureID art = DoomerfallHud.Art(String.Format("DDHUDBar%d", which));
		if (filled <= 0 || !art.IsValid()) return;
		Screen.SetClipRect(x, bottom - filled, w, filled);
		Screen.DrawTexture(art, false, x, bottom - h, DTA_DestWidth, w, DTA_DestHeight, h, DTA_LeftOffset, 0, DTA_TopOffset, 0);
		Screen.ClearClipRect();
	}
}
