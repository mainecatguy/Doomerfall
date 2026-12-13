version "4.10"

// Demo only (not game code): the lockpicking minigame on any map, with its sounds. Two seconds into the map, and two
// seconds after each attempt ends, it starts a new attempt: 3 targets, 50% chance, 2 retries per pick, 3 picks.
// Fire or Use places the pick, Escape quits the attempt (the next one starts two seconds later).
class LPDemo : EventHandler
{
	int wait;

	override void WorldLoaded(WorldEvent e) { wait = 2 * TICRATE; }

	override void WorldTick()
	{
		if (DoomerfallLockpick.Running() || !players[consoleplayer].mo) { wait = 2 * TICRATE; return; }
		if (--wait > 0) return;
		wait = 2 * TICRATE;
		EventHandler.SendNetworkEvent("dflp_start:50:0:3:2:3");
	}
}
