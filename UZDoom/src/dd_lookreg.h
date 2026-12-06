#pragma once
// [Doomerfall] The actors the look label and the use key can pick (dd_lookreg.cpp), so they do not walk every actor.
#include <vector>

class AActor;
struct FLevelLocals;

void DD_LookRegister(AActor *mo);	// Just spawned (or revived; a second call does nothing): kept when it is a pile, container, NPC, townsperson, monster or Inventory item.
void DD_LookUnregister(AActor *mo);	// Being destroyed.
// Spawn order, with null gaps. Everything the old walk over all thinkers could pick is in it.
const std::vector<AActor *> &DD_LookCandidates(FLevelLocals *level);
