version "4.10"

// Test only (glow_shot.py): DRLA shotgun pickups on DOOM.WAD E1M1's floor in front of the player, some carrying a
// DoomerfallGunEnchant0 token as a gun dropped from Daggerfall's inventory does, so the enchanted glow
// (DoomerfallGuns.zs, DoomerfallGunEnchant) can be seen and timed without Daggerfall.
//   dd_glowshot 1  two guns: plain on the left, enchanted on the right (for screenshots)
//   dd_glowshot 2  frame rate: 4 s with no guns, 4 s with N plain guns, 4 s with N enchanted guns (dd_glowcount)
class GlowShot : EventHandler
{
	ui int frames;
	ui int lastTic;
	Array<Actor> guns;
	int phase;

	Actor Gun(PlayerPawn p, double ahead, double side, bool enchanted)
	{
		Vector2 dir = Actor.AngleToVector(p.angle, 1);
		Vector2 right = (dir.y, -dir.x);
		Vector2 at = p.pos.xy + dir * ahead + right * side;
		String drla = "RLShotgunPickup";
		class<Actor> cls = drla;
		if (!cls) cls = "Shotgun";
		let gun = Actor.Spawn(cls, (at, p.floorz));
		if (!gun) return null;
		gun.bDropped = true;
		if (enchanted) gun.GiveInventoryType("DoomerfallGunEnchant0");
		guns.Push(gun);
		return gun;
	}

	void Clear()
	{
		for (int i = 0; i < guns.Size(); i++) if (guns[i]) guns[i].Destroy();
		guns.Clear();
	}

	override void WorldTick()
	{
		let p = players[consoleplayer].mo;
		int mode = CVar.FindCVar("dd_glowshot").GetInt();
		if (!p || mode == 0) return;
		int t = level.maptime;
		if (mode == 1 && t == 10)
		{
			Gun(p, 200, -56, false);
			Gun(p, 200, 56, true);
			Console.Printf("GLOWSHOT spawned plain (left) and enchanted (right)");
		}
		if (mode == 2)
		{
			int n = CVar.FindCVar("dd_glowcount").GetInt();
			if (t == 35 * 5) { phase = 1; }
			if (t == 35 * 9) { phase = 2; for (int i = 0; i < n; i++) Gun(p, 96 + (i / 8) * 40, -140 + (i % 8) * 40, false); }
			if (t == 35 * 13) { phase = 3; Clear(); for (int i = 0; i < n; i++) Gun(p, 96 + (i / 8) * 40, -140 + (i % 8) * 40, true); }
			if (t == 35 * 17) { phase = 4; Console.Printf("GLOWSHOT done"); }
		}
	}

	override void RenderOverlay(RenderEvent e)
	{
		frames++;
		int t = level.maptime;
		// The middle 3 s of each 4 s phase (a second to settle after spawning).
		if (t % (35 * 4) == 35 * 2 && t != lastTic && t >= 35 * 6) { frames = 0; lastTic = t; }
		if (t % (35 * 4) == 35 * 1 && t != lastTic && t >= 35 * 9)
		{
			lastTic = t;
			static const String names[] = { "none", "none", "plain", "enchanted" };
			int ph = (t - 35) / (35 * 4) - 1;
			if (ph >= 1 && ph <= 3) Console.Printf("GLOWSHOT fps %s %.1f", names[ph], frames / 3.0);
		}
	}
}
