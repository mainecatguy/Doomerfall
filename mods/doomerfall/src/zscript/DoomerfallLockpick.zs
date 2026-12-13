// The lockpicking minigame (owner, 2026-11-25; several targets 2026-12-06). It replaces Daggerfall's lockpick dice roll:
// a ring outline with 1 to 5 short white arcs (targets) that never overlap, and a chevron that spins around the ring.
// Use or Fire places the pick: over a white target it turns green, and when every target is green the lock opens.
// Placing it anywhere else (or on a green target) is a miss: it uses one retry, and with no retries left the pick breaks,
// one pick is spent and every target resets (new places, all white again, retries back). Doom keeps running: monsters
// can hurt or kill the player meanwhile. Escape quits at no cost, and so does the player ending up out of reach of the
// door (pushed away) or dying.
//
// While it runs the player can do nothing else (owner, 2026-12-06): one menu that does not pause the game
// (DoomerfallPickMenu) takes every key and mouse event, so nothing reaches the game's bindings, and the look label
// (DoomerfallLook.zs) is hidden. The menu reads only Use, Fire and Escape.
//
// Doom decides only the timing. Daggerfall owns the lock, its chance, the picks and the skill: the attempt starts with
// Daggerfall's own lockpicking chance (FormulaHelper, 5 to 95), the number of targets (from the lock value) and the
// retries (from Lockpicking), and the results go back to the engine as "dflp_result:<token>:<hit|break|miss|cancel>",
// which forwards them to Daggerfall: break is a pick that broke while the minigame goes on, miss is the last held pick
// breaking (the attempt ends). Start one with the network event "dflp_start" (args: chance, token, targets) or
// "dflp_start:<chance>:<token>:<targets>:<retries>:<picks>". The engine starts it when the player uses a pickable locked
// door with picks; at the console, `netevent dflp_start 50 0 3` starts a test attempt at 50% with three targets.
//
// Difficulty: t = (chance - 5) / 90. Each white target is 14 + 56t degrees wide (but never so wide that the targets
// would touch: at most 360 / targets - GAP) and the chevron turns at 230 - 105t degrees a second.

class DoomerfallPickGame : Thinker
{
	const ARC_HARD = 14.0;		const ARC_EASY = 70.0;
	const SPEED_HARD = 230.0;	const SPEED_EASY = 125.0;
	const GAP = 12.0;			// the least gap between two targets, degrees
	const MAX_TARGETS = 5;
	const REACH_SLACK = 8.0;	// map units past the Use range before the door counts as out of reach
	const FLASH_TICS = 8;		// the ring shows red this long after a miss
	const POP_TICS = 12;		// a target that turns green swells and wiggles this long (owner, 2026-12-12)
	const CLIP_HIT = 360;		// Daggerfall's ButtonClick: a target turns green and others remain
	const CLIP_OPEN = 316;		// Daggerfall's ActivateLockUnlock: the last target turns green, the lock opens
	const SOUND_BREAK = "doomerfall/lockpick/break";	// the owner's own sound: any miss, a retry used or a pick broken

	int pnum, token, chance, targets, retries, retriesLeft, picks, serial;
	double arc, speed;			// degrees, degrees per second
	double center[MAX_TARGETS];	// each target's middle, degrees clockwise from the top
	bool lit[MAX_TARGETS];		// turned green
	int litAt[MAX_TARGETS];		// the level time it turned green
	double pointer, lastPointer;
	vector3 doorSpot;			// where the player's Use line met the door when the attempt began
	double reach;
	int flash;
	int closing;				// after the lock opens: tics the ring still shows, so the last target's pop is seen

	// How far a green target is through its pop, 0 to 1, or -1 when it is not popping.
	clearscope double Pop(int i, double fracTic)
	{
		if (!lit[i]) return -1;
		double p = (level.maptime - litAt[i] + fracTic) / POP_TICS;
		return p >= 0 && p < 1 ? p : -1;
	}

