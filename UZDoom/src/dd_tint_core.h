#pragma once
// [Doomerfall] Material tint maths (dd_tint_core.cpp): exact port of the final Python method in
// tools/material_tint/final (owner-accepted 2026-12-07). No engine types, so it runs on the tint worker thread.
// Stages, each replaceable on its own: F14 Decide / Apply (f14split.py), TintNormal (method.tint_normal), TintFiring
// (method.tint_firing_split / tint_firing_glow), Nano (nano.py), and the per-gun choices (run.py).
#include <cstdint>
#include <functional>
#include <memory>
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

// Cache of the material-independent analysis (materialtint 07). Keys are a 128-bit hash of the analysed pixels, their
// size, the method version and the converter build, so a changed sprite or converter misses instead of reading stale
// data. Values are opaque bytes. MemCache keeps them in memory; the engine's file cache derives from it.
struct Key { uint64_t a = 0, b = 0; bool operator==(const Key &o) const { return a == o.a && b == o.b; } };
Key HashBytes(const void *p, size_t n, Key seed);
Key VersionKey();	// the method version and a hash of the gun drawing code (a cache file written by other code is discarded)
struct Cache
{
	virtual ~Cache() {}
	virtual bool Get(const Key &k, std::vector<uint8_t> &v) = 0;
	virtual void Put(const Key &k, std::vector<uint8_t> &&v) = 0;
};

// A frame split into its material-independent part (PrepareFrame: the analysis, alignment, masks and everything else
// that is the same in every material) and the per-material colouring (TintPrepared). Same output as Convert.
struct Prepared;
struct PreparedFree { void operator()(Prepared *p) const; };
typedef std::unique_ptr<Prepared, PreparedFree> PreparedPtr;
PreparedPtr PrepareFrame(const uint8_t *in, const uint8_t *P, int W, int H, const GunColours *gc, const GunOptions &o, Cache *c);
bool TintPrepared(const Prepared &p, const uint8_t *in, int mat, uint8_t *out);
size_t PreparedBytes(const Prepared &p);

// All images are RGBA8, W*H*4; out may not alias in. Each returns false when it changed nothing (out = in).
bool TintNormal(const uint8_t *in, int W, int H, int mat, const GunOptions &o, uint8_t *out);
bool Nano(const uint8_t *in, int W, int H, int mat, uint8_t *out);
// F and P are CanvasW x CanvasH canvases: the firing frame and its pre-shot frame.
bool TintFiring(const uint8_t *F, const uint8_t *P, int mat, const GunColours &gc, const GunOptions &o, uint8_t *out);
// The whole per-frame choice: nano / tint / tint then nano. P null for a normal frame (then in is any size).
bool Convert(const uint8_t *in, const uint8_t *P, int W, int H, int mat, const GunColours *gc, const GunOptions &o, uint8_t *out);

// A frame's per-pixel loops may be split across threads (gunflash 04). Each part is independent of the others and computes
// its pixels exactly as one thread would, so the result is the same on any number of threads. The engine sets the runner
// (dd_tint.cpp's pool: runs part(0) .. part(n - 1), returns when all are done); without one the loops run in order here.
using PartRunner = void (*)(int n, const std::function<void(int)> &part);
void SetPartRunner(PartRunner r);
// The last few decisions this thread remembers (DecideCached): what they hold, and freeing them (when drawing is idle).
size_t ScratchBytes();
void FreeScratch();
// fn(begin, end) over [0, n) in ranges of at least minPer (all of it in one range when n is small).
void ForRanges(int n, int minPer, const std::function<void(int begin, int end)> &fn);

// Colour maths and numpy-exact helpers, shared with the ammo flash layer (dd_flash.cpp).
double SrgbToLinear(uint8_t v);
void LinearToLab(const double *lin, double *lab);	// no clamping
void LabToLinear(const double *lab, double *lin);
uint8_t LinearToSrgb8(double lin);					// clamps to 0..1 first
double PairwiseSum(const double *a, size_t n);		// numpy's sum of a 1-D array
double Percentile(const std::vector<double> &sorted, double p);	// numpy's linear method, p in 0..100
double SmoothStep(double a, double b, double x);
double PyMod(double a, double m);					// Python's %
// F14's metal weight per pixel (material_tint_F14.analyse()['m']) of an RGBA image.
std::vector<double> MetalWeight(const uint8_t *rgba, int W, int H);
}
