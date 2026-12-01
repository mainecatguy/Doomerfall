// [Doomerfall] A quest moved Daggerfall's player ('teleport pc', 'transfer pc inside'; DFB_KIND_QUEST_MOVE). Doom goes
// to the same place the way a plain load goes to its saved place (dd_bridge.cpp, NgTravel and NgDoor): travel to the
// location's world point, then, for a dungeon or building, in through its door to Daggerfall's position inside.
// Daggerfall holds its position sync until Doom reports that place (DoomerfallQuestStandIns.cs).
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
#include "playsim/dd_treadmill.h"

void DD_BridgeLog(const char *text);

namespace
{
enum QuestMoveState { QmIdle, QmStart, QmTravel, QmDoor };
QuestMoveState state = QmIdle;
dfb_plain_load move;
int64_t travelAt, deadline;
constexpr int64_t SettleNs = 1000000000LL;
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
}

bool DD_QuestMoveEvent(const dfb_event &e, int64_t now)
{
	if (e.kind != DFB_KIND_QUEST_MOVE) return false;
	memcpy(&move, e.payload, sizeof(move));
	state = QmStart;
	deadline = now + GiveUpNs;
	Log("quest move: Daggerfall moved the player to area %u at world %.1f,%.1f yaw %.1f, dungeon %d, space start %.1f,%.1f,%.1f yaw %.1f",
		move.context, move.world_x, move.world_z, move.yaw_degrees, move.dungeon_map_id, move.start_x, move.start_y, move.start_z, move.start_yaw);
	return true;
}

bool DD_QuestMoveRunning() { return state != QmIdle; }

void DD_QuestMovePump(int64_t now)
{
	if (state == QmIdle) return;
	if (now > deadline)
	{
		Log("quest move: gave up, Doom did not reach the quest's place");
		state = QmIdle;
		return;
	}
	switch (state)
	{
	case QmStart:
		if (!Settled() || !DDTreadmill_RequestTravel(move.world_x, move.world_z, move.yaw_degrees)) return;
		Log("quest move: travelling to %.1f,%.1f", move.world_x, move.world_z);
		state = QmTravel;
		travelAt = now + SettleNs;
		return;
	case QmTravel:
	{
		if (now < travelAt || !Settled()) return;
		if (move.context == DFB_WORLD_EXTERIOR)
		{
			Log("quest move: arrived outdoors on %s", primaryLevel->MapName.GetChars());
			state = QmIdle;
			return;
		}
		if (primaryLevel->MapName.CompareNoCase("DDOVER01") == 0) return; // Still on the overworld.
		const double start[4] = { move.start_x, move.start_y, move.start_z, move.start_yaw };
		const bool haveStart = std::isfinite(start[0]) && std::isfinite(start[1]) && std::isfinite(start[2]) && std::isfinite(start[3]);
		if (move.context == DFB_WORLD_DUNGEON)
		{
			Log("quest move: at the entrance in %s, going inside dungeon %d", primaryLevel->MapName.GetChars(), move.dungeon_map_id);
			DDTreadmill_RequestDungeon(move.dungeon_map_id, haveStart ? start : nullptr);
		}
		else if (haveStart)
		{
			Log("quest move: in %s, going into the building whose door is at %.1f,%.1f", primaryLevel->MapName.GetChars(), move.world_x, move.world_z);
			DDTreadmill_RequestBuilding(move.world_x, move.world_z, 256, start);
		}
		else
		{
			Log("quest move: no start point inside the building, staying outside its door");
			state = QmIdle;
			return;
		}
		state = QmDoor;
		return;
	}
	case QmDoor:
	{
		// The dungeon's arrival wait holds maptime at 1 until Daggerfall's monster list comes, which Daggerfall sends once
		// it sees Doom inside, so only the area counts here.
		if (gamestate != GS_LEVEL || gameaction != ga_nothing || DDTreadmill_HandoffPending()) return;
		double x, y, z, yaw;
		if (DDTreadmill_PlayerWorld(x, y, z, yaw) != Wanted()) return;
		Log("quest move: Doom is inside on %s", primaryLevel->MapName.GetChars());
		state = QmIdle;
		return;
	}
	default:
		return;
	}
}
