// [Doomerfall] The player's footsteps in Daggerfall's places, played by Doom with Daggerfall's clips.
//
// Daggerfall Unity's own footsteps (PlayerFootsteps) are off in a bridge session: Doom moves the player and Daggerfall's
// audio is off. Doom plays them here instead, in time with its own movement, by Daggerfall's rules:
//   - Ground (PlayerFootsteps): dungeons stone, building interiors wood. Outdoors on Daggerfall's own terrain: water
//     tiles splash, path tiles stone, otherwise grass, or snow in winter outside snow-free climates (Daggerfall sends
//     the tile and season as DFB_PLF_* flags, DoomerfallFallState.cs). Outdoors off the terrain (the town's paving
//     mesh, walls, docks, roofs: Daggerfall's static geometry) stone. Feet in water anywhere splash quietly
//     (SplashSmallLow), and swimming splashes (SplashSmall).
//   - Rate: one step per 2.5 m walked or run (WalkStepInterval, RunStepInterval), counted from the distance Doom's player
//     really moved, so it follows the player's speed. None while standing, in the air (jumping, falling) or flying;
//     one on landing after a real fall, as Daggerfall plays. Swimming counts strokes the same way.
//   - Volume: FootstepVolumeScale 0.7, half while crouched (Daggerfall halves it below half speed, as when crouching),
//     times Doom's footstep volume slider (snd_footstepvolume); Doom's sound volume applies to all of it.
// The ground is chosen by place, as Daggerfall does, not by floor texture: a dirt cave floor in a dungeon is stone, as in
// Daggerfall. Off Daggerfall's places (stock maps, plain WADs) DDTreadmill_Place() is 0 and nothing plays.

#include <cmath>

#include "actor.h"
#include "c_cvars.h"
#include "d_player.h"
#include "doomstat.h"
#include "g_levellocals.h"
#include "s_doomsound.h"
#include "../../bridge/doomerfall_bridge.h"
#include "playsim/dd_log.h"

int DDTreadmill_Place();				// dd_treadmill.cpp: 0 none, 1 exterior, 2 building interior, 3 dungeon
int DD_BridgePlayerFlags();				// dd_bridge.cpp: Daggerfall's DFB_PLF_* flags, 0 with no session
bool DD_BridgeOutdoorSwimming();		// dd_bridge.cpp
bool DD_BridgeOnOpenGround(AActor *pmo);	// dd_bridge.cpp: on Daggerfall's outdoor terrain, not static geometry
FSoundID DD_DaggerfallClip(int clip, bool full = false);	// dd_weather.cpp: a DAGGER.SND clip
EXTERN_CVAR(Float, snd_footstepvolume)

CVAR(Bool, dd_footsteps, true, CVAR_ARCHIVE)		// Daggerfall's footsteps in Daggerfall's places.
CVAR(Bool, dd_footstep_log, false, 0)				// Log every footstep (DD_DebugPrintf), for tests.

