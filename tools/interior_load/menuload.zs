version "4.10"

// Test only (tools/interior_load/run_interior_load.py, menu cases): Doom's own Load Game menu, which picks the save
// named @TARGET@ and presses Enter by itself, so the load runs the same code as a player's Enter in that menu.
// Opened by "openmenu LFLoadMenu" from the run's console script.
class LFLoadMenu : LoadMenu
{
	int frames;

	override void Drawer()
	{
		Super.Drawer();
		if (++frames != 20) return; // Let the menu show for a moment, as a player would see it.
		for (int i = 0; i < manager.SavegameCount(); i++)
		{
			if (manager.GetSavegame(i).Filename.IndexOf("@TARGET@") < 0) continue;
			Selected = i;
			Console.Printf("LFMENU pressing Enter on %s", manager.GetSavegame(i).Filename);
			MenuEvent(MKEY_Enter, false);
			return;
		}
		Console.Printf("LFMENU no save named @TARGET@ in the list (%d saves)", manager.SavegameCount());
	}
}
