// Test harness for passive guard bots (tools/passive_guards/run_passive.py). Inside a converted dungeon (MAP01) it
// waits for the passive guard bots (player pawns other than the console player's), watches them for 10 s (they must
// not attack or chase), has the player hurt the nearest one, watches 8 s more (they must attack, move and jump), then
// has the player kill the nearest one. Prints PG lines to the console log only.
class PGHarness : EventHandler
{
	int first, attacksBefore, attacksAfter, jumps, startHp, stage;
	double movedBefore, movedAfter;
	Array<double> lastX, lastY;

	PlayerPawn Bot(int i)
	{
		if (i == consoleplayer || !playeringame[i] || !players[i].mo || players[i].mo.health <= 0) return null;
		return players[i].mo;
	}

	PlayerPawn Nearest(PlayerPawn p)
	{
		PlayerPawn best = null;
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			PlayerPawn b = Bot(i);
			if (b && (!best || p.Distance3D(b) < p.Distance3D(best))) best = b;
		}
		return best;
	}

	override void WorldTick()
	{
		if (!(level.MapName ~== "MAP01" || level.MapName.Left(3) ~== "DDS")) return;
		PlayerPawn p = players[consoleplayer].mo;
		if (!p) return;
		int count = 0;
		for (int i = 0; i < MAXPLAYERS; i++) if (Bot(i)) count++;
		if (!first)
		{
			if (!count) return;
			first = level.maptime;
			startHp = p.health;
			lastX.Resize(MAXPLAYERS); lastY.Resize(MAXPLAYERS);
			for (int i = 0; i < MAXPLAYERS; i++)
			{
				PlayerPawn b = Bot(i);
				if (!b) continue;
				lastX[i] = b.pos.x; lastY[i] = b.pos.y;
				TextureID tex = b.picnum;
				double h = 0;
				if (tex.IsValid()) { Vector2 size = TexMan.GetScaledSize(tex); h = size.y * b.scale.y; }
				Console.Printf("PGBOT slot=%d at %.1f,%.1f,%.1f dist=%.0f tex=%s scale=%.3f spriteheight=%.1f playerheight=%.1f weapon=%s", i, b.pos.x, b.pos.y, b.pos.z,
					p.Distance3D(b), tex.IsValid() ? TexMan.GetName(tex) : "none", b.scale.y, h, p.height, b.player.ReadyWeapon ? b.player.ReadyWeapon.GetClassName() : 'none');
			}
			Console.Printf("PGSTART bots=%d hp=%d", count, p.health);
			return;
		}
		int t = level.maptime - first;
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			PlayerPawn b = Bot(i);
			if (!b) continue;
			double moved = (b.pos.xy - (lastX[i], lastY[i])).Length();
			lastX[i] = b.pos.x; lastY[i] = b.pos.y;
			bool attacking = b.player.attackdown || (b.player.cmd.buttons & BT_ATTACK);
			if (stage == 0) { movedBefore += moved; attacksBefore += attacking; }
			else { movedAfter += moved; attacksAfter += attacking; jumps += (b.player.cmd.buttons & BT_JUMP) != 0; }
		}
		if (t == 35 * 10 && stage == 0)
		{
			Console.Printf("PGIGNORED bots=%d hp=%d->%d moved=%.1f attacktics=%d", count, startHp, p.health, movedBefore, attacksBefore);
			PlayerPawn n = Nearest(p);
			if (n) n.DamageMobj(p, p, 5, 'None');
			startHp = p.health;
			stage = 1;
		}
		if (t == 35 * 13 && stage == 1) p.GiveInventory("PowerInvulnerable", 1);	// keep the player up to watch them fight
		if (t == 35 * 18 && stage == 1)
		{
			Console.Printf("PGHOSTILE bots=%d hp=%d->%d moved=%.1f attacktics=%d jumptics=%d", count, startHp, p.health, movedAfter, attacksAfter, jumps);
			PlayerPawn n = Nearest(p);
			if (n) n.DamageMobj(p, p, 100000, 'None');
			stage = 2;
		}
		if (t == 35 * 21 && stage == 2) Console.Printf("PGKILLED bots=%d", count);
	}
}
