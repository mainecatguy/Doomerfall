// [Doomerfall] A quest moved Daggerfall's player ('teleport pc', 'transfer pc inside'; DFB_KIND_QUEST_MOVE). Doom goes
// to the same place the way a plain load goes to its saved place (dd_bridge.cpp, NgTravel and NgDoor): travel to the
// location's world point, then, for a dungeon or building, in through its door to Daggerfall's position inside.
// Daggerfall holds its position sync until Doom reports that place (DoomerfallQuestStandIns.cs).
// Doom always ends a move with DFB_KIND_QUEST_MOVE_END (DD_BridgeQuestMoveEnd): arrived, or failed. A move fails once
// nothing is under way (no travel or door request waiting, no map change, no conversion) and Doom is still not at the
// place for StuckNs: no door to the dungeon, no building door near the point, a building whose conversion failed (the
// treadmill drops a quest move's request at once; a plain load's waits as before), travel refused. A conversion still running is under way, so only the old
// 180 s limit bounds it.
// Only a bridge session sends this event, so stock maps and WADs never reach this code.

#include <cmath>
#include <cstdarg>
#include <cstdio>
#include <cstring>

#include "../../bridge/doomerfall_bridge.h"
#include "d_event.h"
#include "doomstat.h"
#include "g_game.h"
#include "g_levellocals.h"
#include "gamestate.h"
#include "i_interface.h"
#include "playsim/dd_treadmill.h"

void DD_BridgeLog(const char *text);
void DD_BridgeQuestMoveEnd(bool arrived, int stage);
bool DD_LoadingActive();
bool DD_BridgeArrivalFrozen(); // dd_bridge.cpp
bool DD_ResyncHolding();       // dd_resync.cpp
void DD_QuestMoveTestTamper(dfb_plain_load &move); // Test only: -dfquestmovefail (dd_questmove_test.cpp)
void DD_QuestMoveTestEnded(bool arrived, int64_t now);
void DD_QuestMoveTestFrame(int64_t now);
int64_t DD_QuestMoveTestGiveUpNs(int64_t giveUpNs);

namespace
{
enum QuestMoveState { QmIdle, QmStart, QmTravel, QmDoor };
QuestMoveState state = QmIdle;
dfb_plain_load move;
int64_t travelAt, deadline, quietSince;
constexpr int64_t SettleNs = 1000000000LL;
constexpr int64_t StuckNs = 3000000000LL;    // nothing under way and not there: the move cannot finish
constexpr int64_t GiveUpNs = 180000000000LL; // as a New Game's longest dungeon conversion

void Log(const char *format, ...)
{
	char text[512];
	va_list args;
	va_start(args, format);
	vsnprintf(text, sizeof(text), format, args);
	va_end(args);
	DD_BridgeLog(text);
}

bool Settled()
{
	return gamestate == GS_LEVEL && gameaction == ga_nothing && !DDTreadmill_HandoffPending() && primaryLevel && primaryLevel->maptime >= 2;
}

DDPlayerArea Wanted()
{
	return move.context == DFB_WORLD_DUNGEON ? DD_AREA_DUNGEON : move.context == DFB_WORLD_INTERIOR ? DD_AREA_INTERIOR : DD_AREA_EXTERIOR;
}

void End(bool arrived, const char *why, int64_t now)
{
	DD_QuestMoveTestEnded(arrived, now); // Test only
	const int stage = int(state);
	Log("quest move: %s at stage %d (%s), on %s", arrived ? "arrived" : "FAILED", stage, why, gamestate == GS_LEVEL && primaryLevel ? primaryLevel->MapName.GetChars() : "-");
	state = QmIdle;
	DD_BridgeQuestMoveEnd(arrived, stage);
}

// Something that can still bring Doom to the place is running, or the game is paused (a menu or Daggerfall's window),
// or a map change's arrival freeze (setup pending, up to 12 s) or a resync hold keeps maptime from advancing.
bool UnderWay(int64_t now)
{
	return paused || pauseext || DD_BridgeArrivalFrozen() || DD_ResyncHolding() || gamestate != GS_LEVEL || gameaction != ga_nothing || DDTreadmill_HandoffPending() || DDTreadmill_RequestPending() || DD_LoadingActive() ||
		(state == QmTravel && now < travelAt);
}

// True once the move has been quiet and short of its place for StuckNs.
bool Stuck(int64_t now)
{
	if (UnderWay(now)) { quietSince = 0; return false; }
	if (!quietSince) quietSince = now;
	return now - quietSince > StuckNs;
}
}

