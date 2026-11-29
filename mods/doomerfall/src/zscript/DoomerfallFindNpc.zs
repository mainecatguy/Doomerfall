// Find NPC (a player control in Doomerfall Controls, N by default): the search window. The engine does the rest
// (UZDoom/src/dd_findnpc.cpp): `dd_findnpc` with no name opens this menu; the engine sends the search to Daggerfall,
// draws the marker, and sends "dffind:clear", "dffind:item:<label>" (one per match), "dffind:list", "dffind:done" and
// "dffind:none" here. This menu sends "ddfindlist:<text>" (the live list: empty lists the active quests' NPCs, typing
// filters it and then everyone) and "ddfindpick:<n>" back as network events.
class DoomerfallFindNpcEvents : StaticEventHandler
{
	ui Array<String> labels;
	ui bool listReady;
	ui bool pickOpen; // one shot: the engine is opening the menu to pick from this list (no menu was open when it came)
	ui bool listAsked; // a list the menu asked for is on its way: its answer never opens the menu, even after Esc

	override void InterfaceProcess(ConsoleEvent e)
	{
		if (e.Name.Left(7) != "dffind:") return;
		String what = e.Name.Mid(7);
		if (what == "clear") { labels.Clear(); listReady = false; }
		else if (what.Left(5) == "item:") labels.Push(what.Mid(5));
		else if (what == "list") { listReady = true; pickOpen = Menu.GetCurrentMenu() == null && !listAsked; listAsked = false; }
	}
}

// One window: type to filter, Up/Down or the mouse to choose, Enter or a click to point to them, Esc to close.
class DoomerfallFindNpcMenu : GenericMenu
{
	const FilterDelay = 180; // ms after the last key before the list is asked for again

	DoomerfallFindNpcEvents events;
	String text, sentText;
	int selected, top, changedAt, openedAt;
	bool pickWhenReady;

	override void Init(Menu parent)
	{
		Super.Init(parent);
		openedAt = MSTime();
		events = DoomerfallFindNpcEvents(StaticEventHandler.Find("DoomerfallFindNpcEvents"));
		if (!events) return;
		if (events.pickOpen) { events.pickOpen = false; return; } // the engine opened this to pick from its list
		AskList("");
	}

	void AskList(String t)
	{
		sentText = t;
		selected = 0;
		top = 0;
		if (!events) return;
		events.listReady = false; // until this answer: Enter must not pick from the old list
		events.listAsked = true;
		EventHandler.SendNetworkEvent("ddfindlist:" .. t);
	}

	bool ListCurrent() { return events && events.listReady && sentText == text; }
	bool HaveList() { return events && events.listReady && events.labels.Size() > 0; }

	void Edit(String t)
	{
		text = t;
		changedAt = MSTime();
		pickWhenReady = false;
	}

	override bool OnUIEvent(UIEvent ev)
	{
		// The key that opened this menu may still send its character: ignore characters for a moment after opening.
		if (ev.Type == UIEvent.Type_Char && MSTime() - openedAt > 250 && (ev.KeyChar > 32 || (ev.KeyChar == 32 && text.Length() > 0)) && text.Length() < 40)
		{
			Edit(String.Format("%s%c", text, ev.KeyChar));
			return true;
		}
		return Super.OnUIEvent(ev);
	}

	override bool MenuEvent(int mkey, bool fromcontroller)
	{
		int count = HaveList() ? events.labels.Size() : 0;
		switch (mkey)
		{
		case MKEY_Clear:
			if (text.Length() > 0) { String t = text; t.DeleteLastCharacter(); Edit(t); }
			return true;
		case MKEY_Up:
			if (count) { selected = (selected + count - 1) % count; MenuSound("menu/cursor"); }
			return true;
		case MKEY_Down:
			if (count) { selected = (selected + 1) % count; MenuSound("menu/cursor"); }
			return true;
		case MKEY_Enter:
			if (!ListCurrent()) { if (sentText != text) AskList(text); pickWhenReady = true; return true; } // pick once it comes
			if (count) Pick(selected);
			else if (text.Length() == 0) Close();
			else MenuSound("menu/invalid"); // nobody matches: the window says so; keep it open to fix the name
			return true;
		case MKEY_Back:
			Close();
			return true;
		}
		return Super.MenuEvent(mkey, fromcontroller);
	}

