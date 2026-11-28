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
	// Doomerfall HUD is up (dd_faces.cpp). Both are in the Doom font, centred, each held for its time (Daggerfall's own,
	// a second by default; Doom's messages as long as con_notifytime) and then scrolled away as Daggerfall Unity's
	// PopupText scrolls. A row scrolling away is cut off at the area's top edge. Daggerfall's mid-screen text stays below
	// the crosshair, at Daggerfall's row 146 of 200. Numbers are pixels of a 1920x1080 screen (DoomerfallHud.zs).
	const HudPopDelay = 1.0;
	const HudMaxRows = 7;
	const HudTop = 72;
	const HudWidth = 700;
	ui Array<String> hudRows;
	ui double hudTimer, hudNextDelay;
	ui int hudLastMs, midUntilMs;
	ui String midText;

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
		for (int i = 0; i < lines.Size(); i++)
		{
			let wrapped = SmallFont.BreakLines(lines[i], int(HudWidth * DoomerfallHud.Unit() / DoomerfallHud.FontScale()));
			for (int j = 0; j < wrapped.Count(); j++)
			{
				if (hudRows.Size() == 0) hudTimer = hold;
				else if (hudTimer >= 0) hudTimer = max(hudTimer, hold);
				else hudNextDelay = max(hudNextDelay, hold);
				hudRows.Push(wrapped.StringAt(j));
			}
		}
	}

	// One centred row of text over its backing.
	ui void DrawMessageRow(String what, String text, double y, int colour)
	{
		int s = DoomerfallHud.FontScale();
		double w = SmallFont.StringWidth(text) * s, h = SmallFont.GetHeight() * s;
		double x = (Screen.GetWidth() - w) / 2, pad = 3 * DoomerfallHud.Unit();
		DoomerfallHud.Backing(x - pad, y, w + pad * 2, h);
		Screen.DrawText(SmallFont, colour, x, y, text, DTA_ScaleX, s, DTA_ScaleY, s);
		// The part on screen: a scrolling row is cut off at the area's top edge.
		double shown = what == "message" ? max(y, int(HudTop * DoomerfallHud.Unit())) : y;
		if (y + h > shown) DoomerfallHud.Mark(what, x - pad, shown, w + pad * 2, y + h - shown);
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
		double rowHeight = (SmallFont.GetHeight() + 1) * DoomerfallHud.FontScale();
		double y = top;
		if (hudTimer < 0) y += rowHeight * hudTimer / HudPopDelay;
		if (hudRows.Size())
		{
			Screen.SetClipRect(0, top, Screen.GetWidth(), Screen.GetHeight() - top);
			for (int i = 0; i < hudRows.Size() && i < HudMaxRows; i++)
			{
				DrawMessageRow("message", hudRows[i], y, Font.CR_GOLD);
				y += rowHeight;
			}
			Screen.ClearClipRect();
		}
		if (now < midUntilMs) DrawMessageRow("midText", midText, 146 / 200.0 * Screen.GetHeight(), Font.CR_GOLD);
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
		else if (e.Name != "df_interact" && e.Name != "df_info" && e.Name != "df_change_ammo" && e.Name != "df_journal" && e.Name != "df_rest" && e.Name != "df_character" && e.Name != "df_spellbook" && e.Name != "df_status" && e.Name != "df_transport" && e.Name != "df_map" && e.Name != "df_skills") // The engine handles these in a bridge session (dd_items.cpp, dd_info.cpp, dd_bridge.cpp).
		{
			DDLog.Debug(String.Format("Doomerfall: unknown action %s", e.Name));
		}
	}
}
