// [Doomerfall] Spells on enemies (goal magic 6, DoomerfallCrowd.zs): how a placed monster takes them. The encounter
// placer records each placement whose planned role is a titan (every member immune) or that is a quest's foe (its
// leader immune; EncounterLeaders.zs SpellRank). A pack's leader (member 0) gets half the seconds. Stock actors carry no
// Daggerfall id, so they are always 0 and plain Doom is unchanged.

#include <cstdint>
#include <unordered_map>

#include "../../bridge/doomerfall_bridge.h"
#include "actor.h"

namespace
{
constexpr uint64_t PlacementMask = (uint64_t(1) << (DFB_MONSTER_TAG_SHIFT - DFB_MONSTER_MEMBER_BITS)) - 1;
constexpr uint64_t MemberMask = (uint64_t(1) << DFB_MONSTER_MEMBER_BITS) - 1;
std::unordered_map<uint64_t, int> kinds;	// placement -> 2 titan, 3 quest foe

uint64_t PlacementOf(uint64_t id) { return (id >> DFB_MONSTER_MEMBER_BITS) & PlacementMask; }
}

void DD_SpellRankSet(uint64_t memberId, int kind)
{
	if (kind == 2 || kind == 3) kinds[PlacementOf(memberId)] = kind;
	else kinds.erase(PlacementOf(memberId));
}

int DD_SpellRank(AActor *mo)
{
	if (!mo) return 0;
	const uint64_t id = mo->ddRecordId ? mo->ddRecordId : mo->ddHandoffId;
	if ((id >> DFB_MONSTER_TAG_SHIFT) != DFB_MONSTER_TAG) return 0;
	const bool leader = (id & MemberMask) == 0;
	auto it = kinds.find(PlacementOf(id));
	if (it != kinds.end() && (it->second == 2 || leader)) return 2;
	return leader ? 1 : 0;
}