	void Pick(int index)
	{
		EventHandler.SendNetworkEvent("ddfindpick:" .. index);
		events.listReady = false;
		MenuSound("menu/choose");
		Close();
	}

	override bool MouseEvent(int type, int x, int y)
	{
		int row = RowAt(y);
		if (!HaveList() || row < 0 || row >= events.labels.Size() || row >= top + Rows()) return Super.MouseEvent(type, x, y);
		selected = row;
		if (type == MOUSE_Release) Pick(row);
		return true;
	}

	int Scale() { return max(1, Screen.GetHeight() / 360); }
	int LineHeight() { return NewSmallFont.GetHeight() * Scale() + 2 * Scale(); }
	int WindowTop() { return Screen.GetHeight() / 10; }
	int Left() { return Screen.GetWidth() / 16; }
	int TextWidth() { return Screen.GetWidth() - 2 * Left(); }
	int ListTop() { return WindowTop() + 8 * LineHeight(); } // room above for the wrapped help, the name and the wrapped note

	// Text wrapped to the window's width, from the given line down.
	void Wrapped(int color, int line, String what)
	{
		let lines = NewSmallFont.BreakLines(what, TextWidth() / Scale());
		for (int i = 0; i < lines.Count(); i++)
			Screen.DrawText(NewSmallFont, color, Left(), WindowTop() + (line + i) * LineHeight(), lines.StringAt(i), DTA_ScaleX, Scale(), DTA_ScaleY, Scale());
	}
	int Rows() { return max(1, (Screen.GetHeight() - ListTop()) / LineHeight() - 1); }
	int RowAt(int y) { return y < ListTop() ? -1 : (y - ListTop()) / LineHeight() + top; }

	override void Ticker()
	{
		Super.Ticker();
		if (text != sentText && MSTime() - changedAt >= FilterDelay) AskList(text); // live filtering once typing pauses
		if (pickWhenReady && ListCurrent())
		{
			pickWhenReady = false;
			if (HaveList()) Pick(0); // the closest match
			else if (text.Length() > 0) MenuSound("menu/invalid");
			else Close();
		}
	}

	override void Drawer()
	{
		int s = Scale();
		int x = Left(), y = WindowTop(), lh = LineHeight();
		Screen.Dim(0, 0.6, 0, 0, Screen.GetWidth(), Screen.GetHeight());
		Screen.DrawText(NewSmallFont, Font.CR_GOLD, x, y, "Find NPC", DTA_ScaleX, s, DTA_ScaleY, s);
		Wrapped(Font.CR_GRAY, 1, "Type part of a name. Up/Down or the mouse to choose, Enter or click to point to them, Esc to close.");
		Screen.DrawText(NewSmallFont, Font.CR_WHITE, x, y + 4 * lh, "Name: " .. text .. NewSmallFont.GetCursor(), DTA_ScaleX, s, DTA_ScaleY, s);
		if (!events) return;
		String note;
		if (!events.listReady) note = "Searching...";
		else if (events.labels.Size() == 0 && sentText.Length() == 0) note = "None of your active quests names anyone. Type a name to search this town.";
		else if (events.labels.Size() == 0) note = "Nobody matches \"" .. sentText .. "\". Find NPC knows your quests' NPCs and the people of the town you are in.";
		else note = sentText.Length() == 0 ? "Your active quests name:" : "Closest matches:";
		Wrapped(Font.CR_DARKGRAY, 5, note);
		if (!HaveList()) return;
		int rows = Rows();
		if (selected < top) top = selected;
		if (selected >= top + rows) top = selected - rows + 1;
		for (int i = top; i < events.labels.Size() && i < top + rows; i++)
		{
			// A long row is narrowed to fit, so who and where are both readable.
			double sx = min(double(s), double(TextWidth()) / max(1, NewSmallFont.StringWidth(events.labels[i])));
			Screen.DrawText(NewSmallFont, i == selected ? Font.CR_WHITE : Font.CR_GRAY, x, ListTop() + (i - top) * lh, events.labels[i], DTA_ScaleX, sx, DTA_ScaleY, s);
		}
	}
}
