version "4.14"

// Coven site test (coven_site.py). A Coven-type location has no dungeon and no buildings: its witches stand outside.
// Waits for the sync, then presses Use (df_interact) on the nearest shown Daggerfall NPCs from close by.
class CSHarness : StaticEventHandler
{
	const LIMIT = 35 * 40;
	const WITCHES = 2;
	int phase, timer, talked;
	Array<Actor> npcs;
	bool done;

	void Finish(String why) { Console.Printf("CSDONE %s", why); done = true; }

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		timer++;
		if (timer > LIMIT) { Console.Printf("CSFAIL timeout in phase %d", phase); Finish("failed"); return; }
		if (phase == 0)
		{
			if (level.maptime < 8 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) { timer = 0; return; }
			if (timer < 35 * 4) return;
			let it = ThinkerIterator.Create("DFNpc");
			Actor mo;
			while (mo = Actor(it.Next()))
				if (!mo.bInvisible) npcs.Push(mo);
			for (int i = 1; i < npcs.Size(); i++)
				for (int j = i; j > 0 && (npcs[j].pos - p.pos).Length() < (npcs[j - 1].pos - p.pos).Length(); j--)
				{
					Actor t = npcs[j]; npcs[j] = npcs[j - 1]; npcs[j - 1] = t;
				}
			Console.Printf("CSLIST %s %d NPCs shown", level.MapName, npcs.Size());
			if (!npcs.Size()) { Finish("failed"); return; }
			phase = 1; timer = 0;
			return;
		}
		// phase 1: stand before each NPC and press Use.
		Actor mo = npcs[talked];
		if (mo && timer <= 20)
		{
			int w, h;
			[w, h] = TexMan.GetSize(mo.picnum);
			vector3 aim = mo.pos + (0, 0, h * mo.scale.y / 2);
			vector2 away = p.pos.xy - aim.xy;
			away = away.Length() > 1 ? away.Unit() : (1, 0);
			p.SetOrigin((aim.xy + away * 48, mo.pos.z), false);
			p.vel = (0, 0, 0);
			vector2 flat = aim.xy - p.pos.xy;
			p.angle = atan2(flat.y, flat.x);
			p.pitch = -atan2(aim.z - (p.pos.z + p.player.viewheight), flat.Length());
			if (timer == 1) Console.Printf("CSAT %08x%08x at %.1f,%.1f", mo.args[1], mo.args[0], aim.x, aim.y);
		}
		if (timer == 20) { Console.Printf("CSPRESS npc %d", talked); EventHandler.SendNetworkEvent("df_interact"); }
		if (timer >= 80)
		{
			timer = 0;
			if (++talked >= min(npcs.Size(), WITCHES)) Finish("route finished");
		}
	}
}
