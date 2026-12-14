#pragma once
// [Doomerfall] Ammo flashes on firing frames (dd_flash.cpp): a 1:1 port of tools/flash_layers (decompose.py, resize.py,
// recolour.py, ammo_fx.py, gun_metal.py), the owner's reference. No engine types, so it runs on the tint worker thread.
//
// A firing frame is split once into layers (Decompose): the gun, the shot's light on it, the flash and the halo; MakePrep
// adds what the ammo steps read from them. An ammo's recipe then redraws the flash (ApplyAmmo: size, lance, colour), and
// Compose puts the gun back under it, in a Daggerfall metal or its own look. Images are CanvasW x CanvasH RGBA canvases (ddtint::CanvasW, the Python's canvas).
#include <atomic>
#include <cstdint>
#include <vector>
#include "dd_tint_core.h"

namespace ddflash
{
using Image = std::vector<uint8_t>;		// RGBA, ddtint::CanvasW x CanvasH
using Mask = std::vector<uint8_t>;		// 0 / 1 per pixel

// The ten ammo tiers, lowest first (ammo_fx.AMMO; Daggerfall's tier numbers).
enum Ammo { Regular, Steel, Silver, Moonstone, Dwemer, Adamantium, Orichalcum, Mithril, Ebony, Daedric, NAMMO };
extern const char *const AmmoNames[NAMMO];

struct Decomp
{
	enum Kind { Overlay, Baked, Redrawn } kind = Overlay;
	Image gun;							// the gun with no flash and no glow
	std::vector<double> change;			// W*H*3 linear RGB: the shot's light on the gun (signed), 0 elsewhere
	Image flash, halo;					// the flame (resizable); gold light on the barrel (never resized)
	Mask light;							// pixels that carry the change
};

// decompose.align_whole: the shift (sy, sx), within 12 px, that makes the most pixels of P identical to F's. Returns
// that number of pixels.
int AlignWhole(const uint8_t *F, const uint8_t *P, int &sy, int &sx);

// decompose.pick_pre: the candidate (normal frames of the same sprite set, in sequence order) that matches the firing
// frame best after its whole shift, and that shift; index -1 if even the best matches too little.
struct Pick { int index = -1, sy = 0, sx = 0; };
Pick PickPre(const uint8_t *F, const std::vector<const uint8_t *> &candidates);

// decompose.decompose with its hints, given P's whole shift (sy, sx) from AlignWhole or PickPre. frame: the firing frame's sprite name
// (NOT_FLASH, LIT_GUN); halo: the gun is in Settings.halo_guns.
Decomp Decompose(const uint8_t *F, const uint8_t *P, int sy, int sx, const ddtint::GunColours &gc, const char *frame, bool halo);

// Everything about one firing frame that neither the ammo nor the metal changes, worked out once (MakePrep) and kept in
// memory and on disk (WritePrep, ReadPrep). The layers hold the barrel alignment (the gun is the pre-shot frame moved onto
// the firing frame) and the heat glow (light, change: where the shot lights the gun, and how). The rest are the figures
// the ammo steps read from the layers alone.
struct Prep
{
	Decomp d;							// its light and change are moved into the lists below (MakePrep, ReadPrep)
	// The shot's light as a list (gunflash 04: a few thousand pixels instead of whole canvases): the lit pixels (y * W + x,
	// ascending), each one's change (3 per pixel, linear RGB) and whether it is grey metal (gun_metal.lit_gun: light and
	// analyse(gun)['m'] > .5).
	std::vector<int32_t> lit;
	std::vector<double> change;
	Mask greyMetal;
	bool anyLight = false, anyGun = false, anyHalo = false;
	int flashPx = 0, fy0 = 0, fy1 = -1, fx0 = 0, fx1 = -1;	// the flash's pixel count and box (fy1 < 0: no flash)
	bool rimOk = false; double rimLo = 0, rimHi = 0;	// ammo_fx.rim_weight's percentiles of the flash
	bool hasHue = false; double hue = 0;	// recolour.main_hue of the flash and halo, degrees
	// resize.resize_map's lookup: for each pixel of the box (ry0, rx0, rh x rw) the gun's biggest flash can reach, its
	// nearest gun-outline pixel (y * W + x), or -1 for a gun pixel or none
	int ry0 = 0, rx0 = 0, rh = 0, rw = 0;
	std::vector<int32_t> nearest;
	// The rows [r0, r1) anything of this frame can be drawn in, for any ammo (the layers, the resize box, a lance's reach):
	// the whole-canvas loops skip the rest (gunflash 04). Worked out by MakePrep and ReadPrep, not stored.
	int r0 = 0, r1 = 0;
};
Prep MakePrep(Decomp d, const char *gun);

// A Prep as it is kept between draws (gun memory, 2026-12-14): its three layers cropped to the box of their non-zero
// bytes, as the flash file stores them, so a kept frame costs about its gun's size, not three whole canvases. Unpack
// gives back the whole-canvas Prep the drawing steps read, exactly.
struct Packed
{
	struct Box { int y0 = 0, x0 = 0, h = 0, w = 0; Image px; };
	Prep rest;							// everything but the layers: rest.d's canvases are empty
	Box gun, flash, halo;
	size_t Bytes() const;				// the memory it holds
};
Packed Pack(Prep p);
// Into p, a Prep reused frame after frame (one per drawing thread): its canvases keep their memory, and only the rows its
// last Unpack can have drawn (Prep::r0, r1) are cleared.
void Unpack(const Packed &k, Prep &p);

void WritePrep(const Prep &p, std::vector<uint8_t> &out);
bool ReadPrep(const uint8_t *data, size_t n, Prep &p);	// false: damaged (p is then unusable)
ddtint::Key PrepVersion();	// changes with this file's code (ddtint::VersionKey), so stored Preps of other code are not read

// One ammo's flash layers on one frame (ammo_fx.apply up to the metal): the same in every metal.
struct Shot
{
	Image flash, halo;					// halo: empty when the frame has none
	std::vector<double> change;			// per pixel of Prep::lit, 3 each
	double kept = 1;					// new flash area / old (resize_flash)
};
void ApplyAmmo(const Prep &p, int ammo, const char *gun, Shot &s);	// s: reused, its canvases' memory kept
// Frees the canvases this thread keeps between frames (ApplyAmmo, Compose); they are made again on the next frame.
void FreeScratch();
size_t ScratchBytes();			// what this thread's canvases hold now
size_t PrepBytes(const Prep &p);	// what a whole-canvas Prep holds (a drawing thread's unpacked one)

// The frame with the shot drawn on it: the gun in metal (ddtint material index) or its own (-1). out: a whole canvas.
// analyses: where the lit gun's F14 analysis is kept (it changes with the ammo's light, so it is keyed by the pixels).
void Compose(const Prep &p, const Shot &s, int metal, ddtint::Cache *analyses, uint8_t *out);

// ammo_fx.SWAP_FRAME: a firing frame drawn as another frame of the same gun, moved down, for every ammo but Regular.
// Returns the other frame's name and sets down, or null.
const char *SwapFrame(const char *frame, int &down);
// The swap's move: the composed other frame shifted down; rows below its gun's lowest row are cleared.
void SwapShift(const Decomp &other, int down, uint8_t *canvas);

// Worker time on flash frames, summed: whole flash frames, and of that their layers. Defined in dd_flash_time.cpp (test
// only, -ddflashtime); dd_tint.cpp starts one clock per stage.
enum Stage { StageFlash, StageLayers, NSTAGE };
extern std::atomic<int64_t> stageNs[NSTAGE];
struct StageClock
{
	Stage stage; int64_t t0;
	explicit StageClock(Stage s);
	~StageClock();
};

bool IsHaloGun(const char *gun);
// sprites.UNMARKED_SHOTS: a firing frame DRLA does not mark Bright (the Stealth Rifle's second flash frame).
bool IsUnmarkedShot(const char *frame);
// sprites.NOT_SHOTS: a sprite DRLA marks Bright that is not a shot (the Widowmaker's screen). frame: a sprite or frame name.
bool IsNotShot(const char *frame);
}
