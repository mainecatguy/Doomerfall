// [Doomerfall] The loaded ammo's change to the player's shot sound (card ammotypes "Each ammo sounds different").
//
// The mod calls Actor.DD_ShotSound(volume, pitch, bass, treble) on the shooter when the held gun fires a toned ammo.
// For the rest of that tic, every sound the shooter starts (the gun's shot, its far copy and extra layers, which DRLA
// plays in the same tic as the shot) plays with that volume and pitch and through the bass and treble equalizer
// (oalsound.cpp, DD_SetTone). Sounds the shooter started earlier in the same tic get it too (DD_ToneJustStarted): a
// few guns play the sound before the shot. Nothing loads a sound or copies one: the change is in how the channel plays.
//
// Volume is a fraction of the sound's own volume and never above 1, so the shot is never louder than the gun's own;
// the player's sound volume applies on top as for any sound. Without a call, every sound starts exactly as before.

#include "dd_shotsound.h"
#include "actor.h"
#include "d_player.h"
#include "doomstat.h"
#include "s_soundinternal.h"
#include "vm.h"
#include "playsim/dd_log.h"

static AActor *ddToneActor;
static int ddToneTic = -1;
static SoundEngine::DDTone ddTone;

DDShotToneScope::DDShotToneScope(AActor *actor)
{
	if (actor == nullptr || actor != ddToneActor || gametic != ddToneTic || soundEngine == nullptr) return;
	soundEngine->DD_Next = ddTone;
	set = true;
}

DDShotToneScope::~DDShotToneScope()
{
	if (set) soundEngine->DD_Next.on = false;
}

// Volume 0 to 1 of the sound's own; pitch as the engine's (lower is also slower); bass and treble in dB.
DEFINE_ACTION_FUNCTION(AActor, DD_ShotSound)
{
	PARAM_SELF_PROLOGUE(AActor);
	PARAM_FLOAT(volume);
	PARAM_FLOAT(pitch);
	PARAM_FLOAT(bass);
	PARAM_FLOAT(treble);
	if (self->player == nullptr || soundEngine == nullptr) return 0;
	bool fresh = ddToneActor != self || ddToneTic != gametic;
	ddTone.on = true;
	ddTone.volume = (float)clamp(volume, 0., 1.);
	ddTone.pitch = (float)clamp(pitch, 0.5, 2.);
	ddTone.bass = (float)clamp(bass, -18., 18.);
	ddTone.treble = (float)clamp(treble, -18., 18.);
	ddToneActor = self;
	ddToneTic = gametic;
	if (fresh)
		DD_DebugPrintf("ammo sound: tic %d volume %.2f pitch %.2f bass %.1f treble %.1f\n", gametic, ddTone.volume, ddTone.pitch, ddTone.bass, ddTone.treble);
	soundEngine->DD_ToneJustStarted(SOURCE_Actor, self, ddTone);
	return 0;
}
