// [Doomerfall] Calmed quest foes ('restrain foe', owner 2026-12-02, card "Quests full 3"). Daggerfall owns the calm
// (Foe.IsRestrained, in its quest save) and tells Doom which packs are calm (DFB_KIND_FOE_CALM), again with every
// monster list and outdoor pack. Every living member of a calm pack, including members spawned later, gets the mod's
// DoomerfallCalm item (zscript/DoomerfallCalm.zs), which stands it still with its AI off, labels it and lets only the
// player's punch hurt it. A pack Daggerfall no longer calls calm ('unrestrain foe') is released.
// Nothing here runs without a bridge session that sends DFB_KIND_FOE_CALM.

#include <algorithm>
#include <cinttypes>
#include <cstring>
#include <map>
#include <string>
#include <vector>

#include "../../bridge/doomerfall_bridge.h"
#include "actor.h"
#include "g_levellocals.h"
#include "vm.h"
#include "playsim/dd_log.h"

namespace
{
constexpr int CheckTics = 5;	// how often new members of a calm pack are looked for
constexpr uint64_t PlacementMask = (uint64_t(1) << (DFB_MONSTER_TAG_SHIFT - DFB_MONSTER_MEMBER_BITS)) - 1;

std::map<uint64_t, FString> calmed;		// placement -> Daggerfall's enemy name
std::vector<uint64_t> released;			// placements to release on the next tick

bool IsMonsterId(uint64_t id) { return (id >> DFB_MONSTER_TAG_SHIFT) == DFB_MONSTER_TAG; }
uint64_t PlacementOf(uint64_t id) { return (id >> DFB_MONSTER_MEMBER_BITS) & PlacementMask; }

VMFunction *Find(const char *name)
{
	VMFunction *f = nullptr;
	PClass::FindFunction(&f, "DoomerfallCalm", name);
	return f;
}
}

// Daggerfall's DFB_KIND_FOE_CALM. True when the event was one.
bool DD_CalmEvent(const dfb_event &e)
{
	if (e.kind != DFB_KIND_FOE_CALM) return false;
	dfb_foe_calm c;
	memcpy(&c, e.payload, sizeof(c));
	if (!IsMonsterId(c.id)) return true;
	const uint64_t placement = PlacementOf(c.id);
	if (c.calm)
	{
		size_t n = 0;
		while (n < sizeof(c.name) && c.name[n]) n++;
		calmed[placement] = FString(c.name, n);
	}
	else
	{
		calmed.erase(placement);
		released.push_back(placement);	// also members a loaded Doom save restored still holding the item
	}
	DD_DebugPrintf("DDCALM %016" PRIx64 " %s\n", c.id, c.calm ? "calm" : "released");
	return true;
}

// Whether mo belongs to a pack Daggerfall calls calm. A calmed foe is not hostile, so it does not stop rest
// (Daggerfall's own rule: a non-hostile enemy does not count; GameManager.AreEnemiesNearby).
bool DD_CalmHolds(AActor *mo)
{
	if (calmed.empty()) return false;
	const uint64_t own = mo->ddRecordId ? mo->ddRecordId : mo->ddHandoffId;
	return IsMonsterId(own) && calmed.count(PlacementOf(own));
}

// A load replaced every actor. Daggerfall tells Doom every calm pack again with its lists.
void DD_CalmResync()
{
	calmed.clear();
	released.clear();
}

// From the playsim tick (DD_MonstersTick).
void DD_CalmTick(FLevelLocals *Level)
{
	if ((calmed.empty() && released.empty()) || Level->maptime % CheckTics != 0) return;
	static VMFunction *apply = Find("Apply"), *release = Find("Release");
	if (!apply || !release) return;
	auto it = Level->GetThinkerIterator<AActor>();
	while (AActor *mo = it.Next())
	{
		const uint64_t own = mo->ddRecordId ? mo->ddRecordId : mo->ddHandoffId;
		if (!IsMonsterId(own) || mo->health <= 0) continue;
		const uint64_t placement = PlacementOf(own);
		auto calm = calmed.find(placement);
		if (calm != calmed.end())
		{
			VMValue params[] = { mo, &calm->second };
			VMCall(apply, params, 2, nullptr, 0);
		}
		else if (!released.empty() && std::find(released.begin(), released.end(), placement) != released.end())
		{
			VMValue params[] = { mo };
			VMCall(release, params, 1, nullptr, 0);
		}
	}
	released.clear();
}
