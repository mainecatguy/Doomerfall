// [Doomerfall] Extraction Playtest (-dfextraction; card "Extraction Playtest", owner 2026-12-15). Doom's side:
// - A death is a blackout. Daggerfall's player blacks out (its own death fade) and Daggerfall then wakes them in the City
//   of Daggerfall or at their homebase, with every item but quest items gone (DoomerfallExtraction.cs). Doom shows its
//   death view but never the death menu, and brings its player back once Daggerfall reports them alive. Daggerfall then
//   moves its player and Doom follows as it follows a Recall (dd_questmove.cpp).
// - No saving or loading in a running game. Save Game opens the Extraction menu (Save and Exit, DEV: FORCE SAVE); the
//   Load Game menu, quickload, quicksave and the save command are refused. Loading still works at the title, so the
//   exit save continues the run. Autosaves are made as normal.
// - Autosaves rotate through two slots. Saves are per character already (DD_BridgeSlotName), so other games' saves are
//   never touched.
// - Set Homebase (dd_sethomebase; U by default when nothing holds it) asks Daggerfall to make this spot home.
// - The flag belongs to each game (card extraction 03): Daggerfall keeps it with the game and sends it for a new
//   character (the startup menu's choice) and for every load (the save's own), DFB_KIND_GAME_FLAGS. Until then
//   -dfextraction stands for it. The mod's dd_extraction_playtest (the dungeon start) is kept the same.
// Without a bridge session and the flag none of this runs, so plain Doom and normal Doomerfall play are unchanged.

#include <algorithm>
#include <cstdarg>
#include <cstdio>
#include <cstring>

#include "../../bridge/doomerfall_bridge.h"
#include "c_bind.h"
#include "c_cvars.h"
#include "c_dispatch.h"
#include "d_player.h"
#include "doomstat.h"
#include "gamestate.h"
#include "keydef.h"
#include "m_argv.h"
#include "menu.h"
#include "name.h"
#include "printf.h"
#include "savegamemanager.h"

FARG(dfextraction, "Doomerfall", "Extraction Playtest: a death sends the player home without their items; no saving or loading in a game.", "", "");

bool DD_BridgeHasSession();
bool DD_BridgeSendEvent(const dfb_event &e);
void DD_BridgeLog(const char *text);
FString DD_BridgeSlotName(const char *slot);
bool DD_BridgeExtractionSave(const char *filename, const char *description); // dd_bridge.cpp
bool DD_BridgeSaveQueued();
bool DD_BridgeSaveCommitted();
bool DD_BridgeAtTitle();

namespace
{
int flag = -1;
bool exitPending, keyChecked;

void Log(const char *format, ...)
{
	char text[512];
	va_list args;
	va_start(args, format);
	vsnprintf(text, sizeof(text), format, args);
	va_end(args);
	DD_BridgeLog(text);
}

bool FlagSet()
{
	if (flag < 0) flag = Args->CheckParm(FArg_dfextraction) != 0;
	return flag != 0;
}

// A running game: a level that is not the title's background level (-dfflow keeps a level behind Doom's title).
bool InRun()
{
	return gamestate == GS_LEVEL && !DD_BridgeAtTitle();
}

bool InGame()
{
	return InRun() && players[consoleplayer].mo && players[consoleplayer].playerstate == PST_LIVE && players[consoleplayer].health > 0;
}

// The mod's dungeon start reads dd_extraction_playtest. A load restores it from the save, so it is set again from the flag.
void SyncCVar()
{
	static FBaseCVar *cvar = FindCVar("dd_extraction_playtest", nullptr);
	if (!cvar || cvar->GetRealType() != CVAR_Bool || cvar->GetGenericRep(CVAR_Bool).Bool == FlagSet()) return;
	UCVarValue value;
	value.Bool = FlagSet();
	cvar->SetGenericRep(value, CVAR_Bool);
	Log("extraction: dd_extraction_playtest set to %d, the game's flag", int(value.Bool));
}

// One of the two saves the mode allows, from the Extraction menu.
bool Save(const char *slot, const char *description, const char *what)
{
	M_ClearMenus();
	if (!InGame() || DD_BridgeSaveQueued() || !DD_BridgeExtractionSave(G_BuildSaveName(DD_BridgeSlotName(slot).GetChars()).GetChars(), description))
	{
		Printf(PRINT_HIGH, "Cannot save right now.\n");
		Log("extraction: %s refused, not in a game or a save is under way", what);
		return false;
	}
	Log("extraction: %s queued (%s)", what, slot);
	return true;
}

// U, the first time a bridge frame runs in this mode, when no key holds Set Homebase and nothing holds U.
void DefaultKey()
{
	if (keyChecked) return;
	keyChecked = true;
	for (int k = 1; k < NUM_KEYS; k++)
		if (Bindings.GetBinding(k).CompareNoCase("dd_sethomebase") == 0) return;
	int key = 0;
	for (int k = 1; k < NUM_KEYS && !key; k++)
		if (KeyNames[k] && !stricmp(KeyNames[k], "u")) key = k;
	if (!key || Bindings.GetBinding(key).IsNotEmpty()) { Log("extraction: U is taken, Set Homebase has no key"); return; }
	Bindings.SetBind(key, "dd_sethomebase");
	Log("extraction: bound U to Set Homebase");
}
}