	static DoomerfallPickGame Begin(int pnum, int chance, int token, int targets, int retries, int picks, int serial)
	{
		let g = new("DoomerfallPickGame");
		g.ChangeStatNum(STAT_USER);
		g.pnum = pnum;
		g.token = token;
		g.serial = serial;
		g.chance = clamp(chance, 5, 95);
		g.targets = clamp(targets, 1, MAX_TARGETS);
		g.retries = clamp(retries, 0, 4);
		g.picks = max(1, picks);
		double t = (g.chance - 5) / 90.0;
		g.arc = min(ARC_HARD + (ARC_EASY - ARC_HARD) * t, 360.0 / g.targets - GAP);
		g.speed = SPEED_HARD + (SPEED_EASY - SPEED_HARD) * t;
		g.pointer = g.lastPointer = 0;
		g.Reset();
		g.FindDoor();
		DDLog.Debug(String.Format("DFLOCKPICK start token %d chance %d targets %d retries %d picks %d arc %.1f speed %.1f reach %.1f",
			token, g.chance, g.targets, g.retries, g.picks, g.arc, g.speed, g.reach));
		return g;
	}

	// New places for every target, all white, and the pick's retries back. The targets sit one in each equal slice of
	// the ring, so they never overlap; the slices start at the top, where the chevron starts, so it never starts on one.
	void Reset()
	{
		double slice = 360.0 / targets;
		for (int i = 0; i < targets; i++)
		{
			lit[i] = false;
			if (targets == 1) { center[i] = 90 + frandom(0, 180); continue; }
			double free = max(0.0, slice - arc - GAP);
			center[i] = i * slice + GAP / 2 + arc / 2 + frandom(0, free);
		}
		retriesLeft = retries;
	}

	// The door the player used: what their Use line meets now. Reach is the Use range (or how far the door already
	// was, for a door the engine let the player use from a little further). With nothing on the line (a console test),
	// the player's own eye position stands in.
	void FindDoor()
	{
		let p = players[pnum];
		double range = p.mo.UseRange;
		vector3 eye = (p.mo.pos.xy, p.viewz);
		FLineTraceData t;
		if (p.mo.LineTrace(p.mo.angle, range * 2, p.mo.pitch, 0, p.viewz - p.mo.pos.z, data: t) && t.HitType != TRACE_HitNone)
		{
			doorSpot = t.HitLocation;
			reach = max(range, (doorSpot - eye).Length()) + REACH_SLACK;
		}
		else
		{
			doorSpot = eye;
			reach = range;
		}
	}

	bool InReach()
	{
		let p = players[pnum];
		return ((p.mo.pos.xy, p.viewz) - doorSpot).Length() <= reach;
	}

	// The angle between the chevron and a target's middle, 0 to 180.
	double Off(double a, int i) { double d = abs((a - center[i]) % 360.0); return d > 180 ? 360 - d : d; }

	override void Tick()
	{
		if (closing > 0) { if (--closing == 0) Destroy(); return; }	// the attempt is over; only the drawing stays
		if (pnum < 0 || !playeringame[pnum] || !players[pnum].mo || players[pnum].health <= 0) { Finish("cancel", "dead"); return; }
		let p = players[pnum];
		// Belt and braces under the menu: nothing held from before it opened moves, turns or fires the player.
		p.cmd.buttons = 0;
		p.cmd.forwardmove = p.cmd.sidemove = p.cmd.upmove = 0;
		p.cmd.yaw = p.cmd.pitch = p.cmd.roll = 0;
		if (!InReach()) { Finish("cancel", "out of reach"); return; }
		if (flash > 0) flash--;
		lastPointer = pointer;
		pointer = (pointer + speed / TICRATE) % 360.0;
	}

	// Use or Fire, from the menu.
	void Place()
	{
		for (int i = 0; i < targets; i++)
		{
			if (lit[i] || Off(pointer, i) > arc / 2) continue;
			lit[i] = true;
			litAt[i] = level.maptime;
			DDLog.Debug(String.Format("DFLOCKPICK target %d of %d green token %d (pointer %.1f)", i + 1, targets, token, pointer));
			for (int j = 0; j < targets; j++) if (!lit[j]) { PlaySound(CLIP_HIT, "", "hit"); return; }
			PlaySound(CLIP_OPEN, "", "open");
			Finish("hit", String.Format("all %d targets green", targets));
			return;
		}
		flash = FLASH_TICS;
		if (retriesLeft > 0)
		{
			retriesLeft--;
			PlaySound(-1, SOUND_BREAK, "retry");	// the same sound as a break (owner, 2026-12-12: "for both")
			DDLog.Debug(String.Format("DFLOCKPICK miss token %d (pointer %.1f), retries left %d", token, pointer, retriesLeft));
			return;
		}
		picks--;
		PlaySound(-1, SOUND_BREAK, "break");
		if (picks <= 0) { Finish("miss", String.Format("pointer %.1f, the last pick broke", pointer)); return; }
		DDLog.Debug(String.Format("DFLOCKPICK break token %d (pointer %.1f), picks left %d", token, pointer, picks));
		EventHandler.SendNetworkEvent(String.Format("dflp_result:%d:break", token));
		Reset();
	}

