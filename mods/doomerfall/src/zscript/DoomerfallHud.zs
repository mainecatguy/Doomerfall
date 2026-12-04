// The Doomerfall HUD (card hud, owner 2026-11-28). It replaces Doom's and DRLA's status bar on a generated Daggerfall
// map in a bridge session (the engine decides: dd_faces.cpp, Actor.DD_HudState, which also gives the view the whole
// screen and sends Doom's messages to the notification area, Doomerfall.zs). Elsewhere Doom keeps its own HUD.
// Every number below is a pixel of a 1920x1080 screen and scales with the screen's height. The left group keeps its
// distance from the left edge, the right group from the right edge, and the compass and notifications stay centred.
// Bottom centre holds the hotkey row (card hud 02, DoomerfallHudHotkeys.zs). It does not depend on the screen size key.
// Daggerfall owns every value shown except the weapon and its live ammo; the portrait, escort faces and compass strip are
// its pictures (DoomerfallFaces.cs, DoomerfallHudArt.cs).
class DoomerfallHud : StaticEventHandler
{
	const LEFT = 0;
	const CENTRE = 1;
	const RIGHT = 2;
	const COMPASS_TURN = 258; // Pixels of Daggerfall's compass strip in one full turn (HUDCompass.cs); the rest wraps.

	// The rectangles drawn this frame, kept only while something reads them (DoomerfallHudTest.zs).
	ui bool keepRects;
	ui Array<String> rects;

	ui static double Unit() { return Screen.GetHeight() / 1080.0; }

	// A design x as a screen x, kept to the left edge, the centre, or the right edge.
	ui static double AtX(double x, int anchor)
	{
		if (anchor == LEFT) return x * Unit();
		if (anchor == CENTRE) return Screen.GetWidth() / 2.0 + (x - 960) * Unit();
		return Screen.GetWidth() - (1920 - x) * Unit();
	}

	// Whole steps keep the pixel font crisp: 3 at 1080 lines, 6 at 2160.
	ui static int FontScale() { return max(1, int(Unit() * 3 + 0.5)); }

	ui static void Mark(String what, double x, double y, double w, double h)
	{
		let hud = DoomerfallHud(StaticEventHandler.Find("DoomerfallHud"));
		if (hud && hud.keepRects) hud.rects.Push(String.Format("%s %d %d %d %d", what, int(x + 0.5), int(y + 0.5), int(w + 0.5), int(h + 0.5)));
	}

	// One line of text, vertically centred on y, from left edge x (or ending at x). A line wider than maxWidth gets a
	// font just small enough to fit, down to half size (which shows any 25 characters of a name, card hud). Only a line
	// still too wide then is cut off at its end.
	ui void Label(String what, String text, double x, double y, double maxWidth, bool rightAligned, int colour)
	{
		double s = FontScale(), pad = 3 * Unit(), room = maxWidth - pad * 2;
		double w = SmallFont.StringWidth(text);
		if (w * s > room)
		{
			s = max(room / w, s / 2);
			while (w * s > room && text.CodePointCount() > 1)
			{
				text.DeleteLastCharacter();
				w = SmallFont.StringWidth(text);
			}
		}
		w *= s;
		double h = SmallFont.GetHeight() * s;
		if (rightAligned) x -= w + pad * 2;
		Screen.DrawText(SmallFont, colour, x + pad, y - h / 2, text, DTA_ScaleX, s, DTA_ScaleY, s);
		Mark(what, x, y - h / 2 - pad, w + pad * 2, h + pad * 2);
	}

	// A picture as large as its design box allows, with its proportions, centred in the box.
	ui void Picture(String what, TextureID tex, double x, double y, double w, double h, int anchor)
	{
		if (!tex.IsValid()) return;
		Vector2 size = TexMan.GetScaledSize(tex);
		if (size.x <= 0 || size.y <= 0) return;
		PictureAt(what, tex, AtX(x, anchor), y * Unit(), w * Unit(), h * Unit());
	}

