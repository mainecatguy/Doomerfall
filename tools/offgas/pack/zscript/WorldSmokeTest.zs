// Test-only lingering gun smoke as world sprites (like Schism's ShotSmoke): a few faint puffs per shot that drift,
// swell, turn slowly and fade over a few seconds. Shots come every dd_smoke_puff_period seconds, in step with the
// shader puff. Nothing here ships.
class DDGunSmoke : Actor
{
	double fade, spin, grow;
	double startAlpha, life, age;   // life in tics; fade unused when life is set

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
		vel.xy *= 0.99;            // and the air settles
		vel.z += 0.003;            // warm smoke keeps rising slowly
		scale *= grow;
		grow = 1 + (grow - 1) * 0.995;   // swelling slows: about 3x in all
		roll += spin;
		if (life > 0)
		{
			// Hold most of the density, then thin out over the second half of its life.
			age += 1;
			double k = clamp((age / life - 0.35) / 0.65, 0, 1);
			alpha = startAlpha * (1 - k * k * (3 - 2 * k));
			if (age >= life) Destroy();
		}
		else
		{
			alpha -= fade;
			if (alpha <= 0) Destroy();
		}
	}
}

class DDWorldSmokeTest : EventHandler
{
	// Build-up (dd_wsmoke_build 1): each shot near the last one adds to it, it drains while not firing, and
	// moving away resets it. Puffs start tiny and few, and grow bigger, denser and longer-lived with it.
	double buildup;
	Vector3 lastShot;
	int lastShotTime;

	override void WorldTick()
	{
		CVar c = CVar.FindCVar("dd_wsmoke");
		if (!c || c.GetFloat() <= 0) return;
		PlayerPawn mo = players[consoleplayer].mo;
		if (!mo) return;
		bool build = CVar.FindCVar("dd_wsmoke_build").GetInt() != 0;
		int t = level.maptime;

		// Test script: fire from tic 70 for dd_wsmoke_fire seconds (0 = forever), then back away dd_wsmoke_back
		// units over 2 s so the cloud can be seen from a distance.
		double fireSecs = CVar.FindCVar("dd_wsmoke_fire").GetFloat();
		int fireEnd = fireSecs > 0 ? 70 + int(fireSecs * TICRATE) : int.max;
		double back = CVar.FindCVar("dd_wsmoke_back").GetFloat();
		if (back > 0 && t > fireEnd && t <= fireEnd + 70)
		{
			mo.TryMove(mo.pos.xy - Actor.AngleToVector(mo.angle, back / 70), false);
			mo.vel = (0, 0, 0);
		}
		if (build) buildup = max(buildup - 0.15 / TICRATE, 0);   // drains over about 7 s from full

		int period = max(int(CVar.FindCVar("dd_smoke_puff_period").GetFloat() * TICRATE + 0.5), 2);
		if (t < 70 && fireSecs > 0) return;
		if (t > fireEnd || t % period != 0) return;

		double strength = c.GetFloat();
		int style = CVar.FindCVar("dd_wsmoke_style").GetInt();
		double life = max(CVar.FindCVar("dd_wsmoke_life").GetFloat(), 0.2);
		Vector3 muzzle = mo.Vec3Angle(30, mo.angle, mo.player.viewheight - 9);
		int count = 4;
		double size = 1, dens = 1;
		if (build)
		{
			if ((muzzle - lastShot).Length() > 48) buildup = 0;   // moved: start over
			buildup = min(buildup + CVar.FindCVar("dd_wsmoke_step").GetFloat(), 1);
			lastShot = muzzle;
			count = 1 + int(buildup * 3 + 0.5);
			size = 0.3 + 0.9 * buildup;
			dens = 0.35 + 0.65 * buildup;
			life *= 0.4 + 0.6 * buildup;   // a full build-up lingers the whole dd_wsmoke_life
		}
		for (int i = 0; i < count; i++)
		{
			// Just past the muzzle, a little below eye level.
			Vector3 at = mo.Vec3Angle(frandom(26, 34), mo.angle + frandom(-4, 4), mo.player.viewheight - 9 + frandom(-1, 1));
			let s = DDGunSmoke(Actor.Spawn("DDGunSmoke", at, NO_REPLACE));
			if (!s) continue;
			double a = strength * dens;
			s.A_SetRenderStyle(a, style == 1 ? STYLE_Add : style == 2 ? STYLE_Subtract : STYLE_Translucent);
			s.scale = (1, 1) * frandom(0.14, 0.22) * size;
			s.grow = 1.0 + frandom(0.004, 0.008);
			s.startAlpha = a;
			s.life = life * TICRATE * frandom(0.8, 1.2);
			s.vel = (Actor.AngleToVector(mo.angle + frandom(-25, 25), frandom(0.4, 1.4) * (0.5 + 0.5 * size)), frandom(0.15, 0.45));
		}
	}
}