	// The owner's sounds (2026-12-12), heard at full volume by the player: a Daggerfall clip (clip >= 0, from the
	// player's DAGGER.SND; silent without Daggerfall's data) or a Doom sound by name.
	void PlaySound(int clip, String snd, String moment)
	{
		let mo = players[pnum].mo;
		if (!mo) return;
		bool on;
		// Raised to full scale: ButtonClick is recorded at a third of it and vanished under the music (2026-12-12).
		if (clip >= 0) { on = mo.DD_DaggerfallSound(clip, 1.0, ATTN_NONE, true); snd = String.Format("clip_%d", clip); }
		else { mo.A_StartSound(snd, CHAN_AUTO, CHANF_DEFAULT, 1.0, ATTN_NONE); on = mo.IsActorPlayingSound(CHAN_AUTO, snd); }
		DDLog.Debug(String.Format("DFLOCKPICK sound %s %s %s", moment, snd, on ? "started" : "not playing"));
	}

	void Finish(String result, String why)
	{
		DDLog.Debug(String.Format("DFLOCKPICK %s token %d (%s)", result, token, why));
		EventHandler.SendNetworkEvent(String.Format("dflp_result:%d:%s", token, result));
		let h = DoomerfallLockpick(EventHandler.Find("DoomerfallLockpick"));
		if (h && h.game == self) h.game = null;
		// The lock opened: the ring stays on screen (input already free) until the last target's pop has played.
		if (h && result == "hit") { h.fading = self; closing = POP_TICS; lastPointer = pointer; return; }
		Destroy();
	}
}

class DoomerfallLockpick : EventHandler
{
	DoomerfallPickGame game;
	DoomerfallPickGame fading;	// an attempt that just opened its lock, drawn until its last pop ends
	int serials;
	ui int menuFor;		// the serial of the attempt the menu was opened for

	// The look label and anything else that must stay out of the way while an attempt runs.
	clearscope static bool Running()
	{
		let h = DoomerfallLockpick(EventHandler.Find("DoomerfallLockpick"));
		return h && h.game;
	}

	// The engine starts an attempt for Daggerfall's answer directly, in the playsim tick (dd_doors.cpp DD_DoorsTick).
	// Returns 1 when the minigame started.
	static int StartFromEngine(int pnum, int chance, int token, int targets, int retries, int picks)
	{
		let h = DoomerfallLockpick(EventHandler.Find("DoomerfallLockpick"));
		if (!h || pnum < 0 || pnum >= MAXPLAYERS || !playeringame[pnum] || !players[pnum].mo) return 0;
		h.Start(pnum, chance, token, targets, retries, picks);
		return 1;
	}

	void Start(int pnum, int chance, int token, int targets, int retries, int picks)
	{
		if (game) game.Finish("cancel", "restarted");
		fading = null;
		game = DoomerfallPickGame.Begin(pnum, chance, token, targets, retries, picks, ++serials);
	}

	override void NetworkProcess(ConsoleEvent e)
	{
		// Console and test harness forms: "dflp_start" with args (chance, token, targets), or
		// "dflp_start:<chance>:<token>:<targets>:<retries>:<picks>".
		if (e.Name == "dflp_start" || e.Name.Left(11) == "dflp_start:")
		{
			if (e.Player < 0 || !players[e.Player].mo) return;
			int chance = e.Args[0], token = e.Args[1], targets = e.Args[2], retries = 0, picks = 1;
			if (e.Name.Length() > 10)
			{
				Array<String> f;
				e.Name.Split(f, ":");
				if (f.Size() < 3) return;
				chance = f[1].ToInt();
				token = f[2].ToInt();
				if (f.Size() > 3) targets = f[3].ToInt();
				if (f.Size() > 4) retries = f[4].ToInt();
				if (f.Size() > 5) picks = f[5].ToInt();
			}
			Start(e.Player, chance, token, targets, retries, picks);
		}
		else if (!game || e.Player != game.pnum) return;
		else if (e.Name == "dflp_place") game.Place();
		else if (e.Name == "dflp_cancel") game.Finish("cancel", e.Args[0] == 1 ? "escape" : "engine");
	}

