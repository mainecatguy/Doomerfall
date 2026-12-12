// Weapon heat and heat shimmer (work/backlog/weapon-heat-shimmer.md). Heat is visual only: it drives the shimmer
// shaders in GLDEFS.txt (shaders/heat_*.fp) and has no gameplay effect. It is live Doom-side state, kept per weapon
// class, kept across map changes (a static handler) and not saved.
//
// Heat model (owner, 2026-12-09):
//   - Heat is a plain number. Nothing shows up to 50; above it the visible level is heat - 50, in percent.
//   - Max heat is set per weapon class (dd_heat_max_*, overrides in dd_heat_overrides). Heat per ammo used is worked out
//     from max heat and the gun's sustained ammo rate (counting reloads), measured in game per weapon class
//     (MeasuredRate), else estimated from the weapon's states (SustainedAmmoRate). Shots add heat and heat drains in proportion to itself (first order), so heat
//     levels out in proportion to the fire rate.
//   - Owner's open choices, as cvars (the .bat presets in the review demo set them):
//       dd_heat_cap 1: max heat is a hard cap; heat levels out at max under sustained fire (time constant dd_heat_tau).
//       dd_heat_cap 0: max heat is the heat after 15 s of sustained fire, and heat climbs past it while firing goes on
//                      (time constant dd_heat_climb_tau; it levels out at max / (1 - exp(-15 / tau))).
//       dd_heat_cool:  how many times slower cooling is than heating, once the gun stops firing.
//   - A holstered gun keeps cooling: its heat and the time are kept, and the time passed is applied on the way back.
class DoomerfallHeat : StaticEventHandler
{
	const VISIBLE_FROM = 50.0;
	const CALIBRATE_SECONDS = 15.0;

	Array<String> mClass;      // weapon class names
	Array<double> mHeat;       // heat at mStamp
	Array<int> mStamp;         // level.totaltime of mHeat
	Array<int> mLastShot;      // level.totaltime of the last shot
	Array<double> mPerAmmo;    // heat per unit of ammo used (cached)
	Array<double> mMax;        // max heat (cached)
	Array<double> mWindow;     // seconds after a shot that still count as sustained fire (cycle plus reload)

	Weapon mWeapon;            // weapon tracked last tic
	int mIndex;                // its row
	int mAmmo;                 // its ammo count last tic
	Vector2 mBob;              // weapon bob this tic, for the shimmer source (read in RenderOverlay)

	double mVisible;           // visible level of the held gun, 1 = 100%

	// ---- heat model ----

	clearscope static double Visible(double heat) { return max(0.0, heat - VISIBLE_FROM) / 100.0; }

	// Max heat for a weapon class: an override from dd_heat_overrides ("RLMinigun=300,RLPistol=90"), else by category.
	static double MaxHeatOf(Weapon w)
	{
		String overrides = CVar.GetCVar("dd_heat_overrides").GetString();
		if (overrides.Length() > 0)
		{
			Array<String> items;
			overrides.Split(items, ",");
			String me = w.GetClassName();
			for (int i = 0; i < items.Size(); i++)
			{
				Array<String> kv;
				items[i].Split(kv, "=");
				if (kv.Size() == 2 && kv[0].MakeLower() == me.MakeLower())
					return kv[1].ToDouble();
			}
		}
		if (DoomerfallRifleTag.IsRifle(w))
			return CVar.GetCVar("dd_heat_max_rifle").GetFloat();
		String name = DoomerfallWeaponCategory.Label(DoomerfallWeaponCategory.Of(w));
		if (name == "melee" || name == "unarmed")
			return 0;
		let cv = CVar.GetCVar("dd_heat_max_" .. name);
		return cv ? cv.GetFloat() : CVar.GetCVar("dd_heat_max_other").GetFloat();
	}

	// Tics from a state to the end of its chain: follows each state's next state (not jumps) until it comes back to
	// the start, reaches Ready, or stops. Zero if the chain never ends within 512 states.
	static int ChainTics(Weapon w, State start)
	{
		if (!start)
			return 0;
		State ready = w.FindState("Ready");
		State s = start;
		int tics = 0;
		for (int i = 0; s && i < 512; i++)
		{
			if (i > 0 && (s == start || s == ready))
				return tics;
			if (s.tics < 0)
				return tics; // a stop or an endless frame
			tics += s.tics;
			State next = s.NextState;
			if (next == s)
				return tics;
			s = next;
		}
		return 0;
	}

