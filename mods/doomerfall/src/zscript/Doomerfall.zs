// Doomerfall event handler. Receives the actions bound in KEYCONF.
// Later tasks replace the log line in each case with a call into Daggerfall.
class Doomerfall_Events : StaticEventHandler
{
	override void OnRegister()
	{
		DDLog.Debug("Doomerfall: mod loaded");
	}

	ui bool menuDone;

	// Put "Doomerfall Controls" right after the last submenu entry of the Controls menu.
	override void UiTick()
	{
		if (menuDone) return;
		let d = OptionMenuDescriptor(MenuDescriptor.GetDescriptor('CustomizeControls'));
		if (d == null) return;
		menuDone = true;
		int at = -1;
		for (int i = 0; i < d.mItems.Size(); i++)
		{
			let it = d.mItems[i];
			if (it.GetClassName() == "OptionMenuItemSubmenu") at = i + 1;
		}
		if (at < 0) at = d.mItems.Size();
		let item = new("OptionMenuItemSubmenu").Init("Doomerfall Controls", 'DoomerfallControlsMenu');
		d.mItems.Insert(at, item);
		// Items leave only by Daggerfall's inventory window (d_net.cpp, DoomerfallGuns), so the drop keys are hidden.
		// The commands and bindings stay for other wads.
		HideControls('InventoryControlsMenu', 'weapdrop', 'invdrop');
		HideControls('DRLAControlsMenu', '+zoom', 'rl_specialitemdropper'); // DRLA's "Drop Item", "Remove Special Item"
	}

	static ui void HideControls(Name menu, Name a, Name b)
	{
		let d = OptionMenuDescriptor(MenuDescriptor.GetDescriptor(menu));
		for (int i = d ? d.mItems.Size() - 1 : -1; i >= 0; i--)
			if (d.mItems[i] is "OptionMenuItemControlBase" && (d.mItems[i].GetAction() == a || d.mItems[i].GetAction() == b)) d.mItems.Delete(i);
	}

	// True on a generated Daggerfall map in a bridge session. The engine sends it when the map context changes (dd_items.cpp).
	bool daggerfallRules;

	// Crouching is Daggerfall's Sneaking, and Use then acts in Daggerfall's Steal mode (dd_items.cpp).
	// The same test as the engine's, so the message shows exactly when Use would steal.
	override void RenderOverlay(RenderEvent e)
	{
		DrawDaggerfallText();
		if (!daggerfallRules || automapactive || consoleplayer < 0) return;
		let p = players[consoleplayer];
		if (p.mo == null || p.health <= 0 || p.camera != p.mo) return;
		if (!(p.cmd.buttons & BT_CROUCH) && p.crouchfactor >= 1) return;

		String text = "Sneaking";
		int scale = DoomerfallText.Scale();
		int w = SmallFont.StringWidth(text) * scale;
		int h = SmallFont.GetHeight() * scale;
		int bottom = min(StatusBar.GetTopOfStatusBar(), int(Screen.GetHeight() * 0.85));
		Screen.DrawText(SmallFont, Font.CR_GOLD, (Screen.GetWidth() - w) / 2, bottom - h * 2, text, DTA_ScaleX, scale, DTA_ScaleY, scale);
	}

	// The one notification area, directly under the compass (card hud, owner 2026-11-28): Daggerfall's HUD text, sent by
	// the engine (dd_info.cpp), and Doom's own messages, which the engine sends here instead of its corner while the
	// Doomerfall HUD is up (dd_faces.cpp). Both are centred, each held for its time (Daggerfall's own,
	// a second by default; Doom's messages as long as con_notifytime) and then scrolled away as Daggerfall Unity's
	// PopupText scrolls. A row scrolling away is cut off at the area's top edge. Daggerfall's mid-screen text stays below
	// the crosshair, at Daggerfall's row 146 of 200, in the Doom font. Numbers are pixels of a 1920x1080 screen
	// (DoomerfallHud.zs).
	// The rows under the compass are a trial in Daggerfall's HUD font (owner, 2026-11-28; CVar dd_hud_dffont, 0 for the
	// Doom font again), drawn as Daggerfall Unity draws its own: at the size of its 320x200 screen, yellow with a dark
	// shadow down and right. The font is FONT0003's smooth face (fonts/dffont3sdf, which the converter puts in
	// ddruntime.pk3; Daggerfall Unity offsets its shadow 0.4 pixel), else the classic pixel FONT0003 (fonts/dffont3,
	// shadow one pixel), else the Doom font.
	const HudGlyphHeight = 7; // FONT0003's classic glyph height
	const HudPopDelay = 1.0;
	const HudMaxRows = 7;
	const HudTop = 72;
	const HudWidth = 700;
	ui Array<String> hudRows;
	ui double hudTimer, hudNextDelay;
	ui int hudLastMs, midUntilMs;
	ui String midText;
	ui Font hudFont;
	ui bool hudSdf, hudFontChecked;

