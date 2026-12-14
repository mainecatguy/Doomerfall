#pragma once
// [Doomerfall] Ammo flashes on firing frames (dd_flash.cpp): a 1:1 port of tools/flash_layers (decompose.py, resize.py,
// recolour.py, ammo_fx.py, gun_metal.py), the owner's reference. No engine types, so it runs on the tint worker thread.
//
// A firing frame is split once into layers (Decompose): the gun, the shot's light on it, the flash and the halo. An ammo's
// recipe then redraws the flash (ApplyAmmo: size, lance, colour), and Compose puts the gun back under it, in a
// Daggerfall metal or its own look. Images are CanvasW x CanvasH RGBA canvases (ddtint::CanvasW, the Python's canvas).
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

// One ammo's flash layers on one frame (ammo_fx.apply up to the metal): the same in every metal.
struct Shot
{
	Image flash, halo;
	std::vector<double> change;
	double kept = 1;					// new flash area / old (resize_flash)
};
Shot ApplyAmmo(const Decomp &d, int ammo, const char *gun);

// The frame with the shot drawn on it: the gun in metal (ddtint material index) or its own (-1). out: a whole canvas.
void Compose(const Decomp &d, const Shot &s, int metal, uint8_t *out);

// ammo_fx.SWAP_FRAME: a firing frame drawn as another frame of the same gun, moved down, for every ammo but Regular.
// Returns the other frame's name and sets down, or null.
const char *SwapFrame(const char *frame, int &down);
// The swap's move: the composed other frame shifted down; rows below its gun's lowest row are cleared.
void SwapShift(const Decomp &other, int down, uint8_t *canvas);

// Worker time per stage of drawing a gun, summed since the last reset: for the logs and -ddflashtime. Compose's metal
// stage is inside Compose, and Pick and Split are what a firing frame's layers cost the first time.
enum Stage { StageTint, StagePick, StageSplit, StageAmmo, StageCompose, StageMetal, NSTAGE };
extern const char *const StageNames[NSTAGE];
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
}