	// Sustained ammo use per second at the gun's best sustained rate, counting reloads. From the weapon's states:
	// the Hold (else Fire) cycle, ammo per cycle, magazine size (the first ammo's max when a second, reserve ammo
	// exists, as DRLA guns have) and the Reload chain. Also returns the seconds a sustained-fire pause may last.
	static double, double SustainedAmmoRate(Weapon w)
	{
		State cycleStart = w.FindState("Hold");
		if (!cycleStart)
			cycleStart = w.FindState("Fire");
		double cycle = ChainTics(w, cycleStart) / double(TICRATE);
		double use = max(1, w.AmmoUse1);
		if (cycle <= 0 || cycle > 10)
			cycle = 0.25; // chain never ended: 4 cycles a second
		double reload = 0;
		double magazine = 0;
		if (w.AmmoType1 && w.AmmoType2 && w.AmmoType1 != w.AmmoType2)
		{
			magazine = GetDefaultByType(w.AmmoType1).MaxAmount;
			reload = ChainTics(w, w.FindState("Reload")) / double(TICRATE);
			if (reload > 10)
				reload = 0;
		}
		double rate = use / cycle;
		if (magazine >= use && reload > 0)
		{
			double perMag = magazine / use * cycle + reload;
			rate = magazine / perMag;
		}
		return rate, cycle * 2 + reload + 0.25;
	}

	// The gun's sustained ammo rate as measured in game (HEATRATE lumps, written by tools/heat/run.py --calibrate; DRLA's
	// is in the DRLA part of the mod): "<class> <ammo per second> <longest pause between shots>". Zero when not listed.
	// Measured, because DRLA's fire states branch on inventory, so walking them (SustainedAmmoRate) is often far off.
	static double, double MeasuredRate(String cls)
	{
		for (int lump = Wads.FindLump("HEATRATE"); lump >= 0; lump = Wads.FindLump("HEATRATE", lump + 1))
		{
			Array<String> lines;
			Wads.ReadLump(lump).Split(lines, "\n");
			for (int i = 0; i < lines.Size(); i++)
			{
				Array<String> f;
				lines[i].Split(f, " ", TOK_SKIPEMPTY);
				if (f.Size() >= 3 && f[0].MakeLower() == cls.MakeLower())
					return f[1].ToDouble(), f[2].ToDouble() + 0.25;
			}
		}
		return 0, 0;
	}

	int RowOf(Weapon w)
	{
		String name = w.GetClassName();
		for (int i = 0; i < mClass.Size(); i++)
			if (mClass[i] == name)
				return i;
		double maxHeat = MaxHeatOf(w);
		double rate, window;
		[rate, window] = MeasuredRate(name);
		if (rate <= 0)
			[rate, window] = SustainedAmmoRate(w);
		double perAmmo = 0;
		if (maxHeat > 0 && rate > 0)
		{
			if (CVar.GetCVar("dd_heat_cap").GetBool())
				perAmmo = maxHeat / (rate * HeatTau());
			else
				perAmmo = maxHeat / (rate * HeatTau() * (1 - exp(-CALIBRATE_SECONDS / HeatTau())));
		}
		mClass.Push(name);
		mHeat.Push(0);
		mStamp.Push(level.totaltime);
		mLastShot.Push(-100000);
		mPerAmmo.Push(perAmmo);
		mMax.Push(maxHeat);
		mWindow.Push(window);
		DDLog.Debug(String.Format("heat: %s max %.0f, sustained %.2f ammo/s, %.3f heat per ammo, pause window %.2f s",
			name, maxHeat, rate, perAmmo, window));
		return mClass.Size() - 1;
	}

	static double HeatTau()
	{
		return CVar.GetCVar("dd_heat_cap").GetBool() ? max(0.1, CVar.GetCVar("dd_heat_tau").GetFloat())
			: max(0.1, CVar.GetCVar("dd_heat_climb_tau").GetFloat());
	}

	// Brings a row's heat up to now: drains at the heating time constant while the gun is in sustained fire (within its
	// pause window of the last shot), and dd_heat_cool times slower after that.
	void Advance(int i)
	{
		int now = level.totaltime;
		if (now <= mStamp[i])
		{
			mStamp[i] = now; // a loaded save can move the clock back
			return;
		}
		double tau = HeatTau();
		double slow = tau * max(1.0, CVar.GetCVar("dd_heat_cool").GetFloat());
		int fireEnd = mLastShot[i] + int(mWindow[i] * TICRATE);
		int t = mStamp[i];
		double heat = mHeat[i];
		if (t < fireEnd)
		{
			int stopAt = min(now, fireEnd);
			heat *= exp(-(stopAt - t) / double(TICRATE) / tau);
			t = stopAt;
		}
		if (t < now)
			heat *= exp(-(now - t) / double(TICRATE) / slow);
		mHeat[i] = heat;
		mStamp[i] = now;
	}

