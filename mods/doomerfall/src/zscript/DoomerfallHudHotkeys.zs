// The hotkey row of the Doomerfall HUD (card hud 02, mockup work/notes/20261201-hud-hotkeys-mockup.png). Daggerfall owns
// the hotkey table and sends what the row shows (DoomerfallHotkeyRow.cs, dd_faces.cpp): per key 1-0, the plain squares
// that hold something usable now. Ctrl and Alt squares are not shown. This only draws; pressing a key works as before.
// Each number shows one item: the one in hand when it came from that number's squares, else its first, which is what
// pressing it draws. The number of the item in hand is gold. For 1.5 seconds after a plain press, that number shows all
// its squares stacked upward, the first at the bottom, the one the press picked bigger.
extend class DoomerfallHud
{
	// The row sits in the gap between the vitals (to x 458 from the left edge) and the weapon picture (from 1164 counted
	// from the right edge): 706 design pixels at 16:9, which places it as the mockup (first slot at x 464). Slots are 64
	// wide, 6 apart (694 in all), centred in the gap; a narrower screen (16:10, 4:3) shrinks the row to fit the gap.
	const HOTKEY_GAP_LEFT = 458;
	const HOTKEY_GAP_RIGHT = 1164;
	const HOTKEY_ROW_WIDTH = 694;
	const HOTKEY_PITCH = 70;
	const HOTKEY_NUMBER_Y = 985; // Centre line of each number
	const HOTKEY_BOX_Y = 1006;   // Top of each picture's box, 58 x 43, bottom 1049
	const HOTKEY_STACK_TIME = 1.5;
	const HOTKEY_FIST = 1;      // DFB_HOTKEY_FIST, DFB_HOTKEY_HAND
	const HOTKEY_HAND = 2;

	ui int hotkeySerial;
	ui bool hotkeySeen;
	ui double hotkeyStackUntil;

	ui void DrawHotkeys()
	{
		int count = Actor.DD_HotkeyValue(-1, 0);
		int serial = Actor.DD_HotkeyValue(-1, 1);
		double now = MSTimeF() / 1000.0;
		if (hotkeySeen && serial != hotkeySerial) hotkeyStackUntil = now + HOTKEY_STACK_TIME;
		hotkeySeen = true;
		hotkeySerial = serial;
		int pressKey = now < hotkeyStackUntil ? Actor.DD_HotkeyValue(-1, 2) : -1;
		int pressSquare = Actor.DD_HotkeyValue(-1, 3);

		// Screen pixels from here on. u: one design pixel of the row.
		double gapLeft = AtX(HOTKEY_GAP_LEFT, LEFT), gap = AtX(HOTKEY_GAP_RIGHT, RIGHT) - gapLeft;
		double u = Unit() * min(1, gap / ((HOTKEY_GAP_RIGHT - HOTKEY_GAP_LEFT) * Unit()));
		double rowLeft = gapLeft + (gap - HOTKEY_ROW_WIDTH * u) / 2;
		for (int i = 0; i < 10; i++)
		{
			int key = (i + 1) % 10;
			double centre = rowLeft + (i * HOTKEY_PITCH + 32) * u;
			int first = -1, shown = -1, entries = 0;
			bool hand = false;
			for (int e = 0; e < count; e++)
			{
				if (Actor.DD_HotkeyValue(e, 0) != key) continue;
				entries++;
				if (first < 0) first = e;
				if (Actor.DD_HotkeyValue(e, 2) & HOTKEY_HAND) { hand = true; shown = e; }
			}
			if (shown < 0) shown = first;
			double numberY = HOTKEY_NUMBER_Y;
			String numberName = "hotkeyNumber";
			if (key == pressKey && entries > 0)
			{
				// The whole stack, upward from the row's own box.
				double bottom = (HOTKEY_BOX_Y + 43) * Unit();
				for (int e = 0; e < count; e++)
				{
					if (Actor.DD_HotkeyValue(e, 0) != key) continue;
					bool big = Actor.DD_HotkeyValue(e, 1) == pressSquare;
					double w = (big ? 76 : 58) * u, h = (big ? 56 : 43) * u;
					HotkeyPicture(String.Format("hotkeyStack%d.%d", key, Actor.DD_HotkeyValue(e, 1)), e, centre - w / 2, bottom - h, w, h);
					bottom -= h + 4 * u;
				}
				numberY = bottom / Unit() - 14;
				numberName = "hotkeyStackNumber";
			}
			else if (shown >= 0)
				HotkeyPicture(String.Format("hotkey%d", key), shown, centre - 29 * u, (HOTKEY_BOX_Y + 43) * Unit() - 43 * u, 58 * u, 43 * u);
			String text = String.Format("%d", key);
			double w = SmallFont.StringWidth(text) * FontScale() + 6 * Unit();
			Label(String.Format("%s%d", numberName, key), text, centre - w / 2, numberY * Unit(), 64 * u, false,
				hand ? Font.CR_GOLD : Font.CR_WHITE);
		}
	}

	// One entry's picture in a box of screen pixels: the fist, a Daggerfall item's picture, or a Doom item's own.
	ui void HotkeyPicture(String what, int entry, double x, double y, double w, double h)
	{
		TextureID tex;
		if (Actor.DD_HotkeyValue(entry, 2) & HOTKEY_FIST) tex = FistArt();
		else if (Actor.DD_HotkeyValue(entry, 3)) tex = Art(String.Format("DDHotkey%d", entry));
		else
		{
			class<Actor> cls = Actor.DD_HotkeyClass(entry);
			if (cls) tex = ClassArt(cls);
		}
		PictureAt(what, tex, x, y, w, h);
	}

	// A Doom item's world picture, found as WeaponArt finds a held weapon's.
	ui static TextureID ClassArt(class<Actor> cls)
	{
		let item = GetDefaultByType(cls);
		for (int i = 0; i < 2; i++)
		{
			State st = i == 0 ? item.FindState("SpawnFrame") : item.SpawnState;
			TextureID tex = FirstSprite(st);
			if (tex.IsValid()) return tex;
		}
		class<Inventory> inv = (class<Inventory>)(cls);
		if (inv) return GetDefaultByType(inv).Icon;
		TextureID none;
		return none;
	}

	// The fist (key 1 always holds it, and it is no Daggerfall item): the ready frame of whatever replaces Doom's Fist
	// (DRLA's RLFist), else Doom's own.
	ui static TextureID FistArt()
	{
		class<Actor> fist = Actor.GetReplacement("Fist");
		TextureID tex;
		if (fist) tex = FirstSprite(GetDefaultByType(fist).FindState("Ready"));
		if (!tex.IsValid()) tex = TexMan.CheckForTexture("PUNGA0", TexMan.Type_Sprite);
		return tex;
	}

	ui static TextureID FirstSprite(State st)
	{
		for (int n = 0; st && n < 16; n++, st = st.NextState)
		{
			TextureID tex;
			bool flip;
			[tex, flip] = st.GetSpriteTexture(0);
			if (tex.IsValid() && TexMan.GetName(tex).Left(4) != "TNT1") return tex;
		}
		TextureID none;
		return none;
	}
}
