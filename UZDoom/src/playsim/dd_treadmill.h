// [Doomerfall] Overworld terrain treadmill. Inactive unless the current map
// is DDOVER01 and a loaded file provides the DDWORLD terrain lump.
#pragma once

#include <cstddef>
#include <cstdint>
#include <vector>

struct FLevelLocals;
struct level_info_t;
class AActor;
class FSerializer;
namespace FileSys { class FileReader; }

extern bool DDTreadmill_Active;
bool DDTreadmill_OnDaggerfallMap();	// A generated Daggerfall map (overworld, town, building or dungeon) is running.

void DDTreadmill_BeginMap(FLevelLocals *Level);
void DDTreadmill_Tick(FLevelLocals *Level);
bool DDTreadmill_MeshOffset(double &x, double &y, double &z);
// [Doomerfall] Distant terrain view. Doom x = globalTileX * 192 + offX (y likewise), Doom z = height + offZ.
// [x0, x1) x [y0, y1) are the global tiles the running map draws itself. False off Daggerfall exteriors.
// [mx0, mx1) x [my0, my1) are the tiles a distant town's mesh draws the ground of, empty when none is drawn.
struct DDHorizonFrame { double offX, offY, offZ; int x0, x1, y0, y1; int mx0 = 0, mx1 = 0, my0 = 0, my1 = 0; };
bool DDTreadmill_HorizonFrame(DDHorizonFrame &f);
float DDTreadmill_HorizonHeight(int gx, int gy);	// Doom height in the overworld's frame at a global tile vertex.
bool DDTreadmill_HorizonWater(float height);	// The height (as above) is at ocean level.
// The ground texture of a global tile's map pixel in its climate and the current season: water, or the grass record
// (snow in winter). -1 when the texture is missing.
int DDTreadmill_HorizonGround(int gx, int gy, bool water);
// Distant nature flats (dd_nature.cpp's layout) of one map pixel as render data: tile corner, Doom units below the
// ground, texture index and sprite scale. Appends nothing when nature is off or its data is missing.
struct DDHorizonFlat { int gx, gy; float sink; int texture; float sx, sy; };
void DDTreadmill_HorizonFlats(int px, int north, std::vector<DDHorizonFlat> &out);
bool DDTreadmill_HorizonMapHasFlat(int gx, int gy);	// The running map spawns this tile corner's flat as an actor.
enum DDPlayerArea { DD_AREA_NONE, DD_AREA_EXTERIOR, DD_AREA_INTERIOR, DD_AREA_DUNGEON };	// Same values as the bridge's DFB_WORLD_*.
DDPlayerArea DDTreadmill_PlayerWorld(double &x, double &y, double &z, double &yawDegrees);	// Position is Daggerfall world units, set only for DD_AREA_EXTERIOR.
bool DDTreadmill_WorldToLocal(double x, double y, double &doomX, double &doomY);	// Outdoors only: Daggerfall world units to Doom.
// [Doomerfall] Outdoor grid packs (dd_monsters.cpp).
bool DDTreadmill_OutdoorSpotLive(double x, double y);	// A Daggerfall world spot is on the running exterior map, its chunk built.
bool DDTreadmill_HasRow(uint64_t id);	// The world table keeps this id (changed, dead, or gone).
bool DDTreadmill_RowDead(uint64_t id);	// The world table keeps this id as a corpse or gone.
int DDTreadmill_RestoreMonsterRowAt(uint64_t id, double x, double y, double z);	// Moves a kept living monster's row to a Doom spot of the running map and restores it there if live and not already here: 1 if restored.
void DDTreadmill_ParkMonster(AActor *mo);	// Removes it from the map as leaving the window would (a row if it changed).
int DDTreadmill_SpaceExits(double *xyznxny, int max);	// [Doomerfall] QA bot: the current building's or dungeon's exits, x y z nx ny each.
int DDTreadmill_TownDoors(double *out, int max);	// [Doomerfall] QA bot: the town map's location doors, x y z nx ny kind target each.
bool DDTreadmill_PlayerSpace(double &x, double &y, double &z, double &yawDegrees, int &target);	// Inside a building or dungeon: position in its own Daggerfall units. False between maps.
bool DDTreadmill_RequestTravel(double x, double y, double yawDegrees);	// Daggerfall world units. Moves the player on the next tic.
bool DDTreadmill_DoorInReach(AActor *pmo, double reach, int &kind, int &index, double &worldX, double &worldY);	// The look label: the location door or exit Use would take now.
struct DDAreaExit { double x, y, z, nx, ny; };	// Doom units: the exit's bottom centre, and its normal (pointing into the room).
void DDTreadmill_AreaExits(std::vector<DDAreaExit> &out);	// The exits of the building or dungeon being played. Empty elsewhere.
void DDTreadmill_PressDoor();	// Daggerfall's Info on a door also enters: one press of Use on a location door, on the next tic.
void DDTreadmill_RequestDungeon(int mapId, const double *start = nullptr);	// Doomerfall New Game: enters this dungeon through the current town's door on the next tic. start (x, y, z, yaw in Daggerfall space units and Doom degrees) replaces the map start.
void DDTreadmill_RequestBuilding(double doorX, double doorY, double tolerance, const double *start, bool giveUp = false);	// Doomerfall plain load: enters the building whose town door is nearest this world point (within tolerance), landing at start (as RequestDungeon), or at the door's own landing when start is null. giveUp (quest moves): drop the request at once if the interior failed to convert or cannot be entered.
bool DDTreadmill_RequestPending();	// [Doomerfall] A travel, dungeon or building request has not been taken up yet.
bool DDTreadmill_CurrentDoor(int &action, double &x, double &y, int &target);	// After a load: which side of which door the player is on. False off Daggerfall maps.
void DD_BridgeTransition(int action, double x, double y, int target);	// Tells Daggerfall about a door. Does nothing without a bridge session.

