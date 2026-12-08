#pragma once
// [Doomerfall] Material tint maths (dd_tint_core.cpp): exact port of the final Python method in
// tools/material_tint/final (owner-accepted 2026-12-07). No engine types, so it runs on the tint worker thread.
// Stages, each replaceable on its own: F14 Decide / Apply (f14split.py), TintNormal (method.tint_normal), TintFiring
// (method.tint_firing_split / tint_firing_glow), Nano (nano.py), and the per-gun choices (run.py).
#include <cstdint>
#include <vector>

namespace ddtint
{
enum { Silver, Elven, Dwarven, Mithril, Adamantium, Ebony, Orcish, Daedric, NMAT };	// Daggerfall material - 2
extern const char *const Names[NMAT];
bool Init();

// Firing frames are converted on the Python reference's canvas: the sprite's offset point sits at (CanvasX, CanvasY).
// The frame alignment depends on where the sprite sits on it (its block grid starts at the canvas corner).
constexpr int CanvasW = 640, CanvasH = 480, CanvasX = 200, CanvasY = 120;

// run.py's per-gun choices, from the gun's class name.
struct GunOptions
{
	enum Conv { Normal, NanoOnly, TintThenNano } conv = Normal;
	bool glint = false;		// method.GLINT_GUNS: speck fix + tinted glints
	bool glow = false;		// method.GLOW_MAP_GUNS: glow map on firing frames
};
GunOptions OptionsFor(const char *gunClass);

// Colours of the gun's normal frames (drla.gun_colour_table): 5 bits per channel, +-1 step on one channel.
struct GunColours
{
	std::vector<uint8_t> t = std::vector<uint8_t>(1 << 15, 0);
	void Add(const uint8_t *rgba, int W, int H);
};

// All images are RGBA8, W*H*4; out may not alias in. Each returns false when it changed nothing (out = in).
bool TintNormal(const uint8_t *in, int W, int H, int mat, const GunOptions &o, uint8_t *out);
bool Nano(const uint8_t *in, int W, int H, int mat, uint8_t *out);
// F and P are CanvasW x CanvasH canvases: the firing frame and its pre-shot frame.
bool TintFiring(const uint8_t *F, const uint8_t *P, int mat, const GunColours &gc, const GunOptions &o, uint8_t *out);
// The whole per-frame choice: nano / tint / tint then nano. P null for a normal frame (then in is any size).
bool Convert(const uint8_t *in, const uint8_t *P, int W, int H, int mat, const GunColours *gc, const GunOptions &o, uint8_t *out);
}
