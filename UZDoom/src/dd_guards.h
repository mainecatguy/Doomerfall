#pragma once
// [Doomerfall] Guard bots: UZDoom bots that Daggerfall's guard spawns create (dd_guards.cpp). The bot code checks
// this to hunt players with them. Only Doomerfall sets the guard tag or queues passive guards, so stock games never see
// a guard bot.

#include <cstdint>

class AActor;
class FCajunMaster;
class DBot;

inline bool DD_IsGuardId(uint64_t id) { return (id >> 61) == 4u; }	// DFB_GUARD_TAG
bool DD_IsPassiveGuardBot(const AActor *mo);	// a passive guard bot (a passive Daggerfall marker), provoked or not
bool DD_PassiveGuardHolds(const AActor *mo);	// a passive guard bot not yet provoked: it leaves the player alone and fights only monsters
bool DD_PassiveGuardThinks(DBot *bot);	// false while a holding passive guard has nothing to fight
bool DD_SamePassiveTeam(const AActor *a, const AActor *b);	// both passive guard bots of one Daggerfall team
uint64_t DD_PassiveGuardStealId(const AActor *mo);	// nonzero when crouching Use on it pickpockets it
AActor *DD_PassiveGuardEnemy(AActor *guard, AActor *playerFound);	// the enemy a guard bot's search settles on
#define DD_IsGuardBot(mo) ((mo) != nullptr && (DD_IsGuardId((mo)->ddRecordId) || DD_IsPassiveGuardBot(mo)))

void DD_GuardsLeaveLevel(FCajunMaster &bots);
class FLevelLocals;
class FSerializer;
// A save keeps each living guard bot (place, health, provoked or not); a load spawns them again (p_saveg.cpp).
void DD_GuardsSerialize(FLevelLocals *Level, FSerializer &arc);
// A passive fixed enemy's marker (dd_monsters.cpp): a passive guard bot spawns there at the next frame. markerFlags are
// the marker's arg3 flags (EnemyRoster.MarkerRecord).
void DD_QueuePassiveGuard(uint64_t id, double x, double y, int mobile, int markerFlags);
void DD_PassiveGuardJump(AActor *mo, uint32_t &buttons);	// a passive guard jumps about while it fights
