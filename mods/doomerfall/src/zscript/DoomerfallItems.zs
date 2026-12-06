// A Daggerfall loot pile in the Doom world. Daggerfall owns it: this actor only shows the latest list. The engine
// (dd_items.cpp DD_ItemsTick) spawns, moves and removes these and the containers below, and calls Show.
class DoomerfallWorldItem : Actor
{
	String dfId;
	int dfGeneration;
	int dfCount;

	Default
	{
		+NOINTERACTION
		+NOBLOCKMAP
		+NOGRAVITY
		+DONTSPLASH
		+NOTONAUTOMAP
		Radius 8;
		Height 16;
	}

	States
	{
	Spawn:
		BON1 A -1; // Shown only if the item sprite package is missing.
		Stop;
	}

	// A dropped pile of one ammo type (DoomerfallAmmoPileArt.cs): record is the type, plus 4 for a box's worth.
	const AmmoArchive = 9100;
	// Doom's own pickup sprites, which DRLA's ammo pickups also use: clip, shells, rocket, cell, then their boxes.
	static const String AmmoSprites[] = { "CLIPA0", "SHELA0", "ROCKA0", "CELLA0", "AMMOA0", "SBOXA0", "BROKA0", "CELPA0" };

	void Show(int archive, int record, double width, double height)
	{
		if (archive == AmmoArchive && ShowAmmo(record)) return;
		TextureID tex = TexMan.CheckForTexture(String.Format("DP%03d%03d", archive, record), TexMan.Type_Any);
		if (!tex.IsValid()) tex = TexMan.CheckForTexture("DPNOSPR", TexMan.Type_Any);
		if (!tex.IsValid()) return;
		int w, h;
		[w, h] = TexMan.GetSize(tex);
		if (w <= 0 || h <= 0) return;
		picnum = tex;
		scale = (width > 0 ? width / w : 1, height > 0 ? height / h : 1);
	}

	bool ShowAmmo(int record)
	{
		if (record < 0 || record >= AmmoSprites.Size()) return false;
		TextureID tex = TexMan.CheckForTexture(AmmoSprites[record], TexMan.Type_Sprite);
		if (!tex.IsValid()) return false;
		picnum = tex;
		scale = (1, 1);
		return true;
	}
}

// A Daggerfall furniture container, such as a shop shelf or a wardrobe. The furniture itself is map geometry, so this
// only holds the box that Use aims at (dd_items.cpp). It sits at the bottom center of the box.
class DoomerfallWorldContainer : Actor
{
	String dfId;
	int dfGeneration;
	double dfMinX, dfMinY, dfMinZ, dfMaxX, dfMaxY, dfMaxZ;

	Default
	{
		+NOINTERACTION
		+NOBLOCKMAP
		+NOGRAVITY
		+DONTSPLASH
		+NOTONAUTOMAP
		RenderStyle "None";
		Radius 8;
		Height 16;
	}

	States
	{
	Spawn:
		TNT1 A -1;
		Stop;
	}
}