	// The same in a box of screen pixels.
	ui void PictureAt(String what, TextureID tex, double bx, double by, double bw, double bh)
	{
		if (!tex.IsValid()) return;
		Vector2 size = TexMan.GetScaledSize(tex);
		if (size.x <= 0 || size.y <= 0) return;
		double s = min(bw / size.x, bh / size.y);
		double dw = size.x * s, dh = size.y * s;
		double dx = bx + (bw - dw) / 2, dy = by + (bh - dh) / 2;
		Screen.DrawTexture(tex, false, dx, dy, DTA_DestWidthF, dw, DTA_DestHeightF, dh, DTA_LeftOffset, 0, DTA_TopOffset, 0);
		Mark(what, dx, dy, dw, dh);
	}

	// An ammo icon at its own size, scaled by whole steps only, so its pixels stay square and unsmoothed: the same step as
	// the HUD's font (3 at 1080 lines), less if the design box is too small for that. Centred in the box.
	ui void Icon(String what, TextureID tex, double x, double y, double w, double h, int anchor)
	{
		if (!tex.IsValid()) return;
		Vector2 size = TexMan.GetScaledSize(tex);
		if (size.x <= 0 || size.y <= 0) return;
		double bx = AtX(x, anchor), by = y * Unit(), bw = w * Unit(), bh = h * Unit();
		double fit = min(bw / size.x, bh / size.y);
		double s = fit < 1 ? fit : min(FontScale(), int(fit));
		int dw = int(size.x * s + 0.5), dh = int(size.y * s + 0.5);
		int dx = int(bx + (bw - dw) / 2), dy = int(by + (bh - dh) / 2);
		Screen.DrawTexture(tex, false, dx, dy, DTA_DestWidth, dw, DTA_DestHeight, dh, DTA_LeftOffset, 0, DTA_TopOffset, 0);
		Mark(what, dx, dy, dw, dh);
	}

	ui static TextureID Art(String texture) { return TexMan.CheckForTexture(texture, TexMan.Type_Override); }

	// DRLA's scrolling weapon name at the top of the screen (ACS "DRLA_WeaponDisplay", which runs on maps with a level
	// number, such as Privateer's Hold) is part of the weapon display this HUD replaces. Its two HUD messages (ACS ids 900
	// and 901, as the engine numbers them) are taken down after each tic, before anything is drawn.
	override void UiTick()
	{
		if (!StatusBar || Actor.DD_HudState() == 0) return;
		for (int id = 900; id <= 901; id++) StatusBar.DetachMessageID(0xff000000 | id);
	}

	override void RenderOverlay(RenderEvent e)
	{
		if (automapactive || consoleplayer < 0 || Actor.DD_HudState() != 1) return;
		let p = players[consoleplayer];
		if (p.mo == null || p.camera != p.mo) return;
		DrawFaces();
		DrawCompass(p.mo.angle);
		Picture("portrait", Art("DDHUDPortrait"), 8, 912, 120, 160, LEFT);
		DrawVitals(p, e.FracTic);
		if (p.health > 0) DrawWeapon(p);
		if (p.health > 0) DrawHotkeys(); // DoomerfallHudHotkeys.zs
	}

	// Escorted and rescued quest people, stacked down from the top left corner.
	ui void DrawFaces()
	{
		int count = Actor.DD_HudFaces();
		for (int i = 0; i < count; i++)
			Picture(String.Format("face%d", i + 1), Art(String.Format("DoomerfallFace%d", i + 1)), 8, 8 + i * 128, 156, 120, LEFT);
	}

