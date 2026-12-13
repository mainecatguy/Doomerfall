// [Doomerfall] Locked doors. Doom owns the live lock (door_objects.zs DFDoor.lockValue): each door starts the map at the
// converted map's starting lock, the location record's door fact brings later changes (DFDoorHandler.Distill/Restore,
// dd_treadmill.cpp), and Doom runs Daggerfall's door order. Daggerfall answers only about the player's attempt.
// This file only relays:
//   mod "dfdoor_ask:<id>:<lock>"             -> DFB_KIND_DOOR_USE
//   mod "dflp_result:<id>:<hit|miss|break|cancel>" -> DFB_KIND_LOCKPICK, and still to the mod (it opens the door itself on a hit)
//   DFB_KIND_DOOR_STATE                      -> the lockpick minigame starts (DoomerfallLockpick.StartFromEngine), or the
//                                               door unlocks and opens (DFDoor.lockValue = 0, DFDoor.ActionSet)
//   mod "dfdoortext:<id>:<index>:<axis>:<count>" -> DFB_KIND_DOOR_WARNING (a DoorText record ran)
//   DFB_KIND_DOOR_TEXT                       -> Daggerfall's HUD message
//   mod "dfaction:<id>:<flag>:<index>:<axis>:<count>" -> DFB_KIND_DUNGEON_ACTION (a text, riddle or quest global record ran)
//   DFB_KIND_ACTION_ANSWER                   -> DFActionRules.AnswerAccepted (a riddle was answered right)
// Daggerfall's answers are applied in the playsim tick (DD_DoorsTick), not sent as network events, which stall while
// Doom is paused and share one tic's limited buffer.
// Town building doors (DFB_DOOR_BUILDING): Daggerfall owns their locks (open hours, guilds, quests). dd_treadmill.cpp
// TickTownDoors asks through DD_DoorsBuildingLet before entering, and enters only on Daggerfall's _OPEN; a _PICK answer
// runs the minigame, whose result goes back as a building LOCKPICK and gets another answer.
// Locks hold only in a bridge session (dd_bridge_session, door_objects.zs DFDoorHandler.LocksHold).

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <string>

#include "../../bridge/doomerfall_bridge.h"
#include "actor.h"
#include "d_player.h"
#include "doomstat.h"
#include "events.h"
#include "g_levellocals.h"
#include "gamestate.h"
#include "printf.h"
#include "vm.h"

void DD_BridgeLog(const char *text);
void DD_InfoShow(const std::string &text, bool mid);

namespace
{
// One answer from Daggerfall, waiting for the playsim tick.
struct DoorAnswer
{
	enum { Pick, Open, Riddle, BuildingPick } what;
	uint64_t id;
	int chance, targets, retries, picks;
};
std::deque<DoorAnswer> answers;
std::string pendingText;
uint32_t lastContext = ~0u;
int32_t lastTarget = -2;
bool lastInSpace;
// The building door asked about (0 none), Daggerfall's answer (-1 waiting, 0 stay out, 1 enter), and the minigame
// token of its pick (the minigame keeps an int id; a building key fits in the low 24 bits).
uint64_t buildingAsked;
int buildingAnswer = -1;
int buildingToken;
int buildingAskedTic;
}

bool DD_BridgeSendEvent(const dfb_event &e);

// The minigame's result word as DFB_PICK_*.
static uint32_t PickState(const char *word)
{
	if (!strcmp(word, "hit")) return DFB_PICK_HIT;
	if (!strcmp(word, "miss")) return DFB_PICK_MISS;
	if (!strcmp(word, "break")) return DFB_PICK_BREAK;
	return DFB_PICK_CANCEL;
}