// Generated locations. All of these return false or null unless the map name is DDT<5 digits> and the runtime package is loaded.
level_info_t *DDTreadmill_FindLevelInfo(const char *mapname);
bool DDTreadmill_OpenTownMap(const char *mapname, FileSys::FileReader &reader);
bool DDTreadmill_MapChecksum(const char *mapname, uint8_t md5[16]);	// The checksum a save made on mapname now would record. False if it cannot be opened.
bool DDTreadmill_MapMesh(const char *mapname, const uint8_t *&data, size_t &size, int &key);
bool DDTreadmill_LodMesh(const uint8_t *&data, size_t &size, int &key);
bool DDTreadmill_RuntimeTowns();
level_info_t *DDTreadmill_LevelInfoAt(unsigned index);	// Null past the end. Empty unless a generated location was used.
bool DDTreadmill_HandoffPending();	// True during a stitched map change. Its autosave runs before the first frame, not a tic later.
bool DDTreadmill_OnTownMap();	// True outdoors on a town's own map (not the overworld, not a building or dungeon), outside a map change.

// The world table has a tombstone for this Daggerfall monster id: it vanished (its corpse was destroyed), so its
// placement must not bring it back. Kept in the save with the table.
bool DDTreadmill_MonsterGone(uint64_t id);
void DDTreadmill_NoteDeath(AActor *mo);	// Where a Daggerfall monster died, for its tombstone if its corpse is destroyed.
void DDTreadmill_ForgetMonster(uint64_t id);	// A quest removed it alive: drop its row, so no tombstone is left.

void DDTreadmill_Serialize(FLevelLocals *Level, FSerializer &arc);
void DDTreadmill_PrepareSectorSave(FLevelLocals *Level);	// before sectors are written: skip the terrain the treadmill rebuilds
void DDTreadmill_FrameEnd();
void DDTreadmill_UploadBegin();
void DDTreadmill_UploadEnd();

struct DDTreadmillUploadScope
{
	bool timed;
	DDTreadmillUploadScope() : timed(DDTreadmill_Active) { if (timed) DDTreadmill_UploadBegin(); }
	~DDTreadmillUploadScope() { if (timed) DDTreadmill_UploadEnd(); }
};
