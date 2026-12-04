version "4.14"

// Monster gone demo (review\monster-gone\play.bat): the console command "netevent mg_destroycorpses" destroys every
// monster corpse on the map, as a crusher or a mod's corpse cleanup would. Demo only; not part of the game.
class MGDemo : EventHandler
{
	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name != "mg_destroycorpses") return;
		Array<Actor> corpses;
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next())) if (mo.bISMONSTER && mo.health <= 0 && !mo.player) corpses.Push(mo);
		for (int i = 0; i < corpses.Size(); i++) corpses[i].Destroy();
		Console.Printf("Demo: destroyed %d corpses", corpses.Size());
	}
}
