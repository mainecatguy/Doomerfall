version "4.14"

// Quest foe test. After the save inside a building loads, Daggerfall's -dfquestfoetest starts a test quest with a
// foe at a building marker and a 'create foe' ambush. Every few seconds this reports the living monsters, and from
// KILLFROM on asks dd_monsters.cpp (-ddmontest) to kill one quest leader at a time (dd_mon_test_kill 2).
class QFHarness : StaticEventHandler
{
	const KILLFROM = 35 * 25;
	const EVERY = 35 * 6;
	const LIMIT = 35 * 75;
	int timer, kills;
	String last;

	override void WorldTick()
	{
		timer++;
		if (timer % 70 == 0)
		{
			int alive = 0;
			let it = ThinkerIterator.Create("Actor");
			Actor mo;
			while (mo = Actor(it.Next()))
				if (mo.bIsMonster && mo.health > 0) alive++;
			String now = String.Format("QF alive monsters %d", alive);
			if (now != last) { Console.Printf("%s", now); last = now; }
		}
		if (timer >= KILLFROM && (timer - KILLFROM) % EVERY == 0 && kills < 4)
		{
			kills++;
			CVar.FindCVar("dd_mon_test_kill").SetInt(2);
			Console.Printf("QF asked for quest leader kill %d", kills);
		}
		if (timer == LIMIT) Console.Printf("QFDONE time");
	}
}
