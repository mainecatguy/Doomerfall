// Test-only lingering gun smoke as world sprites (like Schism's ShotSmoke): a few faint puffs per shot that drift,
// swell, turn slowly and fade over a few seconds. Shots come every dd_smoke_puff_period seconds, in step with the
// shader puff. Nothing here ships.
class DDGunSmoke : Actor
{
	double fade, spin, grow;

	Default
	{
		+NOINTERACTION
		+NOBLOCKMAP
		+NOGRAVITY
		+FORCEXYBILLBOARD
		+ROLLSPRITE
		+ROLLCENTER
		RenderStyle "Translucent";
		Alpha 0.12;
		Scale 0.18;
	}

	States
	{
	Spawn:
		DSMK A -1;
		Stop;
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		frame = random(0, 3);
		roll = frandom(0, 360);
		spin = frandom(-0.6, 0.6);
	}

	override void Tick()
	{
		Super.Tick();
		if (bDestroyed) return;
		vel *= 0.94;               // the shot's push dies quickly
		vel.z += 0.006;            // warm smoke keeps rising slowly
		scale *= grow;
		roll += spin;
		alpha -= fade;
		if (alpha <= 0) Destroy();
	}
}

class DDWorldSmokeTest : EventHandler
{
	override void WorldTick()
	{
		CVar c = CVar.FindCVar("dd_wsmoke");
		if (!c || c.GetFloat() <= 0) return;
		PlayerPawn mo = players[consoleplayer].mo;
		if (!mo) return;
		int period = max(int(CVar.FindCVar("dd_smoke_puff_period").GetFloat() * TICRATE + 0.5), 4);
		if (level.maptime % period != 0) return;

		double strength = c.GetFloat();
		int style = CVar.FindCVar("dd_wsmoke_style").GetInt();
		double life = max(CVar.FindCVar("dd_wsmoke_life").GetFloat(), 0.2) * TICRATE;
		for (int i = 0; i < 4; i++)
		{
			// Just past the muzzle, a little below eye level.
			Vector3 at = mo.Vec3Angle(frandom(26, 34), mo.angle + frandom(-4, 4), mo.player.viewheight - 9 + frandom(-1, 1));
			let s = DDGunSmoke(Actor.Spawn("DDGunSmoke", at, NO_REPLACE));
			if (!s) continue;
			s.A_SetRenderStyle(strength, style == 1 ? STYLE_Add : style == 2 ? STYLE_Subtract : STYLE_Translucent);
			s.scale = (1, 1) * frandom(0.14, 0.22);
			s.grow = 1.0 + frandom(0.004, 0.008);
			s.fade = strength / life * frandom(0.8, 1.2);
			s.vel = (Actor.AngleToVector(mo.angle + frandom(-25, 25), frandom(0.4, 1.4)), frandom(0.15, 0.45));
		}
	}
}