	clearscope static int AmmoCount(Weapon w)
	{
		if (!w || !w.owner)
			return -1;
		let a = w.Ammo1 ? w.Ammo1 : w.Ammo2;
		return a ? a.Amount : -1;
	}

	// A load or New Game (no next map: not a map change) starts every gun cold: heat is not saved, and the level clock
	// the stamps count in starts again.
	override void WorldUnloaded(WorldEvent e)
	{
		if (e.NextMap != "") return;
		double hottest = 0;
		for (int i = 0; i < mClass.Size(); i++)
			hottest = max(hottest, mHeat[i]);
		DDLog.Debug(String.Format("heat: a load or New Game cooled %d guns, hottest %.1f", mClass.Size(), hottest));
		for (int i = 0; i < mClass.Size(); i++)
		{
			mHeat[i] = 0;
			mStamp[i] = 0;
			mLastShot[i] = -100000;
		}
		mWeapon = null;
		mVisible = 0;
	}

	override void WorldTick()
	{
		if (!CVar.GetCVar("dd_heat").GetBool())
		{
			mVisible = 0;
			return;
		}
		let p = players[consoleplayer];
		let w = p.ReadyWeapon;
		if (!p.mo || !w)
		{
			mWeapon = null;
			mVisible = 0;
			return;
		}
		if (w != mWeapon)
		{
			mWeapon = w;
			mIndex = RowOf(w);
			mAmmo = AmmoCount(w);
		}
		int i = mIndex;
		Advance(i);
		int ammo = AmmoCount(w);
		if (ammo >= 0 && mAmmo >= 0 && ammo < mAmmo && mPerAmmo[i] > 0)
		{
			mHeat[i] += (mAmmo - ammo) * mPerAmmo[i];
			mLastShot[i] = level.totaltime;
			if (CVar.GetCVar("dd_heat_cap").GetBool())
				mHeat[i] = min(mHeat[i], mMax[i]);
		}
		mAmmo = ammo;
		mVisible = Visible(mHeat[i]);
		mBob = p.mo.BobWeapon(1.0);
	}

	// Heat of the held gun, for test tools.
	clearscope double HeldHeat() const { return mWeapon ? mHeat[mIndex] : 0; }
	clearscope double HeldMax() const { return mWeapon ? mMax[mIndex] : 0; }

	// ---- shimmer ----

	// The shimmer function (backlog card): ripple shift in px at 720p, rise length in weapon px, share of air.
	clearscope static double ShiftPx(double v)
	{
		if (v <= 0.3) return 1.3;
		static const double vs[] = { 0.3, 0.5, 0.7, 1.0, 1.5, 2.0 };
		static const double ss[] = { 1.3, 1.4, 1.6, 2.0, 2.36, 2.68 };
		for (int i = 1; i < 6; i++)
		{
			if (v <= vs[i])
			{
				double t = (v - vs[i - 1]) / (vs[i] - vs[i - 1]);
				t = t * t * (3 - 2 * t); // smooth joins
				return ss[i - 1] + (ss[i] - ss[i - 1]) * t;
			}
		}
		return 2.68 + (v - 2.0) * 0.64; // above 200%: extrapolated (card question 4)
	}
	clearscope static double RiseLength(double v) { return max(4.0, 36.0 * v); }
	clearscope static double Coverage(double v) { return clamp(v / 0.3, 0.0, 1.0); }