	// Daggerfall's font for the rows, or null while they are in the Doom font.
	ui Font RowFont()
	{
		if (!CVar.GetCVar("dd_hud_dffont", players[consoleplayer]).GetBool()) return null;
		if (!hudFontChecked)
		{
			hudFontChecked = true;
			hudFont = Font.GetFont("dffont3sdf");
			hudSdf = hudFont != null;
			if (!hudFont) hudFont = Font.GetFont("dffont3");
		}
		return hudFont;
	}

	// Screen pixels for one pixel of Daggerfall's 320x200 screen.
	ui static double DfPixel() { return min(Screen.GetWidth() / 320.0, Screen.GetHeight() / 200.0); }

	// A message without Doom's colour codes, which would tint Daggerfall's white glyphs.
	static clearscope String Uncoloured(String text)
	{
		String code = String.Format("%c", 28);
		for (int at = text.IndexOf(code); at >= 0; at = text.IndexOf(code, at))
		{
			int end = at + 2;
			if (at + 1 < text.Length() && text.ByteAt(at + 1) == 91) // "[name]"
			{
				int close = text.IndexOf("]", at + 1);
				end = close < 0 ? text.Length() : close + 1;
			}
			text.Remove(at, min(end, text.Length()) - at);
		}
		return text;
	}

	override void InterfaceProcess(ConsoleEvent e)
	{
		bool mid = e.Name.Left(10) == "dfhud_mid:";
		bool doom = e.Name.Left(11) == "dfhud_doom:";
		if (!mid && !doom && e.Name.Left(10) != "dfhud_top:") return;
		// "<ms>:<text>": how long Daggerfall holds the line, 0 for its default.
		// Doom's own messages carry no time.
		String body = e.Name.Mid(doom ? 11 : 10);
		int colon = doom ? -1 : body.IndexOf(":");
		double hold = colon > 0 ? body.Left(colon).ToInt() / 1000.0 : 0;
		if (colon >= 0) body = body.Mid(colon + 1);
		if (doom) hold = CVar.FindCVar("con_notifytime").GetFloat();
		Array<String> lines;
		body.Split(lines, "\n", TOK_SKIPEMPTY);
		if (mid)
		{
			if (lines.Size()) midText = lines[lines.Size() - 1];
			midUntilMs = MSTime() + int((hold > 0 ? hold : 1.5) * 1000);
			return;
		}
		if (hold <= 0) hold = HudPopDelay;
		Font f = RowFont();
		double s = f ? DfPixel() * HudGlyphHeight / f.GetHeight() : DoomerfallHud.FontScale();
		Font measure = f ? f : SmallFont;
		for (int i = 0; i < lines.Size(); i++)
		{
			let wrapped = measure.BreakLines(f ? Uncoloured(lines[i]) : lines[i], int(HudWidth * DoomerfallHud.Unit() / s));
			for (int j = 0; j < wrapped.Count(); j++)
			{
				if (hudRows.Size() == 0) hudTimer = hold;
				else if (hudTimer >= 0) hudTimer = max(hudTimer, hold);
				else hudNextDelay = max(hudNextDelay, hold);
				hudRows.Push(wrapped.StringAt(j));
			}
		}
	}

