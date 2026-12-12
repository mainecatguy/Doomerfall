// [Doomerfall] Events between the engine and the Doomerfall mod never use Doom's network stream.
//
// Doom's network events (DEM_NETEVENT) are multiplayer commands: written into a fixed-size buffer (about 15 KB per
// tic) and emptied only when a tic is built. Daggerfall's windows pause Doom so no tic is built, and a burst of
// events there overflowed the buffer ("Attempted to write past end of stream"). Doomerfall is single player and its
// data arrives through the shared-memory bridge, so nothing here needs the network at all.
//
// Instead, both directions go through this plain queue, run once per game tic at the point where Doom runs its
// players' network commands (G_Ticker, before P_Ticker), so ordering and timing match what the network gave:
// - Engine -> mod (dd_items, dd_climb, dd_setup): DD_LocalEventPost. Delivered to the mod's NetworkProcess handlers.
// - Mod -> engine (ZScript EventHandler.SendNetworkEvent, the `netevent` console command): in a bridge session,
//   EventManager::SendNetworkEvent hands them here (DD_LocalEventCapture) instead of the network stream. Delivered to
//   the engine's DD_*NetEvent handlers first (DD_BridgeItemNetEvent), else to the mod's handlers.
// Without a bridge session (stock Doom, standard WADs) SendNetworkEvent is unchanged and this queue stays empty.
// tools/netevents/check_no_netevents.py (run by the UZDoom build) fails if Doomerfall code writes to the network.

#include <deque>
#include "doomstat.h"
#include "d_player.h"
#include "g_levellocals.h"
#include "events.h"

bool DD_BridgeHasSession();
bool DD_BridgeItemNetEvent(const char *name);
void DD_DebugPrintf(const char *fmt, ...);

namespace
{
struct LocalEvent
{
	FString name;
	int args[3];
	bool manual;
};

std::deque<LocalEvent> queued;	// Unbounded by design: a paused Doom only grows this list, it cannot overflow it.
}

// Engine -> mod: delivered in the next game tic, as a network event sent now would have been.
void DD_LocalEventPost(const FString &name)
{
	queued.push_back({ name, { 0, 0, 0 }, false });
}

// EventManager::SendNetworkEvent: true when a bridge session takes the event off the network stream.
bool DD_LocalEventCapture(const FString &name, int arg1, int arg2, int arg3, bool manual)
{
	if (!DD_BridgeHasSession()) return false;
	queued.push_back({ name, { arg1, arg2, arg3 }, manual });
	return true;
}

// G_Ticker, right after the players' network commands run: delivers what was queued before this tic.
void DD_LocalEventsRun()
{
	if (queued.empty() || !primaryLevel || !primaryLevel->localEventManager) return;
	std::deque<LocalEvent> now;
	now.swap(queued);	// Events sent while these run wait for the next tic, as network events did.
	if (now.size() > 64) DD_DebugPrintf("DDLOCALEVENTS %d events in one tic\n", int(now.size()));
	for (const LocalEvent &e : now)
	{
		if (!DD_BridgeItemNetEvent(e.name.GetChars()))
			primaryLevel->localEventManager->Console(consoleplayer, e.name, e.args[0], e.args[1], e.args[2], e.manual, false);
	}
}
