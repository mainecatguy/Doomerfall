version "4.14"

// Find NPC key check (findnpc.py keys): logs what N is bound to, the keys bound to dd_findnpc, the once-per-config
// flag, and the Find NPC entry of Options, Customize Controls, Doomerfall Controls, once the mod's own UiTick has run.
class FNKeys : StaticEventHandler
{
	ui int ticks;

	override void UiTick()
	{
		if (++ticks != 35) return;
		int k1, k2;
		[k1, k2] = Bindings.GetKeysForCommand("dd_findnpc");
		let done = CVar.FindCVar("dd_findnpc_keyset");
		String label = "(none)", entry = "(none)";
		let d = OptionMenuDescriptor(MenuDescriptor.GetDescriptor('DoomerfallControlsMenu'));
		for (int i = 0; d && i < d.mItems.Size(); i++)
			if (d.mItems[i] is "OptionMenuItemControlBase" && d.mItems[i].GetAction() == 'dd_findnpc') label = d.mItems[i].mLabel;
		let c = OptionMenuDescriptor(MenuDescriptor.GetDescriptor('CustomizeControls'));
		for (int i = 0; c && i < c.mItems.Size(); i++)
			if (c.mItems[i] is "OptionMenuItemSubmenu" && c.mItems[i].GetAction() == 'DoomerfallControlsMenu') entry = c.mItems[i].mLabel;
		int keyset = -1;
		if (done) keyset = done.GetBool();
		Console.Printf("FNKEYS N=[%s] keys=[%s] keyset=%d label=[%s] submenu=[%s]", Bindings.GetBinding(0x31), KeyBindings.NameKeys(k1, k2, false),
			keyset, label, entry);
	}
}
