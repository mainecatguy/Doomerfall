// The Automatics slow band's pop (automaticspop 01; owner, 2026-11-27): with the 50 perk, each bullet of a slow-band
// gun (4+ base tics between shots, DoomerfallAutomaticBands) shows a small, quick explosion where it hits. Purely
// visual: no damage, no splash, no light, no sound; it never blocks or interacts. DoomerfallAutomatics spawns it.
//
// The look is the explosion of the Schism mod's Heavy Rifle round (its HeavyRifleBulletPuff spawns HeavyRifleHitFlame,
// Schism's PyromancyHitSparks at scale 0.7), without the rest of that puff (smoke, shockwave, quake, sparks, crater).
// Sprites DDAP A-E are Schism's HITL B-F unchanged (Schism ships no HITL A), art/README.md. Schism shows each frame
// for 2 tics, so the pop lasts 10 tics (0.29 s), against 18 for the stock rocket explosion. Scale 0.5 makes it about
// 30 by 26 units, smaller than Schism's 0.7, to fit a bullet hit.
class DoomerfallAutomaticsPop : Actor
{
	Default
	{
		+NOINTERACTION
		+NOBLOCKMAP
		+NOGRAVITY
		+NOTONAUTOMAP
		+FORCEXYBILLBOARD
		RenderStyle "Add";
		Scale 0.5;
	}
	States
	{
	Spawn:
		DDAP ABCDE 2 Bright;
		Stop;
	}
}
