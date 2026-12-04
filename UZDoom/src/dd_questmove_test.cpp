// [Doomerfall] Test only: a quest teleport Doom cannot finish (dd_questmove.cpp). Does nothing without its flag.
//   -dfquestmovefail   every quest move Doom is sent aims at a place it cannot reach: a dungeon move asks for dungeon
//                      map id 1 (no town has a door to it), a building or outdoor move a world point off the map.
//   -dfquestmovefail travel   every move aims at a world point off the map, so travel is refused (stage 1).
//   -dfquestmovefail travelonce|dooronce   only the first move fails (travel refused, or no door); later ones are left alone.
//   -dfquestmovefail timeoutonce   the first move keeps its real place but gives up after 2 s (the 180 s limit's path).
//   -dfquestmovefail building every move goes into the building the player stands in, through its town door, and that
//                             building's conversion counts as failed (the treadmill's building request must give up).
//                      Daggerfall keeps the real place, so its hold must end on Doom's QUEST_MOVE_END, not on arrival.
//                      5 s after the move ends, one real synchronized save is made (questmovefail.zds), to show saving
//                      works again.
// Lines start with "quest move test:". tools/quest_foes/quest_foes.py (--fail) reads them.

#include <cstdio>
#include <cstring>

#include "../../bridge/doomerfall_bridge.h"
#include "g_game.h"
#include "gamestate.h"
#include "m_argv.h"
#include "playsim/dd_treadmill.h"

FString G_BuildSaveName(const char *prefix); // savegamemanager.cpp

FARG_ADVANCED(dfquestmovefail, "Doomerfall", "[travel|building|travelonce|dooronce|timeoutonce]", "Quest move test only: every quest teleport aims at a place Doom cannot reach (travel: an off-map point, refused before any travel), then one save is made.");

void DD_BridgeLog(const char *text);
bool DD_BridgeSaveIdle();

namespace
{
int64_t saveAt; // when the post-move save is due (0: none)
int failGroup = -1; // building mode: the interior whose conversion counts as failed

bool Enabled()
{
	static const bool on = Args->CheckParm(FArg_dfquestmovefail) > 0;
	return on;
}

void Log(const char *text)
{
	char line[200];
	snprintf(line, sizeof(line), "quest move test: %s", text);
	DD_BridgeLog(line);
}
}

void DD_QuestMoveTestTamper(dfb_plain_load &move)
{
	if (!Enabled()) return;
	const char *mode = Args->CheckValue(FArg_dfquestmovefail);
	static int tampered;
	if (mode && strstr(mode, "once") && tampered++) { Log("left this move alone (once)"); return; } // travelonce, dooronce: only the first move fails
	if (mode && !strcmp(mode, "timeoutonce")) { Log("left the place alone; this move's give-up is 2 s"); return; }
	int action, target;
	double doorX, doorY;
	if (mode && !strcmp(mode, "building") && DDTreadmill_CurrentDoor(action, doorX, doorY, target) && action == int(DFB_TRANSITION_ENTER_BUILDING))
	{
		// Into the building the player stands in, through its town door, with that building's conversion made to fail.
		move.context = DFB_WORLD_INTERIOR;
		move.world_x = doorX;
		move.world_z = doorY;
		move.start_x = move.start_y = move.start_z = move.start_yaw = 0;
		failGroup = target;
		char text[120];
		snprintf(text, sizeof(text), "aimed the move into building %d at door %.1f,%.1f, whose conversion fails", target, doorX, doorY);
		Log(text);
		return;
	}
	if (move.context == DFB_WORLD_DUNGEON && !(mode && !strncmp(mode, "travel", 6))) move.dungeon_map_id = 1;
	else move.world_x = move.world_z = -1000.0;
	Log("aimed the move at an unreachable place");
}

int64_t DD_QuestMoveTestGiveUpNs(int64_t giveUpNs)
{
	static int moves;
	const char *mode = Enabled() ? Args->CheckValue(FArg_dfquestmovefail) : nullptr;
	return mode && !strcmp(mode, "timeoutonce") && moves++ == 0 ? 2000000000LL : giveUpNs;
}

bool DD_QuestMoveTestConvertFailed(int group)
{
	return failGroup >= 0 && group == failGroup;
}

void DD_QuestMoveTestEnded(bool arrived, int64_t now)
{
	if (!Enabled()) return;
	saveAt = now + 5000000000LL;
	Log(arrived ? "the move ended as arrived" : "the move ended as failed; saving in 5 s");
}

void DD_QuestMoveTestFrame(int64_t now)
{
	if (!saveAt || now < saveAt || gamestate != GS_LEVEL || !DD_BridgeSaveIdle()) return;
	saveAt = 0;
	const FString file = G_BuildSaveName("questmovefail"); // a full path in the save folder, as the menu's saves
	Log("saving to questmovefail.zds in the save folder");
	G_SaveGame(file.GetChars(), "Doomerfall quest move test", false);
}
