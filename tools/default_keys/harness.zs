version "4.14"

// Default keys test harness (defaultkeys.py press): logs what each posted key did, so the driver can tell the binding
// fired. Every network event (the Daggerfall controls), each menu that opens (Find NPC, the tween menu, Doom's menus),
// and the player's crouch (X, Left Ctrl). Loaded only by the test.
class DKHarness : StaticEventHandler
{
	ui Name lastMenu;
	int lastCrouch;

	override void NetworkProcess(ConsoleEvent e)
	{
		Console.PrintfEx(PRINT_HIGH | PRINT_NONOTIFY | PRINT_NOCONSOLE, "DKNET %s", e.Name);
	}

	override void UiTick()
	{
		let m = Menu.GetCurrentMenu();
		Name now = m ? m.GetClassName() : 'None';
		if (now != lastMenu) Console.PrintfEx(PRINT_HIGH | PRINT_NONOTIFY | PRINT_NOCONSOLE, "DKMENU %s", now);
		lastMenu = now;
	}

	override void WorldTick()
	{
		let p = players[consoleplayer].mo;
		if (!p) return;
		int crouch = players[consoleplayer].crouchdir;
		if (crouch != lastCrouch) Console.PrintfEx(PRINT_HIGH | PRINT_NONOTIFY | PRINT_NOCONSOLE, "DKCROUCH %d", crouch);
		lastCrouch = crouch;
	}
}