// From DD_BridgeItemNetEvent. True for the door and minigame events.
bool DD_DoorsNetEvent(dfb_session *session, const char *name)
{
	const bool ask = !strncmp(name, "dfdoor_ask:", 11);
	const bool pick = !ask && !strncmp(name, "dflp_result:", 12);
	if (!strncmp(name, "dfdoortext:", 11))
	{
		dfb_door_warning w{};
		unsigned long long id = 0;
		if (sscanf(name + 11, "%llu:%u:%u:%u", &id, &w.index, &w.axis, &w.count) != 4) return true;
		w.id = id;
		dfb_event e{};
		e.kind = DFB_KIND_DOOR_WARNING;
		e.tic = gametic;
		memcpy(e.payload, &w, sizeof(w));
		dfb_send(session, &e);
		DD_BridgeLog(FStringf("doors: warning record %llu index %u axis %u count %u", id, w.index, w.axis, w.count).GetChars());
		return true;
	}
	if (!strncmp(name, "dfaction:", 9))
	{
		dfb_dungeon_action a{};
		unsigned long long id = 0;
		if (sscanf(name + 9, "%llu:%u:%u:%u:%u", &id, &a.flag, &a.index, &a.axis, &a.count) != 5) return true;
		a.id = id;
		dfb_event e{};
		e.kind = DFB_KIND_DUNGEON_ACTION;
		e.tic = gametic;
		memcpy(e.payload, &a, sizeof(a));
		dfb_send(session, &e);
		DD_BridgeLog(FStringf("actions: record %llu type %u index %u axis %u count %u", id, a.flag, a.index, a.axis, a.count).GetChars());
		return true;
	}
	if (!ask && !pick) return false;
	if (pick && buildingToken != 0 && strtol(name + 12, nullptr, 10) == buildingToken)
	{
		const char *result = strchr(name + 12, ':');
		dfb_door d{};
		d.kind = DFB_DOOR_BUILDING;
		d.id = buildingAsked;
		d.state = PickState(result ? result + 1 : "");
		if (d.state != DFB_PICK_BREAK) buildingToken = 0; // a broken pick: the minigame goes on
		dfb_event e{};
		e.kind = DFB_KIND_LOCKPICK;
		e.tic = gametic;
		memcpy(e.payload, &d, sizeof(d));
		dfb_send(session, &e);
		DD_BridgeLog(FStringf("doors: building %llu lockpick state %u", (unsigned long long)d.id, d.state).GetChars());
		return true;
	}
	dfb_door d{};
	d.kind = DFB_DOOR_DUNGEON;
	char *end = nullptr;
	d.id = strtoull(name + (ask ? 11 : 12), &end, 10);
	if (d.id == 0 || !end || *end != ':') return true; // the minigame's own test token
	if (ask) d.state = uint32_t(strtoul(end + 1, nullptr, 10));
	else d.state = PickState(end + 1);
	dfb_event e{};
	e.kind = ask ? DFB_KIND_DOOR_USE : DFB_KIND_LOCKPICK;
	e.tic = gametic;
	memcpy(e.payload, &d, sizeof(d));
	dfb_send(session, &e);
	DD_BridgeLog(FStringf("doors: %s %llu state %u", ask ? "ask" : "lockpick", (unsigned long long)d.id, d.state).GetChars());
	return !pick; // the mod's door handler also hears a pick result: it opens the door on a hit
}

// Daggerfall's door events. True when the event was one.
bool DD_DoorsEvent(const dfb_event &e)
{
	if (e.kind == DFB_KIND_DOOR_TEXT)
	{
		dfb_info_text t;
		memcpy(&t, e.payload, sizeof(t));
		pendingText.append(t.text, strnlen(t.text, sizeof(t.text)));
		if (e.flags & DFB_INFO_MORE) return true;
		DD_InfoShow(pendingText, t.style == DFB_INFO_MID);
		pendingText.clear();
		return true;
	}
	if (e.kind == DFB_KIND_ACTION_ANSWER)
	{
		dfb_dungeon_action a;
		memcpy(&a, e.payload, sizeof(a));
		if (a.id != 0) answers.push_back({ DoorAnswer::Riddle, a.id, 0 });
		DD_BridgeLog(FStringf("actions: record %llu answered", (unsigned long long)a.id).GetChars());
		return true;
	}
	if (e.kind != DFB_KIND_DOOR_STATE) return false;
	dfb_door d;
	memcpy(&d, e.payload, sizeof(d));
	const unsigned long long id = d.id;
	if (d.kind == DFB_DOOR_BUILDING)
	{
		if (id != buildingAsked || buildingAsked == 0) return true;	// an answer for a door given up on
		if (d.flags & DFB_DOOR_PICK) answers.push_back({ DoorAnswer::BuildingPick, id, d.chance, d.targets, d.retries, d.picks });
		else buildingAnswer = (d.flags & DFB_DOOR_OPEN) ? 1 : 0;
		DD_BridgeLog(FStringf("doors: building %llu answer flags %u chance %d", id, d.flags, d.chance).GetChars());
		return true;
	}
	if (id == 0) return true;
	else if (d.flags & DFB_DOOR_PICK) answers.push_back({ DoorAnswer::Pick, id, d.chance, d.targets, d.retries, d.picks });
	else if (d.flags & DFB_DOOR_OPEN) answers.push_back({ DoorAnswer::Open, id, 0 });
	return true;
}

// Each frame: a change of space drops answers meant for the old one.
void DD_DoorsFrame(uint32_t context, bool inSpace, int32_t target)
{
	if (context != lastContext || inSpace != lastInSpace || target != lastTarget)
	{
		lastContext = context;
		lastInSpace = inSpace;
		lastTarget = target;
		answers.clear();
	}
}

// The converted map's door or action record with this Daggerfall LoadID (the map's scripts keep it as an int).
static AActor *FindRecord(FLevelLocals *Level, const char *cls, uint64_t id)
{
	PClassActor *type = PClass::FindActor(cls);
	if (!type) return nullptr;
	const int loadId = int(uint32_t(id));
	auto it = Level->GetThinkerIterator<AActor>(type->TypeName);
	while (AActor *mo = it.Next())
		if (mo->IntVar(FName("loadId")) == loadId) return mo;
	return nullptr;
}

