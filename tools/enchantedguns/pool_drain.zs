
// Test only (enchantedguns.py, appended to droplabel's harness in the save run): the first time the player holds a gun
// whose enchantment pool 0 is full (DoomerfallGunMagicPool0, DoomerfallGunMagic.zs), it is drained to a tenth, as if the
// gun had been fired, so a drop and retake can show whether the pool comes back as it was or is refilled. The pool
// refills while held (empty to full in 15 s), so the check compares the value Doom's drop put on the pickup ("dfg drop:
// ... pools:") with the value the retaken gun gets, not with this one.
class EGPoolDrain : StaticEventHandler
{
	bool drained;

	override void WorldTick()
	{
		if (drained || consoleplayer < 0 || !players[consoleplayer].mo) return;
		let pool = players[consoleplayer].mo.FindInventory("DoomerfallGunMagicPool0");
		if (!pool || pool.Amount < 1000) return;
		int full = pool.Amount;
		pool.Amount = 1 + (full - 1) / 10;
		drained = true;
		Console.Printf("EGPOOL drained slot 0 from %d to %d", full, pool.Amount);
	}
}
