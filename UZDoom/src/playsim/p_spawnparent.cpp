// [spawn parent] Which actor spawned which, for scripts that pass data down a spawn chain (Actor.GetSpawnParentSerial,
// Actor.GetSpawnSerial).
//
// When an actor is spawned, its parent is the actor whose state action, PostBeginPlay or death is running
// (P_SpawnParent, set by FSpawnParentScope in FState::CallAction, AActor::CallPostBeginPlay and AActor::CallDie). Nothing
// else counts: not the actor whose Tick is running (blood a missile sheds as it moves is not its child), and nobody
// inside damage processing or blood spawning (P_DamageMobj, DoDamageMobj, P_SpawnBlood, P_BloodSplatter*,
// P_RipperBlood, P_TraceBleed set it to null), so things spawned on a hit, such as an event handler's splash, have no
// parent; a victim's death inside the damage sets it again to the victim. A missile that explodes is in its death
// state's actions, so what it spawns there names it. A weapon's state actions run with the player's body as self, so
// a weapon's shots name the player.
//
// The new actor records the parent's spawn serial in SpawnParentSerial. Serials are handed out lazily (to actors that
// spawn something, or when a script asks) from a counter that never repeats in a run, so a script can still match a
// child to a parent that has since been destroyed. Neither field is saved: a game loaded from a save hands out new
// serials, so a script should read SpawnParentSerial in the tic the actor is spawned (WorldThingSpawned).
// Recording costs one compare per spawn and changes nothing in play.

#include "actor.h"
#include "p_spawnparent.h"
#include "vm.h"

AActor *P_SpawnParent;

namespace
{
	uint32_t nextSerial;

	uint32_t SerialOf(AActor *mo)
	{
		if (!mo->SpawnSerial)
		{
			if (++nextSerial == 0) nextSerial = 1;
			mo->SpawnSerial = nextSerial;
		}
		return mo->SpawnSerial;
	}
}

void P_RecordSpawnParent(AActor *mo)
{
	AActor *from = P_SpawnParent;
	if (from && from != mo && !(from->ObjectFlags & OF_EuthanizeMe)) mo->SpawnParentSerial = SerialOf(from);
}

// The spawn serial of the actor that spawned this one, or 0 when none (spawned by the map, a script, the level, or
// inside damage processing).
DEFINE_ACTION_FUNCTION(AActor, GetSpawnParentSerial)
{
	PARAM_SELF_PROLOGUE(AActor);
	ACTION_RETURN_INT(int(self->SpawnParentSerial));
}

// This actor's spawn serial, handed out now if it has none, so a script can file data under the serial this actor's
// children will name before it spawns any of them.
DEFINE_ACTION_FUNCTION(AActor, GetSpawnSerial)
{
	PARAM_SELF_PROLOGUE(AActor);
	ACTION_RETURN_INT(int(SerialOf(self)));
}