	// Daggerfall's compass strip around the player's heading. Doom's angle turns into Daggerfall's yaw as
	// DoomerfallPositionSync turns it (90 - angle).
	ui void DrawCompass(double angle)
	{
		TextureID strip = Art("DDHUDCompass");
		if (!strip.IsValid()) return;
		Vector2 size = TexMan.GetScaledSize(strip);
		if (size.x < COMPASS_TURN || size.y <= 0) return;
		double x = AtX(666, CENTRE), y = 4 * Unit(), w = 588 * Unit(), h = 56 * Unit();
		double s = h / size.y;
		double heading = (90 - angle) % 360;
		if (heading < 0) heading += 360;
		// Daggerfall shows 64 strip pixels from heading / 360 * COMPASS_TURN, so their middle is 32 further on.
		double first = (heading / 360 * COMPASS_TURN + 32 - w / s / 2) % COMPASS_TURN;
		if (first < 0) first += COMPASS_TURN;
		for (double at = x - first * s; at < x + w; at += COMPASS_TURN * s)
		{
			// One turn of the strip, cut to the box.
			int left = int(max(at, x)), right = int(ceil(min(at + COMPASS_TURN * s, x + w)));
			if (right <= left) continue;
			Screen.SetClipRect(left, int(y), right - left, int(ceil(h)));
			Screen.DrawTexture(strip, false, at, y, DTA_DestWidthF, size.x * s, DTA_DestHeightF, h, DTA_LeftOffset, 0,
				DTA_TopOffset, 0);
		}
		Screen.ClearClipRect();
		Screen.Dim("FFFFFF", 0.8, int(x + w / 2 - Unit()), int(y + h - 10 * Unit()), max(1, int(2 * Unit())), int(10 * Unit())); // Heading mark
		Mark("compass", x, y, w, h);
	}

	ui DoomerfallVitalBar vitalBars[3];
	ui PlayerPawn barsOwner;
	ui double barsTime;

	// Left to right and top to bottom: HP, fatigue (64 to a point), magicka, each as current/max in its bar's colour and
	// without a label (owner, 2026-11-28). The bars are Daggerfall's own (DoomerfallHudBars.zs): 4 x 32 pixels of its
	// 320x200 screen, 4 apart, one such pixel being 5.4 of ours.
	ui void DrawVitals(PlayerInfo p, double fracTic)
	{
		// A new character, map or load, or a while unseen, shows the values at once.
		double time = (level.maptime + fracTic) / TICRATE;
		bool snap = barsOwner != p.mo || time < barsTime - 0.1 || time > barsTime + 1;
		double passed = snap ? 0 : max(0, time - barsTime);
		barsOwner = p.mo;
		barsTime = time;

		int now[3], most[3], raw[3], rawMost[3];
		now[0] = max(0, p.health);
		most[0] = p.mo.GetMaxHealth();
		raw[0] = now[0];
		rawMost[0] = most[0];
		raw[1] = Actor.DD_SheetValue(4); // DFB_SHEET_FATIGUE_CURRENT, MAX, MAGICKA_CURRENT, MAX
		rawMost[1] = Actor.DD_SheetValue(5);
		now[1] = raw[1] / 64;
		most[1] = rawMost[1] / 64;
		raw[2] = now[2] = Actor.DD_SheetValue(6);
		rawMost[2] = most[2] = Actor.DD_SheetValue(7);
		static const int Colours[] = { Font.CR_RED, Font.CR_GREEN, Font.CR_LIGHTBLUE }; // Plain Doom blue is too dim to read.
		static const String Bars[] = { "barHP", "barFT", "barMP" };
		static const String Texts[] = { "textHP", "textFT", "textMP" };
		double dfPixel = 5.4 * Unit();
		int w = int(4 * dfPixel + 0.5), h = int(32 * dfPixel + 0.5);
		int bottom = int(1068 * Unit() + 0.5);
		for (int i = 0; i < 3; i++)
		{
			int x = int(AtX(140, LEFT) + i * 8 * dfPixel + 0.5);
			if (!vitalBars[i]) vitalBars[i] = new("DoomerfallVitalBar");
			vitalBars[i].Advance(raw[i], rawMost[i], snap, passed);
			vitalBars[i].Draw(i, x, bottom, w, h);
			Mark(Bars[i], x, bottom - h, w, h); // The whole bar's room, filled or not.
			Label(Texts[i], String.Format("%d/%d", now[i], most[i]), AtX(260, LEFT), (948 + i * 42) * Unit(), 190 * Unit(), false, Colours[i]);
		}
		// A Shield spell's absorb pool (DFB_SHEET_SHIELD_LEFT, _MAX; goal magic 1), above the numbers while it lasts.
		int shield = Actor.DD_SheetValue(208);
		if (shield > 0)
			Label("textShield", String.Format("Shield %d/%d", shield, Actor.DD_SheetValue(209)), AtX(260, LEFT), 906 * Unit(), 190 * Unit(), false, Font.CR_GOLD);
	}