	// One centred row of text: in Daggerfall's font when one is given, else in the Doom font.
	ui void DrawMessageRow(String what, Font f, String text, double y)
	{
		double w, h, x;
		if (f)
		{
			double pixel = DfPixel(), s = pixel * HudGlyphHeight / f.GetHeight();
			w = f.StringWidth(text) * s;
			h = HudGlyphHeight * pixel;
			x = (Screen.GetWidth() - w) / 2;
			double shadow = (hudSdf ? 0.4 : 1) * pixel;
			// Daggerfall's glyphs are plain white, which a translation would darken: they are tinted untranslated.
			Screen.DrawText(f, Font.CR_UNTRANSLATED, x + shadow, y + shadow, text, DTA_ScaleX, s, DTA_ScaleY, s, DTA_Color, Color(255, 93, 77, 12));
			Screen.DrawText(f, Font.CR_UNTRANSLATED, x, y, text, DTA_ScaleX, s, DTA_ScaleY, s, DTA_Color, Color(255, 243, 239, 44));
		}
		else
		{
			int s = DoomerfallHud.FontScale();
			w = SmallFont.StringWidth(text) * s;
			h = SmallFont.GetHeight() * s;
			x = (Screen.GetWidth() - w) / 2;
			Screen.DrawText(SmallFont, Font.CR_GOLD, x, y, text, DTA_ScaleX, s, DTA_ScaleY, s);
		}
		// The part on screen: a scrolling row is cut off at the area's top edge.
		double shown = what == "message" ? max(y, int(HudTop * DoomerfallHud.Unit())) : y;
		if (y + h > shown) DoomerfallHud.Mark(what, x, shown, w, y + h - shown);
	}

	ui void DrawDaggerfallText()
	{
		int now = MSTime();
		// Capped as Unity caps PopupText's Time.deltaTime (the project's maximum timestep, 1/3 s), so a map load does not
		// expire lines that arrived just before it, such as a skill point message on arrival from fast travel.
		double dt = hudLastMs ? min((now - hudLastMs) / 1000.0, 1.0 / 3) : 0;
		hudLastMs = now;
		if (hudRows.Size())
		{
			int late = hudRows.Size() - HudMaxRows;
			hudTimer -= dt * (late > 0 ? 1 + 0.8 * late : 1);
			if (hudNextDelay <= 0) hudNextDelay = HudPopDelay;
			while (hudRows.Size() && hudTimer < -HudPopDelay)
			{
				hudTimer += hudNextDelay;
				hudRows.Delete(0);
				hudNextDelay = HudPopDelay;
			}
		}
		if (!hudRows.Size() && now >= midUntilMs) return;

		int top = int(HudTop * DoomerfallHud.Unit());
		Font f = RowFont();
		double rowHeight = f ? (HudGlyphHeight + 1) * DfPixel() : (SmallFont.GetHeight() + 1) * DoomerfallHud.FontScale();
		double y = top;
		if (hudTimer < 0) y += rowHeight * hudTimer / HudPopDelay;
		if (hudRows.Size())
		{
			Screen.SetClipRect(0, top, Screen.GetWidth(), Screen.GetHeight() - top);
			for (int i = 0; i < hudRows.Size() && i < HudMaxRows; i++)
			{
				DrawMessageRow("message", f, hudRows[i], y);
				y += rowHeight;
			}
			Screen.ClearClipRect();
		}
		if (now < midUntilMs) DrawMessageRow("midText", null, midText, 146 / 200.0 * Screen.GetHeight());
	}

	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name.Left(10) == "dfi_rules:")
		{
			daggerfallRules = e.Name.Mid(10) == "1";
			return;
		}
		// Only handle our own events; DRLA and others use different names.
		if (e.Name.Left(3) != "df_") return;

		if (e.Name == "df_fast_travel")
		{
			DDLog.Debug("Doomerfall: action fired: Open Fast Travel");
		}
		else if (e.Name == "df_inventory")
		{
			DDLog.Debug("Doomerfall: action fired: Open Inventory");
		}
		else if (e.Name != "df_interact" && e.Name != "df_info" && e.Name != "df_change_ammo" && e.Name != "df_cast" && e.Name != "df_journal" && e.Name != "df_rest" && e.Name != "df_character" && e.Name != "df_spellbook" && e.Name != "df_status" && e.Name != "df_transport" && e.Name != "df_map" && e.Name != "df_skills") // The engine handles these in a bridge session (dd_items.cpp, dd_info.cpp, dd_bridge.cpp).
		{
			DDLog.Debug(String.Format("Doomerfall: unknown action %s", e.Name));
		}
	}
}
