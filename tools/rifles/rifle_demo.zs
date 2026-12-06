version "4.10"

// The Rifles perks demo (tools/rifles/make_demo.py). Not part of the game. With +set dd_ruletest 1 it sets the Rifles
// rules to the skill in rifle_demo_skill (change it in the console, then it applies at once) and hands out the rifles.
class RifleDemo : EventHandler
{
	bool given;

	override void WorldTick()
	{
		let r = DoomerfallRules(StaticEventHandler.Find("DoomerfallRules"));
		let skill = CVar.FindCVar("rifle_demo_skill");
		int s = skill ? skill.GetInt() : 100;
		r.testRules = true;
		for (int i = 0; i < DoomerfallRules.RuleCount; i++)
			r.testRule[i] = i >= DoomerfallRules.RifleDamageBp ? DoomerfallRules.Compute(i, s) : 0;

		let mo = players[consoleplayer].mo;
		if (given || !mo || level.maptime < 10) return;
		given = true;
		static const String guns[] = { "DoomerfallBoltActionRifle", "RLMarksmanRifle", "RLSniperRifle", "RLAntiMaterielRifle", "RLGaussRifle" };
		for (int i = 0; i < guns.Size(); i++)
		{
			class<Actor> k = guns[i];
			if (k) mo.GiveInventory((class<Inventory>)(k), 1);
		}
		mo.GiveInventory("Backpack", 1);
		mo.GiveInventory("Clip", 1000);
		mo.GiveInventory("Cell", 1000);
		mo.GiveInventory("Shell", 200);
		Console.Printf("Rifles demo: skill %d. Console: rifle_demo_skill 0/25/50/75/100.", s);
	}
}
