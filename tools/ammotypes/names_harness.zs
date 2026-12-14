version "4.10"
// Ammo names test (tools/ammotypes/names_test.py), Doom only. Based on tools/ammoname/harness.zs. A new map prints every
// DFAmmo class's tag, the HUD name and the pickup message, and spawns a few pickups in front of the player. A loaded
// save prints the tag and pickup message of each pickup it holds, which shows whether pickups saved by the older mod
// get the new name.
class ATNHarness : StaticEventHandler
{
	override void WorldLoaded(WorldEvent e)
	{
		if (e.IsSaveGame)
		{
			let it = ThinkerIterator.Create("DoomerfallAmmoPickup");
			DoomerfallAmmoPickup p;
			int n = 0;
			while (p = DoomerfallAmmoPickup(it.Next()))
			{
				Console.Printf("ATNLOAD class=%s tag=%s message=%s", p.GetClassName(), p.GetTag(), p.PickupMessage());
				n++;
			}
			Console.Printf("ATNLOAD count=%d", n);
			return;
		}
		static const String TypeNames[] = { "Clip", "Shell", "Rocket", "Cell" };
		for (int type = 0; type < 4; type++)
			for (int tier = 0; tier < 10; tier++)
			{
				class<Actor> cls = String.Format("DFAmmo_%s_%d", TypeNames[type], tier);
				Console.Printf("ATNTAG type=%d tier=%d tag=%s hud=%s", type, tier, GetDefaultByType(cls).GetTag(), DoomerfallAmmoTiers.AmmoName(type, tier));
			}
		let pmo = players[consoleplayer].mo;
		if (!pmo) return;
		static const String Spawned[] = { "DFAmmo_Clip_0", "DFAmmo_Clip_3", "DFAmmo_Clip_8", "DFAmmo_Shell_3", "DFAmmo_Shell_8" };
		for (int i = 0; i < Spawned.Size(); i++)
		{
			Vector3 at = pmo.Vec3Angle(128 + 24 * i, pmo.angle);
			let p = DoomerfallAmmoPickup(Actor.Spawn(Spawned[i], at));
			if (p) Console.Printf("ATNSPAWN class=%s tag=%s message=%s", p.GetClassName(), p.GetTag(), p.PickupMessage());
		}
	}
}