bool DD_ExtractionActive() { return FlagSet() && DD_BridgeHasSession(); }

// DFB_KIND_GAME_FLAGS: the special flags of the game in play, from Daggerfall.
bool DD_ExtractionEvent(const dfb_event &e)
{
	if (e.kind != DFB_KIND_GAME_FLAGS) return false;
	dfb_game_flags body;
	memcpy(&body, e.payload, sizeof(body));
	flag = (body.flags & DFB_GAME_FLAG_EXTRACTION) != 0;
	exitPending = false;
	Log("extraction: game flags from Daggerfall (%s): Extraction Playtest %s", body.why == 1 ? "new character" : body.why == 2 ? "loaded save" : "startup", flag ? "on" : "off");
	return true;
}

// G_DoAutoSave: at most two autosave slots in the mode.
int DD_ExtractionAutosaveCount(int count, int &next)
{
	if (!DD_ExtractionActive()) return count;
	count = std::min(count, 2);
	if (next >= count) next = 0;
	return count;
}

// G_SaveGame (menu, quicksave and the save command): refused in a game.
bool DD_ExtractionRefusesSave()
{
	if (!DD_ExtractionActive() || !InRun()) return false;
	Printf(PRINT_HIGH, "Saving is off in Extraction Playtest. Use Save and Exit from the Save Game menu.\n");
	Log("extraction: refused a save");
	return true;
}

// G_LoadGame (menu and quickload): refused in a game. At the title a save loads as usual.
bool DD_ExtractionRefusesLoad()
{
	if (!DD_ExtractionActive() || !InRun()) return false;
	Printf(PRINT_HIGH, "Loading is off in Extraction Playtest.\n");
	Log("extraction: refused a load");
	return true;
}

// M_SetSpecialMenu: true when the menu is refused. In a game, Save Game opens the Extraction menu instead.
bool DD_ExtractionSpecialMenu(FName &menu)
{
	if (!DD_ExtractionActive() || !InRun()) return false;
	if (menu == FName("SaveGameMenu")) menu = FName("DoomerfallExtractionMenu");
	else if (menu == FName("LoadGameMenu")) return DD_ExtractionRefusesLoad();
	return false;
}

// PumpDeath, once the player is dead: 0 outside the mode (the death menu as usual), 1 while the blackout lasts (no
// death menu), 2 once Daggerfall reports its player alive and Doom's player is back with Daggerfall's HP.
int DD_ExtractionDeath(uint32_t hpFlags, int hpCurrent)
{
	if (!DD_ExtractionActive()) return 0;
	if ((hpFlags & DFB_HPF_DEAD) || !(hpFlags & DFB_HPF_VALID) || hpCurrent <= 0) return 1;
	player_t &player = players[consoleplayer];
	if (player.playerstate != PST_LIVE && !player.Resurrect()) return 1;
	player.health = player.mo->health = hpCurrent;
	player.damagecount = player.poisoncount = player.bonuscount = 0;
	Log("extraction: Daggerfall's player woke from the blackout, Doom's player is back with hp %d", hpCurrent);
	return 2;
}

// Each bridge frame: the default key, and the exit once the exit save is written.
void DD_ExtractionPump()
{
	if (DD_BridgeHasSession()) SyncCVar();
	if (!DD_ExtractionActive()) return;
	DefaultKey();
	if (!exitPending || DD_BridgeSaveQueued()) return;
	exitPending = false;
	if (!DD_BridgeSaveCommitted())
	{
		Printf(PRINT_HIGH, "Save and Exit: the save failed, so the game goes on.\n");
		Log("extraction: the exit save failed, not quitting");
		return;
	}
	Log("extraction: exit save written, quitting");
	AddCommandString("quit");
}

CCMD(dd_extraction_saveexit)
{
	if (!DD_ExtractionActive()) return;
	if (Save("exitsave", "Exit save", "Save and Exit")) exitPending = true;
}

CCMD(dd_extraction_forcesave)
{
	if (!DD_ExtractionActive()) return;
	Save("devforcesave", "DEV: FORCE SAVE", "DEV: FORCE SAVE");
}

CCMD(dd_sethomebase)
{
	if (!DD_ExtractionActive() || !InRun()) return;
	dfb_event e{};
	e.kind = DFB_KIND_EXTRACTION_HOMEBASE;
	e.tic = gametic;
	DD_BridgeSendEvent(e);
	Log("extraction: Set Homebase sent to Daggerfall");
}
