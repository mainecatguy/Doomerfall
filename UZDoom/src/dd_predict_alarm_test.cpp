// [Doomerfall] Test only: makes the prediction mistake on purpose, so the alarm (dd_predict_alarm.cpp) must report it.
// With -ddpredictalarmtest, once the map has run 2 s, from the start of DD_BridgeFrame while UZDoom still predicts the
// player: spawns a Clip, destroys one monster, and sets CF_NOTARGET on the player. Each step logs "DDPREDICT TEST".
// Does nothing without the flag. tools/predict_alarm/run_alarm.py runs it.

#include "actor.h"
#include "d_player.h"
#include "doomstat.h"
#include "g_levellocals.h"
#include "m_argv.h"
#include "playsim/dd_log.h"

FARG_ADVANCED(ddpredictalarmtest, "Doomerfall", "", "Prediction alarm test only: changes the game once while UZDoom predicts the player.");

void DD_PredictAlarmTestFrame()
{
	static int state = -1;	// -1 unknown, 0 off or done, 1 waiting
	if (state < 0) state = Args->CheckParm(FArg_ddpredictalarmtest) > 0 ? 1 : 0;
	if (state == 0 || gamestate != GS_LEVEL || !primaryLevel || primaryLevel->maptime < 70 || !NetworkEntityManager::IsPredicting()) return;
	state = 0;
	AActor *pmo = players[consoleplayer].mo;
	if (!pmo) return;
	AActor *clip = Spawn(primaryLevel, PClass::FindActor("Clip"), pmo->Vec3Angle(64, pmo->Angles.Yaw, 0), NO_REPLACE);
	DD_DebugPrintf("DDPREDICT TEST spawn %s\n", clip ? "Clip" : "failed");
	auto it = primaryLevel->GetThinkerIterator<AActor>();
	AActor *mo;
	while ((mo = it.Next()) && !((mo->flags3 & MF3_ISMONSTER) && mo->IsNetworked())) {}
	DD_DebugPrintf("DDPREDICT TEST destroy %s\n", mo ? mo->GetClass()->TypeName.GetChars() : "none");
	if (mo) mo->Destroy();
	players[consoleplayer].cheats |= CF_NOTARGET;
	DD_DebugPrintf("DDPREDICT TEST player cheats set\n");
}