// Calls a ZScript function of the converted map or the mod. returns: whether it returns an int or bool.
static int CallInt(const char *cls, const char *name, VMValue *params, int count, bool returns = true)
{
	VMFunction *f = nullptr;
	PClass::FindFunction(&f, cls, name);
	if (!f) return -1;
	int result = 0;
	VMReturn ret(&result);
	VMCall(f, params, count, returns ? &ret : nullptr, returns ? 1 : 0);
	return result;
}

// The playsim tick (dd_treadmill): applies Daggerfall's answers, as the mod's network handlers did before.
void DD_DoorsTick(FLevelLocals *Level)
{
	if (answers.empty() || Level != primaryLevel || gamestate != GS_LEVEL) return;
	while (!answers.empty())
	{
		const DoorAnswer a = answers.front();
		answers.pop_front();
		if (a.what == DoorAnswer::BuildingPick)
		{
			if (a.id != buildingAsked) continue;
			buildingToken = 0x40000000 | int(uint32_t(a.id) & 0xFFFFFF);
			VMValue params[] = { consoleplayer, a.chance, buildingToken, a.targets, a.retries, a.picks };
			const int started = CallInt("DoomerfallLockpick", "StartFromEngine", params, 6);
			if (started != 1) { buildingToken = 0; buildingAnswer = 0; }
			DD_BridgeLog(FStringf("doors: building lockpick %llu at %d%%: %s", (unsigned long long)a.id, a.chance, started == 1 ? "started" : "not started").GetChars());
		}
		else if (a.what == DoorAnswer::Pick)
		{
			// The lockpicking minigame (DoomerfallLockpick.zs) for the local player.
			VMValue params[] = { consoleplayer, a.chance, int(uint32_t(a.id)), a.targets, a.retries, a.picks };
			const int started = CallInt("DoomerfallLockpick", "StartFromEngine", params, 6);
			DD_BridgeLog(FStringf("doors: lockpick %llu at %d%%: %s", (unsigned long long)a.id, a.chance, started == 1 ? "started" : "not started").GetChars());
		}
		else if (a.what == DoorAnswer::Open)
		{
			// Unlock and open, not as the player's toggle (door_objects.zs DFDoor.ActionSet; Castle Daggerfall's foyer doors).
			AActor *door = FindRecord(Level, "DFDoor", a.id);
			VMValue self[] = { door };
			if (door && door->IntVar(FName("lockValue")) > 0 && CallInt("DFDoor", "IsShut", self, 1) == 1)
			{
				door->IntVar(FName("lockValue")) = 0;
				VMValue params[] = { door, 1 };
				CallInt("DFDoor", "ActionSet", params, 2);
			}
			DD_BridgeLog(FStringf("doors: open %llu: %s", (unsigned long long)a.id, door ? "door found" : "no such door").GetChars());
		}
		else
		{
			AActor *record = FindRecord(Level, "DFAction", a.id);
			VMValue params[] = { record };
			if (record) CallInt("DFActionRules", "AnswerAccepted", params, 1, false);
			DD_BridgeLog(FStringf("actions: record %llu answer applied: %s", (unsigned long long)a.id, record ? "yes" : "no such record").GetChars());
		}
	}
}

// [Doomerfall] dd_treadmill.cpp TickTownDoors: may the player go in through this building door (DFB_DOOR_BUILDING id)?
// Asks Daggerfall once per door; -1 while waiting (or the minigame runs), 0 when Daggerfall keeps it shut, 1 to enter.
int DD_DoorsBuildingLet(uint64_t id)
{
	if (id == buildingAsked)
	{
		if (buildingToken != 0) return -1;
		if (buildingAnswer < 0 && gametic - buildingAskedTic > 3 * TICRATE)
		{
			DD_BridgeLog(FStringf("doors: building %llu: no answer from Daggerfall; the door stays shut", (unsigned long long)id).GetChars());
			return 0;
		}
		return buildingAnswer;
	}
	buildingAsked = id;
	buildingAskedTic = gametic;
	buildingAnswer = -1;
	buildingToken = 0;
	dfb_door d{};
	d.kind = DFB_DOOR_BUILDING;
	d.id = id;
	dfb_event e{};
	e.kind = DFB_KIND_DOOR_USE;
	e.tic = gametic;
	memcpy(e.payload, &d, sizeof(d));
	if (!DD_BridgeSendEvent(e)) buildingAnswer = 1;	// no Daggerfall: Doom's own rules, which have no building locks
	DD_BridgeLog(FStringf("doors: building %llu asked", (unsigned long long)id).GetChars());
	return buildingAnswer;
}

// The door was entered, given up on, or kept shut: the next Use asks again.
void DD_DoorsBuildingForget()
{
	buildingAsked = 0;
	buildingAnswer = -1;
	buildingToken = 0;
}
