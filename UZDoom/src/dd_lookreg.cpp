// [Doomerfall] The actors the look label and the use key can pick (dd_items.cpp ItemInView, ContainerOnRay,
// dd_info.cpp Pick). A level holds thousands of corpses, gibs and puffs that none of them can pick, so each level keeps
// the ones that can be picked, in spawn order (the order the thinker walk gave, which breaks ties).
//
// The list is exact when it is rebuilt (one walk over the thinkers, by each actor's flags at that moment) and kept
// current in between by the spawn, destroy and revive hooks. Flags and health can change without a hook (a script
// sets SPECIAL or ISMONSTER, or health), and actors restored from a save never pass the spawn hook, so the list is
// rebuilt from the thinkers every RebuildTics, when it was never built or the clock went backwards (a new or reloaded
// level), and whenever a caller asks for a fresh one (the use key and Info). The label can therefore lag a script's
// flag change by up to RebuildTics (one second); a press never does.
#include <unordered_map>
#include "dd_lookreg.h"
#include "actor.h"
#include "doomstat.h"
#include "g_levellocals.h"
#include "info.h"

namespace
{
constexpr int RebuildTics = 35;

struct Registry
{
	std::vector<AActor *> actors;
	size_t gaps = 0;
	int builtAt = -1;
};

// Never destroyed: actors can still unregister during static destruction at exit, in any order.
auto &registries = *new std::unordered_map<FLevelLocals *, Registry>;

// By class, which is fixed: Daggerfall's piles, containers and NPCs, and anything Inventory (items, Doom guns and ammo).
bool PickableClass(PClass *cls)
{
	static std::unordered_map<PClass *, bool> known;
	auto it = known.find(cls);
	if (it != known.end()) return it->second;
	static const FName names[] = { "DoomerfallWorldItem", "DoomerfallWorldContainer", "DFNpc", "DFDungeonNpc", "DFTownsperson" };
	bool pickable = cls->IsDescendantOf(NAME_Inventory);
	for (const FName &n : names) pickable |= cls->TypeName == n;
	known[cls] = pickable;
	return pickable;
}

// What the picks can ever choose, by the actor's flags now. A dead monster is out until it lives again.
bool Wanted(AActor *mo)
{
	return PickableClass(mo->GetClass()) || ((mo->flags3 & MF3_ISMONSTER) && mo->health > 0) || (mo->flags & MF_SPECIAL);
}

void Rebuild(FLevelLocals *level, Registry &r)
{
	for (AActor *mo : r.actors)
		if (mo) { mo->ddLookSlot = -1; mo->ddLookLevel = nullptr; }
	r.actors.clear();
	r.gaps = 0;
	TThinkerIterator<AActor> it(level);
	while (AActor *mo = it.Next())
	{
		if (!Wanted(mo)) continue;
		if (mo->ddLookLevel && mo->ddLookLevel != level) DD_LookUnregister(mo);	// Travelled in from another level.
		mo->ddLookLevel = level;
		mo->ddLookSlot = int(r.actors.size());
		r.actors.push_back(mo);
	}
	r.builtAt = gametic;
}
}

void DD_LookRegister(AActor *mo)
{
	if (!mo->Level || !Wanted(mo)) return;
	if (mo->ddLookSlot >= 0)
	{
		if (mo->ddLookLevel == mo->Level) return;
		DD_LookUnregister(mo);	// Travelled: leave the old level's list first.
	}
	Registry &r = registries[mo->Level];
	mo->ddLookLevel = mo->Level;
	mo->ddLookSlot = int(r.actors.size());
	r.actors.push_back(mo);
}

void DD_LookUnregister(AActor *mo)
{
	if (mo->ddLookSlot < 0) return;
	// By the level that holds the slot, not mo->Level: that can be null or another level by now.
	auto it = registries.find(mo->ddLookLevel);
	if (it != registries.end())
	{
		Registry &r = it->second;
		if (size_t(mo->ddLookSlot) < r.actors.size() && r.actors[mo->ddLookSlot] == mo)
		{
			r.actors[mo->ddLookSlot] = nullptr;
			r.gaps++;
		}
	}
	mo->ddLookSlot = -1;
	mo->ddLookLevel = nullptr;	// Never shrinks the list here: a caller may be walking it.
}

const std::vector<AActor *> &DD_LookCandidates(FLevelLocals *level, bool fresh)
{
	Registry &r = registries[level];
	if (fresh || r.builtAt < 0 || gametic < r.builtAt || gametic - r.builtAt >= RebuildTics) Rebuild(level, r);
	else if (r.gaps > 16 && r.gaps * 4 > r.actors.size())
	{
		size_t out = 0;
		for (AActor *mo : r.actors)
			if (mo) { mo->ddLookSlot = int(out); r.actors[out++] = mo; }
		r.actors.resize(out);
		r.gaps = 0;
	}
	return r.actors;
}

// The level is being freed: its list goes, and any actor still in it (one that travelled out) forgets it.
void DD_LookLevelGone(FLevelLocals *level)
{
	auto it = registries.find(level);
	if (it == registries.end()) return;
	for (AActor *mo : it->second.actors)
		if (mo && mo->ddLookLevel == level) { mo->ddLookSlot = -1; mo->ddLookLevel = nullptr; }
	registries.erase(it);
}
