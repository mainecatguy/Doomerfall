// [Doomerfall] Log-only load timing; see dd_loadtiming.h.

#include "c_cvars.h"
#include "events.h"
#include "i_time.h"
#include "playsim/dd_log.h"
#include "playsim/dd_loadtiming.h"

// Off by default and never saved: a profiling run turns it on from the command line.
CVAR(Bool, dd_loadtiming, false, CVAR_NOSAVE)

uint64_t DD_LoadTimingStart()
{
	return dd_loadtiming ? I_nsTime() : 0;
}

void DD_LoadTimingEnd(uint64_t start, const char *what, double min_ms)
{
	if (start == 0) return;
	const double ms = (I_nsTime() - start) / 1e6;
	if (ms >= min_ms) DD_DebugPrintf("DDLOADTIME %s %.2f ms\n", what, ms);
}

void DD_LoadTimingHandler(uint64_t start, DStaticEventHandler *handler)
{
	if (start == 0) return;
	FString what;
	what.Format("WorldLoaded %s", handler->GetClass()->TypeName.GetChars());
	DD_LoadTimingEnd(start, what.GetChars());
}