	// The weapon's pickup picture, found as the engine finds it for Daggerfall's inventory (dd_items.cpp ArtFor): DRLA's
	// SpawnFrame label first, then the spawn states, else the inventory icon.
	ui static TextureID WeaponArt(Weapon gun)
	{
		for (int i = 0; i < 2; i++)
		{
			State st = i == 0 ? gun.FindState("SpawnFrame") : gun.SpawnState;
			for (int n = 0; st && n < 16; n++, st = st.NextState)
			{
				TextureID tex;
				bool flip;
				[tex, flip] = st.GetSpriteTexture(0);
				if (tex.IsValid() && TexMan.GetName(tex).Left(4) != "TNT1") return tex;
			}
		}
		return gun.Icon;
	}

	ui void DrawWeapon(PlayerInfo p)
	{
		let gun = p.ReadyWeapon;
		if (!gun) return;
		// Two rows, at y 978 and 1034: the weapon's picture, name and magazine on the upper one, the ammo's icon, name and
		// reserve on the lower one. A name has from x 1294 up to the counts.
		Picture("weapon", WeaponArt(gun), 1165, 950, 108, 56, RIGHT);
		Label("weaponName", gun.GetTag(), AtX(1294, RIGHT), 978 * Unit(), 420 * Unit(), false, Font.CR_GOLD);
		if (!gun.Ammo1) return; // Fists and melee: no ammo icon, name or numbers.

		// A gun with a magazine draws on its own ammo class and reloads from a reserve (DRLA); any other on a reserve.
		bool magazine = gun.Ammo2 && !DoomerfallAmmoTiers.IsReserve(gun.AmmoType1) && DoomerfallAmmoTiers.IsReserve(gun.AmmoType2);
		Inventory pool = magazine ? Inventory(gun.Ammo2) : Inventory(gun.Ammo1);
		class<Inventory> kind = magazine ? gun.AmmoType2 : gun.AmmoType1;

		// The loaded tier's tinted picture (TEXTURES.ammoicons) and name when Daggerfall's last answer is for this
		// weapon's kind of ammo, else the reserve's own.
		let tiers = DoomerfallAmmoTiers.Get();
		TextureID icon = pool.Icon;
		String ammoName = pool.GetTag();
		if (tiers && tiers.loadedTier >= 0 && DoomerfallAmmoTiers.KindOf(kind) == tiers.loadedType)
		{
			static const String Letters[] = { "C", "S", "R", "E" };
			icon = TexMan.CheckForTexture(String.Format("DFAI%s%d", Letters[tiers.loadedType], tiers.loadedTier), TexMan.Type_Any);
			ammoName = tiers.loadedName;
		}
		Icon("ammoIcon5", icon, 1173, 1007, 92, 54, RIGHT);
		Label("ammoName", ammoName, AtX(1294, RIGHT), 1034 * Unit(), 420 * Unit(), false, Font.CR_GOLD);
		if (magazine) Label("magazine", String.Format("%d", gun.Ammo1.Amount), AtX(1823, RIGHT), 978 * Unit(), 100 * Unit(), true, Font.CR_WHITE);
		Label("pool", String.Format("%d", pool.Amount), AtX(1823, RIGHT), 1034 * Unit(), 100 * Unit(), true, Font.CR_WHITE);
		Icon("ammoIcon4", icon, 1844, 974, 64, 64, RIGHT);
	}
}