namespace
{
// SoundClips (DaggerfallWorkshop.SoundClips): clip numbers in DAGGER.SND.
enum Clip
{
	Stone1 = 309, Outside1 = 310, Snow1 = 311, Wood1 = 313,
	Stone2 = 330, Outside2 = 331, Snow2 = 332, Wood2 = 333,
	SplashSmallLow = 334, SplashSmall = 346,
};
struct Ground { const char *name; int clip1, clip2; };
constexpr Ground Dungeon = { "dungeon stone", Stone1, Stone2 };
constexpr Ground Building = { "building wood", Wood1, Wood2 };
constexpr Ground Grass = { "outdoor grass", Outside1, Outside2 };
constexpr Ground Snow = { "outdoor snow", Snow1, Snow2 };
constexpr Ground Path = { "path stone", Stone1, Stone2 };
constexpr Ground Paving = { "static geometry stone", Stone1, Stone2 };
constexpr Ground Shallow = { "shallow water", SplashSmallLow, SplashSmallLow };
constexpr Ground Swim = { "water", SplashSmall, SplashSmall };

constexpr double DOOM_PER_METER = 100 * 0.75;			// Unity units are 100 Daggerfall units; Doom maps are at 0.75.
constexpr double STEP = 2.5 * DOOM_PER_METER;			// PlayerFootsteps.WalkStepInterval and RunStepInterval
constexpr double FOOTSTEP_VOLUME = 0.7;				// PlayerFootsteps.FootstepVolumeScale
constexpr double MAX_MOVE = 48;						// a longer move in one tic is a teleport or area change, not walking (running is ~20)
constexpr double MIN_MOVE = 0.25;						// less in one tic is standing still
constexpr int FALL_TICS = 12;							// in the air this long is a jump or fall, not a step down

DVector2 lastPos;
double distance;
int airTics;
bool alternate;
bool haveLast;
int lastTime;
const Ground *lastGround;

const Ground &Choose(AActor *pmo, int place, bool swimming)
{
	if (swimming) return Swim;
	if (pmo->waterlevel >= 1) return Shallow;			// PlayerFootsteps: dungeon water, feet in it
	if (place == 3) return Dungeon;
	if (place == 2) return Building;
	const int flags = DD_BridgePlayerFlags();
	if (!DD_BridgeOnOpenGround(pmo)) return Paving;		// PlayerFootsteps: outdoors on static geometry, stone
	if (flags & (DFB_PLF_OUTDOOR_WATER | DFB_PLF_SHALLOW_WATER)) return Swim;	// PlayerFootsteps: on exterior water, swum or walked
	if (flags & DFB_PLF_PATH_TILE) return Path;
	return (flags & DFB_PLF_SNOW_GROUND) ? Snow : Grass;
}

void Step(AActor *pmo, const Ground &g, bool crouched)
{
	const int clip = alternate ? g.clip2 : g.clip1;
	alternate = !alternate;
	const FSoundID id = DD_DaggerfallClip(clip);
	const float volume = float(FOOTSTEP_VOLUME * (crouched ? 0.5 : 1.0) * *snd_footstepvolume);
	if (&g != lastGround) DD_DebugPrintf("DDSTEP ground %s (clips %d %d)%s\n", g.name, g.clip1, g.clip2, id == INVALID_SOUND ? ": no DAGGER.SND clip" : "");
	lastGround = &g;
	if (*dd_footstep_log) DD_DebugPrintf("DDSTEP step %s clip %d volume %.2f tic %d\n", g.name, clip, volume, pmo->Level->maptime);
	if (id != INVALID_SOUND) S_Sound(pmo, CHAN_BODY, CHANF_OVERLAP, id, volume, ATTN_NORM);
}
}

// Once per tic from the treadmill, in Daggerfall's places only.
void DD_FootstepsTick(FLevelLocals *Level)
{
	player_t *player = Level->Players[consoleplayer];
	AActor *pmo = player ? player->mo : nullptr;
	const int place = DDTreadmill_Place();
	if (Level->maptime < lastTime || Level->maptime <= 1) haveLast = false;	// a new map or a load
	lastTime = Level->maptime;
	if (!*dd_footsteps || !pmo || place == 0 || pmo->health <= 0 || player->playerstate != PST_LIVE)
	{
		haveLast = false;
		return;
	}
	const DVector2 pos = pmo->Pos().XY();
	const double moved = haveLast ? (pos - lastPos).Length() : 0;
	lastPos = pos;
	if (!haveLast || moved > MAX_MOVE)
	{
		haveLast = true;
		distance = 0;
		airTics = 0;
		return;
	}

	const bool swimming = pmo->waterlevel >= 2 || DD_BridgeOutdoorSwimming();
	const bool flying = (pmo->flags & MF_NOGRAVITY) || (pmo->flags2 & MF2_FLY);
	const bool grounded = pmo->Z() <= pmo->floorz + 1 || (pmo->flags2 & MF2_ONMOBJ);
	const bool crouched = player->crouchfactor < 1;
	if (flying && !swimming)
	{
		distance = 0;
		airTics = 0;
		return;
	}
	if (!swimming && !grounded)
	{
		if (++airTics >= FALL_TICS) distance = 0;	// PlayerFootsteps: losing the ground starts the count over
		return;
	}
	if (airTics >= FALL_TICS && !swimming) Step(pmo, Choose(pmo, place, swimming), crouched);	// the landing
	airTics = 0;
	if (moved < MIN_MOVE) return;
	distance += moved;
	if (distance > STEP)
	{
		distance = 0;
		Step(pmo, Choose(pmo, place, swimming), crouched);
	}
}
