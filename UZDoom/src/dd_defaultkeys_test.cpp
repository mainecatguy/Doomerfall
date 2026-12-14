// Default keys test only (-ddkeytest "<key> <key> ..."; tools/default_keys/defaultkeys.py press). Window messages do
// not reach UZDoom's game input (it reads raw input or DirectInput), so this posts each named key's press and release
// into the engine's event queue, the step after the keyboard driver: the binding runs as for a real key. 15 s after the
// first bridge frame, one key every 3 s; a key that opened something is pressed again 1.5 s later to close it (Escape
// for Doom's menus). Then quits, so the config is saved. Nothing runs without the flag.

#include <chrono>
#include <cstring>
#include <string>
#include <vector>

#include "c_bind.h"
#include "c_dispatch.h"
#include "d_eventbase.h"
#include "keydef.h"
#include "m_argv.h"
#include "menustate.h"

void DD_BridgeLog(const char *text);

FARG_ADVANCED(ddkeytest, "Doomerfall", "\"<key> ...\"", "Default keys test only: presses the named keys in turn through the engine's event queue, then quits.");

namespace
{
using Clock = std::chrono::steady_clock;

void Post(int key, bool down)
{
	event_t ev = {};
	ev.type = down ? EV_KeyDown : EV_KeyUp;
	ev.data1 = int16_t(key);
	D_PostEvent(&ev);
	if (menuactive != MENU_Off) // a menu takes GUI events
	{
		event_t gui = {};
		gui.type = EV_GUI_Event;
		gui.subtype = down ? EV_GUI_KeyDown : EV_GUI_KeyUp;
		gui.data1 = key == KEY_ESCAPE ? GK_ESCAPE : key == KEY_TAB ? '\t' : 0;
		if (gui.data1) D_PostEvent(&gui);
	}
}

int Key(const std::string &name)
{
	for (int k = 1; k < NUM_KEYS; k++)
		if (KeyNames[k] && !stricmp(KeyNames[k], name.c_str())) return k;
	return 0;
}
}

void DD_DefaultKeysTestFrame()
{
	static int state = -1; // -1 not read, 0 off, 1 on
	static std::vector<int> keys;
	static size_t next;
	static Clock::time_point at;
	static int phase; // 0 press, 1 release, 2 close press, 3 close release
	if (state == 0) return;
	if (state < 0)
	{
		const char *list = Args->CheckValue(FArg_ddkeytest);
		state = list != nullptr;
		if (!list) return;
		std::string word;
		for (const char *c = list;; c++)
		{
			if (*c && *c != ' ') { word += *c; continue; }
			if (!word.empty()) keys.push_back(Key(word));
			word.clear();
			if (!*c) break;
		}
		at = Clock::now() + std::chrono::seconds(15);
		return;
	}
	const auto now = Clock::now();
	if (now < at) return;
	if (next >= keys.size()) { DD_BridgeLog("keytest: done"); C_DoCommand("quit"); state = 0; return; }
	const int key = keys[next];
	char line[96];
	switch (phase)
	{
	case 0: snprintf(line, sizeof(line), "keytest: press %s", KeyNames[key] ? KeyNames[key] : "?"); DD_BridgeLog(line); Post(key, true); at = now + std::chrono::milliseconds(80); phase = 1; break;
	case 1: Post(key, false); at = now + std::chrono::milliseconds(1500); phase = 2; break;
	case 2: Post(menuactive != MENU_Off ? KEY_ESCAPE : key, true); at = now + std::chrono::milliseconds(80); phase = 3; break;
	default: Post(menuactive != MENU_Off ? KEY_ESCAPE : key, false); at = now + std::chrono::milliseconds(1400); phase = 0; next++; break;
	}
}
