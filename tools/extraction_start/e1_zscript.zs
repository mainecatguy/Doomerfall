version "4.10"

// Test only (e1m1_check.py): proves the map is running, two seconds in.
class DDE1Check : EventHandler
{
	override void WorldTick()
	{
		if (level.maptime != 70) return;
		let v = CVar.FindCVar("dd_extraction_playtest");
		Console.Printf("DDE1CHECK running %s flag %d", level.MapName, v ? v.GetInt() : -1);
		Console.Printf("DDE1CHECK DONE");
	}
}