	// The menu that takes the player's input opens for each attempt of this player's.
	override void UiTick()
	{
		if (!game || game.pnum != consoleplayer || game.serial == menuFor || menuactive != Menu.Off) return;
		menuFor = game.serial;
		Menu.SetMenu('DoomerfallPickMenu');
		if (Menu.GetCurrentMenu() is "DoomerfallPickMenu") menuactive = Menu.OnNoPause;
	}

	override void RenderOverlay(RenderEvent e)
	{
		let g = game ? game : fading;
		if (!g || automapactive || g.pnum != consoleplayer) return;
		int vx, vy, vw, vh;
		[vx, vy, vw, vh] = Screen.GetViewWindow();
		double cx = vx + vw / 2.0, cy = vy + vh / 2.0;
		double r = max(24.0, Screen.GetHeight() / 14.0);
		double thin = max(1.0, r / 18.0), thick = max(3.0, r / 6.0);

		// The ring: an outline, transparent inside; red for a moment after a miss.
		Color ring = g.flash > 0 ? Color(255, 230, 60, 50) : Color(255, 200, 200, 200);
		int segs = 72;
		for (int i = 0; i < segs; i++)
		{
			double a0 = i * 360.0 / segs, a1 = (i + 1) * 360.0 / segs;
			Screen.DrawThickLine(int(cx + r * sin(a0)), int(cy - r * cos(a0)), int(cx + r * sin(a1)), int(cy - r * cos(a1)), thin, ring, 200);
		}
		// The targets: white, green once hit. A target that just turned green pops: it swells (thicker, longer and a
		// little outward), wiggles along the ring and flashes pale before settling green, over POP_TICS.
		for (int t = 0; t < g.targets; t++)
		{
			Color c = g.lit[t] ? Color(255, 60, 220, 80) : Color(255, 255, 255, 255);
			double arc = g.arc, mid = g.center[t], rr = r, w = thick;
			double p = g.Pop(t, e.FracTic);
			if (p >= 0)
			{
				double k = sin(180 * p);	// 0 -> 1 -> 0
				w = thick * (1 + 1.2 * k);
				rr = r + thick * k;
				arc *= 1 + 0.4 * k;
				mid += 7 * sin(1080 * p) * (1 - p);
				int pale = int(170 * (1 - p) * (1 - p));
				c = Color(255, 60 + pale, 220 + pale * 35 / 170, 80 + pale);
			}
			double from = mid - arc / 2;
			if (p >= 0)
			{
				// Swollen, the short thick segments below would show gaps: fill the band with radial strokes.
				int n = max(8, int(arc * rr * M_PI / 180 / 1.5));
				double inner = rr - w / 2, outer = rr + w / 2;
				for (int i = 0; i <= n; i++)
				{
					double a0 = from + arc * i / n;
					Screen.DrawThickLine(int(cx + inner * sin(a0)), int(cy - inner * cos(a0)), int(cx + outer * sin(a0)), int(cy - outer * cos(a0)), 2.5, c, 255);
				}
				continue;
			}
			int steps = max(2, int(arc / 2));
			for (int i = 0; i < steps; i++)
			{
				double a0 = from + arc * i / steps, a1 = from + arc * (i + 1) / steps;
				Screen.DrawThickLine(int(cx + rr * sin(a0)), int(cy - rr * cos(a0)), int(cx + rr * sin(a1)), int(cy - rr * cos(a1)), w, c, 255);
			}
		}
		// The chevron, just outside the ring and pointing in at it.
		double d = g.pointer - g.lastPointer;
		if (d < 0) d += 360;
		double a = g.lastPointer + d * e.FracTic;
		double tipR = r + thick, backR = r + thick + r / 4, wing = 9.0;
		int tx = int(cx + tipR * sin(a)), ty = int(cy - tipR * cos(a));
		Screen.DrawThickLine(tx, ty, int(cx + backR * sin(a - wing)), int(cy - backR * cos(a - wing)), thick * 0.6, Color(255, 255, 210, 60), 255);
		Screen.DrawThickLine(tx, ty, int(cx + backR * sin(a + wing)), int(cy - backR * cos(a + wing)), thick * 0.6, Color(255, 255, 210, 60), 255);
	}
}

