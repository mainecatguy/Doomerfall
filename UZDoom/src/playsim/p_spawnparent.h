#pragma once
// [spawn parent] Which actor spawned which (p_spawnparent.cpp), so a mod can pass data from a projectile to exactly the
// things it spawns (its explosion, fragments, and their own spawns), with no guessing from distance or timing.

class AActor;

// The actor whose state action, PostBeginPlay or death is running: what it spawns names it as the parent. Null inside
// damage processing and blood spawning (FSpawnParentScope(nullptr)), so blood and things spawned on a hit are nobody's.
extern AActor *P_SpawnParent;

struct FSpawnParentScope
{
	AActor *prev;
	explicit FSpawnParentScope(AActor *mo) : prev(P_SpawnParent) { P_SpawnParent = mo; }
	~FSpawnParentScope() { P_SpawnParent = prev; }
	FSpawnParentScope(const FSpawnParentScope &) = delete;
	FSpawnParentScope &operator=(const FSpawnParentScope &) = delete;
};

void P_RecordSpawnParent(AActor *mo);	// Just spawned: remember P_SpawnParent as its parent (SpawnParentSerial).
