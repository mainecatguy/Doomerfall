#pragma once
// [Doomerfall] The actors the look label and the use key can pick (dd_lookreg.cpp), so they do not walk every actor.
#include <vector>

class AActor;
struct FLevelLocals;

void DD_LookRegister(AActor *mo);	// Just spawned (or revived; a second call does nothing): kept when it is a pile, container, NPC, townsperson, monster or Inventory item.
void DD_LookUnregister(AActor *mo);	// Being destroyed.
void DD_LookLevelGone(FLevelLocals *level);	// The level is unloaded (ClearLevelData): drop its list.
// Spawn order, with null gaps. Everything the old walk over all thinkers could pick is in it.
// `fresh` rebuilds first from the thinkers (the use key and Info); otherwise a list up to a second old may be returned.
const std::vector<AActor *> &DD_LookCandidates(FLevelLocals *level, bool fresh = false);
