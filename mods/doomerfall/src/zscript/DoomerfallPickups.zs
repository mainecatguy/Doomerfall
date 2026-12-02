// Health and cheap ammo that the dungeon converter places in generated Daggerfall maps (PickupExport.cs).
// Each marker becomes one concrete item when the map loads: the DRLA version when DRLA is loaded, else the stock one.
// The concrete class is spawned directly, so DRLA's random spawners (its Clip spawner can give a pistol) never roll,
// and the item exists before the treadmill sorts a revisited space's items (dd_treadmill.cpp StartTown).
// Only generated maps place these editor numbers (MAPINFO.txt).
class DoomerfallPickupMarker : Actor abstract
{
	meta String drlaClass, stockClass;
	property Items: drlaClass, stockClass;

	Default
	{
		+NOBLOCKMAP
		+NOGRAVITY
		+NOINTERACTION
		+NOTONAUTOMAP
		RenderStyle "None";
	}

	override void BeginPlay()
	{
		Super.BeginPlay();
		class<Actor> cls = drlaClass;
		if (cls == null) cls = stockClass;
		if (cls != null) Spawn(cls, Pos, NO_REPLACE);
	}

	States
	{
	Spawn:
		TNT1 A 0;
		Stop;
	}
}

class DoomerfallPickupStimpack : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "RLStimpack", "Stimpack"; } }
class DoomerfallPickupClip : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "RLClip", "Clip"; } }
class DoomerfallPickupShells : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "RLShell", "Shell"; } }
class DoomerfallPickupRockets : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "RLRocketAmmo", "RocketAmmo"; } }
class DoomerfallPickupCells : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "RLCell", "Cell"; } }
// Powerups. DRLA replaces the stock ones with spot spawners that also roll a supply crate, so the concrete class is used.
class DoomerfallPickupBerserk : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "RLBerserk", "Berserk"; } }
class DoomerfallPickupBlur : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "RLBlurSphere", "BlurSphere"; } }
class DoomerfallPickupVisor : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "RLInfrared", "Infrared"; } }
class DoomerfallPickupSoulsphere : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "RLSoulsphere", "Soulsphere"; } }
class DoomerfallPickupMegasphere : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "RLMegasphere", "Megasphere"; } }
class DoomerfallPickupInvulnerability : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "RLInvulnerabilitySphere", "InvulnerabilitySphere"; } }
// DRLA X gizmo kits (DoomerfallGizmos.zs in doomerfall-drla.pk3, which bridged games load with DRLA and DRLA X). Without
// them the spot holds a stimpack, so stock Doom never sees a missing class.
class DoomerfallPickupFabricator : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "DoomerfallGizmoFabricator", "Stimpack"; } }
class DoomerfallPickupReviser : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "DoomerfallGizmoReviser", "Stimpack"; } }
class DoomerfallPickupExtractor : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "DoomerfallGizmoExtractor", "Stimpack"; } }
class DoomerfallPickupTome : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "DoomerfallGizmoTome", "Stimpack"; } }
class DoomerfallPickupShrine : DoomerfallPickupMarker { Default { DoomerfallPickupMarker.Items "DoomerfallGizmoShrine", "Stimpack"; } }

// Dungeon loot (maploot 02, tools/dungeon_converter/LootExport.cs): guns, weapon mod packs, backpacks, skulls and DRLA X
// items. arg0 names the item in DoomerfallLootTable (generated in the converter's order). The DRLA class when DRLA is
// loaded, else the stock one; an item with neither (a DRLA X item without DRLA X) places nothing.
class DoomerfallLoot : Actor
{
	Default
	{
		+NOBLOCKMAP
		+NOGRAVITY
		+NOINTERACTION
		+NOTONAUTOMAP
		RenderStyle "None";
	}

	override void BeginPlay()
	{
		Super.BeginPlay();
		class<Actor> cls = DoomerfallLootTable.Drla(args[0]);
		if (cls == null) cls = DoomerfallLootTable.Stock(args[0]);
		if (cls != null) Spawn(cls, Pos, NO_REPLACE);
	}

	States
	{
	Spawn:
		TNT1 A 0;
		Stop;
	}
}