	override void RenderOverlay(RenderEvent e)
	{
		double v = mVisible;
		bool on = v > 0;
		PPShader.SetEnabled("DDHeatBuffer", on || mHeatLeft > 0);
		PPShader.SetEnabled("DDHeatWarp", on || mHeatLeft > 0);
		PPShader.SetEnabled("DDHeatGun", on);
		// Keep the buffer running a few seconds after the gun goes cold, so the air clears instead of freezing.
		double frameNow = MSTimeF();
		double dt = mLastFrame > 0 ? clamp((frameNow - mLastFrame) / 1000.0, 0.0, 0.1) : 0;
		mLastFrame = frameNow;
		mHeatLeft = on ? 3.0 : max(0.0, mHeatLeft - dt);
		if (!on && mHeatLeft <= 0)
		{
			mLastAngle = e.ViewAngle;
			mLastPitch = e.ViewPitch;
			return;
		}

		// View turn since last frame, as a shift of the stored heat in texture coordinates (y up).
		double w = Screen.GetWidth(), h = Screen.GetHeight();
		double fov = players[consoleplayer].FOV;
		double focal = (h * 4.0 / 3.0 / 2.0) / tan(fov / 2); // px per radian at the centre
		double dYaw = Actor.DeltaAngle(mLastAngle, e.ViewAngle) * (M_PI / 180);
		double dPitch = (e.ViewPitch - mLastPitch) * (M_PI / 180);
		mLastAngle = e.ViewAngle;
		mLastPitch = e.ViewPitch;
		PPShader.SetUniform2f("DDHeatBuffer", "uViewShift", (dYaw * focal / w, dPitch * focal / h));

		// Weapon sprite rectangle in texture coordinates, from the weapon layer's frame (UZDoom hw_weapon.cpp maths,
		// full-screen HUD). The heat source is its top edge; the gun shimmer covers it.
		let psp = players[consoleplayer].FindPSprite(PSP_WEAPON);
		if (psp && psp.CurState)
		{
			TextureID tex;
			bool flip;
			Vector2 sc;
			[tex, flip, sc] = psp.CurState.GetSpriteTexture(0);
			Vector2 size = TexMan.GetScaledSize(tex);
			if (tex.IsValid() && size.x > 2)
			{
				Vector2 ofs = TexMan.GetScaledOffset(tex);
				double sx = psp.x + mBob.x, sy = psp.y + mBob.y;
				double pxX = h / 240.0 * psp.baseScale.x; // viewwidth / (240 * widescreen ratio) per weapon px
				double pxY = h / 240.0 * psp.baseScale.y; // baseScale.y is 1.2 by default: h / 200
				double left = w / 2 + (sx - 160 - ofs.x) * pxX;
				double top = h / 2 - (100 - sy + ofs.y) * pxY;
				mBox = (left / w, 1 - top / h, (left + size.x * pxX) / w, 1 - (top + size.y * pxY) / h);
			}
		}
		// Source: the top edge, over the middle 60% of the sprite's width (without metal masks, the barrel is assumed
		// to be the highest part and centred; card follow-up).
		double x0 = mBox.x + (mBox.z - mBox.x) * 0.2, x1 = mBox.z - (mBox.z - mBox.x) * 0.2;
		Vector2 a = (x0, mBox.y), b = (x1, mBox.y);
		PPShader.SetUniform4f("DDHeatBuffer", "uSource", (a.x, a.y, b.x, b.y));
		PPShader.SetUniform4f("DDHeatBuffer", "uSourcePrev", (mPrevA.x, mPrevA.y, mPrevB.x, mPrevB.y));
		mPrevA = a;
		mPrevB = b;

		// Rise: heat drifts up at a fixed speed; the fade makes the plume's e-folding length the card's rise length.
		double rise = 0.22;                                   // texture heights per second
		double length = RiseLength(v) / 200.0;                // weapon px -> texture heights (200-line HUD)
		PPShader.SetUniform1f("DDHeatBuffer", "uRise", rise);
		PPShader.SetUniform1f("DDHeatBuffer", "uFade", rise / max(length, 0.005));
		PPShader.SetUniform1f("DDHeatBuffer", "uInject", on ? 1.0 : 0.0);
		PPShader.SetUniform1f("DDHeatBuffer", "uThickness", 2.5 / 200.0);

		double shift = ShiftPx(v) * CVar.GetCVar("dd_heat_shift_scale").GetFloat();
		PPShader.SetUniform1f("DDHeatWarp", "uShiftPx", shift);
		PPShader.SetUniform1f("DDHeatWarp", "uCoverage", Coverage(v));
		PPShader.SetUniform1f("DDHeatGun", "uShiftPx", shift * CVar.GetCVar("dd_heat_gun_share").GetFloat());
		PPShader.SetUniform1f("DDHeatGun", "uCoverage", Coverage(v));
		PPShader.SetUniform4f("DDHeatGun", "uBox", mBox);
	}

	ui double mLastFrame;
	ui double mLastAngle, mLastPitch;
	ui double mHeatLeft;
	ui Vector2 mPrevA, mPrevB;
	ui Vector4 mBox;
}
