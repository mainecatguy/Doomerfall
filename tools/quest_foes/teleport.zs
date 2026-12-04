version "4.14"

// Quest teleport watch (quest_foes.py run NAME --quest A0C00Y06:_hidingplace_ --teleport). Static, so it keeps its state
// across map changes. Logs each map Doom is on and the player's spot. Fresh: once Doom has left the start map (the
// quest's teleport) and stayed 25 s on a dungeon map, it finishes. Load: 25 s after the save loads, it finishes.
class QFTeleport : StaticEventHandler
{
	const SETTLE = 35 * 25;
	const LIMIT = 35 * 200;
	String startMap, lastMap;
	int timer, onMap;
	bool load, fail, done;

	// --finish (with --fail): from 30 s in, asks for one quest leader kill every 5 s (dd_mon_test_kill 2, -ddmontest) up
	// to FINISHKILLS times, wherever Doom is, so the run shows whether the quest can still end after a failed move.
	const FINISHKILLS = @FINISH@;
	int asked;

	override void OnRegister() { load = @LOAD@; fail = @FAIL@; }

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		timer++;
		if (startMap == "") startMap = level.MapName;
		if (!(level.MapName ~== lastMap))
		{
			lastMap = level.MapName;
			onMap = 0;
			Console.Printf("QFMAP %s at %.1f,%.1f,%.1f", level.MapName, p.pos.x, p.pos.y, p.pos.z);
		}
		onMap++;
		if (onMap % 350 == 0) Console.Printf("QF status map %s at %.1f,%.1f,%.1f maptime %d", level.MapName, p.pos.x, p.pos.y, p.pos.z, level.maptime);
		if (fail && asked < FINISHKILLS && timer >= 35 * 30 && timer % (35 * 5) == 0)
		{
			CVar.FindCVar("dd_mon_test_kill").SetInt(2);
			asked++;
			Console.Printf("QF asked for quest leader kill %d on %s", asked, level.MapName);
		}
		bool dungeon = level.MapName.Left(3) ~== "DDS" || level.MapName ~== "MAP01";
		// Fail (--fail): the move cannot finish; 60 s from the start covers the teleport (~10 s in), the give-up and the
		// save made 5 s after it, wherever Doom stays.
		if (fail && timer >= 35 * @FAILSECONDS@) { Console.Printf("QFDONE failed move, on %s", level.MapName); done = true; }
		else if ((load || !(level.MapName ~== startMap)) && dungeon && onMap >= SETTLE) { Console.Printf("QFDONE in %s", level.MapName); done = true; }
		else if (timer > LIMIT) { Console.Printf("QFDONE timeout on %s", level.MapName); done = true; }
	}
}
