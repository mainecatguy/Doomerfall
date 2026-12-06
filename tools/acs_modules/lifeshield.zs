version "4.14"

// Schism's Lifeshield Sphere, which runs on the Acs/LFSHITEM scripts (tools/acs_modules/lifeshield.py). Test only.
// Gives 100 armor and a sphere, uses it, checks that the power starts, blocks damage, drains 1 armor every 6 tics, and
// ends when the armor is gone. Prints LS lines.
class LSHarness : StaticEventHandler
{
	int timer, armorAtUse;

	static int Armor(Actor p) { return p.CountInv("BasicArmor"); }
	static bool Powered(Actor p) { return p.FindInventory("PowerLifeshield") != null; }

	override void WorldTick()
	{
		if (!playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		timer++;
		p.bNOTARGET = true;
		if (timer == 35)
		{
			p.GiveInventory("GreenArmor", 1);
			p.GiveInventory("LifeshieldSphere", 1);
			Console.Printf("LSGIVEN armor %d spheres %d", Armor(p), p.CountInv("LifeshieldSphere"));
		}
		else if (timer == 40)
		{
			armorAtUse = Armor(p);
			let s = p.FindInventory("LifeshieldSphere");
			bool used = s && p.UseInventory(s);
			Console.Printf("LSUSE used %d powered %d spheres left %d", used, Powered(p), p.CountInv("LifeshieldSphere"));
		}
		else if (timer == 40 + 60)
		{
			int h = p.health;
			p.DamageMobj(null, null, 40, 'Normal');
			Console.Printf("LSDRAIN armor %d -> %d in 60 tics; damage 40 took health %d -> %d; powered %d", armorAtUse, Armor(p), h, p.health, Powered(p));
		}
		else if (timer > 40 + 60 && timer % 35 == 0 && !Powered(p))
		{
			Console.Printf("LSEND power ended at tic %d with armor %d", timer - 40, Armor(p));
			Console.Printf("LSDONE");
			timer = -100000;
		}
		else if (timer == 40 + 35 * 25)
		{
			Console.Printf("LSEND power still on after 25 s, armor %d", Armor(p));
			Console.Printf("LSDONE");
		}
	}
}
