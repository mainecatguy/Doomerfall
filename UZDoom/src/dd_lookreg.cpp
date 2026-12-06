// [Doomerfall] The actors the look label and the use key can pick (dd_items.cpp ItemInView, ContainerOnRay,
// dd_info.cpp Pick). A level holds thousands of corpses, gibs and puffs that none of them can pick, so each level keeps
// the ones that can be picked, in spawn order (the order the thinker walk gave, which breaks ties).
#include <unordered_map>
#include <unordered_set>
#include "dd_lookreg.h"
#include "actor.h"
#include "g_levellocals.h"
#include "info.h"

namespace
{
struct Registry
{
	std::vector<AActor *> actors;
	size_t gaps = 0;
};

std::unordered_map<FLevelLocals *, Registry> registries;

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
}

void DD_LookRegister(AActor *mo)
{
	// Flags can differ from the class's, so a monster or a special actor counts by its own flags.
	if (mo->ddLookSlot >= 0 || !mo->Level || !(PickableClass(mo->GetClass()) || (mo->flags3 & MF3_ISMONSTER) || (mo->flags & MF_SPECIAL))) return;
	Registry &r = registries[mo->Level];
	mo->ddLookSlot = int(r.actors.size());
	r.actors.push_back(mo);
}

void DD_LookUnregister(AActor *mo)
{
	if (mo->ddLookSlot < 0 || !mo->Level) return;
	auto it = registries.find(mo->Level);
	if (it == registries.end()) return;
	Registry &r = it->second;
	if (size_t(mo->ddLookSlot) < r.actors.size() && r.actors[mo->ddLookSlot] == mo)
	{
		r.actors[mo->ddLookSlot] = nullptr;
		r.gaps++;
	}
	mo->ddLookSlot = -1;	// Never shrinks the list here: a caller may be walking it.
}

const std::vector<AActor *> &DD_LookCandidates(FLevelLocals *level)
{
	Registry &r = registries[level];
	if (r.gaps > 16 && r.gaps * 4 > r.actors.size())
	{
		size_t out = 0;
		for (AActor *mo : r.actors)
			if (mo) { mo->ddLookSlot = int(out); r.actors[out++] = mo; }
		r.actors.resize(out);
		r.gaps = 0;
	}
	return r.actors;
}
