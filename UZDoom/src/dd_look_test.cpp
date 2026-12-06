// [Doomerfall] Test only: see dd_look_test.h.
#include <chrono>
#include "dd_look_test.h"
#include "actor.h"
#include "c_dispatch.h"
#include "d_player.h"
#include "doomstat.h"
#include "g_levellocals.h"
#include "m_argv.h"
#include "playsim/dd_log.h"
#include "zstring.h"

FARG_ADVANCED(ddlooktest, "Doomerfall", "actors", "Look work test only: adds this many actors to the level and logs the look work per tic.");

namespace
{
int wanted = -1, tics;
bool filled;
double sumUs, worstUs;
int64_t NowNs() { return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count(); }

void Fill(int count)
{
	AActor *pmo = players[consoleplayer].mo;
	PClassActor *decor = PClass::FindActor("DeadMarine"), *corpse = PClass::FindActor("ZombieMan"), *item = PClass::FindActor("Clip");
	if (!pmo || !decor || !corpse || !item) return;
	for (int i = 0; i < count; i++)
	{
		const DVector3 at(pmo->X() + (i % 97 - 48) * 24, pmo->Y() + (i / 97 % 97 - 48) * 24 + 2000, pmo->Z());
		AActor *mo = AActor::StaticSpawn(pmo->Level, i % 5 == 0 ? item : i % 5 == 1 ? corpse : decor, at, NO_REPLACE);
		if (mo && i % 5 == 1) mo->health = 0;
	}
	DD_DebugPrintf("looktest: added %d actors\n", count);
}
}

DDLookProbe::DDLookProbe()
{
	if (wanted < 0)
	{
		const int at = Args->CheckParm("-ddlooktest");
		wanted = at > 0 && at + 1 < Args->NumArgs() ? atoi(Args->GetArg(at + 1)) : 0;
	}
	on = wanted > 0 && consoleplayer >= 0 && players[consoleplayer].mo;
	if (!on) return;
	if (!filled) { filled = true; Fill(wanted); }
	startNs = NowNs();
}

DDLookProbe::~DDLookProbe()
{
	if (!on) return;
	const double us = (NowNs() - startNs) / 1000.0;
	sumUs += us;
	if (us > worstUs) worstUs = us;
	if (++tics < 200) return;
	DD_DebugPrintf("looktest: %d extra actors, look work per tic avg %.1f us, worst %.1f us over %d tics\n", wanted, sumUs / tics, worstUs, tics);
	tics = 0;
	sumUs = worstUs = 0;
}
