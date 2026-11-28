#pragma once
// [Doomerfall] Guard bots: UZDoom bots that Daggerfall's guard spawns create (dd_guards.cpp). The bot code checks
// this to hunt players with them. Only Doomerfall sets the guard tag or queues passive guards, so stock games never see
// a guard bot.

#include <cstdint>

class AActor;
class FCajunMaster;

inline bool DD_IsGuardId(uint64_t id) { return (id >> 61) == 4u; }	// DFB_GUARD_TAG
bool DD_IsPassiveGuardBot(const AActor *mo);	// a passive guard bot (a passive Daggerfall marker), provoked or not
bool DD_PassiveGuardHolds(const AActor *mo);	// a passive guard bot not yet provoked: it holds its post and targets no one
#define DD_IsGuardBot(mo) ((mo) != nullptr && (DD_IsGuardId((mo)->ddRecordId) || DD_IsPassiveGuardBot(mo)))

void DD_GuardsLeaveLevel(FCajunMaster &bots);
// A passive fixed enemy's marker (dd_monsters.cpp): a passive guard bot spawns there at the next frame. markerFlags are
// the marker's arg3 flags (EnemyRoster.MarkerRecord).
void DD_QueuePassiveGuard(uint64_t id, double x, double y, int mobile, int markerFlags);
void DD_PassiveGuardJump(AActor *mo, uint32_t &buttons);	// a provoked passive guard jumps about while it fights
