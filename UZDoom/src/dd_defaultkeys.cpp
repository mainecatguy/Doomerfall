// Doomerfall's default keys (the owner's layout, 2026-12-13; manual.md "Keys"). UZDoom's own defaults already give
// movement, mouse, F keys, number keys, Tab (automap; the tween menu on Daggerfall maps, DD_BridgeToggleMap) and the
// rest of the table; this sets the Daggerfall commands and moves the few keys the layout takes from Doom or the mods.
//
// Once per config (the mod's dd_keys_layout), when Daggerfall first runs (a bridge session), so plain Doom never gets
// these keys and a player's later changes are kept. A key or command is only moved when what holds it was not the
// player's choice: empty, a UZDoom or mod default (KEYCONF defaultbind), or an older Doomerfall default. Anything else
// stays, and that layout key is skipped and logged. Here and not in the mod, because ZScript may change bindings only
// from menu code.

#include <cstdarg>
#include <cstdio>
#include <cstring>

#include "c_bind.h"
#include "c_cvars.h"
#include "keydef.h"

void DD_BridgeLog(const char *text);

namespace
{
struct Bind { const char *key, *command; };

// The keys this layout sets that UZDoom does not. L is DRLA's own (defaultbind).
const Bind Layout[] = {
	{ "t", "netevent df_fast_travel" }, { "h", "netevent df_transport" }, { "z", "netevent df_rest" }, { "n", "dd_findnpc" },
	{ "y", "netevent df_status" }, { "i", "netevent df_inventory" }, { "j", "netevent df_journal" }, { "k", "netevent df_skills" },
	{ "c", "netevent df_character" }, { "b", "netevent df_spellbook" }, { "m", "netevent df_map" }, { "g", "netevent df_cast" },
	{ "v", "netevent df_change_ammo" }, { "q", "netevent df_info" }, { "x", "crouch" }, { "tab", "togglemap" },
};

// Added in layout 2, so a config that already has layout 1 gets them too.
const Bind Layout2[] = {
	{ "f", "netevent dd_kick" },
};

// Bindings no player chose, so the layout may take their key or move their command.
const Bind NotChosen[] = {
	{ "t", "messagemode" }, // UZDoom (commonbinds.txt)
	{ "v", "rl_removearmor" }, { "b", "rl_removeboots" }, { "c", "rl_armorspecial" }, { "m", "rl_specialitemdropper" }, // DRLA's KEYCONF
	{ "q", "kickem" }, { "g", "grenadetoss" }, { "h", "brutaltaunt" }, { "v", "wave1" }, { "n", "wave2" }, { "j", "advtaunt" },
	{ "k", "oneliner" }, { "c", "roright" }, { "z", "roleft" }, { "i", "selectammodrop" }, // other mods' KEYCONF
	// Doomerfall's earlier defaults (the play folder's first-launch binds, Find NPC's own key).
	{ "q", "netevent df_info" }, { "i", "netevent df_inventory" }, { "k", "netevent df_fast_travel" }, { "j", "netevent df_journal" },
	{ "z", "netevent df_rest" }, { "p", "netevent df_character" }, { "backspace", "netevent df_spellbook" },
	{ "y", "netevent df_status" }, { "t", "netevent df_transport" }, { "u", "netevent df_skills" }, { "x", "netevent df_cast" },
	{ "n", "dd_findnpc" },
};

void Log(const char *format, ...)
{
	char text[512];
	va_list args;
	va_start(args, format);
	vsnprintf(text, sizeof(text), format, args);
	va_end(args);
	DD_BridgeLog(text);
}

int Key(const char *name)
{
	for (int k = 1; k < NUM_KEYS; k++)
		if (KeyNames[k] && !stricmp(KeyNames[k], name)) return k;
	return 0;
}

bool Chosen(int key, const FString &command)
{
	for (const Bind &b : NotChosen)
		if (Key(b.key) == key && command.CompareNoCase(b.command) == 0) return false;
	return true;
}

// Gamepad buttons and sticks keep their own bindings (UZDoom binds Pad_B to crouch, Pad_Back to the automap): a
// command on one doesn't stop the layout, and the layout never unbinds one.
bool Pad(int key)
{
	return key >= KEY_FIRSTJOYBUTTON && !(KeyNames[key] && !strnicmp(KeyNames[key], "mwheel", 6));
}

// Sets one layout key. False when the player's own binding keeps it.
bool Apply(const Bind &b, bool findNpcSet)
{
	const int key = Key(b.key);
	if (key == 0) return false;
	const FString &now = Bindings.GetBinding(key);
	if (now.CompareNoCase(b.command) == 0) return true;
	bool onAnother = false;
	for (int k = 1; k < NUM_KEYS; k++)
		if (k != key && !Pad(k) && Bindings.GetBinding(k).CompareNoCase(b.command) == 0)
		{
			if (Chosen(k, Bindings.GetBinding(k))) { Log("keys: %s kept on %s (player's choice)", b.command, KeyNames[k]); return false; }
			onAnother = true;
		}
	if (!onAnother && findNpcSet && !strcmp(b.command, "dd_findnpc")) { Log("keys: dd_findnpc left unbound (player's choice)"); return false; }
	if (now.IsNotEmpty() && Chosen(key, now)) { Log("keys: %s is taken (%s): %s not bound there", b.key, now.GetChars(), b.command); return false; }
	for (int k = 1; k < NUM_KEYS; k++)
		if (!Pad(k) && Bindings.GetBinding(k).CompareNoCase(b.command) == 0) Bindings.SetBind(k, "");
	Bindings.SetBind(key, b.command);
	Log("keys: bound %s to %s", b.key, b.command);
	return true;
}
}

// From DD_FindNpcFrame (bridge frames only). Does nothing after the first call or once the config has the layout.
void DD_DefaultKeysTestFrame(); // dd_defaultkeys_test.cpp, -ddkeytest only

void DD_DefaultKeys()
{
	DD_DefaultKeysTestFrame();
	static bool checked;
	if (checked) return;
	checked = true;
	FBaseCVar *done = FindCVar("dd_keys_layout", nullptr); // the Doomerfall mod's; nothing to do without it
	const int had = done ? done->GetGenericRep(CVAR_Int).Int : 2;
	if (had >= 2) return;
	FBaseCVar *findNpc = FindCVar("dd_findnpc_keyset", nullptr);
	const bool findNpcSet = findNpc && findNpc->GetGenericRep(CVAR_Bool).Bool; // set by the old Find NPC default
	int kept = 0;
	if (had < 1)
		for (const Bind &b : Layout) kept += !Apply(b, findNpcSet);
	for (const Bind &b : Layout2) kept += !Apply(b, findNpcSet);
	Log("keys: default layout 2 applied (config had %d), %d key%s kept as the player set them", had, kept, kept == 1 ? "" : "s");
	UCVarValue two;
	two.Int = 2;
	done->SetGenericRep(two, CVAR_Int);
}
