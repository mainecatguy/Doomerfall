// Test only (tools/magic): does nothing unless "+set dd_magictest 1". Then every 4 s it sends the cast key's command
// and hurts the player with 2 points as a monster's hit would (P_DamageMobj, so the bridge sends it to Daggerfall), and
// every 35 tics it logs the mirrored state. Once while Shield is up it lowers health by direct assignment.
class DoomerfallMagicTest : StaticEventHandler
{
	bool assigned;

	override void WorldTick()
	{
		let on = CVar.FindCVar("dd_magictest");
		if (!on || on.GetInt() != 1 || level.maptime % 35 || !players[consoleplayer].mo) return;
		let mo = players[consoleplayer].mo;
		// Every 4 s: the cast key's command and a 2-point hit, as the test driver's key and a monster would.
		if (level.maptime % 140 == 0 && level.maptime > 0)
		{
			EventHandler.SendNetworkEvent("df_cast");
			mo.DamageMobj(null, null, 2, 'None');
		}
		// Once, between hits while Shield is up: a script assigns health 5 lower (not a hit, so Shield must not absorb it).
		if (!assigned && level.maptime % 140 == 70 && Actor.DD_SheetValue(208) > 0)
		{
			assigned = true;
			DDLog.Debug(String.Format("DFMAGICTEST assign health %d -> %d", mo.health, mo.health - 5));
			mo.player.health -= 5;
			mo.health = mo.player.health;
		}
		let fx = Inventory(mo.FindInventory("DoomerfallMagicEffects"));
		double speed = fx ? fx.GetSpeedFactor() : 1.0;
		DDLog.Debug(String.Format("DFMAGICTEST hp %d fly %d nograv %d shadow %d nevertarget %d speed %.3f jumpz %.2f shield %d/%d flags %d",
			mo.health, int(mo.bFly), int(mo.bNoGravity), int(mo.bShadow), int(mo.bNeverTarget), speed, mo.JumpZ,
			Actor.DD_SheetValue(208), Actor.DD_SheetValue(209), Actor.DD_SheetValue(205)));
	}
}
