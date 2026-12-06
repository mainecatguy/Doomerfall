version "4.10"

// Compact ledger check (ingame.py): after the loaded game has settled, autosave once, then say CLDONE.
class CLHarness : StaticEventHandler
{
	int ticks;
	bool saved;

	override void WorldTick()
	{
		if (gamestate != GS_LEVEL)
			return;
		ticks++;
		if (ticks == 35 * 25 && !saved)
		{
			saved = true;
			Console.Printf("CLSAVE autosave at tick %d", ticks);
			level.MakeAutoSave();
		}
		if (ticks == 35 * 32)
			Console.Printf("CLDONE");
	}
}
