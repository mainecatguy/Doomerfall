version "4.14"

// Walk-back check harness (work/notes/20261214-093958.md), loaded beside the QA bot (tools/qa/qa.py) by a wrapper.
// Console "netevent wb" prints every monster within 60000 units: "WB class living|dead hp x,y,z dist", then "WB total".
// Does nothing else. Test only.
class WBHarness : StaticEventHandler
{
	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name != "wb") return;
		let p = players[0].mo;
		if (!p) return;
		int living = 0, dead = 0;
		Actor mo;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
		{
			if (!mo.bISMONSTER || mo.bFRIENDLY || mo.player) continue;
			if (p.Distance2D(mo) > 60000) continue;
			if (mo.health > 0) living++; else dead++;
			Console.Printf("WB %s %s %d %.0f,%.0f,%.0f %.0f", mo.GetClassName(), mo.health > 0 ? "living" : "dead", max(mo.health, 0), mo.pos.x, mo.pos.y, mo.pos.z, p.Distance2D(mo));
		}
		Console.Printf("WB total %d living, %d dead; player at %.0f,%.0f,%.0f map %s tic %d", living, dead, p.pos.x, p.pos.y, p.pos.z, level.MapName, level.maptime);
	}
}