// The input block while an attempt runs (owner, 2026-12-06: "it can open a menu to block input"). A menu that does not
// pause the game: every key, mouse button and mouse movement goes to it, never to the game's bindings. It draws nothing
// (the minigame draws itself); it closes when the attempt ends. Use or Fire places the pick; Escape quits.
class DoomerfallPickMenu : GenericMenu
{
	int serial;

	override void Init(Menu parent)
	{
		Super.Init(parent);
		DontDim = true;
		DontBlur = true;
		let h = DoomerfallLockpick(EventHandler.Find("DoomerfallLockpick"));
		serial = h && h.game ? h.game.serial : -1;
	}

	// Every keyboard event comes to OnUIEvent as it is, Escape included.
	override bool TranslateKeyboardEvents() { return false; }

	override void Ticker()
	{
		let h = DoomerfallLockpick(EventHandler.Find("DoomerfallLockpick"));
		if (!h || !h.game || h.game.serial != serial) Close();
	}

	override void Drawer() {}

	void Quit()
	{
		EventHandler.SendNetworkEvent("dflp_cancel", 1);
		Close();
	}

	// A key bound to Use or Fire places the pick.
	static bool Places(int key)
	{
		return key != 0 && (Bound(key, "+use") || Bound(key, "+attack"));
	}

	static bool Bound(int key, String command)
	{
		Array<int> keys;
		Bindings.GetAllKeysForCommand(keys, command);
		return keys.Find(key) != keys.Size();
	}

	// A keyboard key's bound name for a GUI key (the menu hears GUI keys, not scan codes): its character, or the names
	// of the few keys that have none. Modifier keys alone send no GUI key, so Ctrl, Alt or Shift cannot place the pick.
	static bool PlacesChar(int ch)
	{
		String want;
		if (ch == 32) want = "space";
		else if (ch == UiEvent.Key_Return) want = "enter";
		else if (ch == UiEvent.Key_Tab) want = "tab";
		else if (ch == UiEvent.Key_Backspace) want = "backspace";
		else if (ch > 32 && ch < 127) want = String.Format("%c", ch);
		else return false;
		Array<int> keys;
		Bindings.GetAllKeysForCommand(keys, "+use");
		Array<int> fire;
		Bindings.GetAllKeysForCommand(fire, "+attack");
		keys.Append(fire);
		for (int i = 0; i < keys.Size(); i++)
			if (keys[i] < InputEvent.Key_Mouse1 && KeyBindings.NameKeys(keys[i], 0, false) ~== want) return true;
		return false;
	}

	override bool OnUIEvent(UIEvent ev)
	{
		int key = 0;
		switch (ev.Type)
		{
		case UIEvent.Type_KeyDown:
			if (ev.KeyChar == UiEvent.Key_Escape) { Quit(); return true; }
			if (PlacesChar(ev.KeyChar)) EventHandler.SendNetworkEvent("dflp_place");
			return true;
		case UIEvent.Type_LButtonDown: key = InputEvent.Key_Mouse1; break;
		case UIEvent.Type_RButtonDown: key = InputEvent.Key_Mouse2; break;
		case UIEvent.Type_MButtonDown: key = InputEvent.Key_Mouse3; break;
		case UIEvent.Type_BackButtonDown: key = InputEvent.Key_Mouse4; break;
		case UIEvent.Type_FwdButtonDown: key = InputEvent.Key_Mouse5; break;
		case UIEvent.Type_WheelUp: key = InputEvent.Key_MWheelUp; break;
		case UIEvent.Type_WheelDown: key = InputEvent.Key_MWheelDown; break;
		}
		if (Places(key)) EventHandler.SendNetworkEvent("dflp_place");
		return true;
	}

	// Controllers: their buttons arrive as raw keys, and the menu's own Back (B) and Enter (A) as menu events.
	override bool OnInputEvent(InputEvent ev)
	{
		if (ev.Type == InputEvent.Type_KeyDown)
		{
			if (ev.KeyScan == InputEvent.Key_Escape) Quit();
			else if (Places(ev.KeyScan)) EventHandler.SendNetworkEvent("dflp_place");
			return true;
		}
		return false;	// key releases reach the game, so nothing stays held
	}

	override bool MenuEvent(int mkey, bool fromcontroller)
	{
		if (mkey == MKEY_Back) Quit();
		else if (mkey == MKEY_Enter) EventHandler.SendNetworkEvent("dflp_place");
		return true;
	}
}