bool DD_QuestMoveEvent(const dfb_event &e, int64_t now)
{
	if (e.kind != DFB_KIND_QUEST_MOVE) return false;
	memcpy(&move, e.payload, sizeof(move));
	DD_QuestMoveTestTamper(move);
	if (state != QmIdle) Log("quest move: a new move replaces the one at stage %d", int(state));
	state = QmStart;
	quietSince = 0;
	deadline = now + DD_QuestMoveTestGiveUpNs(GiveUpNs); // Test only: -dfquestmovefail timeoutonce shortens it
	Log("quest move: Daggerfall moved the player to area %u at world %.1f,%.1f yaw %.1f, dungeon %d, space start %.1f,%.1f,%.1f yaw %.1f",
		move.context, move.world_x, move.world_z, move.yaw_degrees, move.dungeon_map_id, move.start_x, move.start_y, move.start_z, move.start_yaw);
	return true;
}

bool DD_QuestMoveRunning() { return state != QmIdle; }

// A synchronized load is restoring Doom (dd_bridge.cpp LoadRestoreDoom): a move under way belongs to the game being left.
// Daggerfall has already dropped its side (DoomerfallQuestStandIns.OnGameLoaded), so nothing is sent.
void DD_QuestMoveDropForLoad()
{
	if (state == QmIdle) return;
	Log("quest move: dropped at stage %d, a game is being loaded", int(state));
	state = QmIdle;
	quietSince = 0;
}

void DD_QuestMovePump(int64_t now)
{
	DD_QuestMoveTestFrame(now); // Test only: -dfquestmovefail
	if (state == QmIdle) return;
	if (now > deadline)
	{
		End(false, "Doom did not reach the quest's place in 180 s", now);
		return;
	}
	switch (state)
	{
	case QmStart:
		if (!Settled() || !DDTreadmill_RequestTravel(move.world_x, move.world_z, move.yaw_degrees))
		{
			if (Stuck(now)) End(false, "travel to the place was refused", now);
			return;
		}
		Log("quest move: travelling to %.1f,%.1f", move.world_x, move.world_z);
		state = QmTravel;
		quietSince = 0;
		travelAt = now + SettleNs;
		return;
	case QmTravel:
	{
		if (now < travelAt || !Settled())
		{
			if (Stuck(now)) End(false, "the travel did not settle", now);
			return;
		}
		if (move.context == DFB_WORLD_EXTERIOR)
		{
			End(true, "outdoors", now);
			return;
		}
		if (primaryLevel->MapName.CompareNoCase("DDOVER01") == 0) // Still on the overworld.
		{
			if (Stuck(now)) End(false, "the travel left Doom on the overworld, with no town map there", now);
			return;
		}
		const double start[4] = { move.start_x, move.start_y, move.start_z, move.start_yaw };
		const bool haveStart = std::isfinite(start[0]) && std::isfinite(start[1]) && std::isfinite(start[2]) && std::isfinite(start[3]);
		if (move.context == DFB_WORLD_DUNGEON)
		{
			Log("quest move: at the entrance in %s, going inside dungeon %d", primaryLevel->MapName.GetChars(), move.dungeon_map_id);
			DDTreadmill_RequestDungeon(move.dungeon_map_id, haveStart ? start : nullptr);
		}
		else
		{
			// No start point: in through the door as a Use on it would go (towndoor's landing and fade).
			Log("quest move: in %s, going into the building whose door is at %.1f,%.1f, %s", primaryLevel->MapName.GetChars(), move.world_x, move.world_z,
				haveStart ? "to Daggerfall's spot" : "no start point, to the door's landing");
			DDTreadmill_RequestBuilding(move.world_x, move.world_z, 256, haveStart ? start : nullptr, true);
		}
		state = QmDoor;
		quietSince = 0;
		return;
	}
	case QmDoor:
	{
		// The dungeon's arrival wait holds maptime at 1 until Daggerfall's monster list comes, which Daggerfall sends once
		// it sees Doom inside, so only the area counts here.
		double x, y, z, yaw;
		if (gamestate == GS_LEVEL && gameaction == ga_nothing && !DDTreadmill_HandoffPending() && DDTreadmill_PlayerWorld(x, y, z, yaw) == Wanted())
		{
			End(true, "inside", now);
			return;
		}
		if (Stuck(now)) End(false, move.context == DFB_WORLD_DUNGEON ? "no door to the dungeon here" : "the building's door is missing or its interior cannot be entered", now);
		return;
	}
	default:
		return;
	}
}
