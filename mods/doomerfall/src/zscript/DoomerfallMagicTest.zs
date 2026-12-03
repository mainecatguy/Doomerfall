// Test only (tools/magic): "netevent dfmt_hurt <amount>" hurts the player as a monster's hit would (P_DamageMobj, so
// the bridge sends it to Daggerfall), and every 35 tics while "+set dd_magictest 1" it logs the mirrored state. Nothing
// sends these events or sets the CVar outside the test.
class DoomerfallMagicTest : StaticEventHandler
{
	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name == "dfmt_hurt" && playeringame[e.Player] && players[e.Player].mo)
			players[e.Player].mo.DamageMobj(null, null, e.Args[0], 'None');
	}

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
		let fx = Inventory(mo.FindInventory("DoomerfallMagicEffects"));
		double speed = fx ? fx.GetSpeedFactor() : 1.0;
		DDLog.Debug(String.Format("DFMAGICTEST hp %d fly %d nograv %d shadow %d nevertarget %d speed %.3f jumpz %.2f shield %d/%d flags %d",
			mo.health, int(mo.bFly), int(mo.bNoGravity), int(mo.bShadow), int(mo.bNeverTarget), speed, mo.JumpZ,
			Actor.DD_SheetValue(208), Actor.DD_SheetValue(209), Actor.DD_SheetValue(205)));
	}
}
