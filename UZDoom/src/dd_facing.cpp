// [Doomerfall] A placed monster faces its nearest doorway (owner, 2026-12-10, card facing 01), with a spread of its own,
// all fixed by its id. Doorways are the converted dungeon's hinged doors (the DFDOORS lump, door_objects.zs), so this
// runs only in a dungeon converted during play. The nearest door on about the monster's floor, within reach and not
// behind a wall, wins; with none, the monster keeps the facing SpawnMook already gave it (one of 8 directions from its id).

#include <algorithm>
#include <cinttypes>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <vector>

#include "actor.h"
#include "dd_lootrng.h"
#include "filesystem.h"
#include "g_levellocals.h"
#include "p_trace.h"
#include "playsim/dd_log.h"

bool DDTreadmill_RuntimeLump(const char *mapname, const char *name, FString *out); // dd_treadmill.cpp

namespace
{
constexpr double Reach = 768;		// about 24 m: farther doors are not "nearby"
constexpr double FloorBand = 128;	// a door more than this above or below is on another floor
constexpr double TooClose = 24;		// standing in the doorway itself gives no direction
constexpr double Slack = 48;		// a trace may stop this short of the door (its own sight-blocking slab)
constexpr int Spread = 30;			// degrees either side of the doorway
constexpr int Tries = 4;			// nearest doors tested for a clear line

FString cachedBody;
std::vector<DVector3> doorways;	// the middle of each door's panel when closed, at its foot

const std::vector<DVector3> &Doorways(FLevelLocals *Level)
{
	// As door_objects.zs DFDungeonData.Read: the runtime dungeon's cache, else a packaged converted MAP01's doors pk3.
	FString body;
	if (!DDTreadmill_RuntimeLump(Level->MapName.GetChars(), "DFDOORS", &body))
	{
		body = "";
		const int lump = stricmp(Level->MapName.GetChars(), "MAP01") == 0 && fileSystem.CheckNumForName("DFPOINTS") >= 0
			? fileSystem.CheckNumForFullName("DFDOORS") : -1;
		if (lump >= 0)
		{
			auto data = fileSystem.ReadFile(lump);
			body = FString((const char *)data.data(), data.size());
		}
	}
	if (body.Compare(cachedBody) == 0) return doorways;
	cachedBody = body;
	doorways.clear();
	// One door per line: slot pivotX pivotY pivotZ closedAngle x0 x1 y0 y1 z0 z1 ... (DoorExport.cs)
	const char *p = body.GetChars();
	while (p && *p)
	{
		const char *end = strchr(p, '\n');
		char slot[64];
		double px, py, pz, angle, x0, x1, y0, y1, z0, z1;
		if (sscanf(p, "%63s %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf", slot, &px, &py, &pz, &angle, &x0, &x1, &y0, &y1, &z0, &z1) == 11)
		{
			// DFDoor.ToWorld of the panel's middle at the closed angle.
			const double cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, c = cos(angle * M_PI / 180), s = sin(angle * M_PI / 180);
			doorways.push_back(DVector3(px + cx * c - cy * s, py + cx * s + cy * c, pz + z0));
		}
		p = end ? end + 1 : nullptr;
	}
	return doorways;
}

// Whether a line from the monster's middle reaches the doorway without a wall, floor or ceiling in between.
bool Reaches(AActor *mo, const DVector3 &door)
{
	const double rise = std::min(mo->Height / 2, 28.);
	const DVector3 from = mo->Pos().plusZ(rise), to = door.plusZ(rise);
	DVector3 dir = to - from;
	const double len = dir.Length();
	if (len <= 0) return false;
	dir /= len;
	FTraceResults res;
	if (!Trace(from, mo->Sector, dir, len, 0, ML_BLOCKEVERYTHING | ML_BLOCKSIGHT, mo, res)) return true;
	return res.Distance >= len - Slack;
}
}

void DD_FaceNearestDoorway(FLevelLocals *Level, AActor *mo, uint64_t id)
{
	if (!Level || !mo || !mo->Sector) return;
	const std::vector<DVector3> &all = Doorways(Level);
	if (all.empty()) return;
	std::vector<std::pair<double, size_t>> near;
	for (size_t n = 0; n < all.size(); n++)
	{
		const DVector2 d = all[n].XY() - mo->Pos().XY();
		const double dist = d.Length();
		if (dist < TooClose || dist > Reach || fabs(all[n].Z - mo->Z()) > FloorBand) continue;
		near.push_back({ dist, n });
	}
	std::sort(near.begin(), near.end());
	for (int t = 0; t < Tries && t < int(near.size()); t++)
	{
		const DVector3 &door = all[near[t].second];
		if (!Reaches(mo, door)) continue;
		const DVector2 d = door.XY() - mo->Pos().XY();
		const int spread = int(DD_LootSeedOf(id, 0x646f6f72ull) % (2 * Spread + 1)) - Spread;	// "door"
		mo->Angles.Yaw = DAngle::fromDeg(atan2(d.Y, d.X) * 180 / M_PI + spread);
		DD_DebugPrintf("DDFACE %016" PRIx64 " door %.0f,%.0f dist %.0f spread %d yaw %.0f\n", id, door.X, door.Y, near[t].first, spread, mo->Angles.Yaw.Degrees());
		return;
	}
	DD_DebugPrintf("DDFACE %016" PRIx64 " random yaw %.0f (%d doors near, none clear)\n", id, mo->Angles.Yaw.Degrees(), int(near.size()));
}
