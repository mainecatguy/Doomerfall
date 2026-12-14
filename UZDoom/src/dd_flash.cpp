// [Doomerfall] Ammo flashes on firing frames: a 1:1 port of tools/flash_layers (owner's reference, commit 71c07a97).
// Each function names the Python it follows; where the C++ and the Python differ, the Python is right (owner, 2026-12-13).
// Exactness follows dd_tint_core.cpp's notes: numpy's FMA chain for OKLab, pairwise sums, linear percentiles, x ** .5 as
// sqrt, x ** 2 as x * x, np.rint and round() as round-half-even.
#include <algorithm>
#include <cmath>
#include <cstring>
#include <string>
#include "dd_flash.h"

namespace ddflash
{
using ddtint::CanvasW;
using ddtint::CanvasH;
using std::vector;
typedef vector<double> VD;
static constexpr int W = CanvasW, H = CanvasH, N = W * H;
static const double PI = 3.141592653589793238462643383279502884, R2D = 180.0 / PI, D2R = PI / 180.0;

const char *const AmmoNames[NAMMO] = {"Regular", "Steel", "Silver", "Moonstone", "Dwemer", "Adamantium", "Orichalcum", "Mithril", "Ebony", "Daedric"};

// ================================================================ the owner's tables (decompose.py, ammo_fx.py)

// decompose.NOT_FLASH: a hand-drawn outline of the gun and hand on single frames the general rules split wrongly. As PIL fills
// it: one span per row from `top`, then every row from `full` down is whole. Written by tools/flash_layers/hint_spans.py.
struct Span { short x0, x1; };
struct NotFlash { const char *frame; int top, full; vector<Span> rows; };
static const NotFlash NOT_FLASH[] = {
	{"HUNTC0", 231, 258, {{358, 360}, {358, 360}, {357, 361}, {357, 361}, {356, 362}, {355, 363}, {354, 364}, {353, 365}, {352, 366}, {351, 367}, {350, 368}, {349, 369}, {347, 370}, {346, 371}, {345, 372}, {345, 373}, {344, 374}, {343, 375}, {342, 377}, {342, 378}, {341, 378}, {340, 379}, {340, 380}, {339, 380}, {338, 381}, {338, 381}, {337, 382}}},
	{"MMAXB0", 200, 247, {{358, 358}, {357, 359}, {356, 360}, {355, 361}, {354, 362}, {354, 363}, {353, 363}, {353, 364}, {352, 364}, {352, 365}, {352, 365}, {352, 365}, {352, 365}, {351, 366}, {351, 366}, {351, 366}, {351, 366}, {351, 366}, {351, 366}, {351, 366}, {350, 367}, {350, 367}, {350, 367}, {350, 367}, {349, 368}, {347, 370}, {346, 371}, {346, 371}, {345, 372}, {345, 372}, {345, 372}, {344, 373}, {344, 373}, {344, 373}, {343, 373}, {343, 373}, {342, 374}, {342, 374}, {342, 374}, {342, 374}, {342, 374}, {342, 374}, {342, 374}, {342, 374}, {342, 374}, {342, 374}, {342, 374}}},
	{"RCP9C0", 209, 241, {{352, 368}, {352, 368}, {352, 369}, {352, 369}, {352, 370}, {352, 370}, {352, 370}, {349, 370}, {349, 370}, {349, 370}, {349, 370}, {349, 370}, {349, 370}, {349, 371}, {349, 371}, {349, 371}, {349, 371}, {349, 371}, {349, 371}, {349, 371}, {349, 372}, {348, 373}, {346, 374}, {345, 375}, {344, 376}, {343, 377}, {342, 378}, {342, 378}, {341, 379}, {341, 380}, {340, 380}, {170, 381}}},
	{"GCBPD0", 214, 230, {{350, 369}, {350, 369}, {350, 370}, {349, 370}, {349, 370}, {349, 370}, {349, 371}, {349, 371}, {348, 371}, {348, 371}, {348, 372}, {348, 372}, {348, 372}, {347, 372}, {347, 373}, {347, 373}}},
	{"GCBPE0", 215, 236, {{350, 370}, {350, 370}, {350, 370}, {350, 370}, {350, 370}, {349, 371}, {349, 371}, {349, 371}, {349, 371}, {349, 371}, {349, 371}, {349, 371}, {349, 371}, {349, 371}, {348, 372}, {348, 372}, {348, 372}, {348, 372}, {348, 372}, {232, 461}, {116, 551}}},
	{"QCPSB0", 229, 244, {{357, 362}, {356, 363}, {354, 365}, {353, 366}, {353, 366}, {352, 367}, {351, 367}, {351, 368}, {351, 368}, {350, 368}, {350, 369}, {350, 369}, {350, 369}, {349, 370}, {348, 371}}},
	{"STELB0", 203, 214, {{359, 359}, {358, 360}, {357, 360}, {356, 361}, {356, 362}, {355, 362}, {355, 363}, {354, 363}, {354, 363}, {353, 364}, {353, 364}}},
	{"STELC0", 208, 220, {{358, 360}, {358, 361}, {357, 362}, {356, 363}, {356, 363}, {355, 364}, {355, 364}, {354, 365}, {354, 365}, {353, 365}, {353, 365}, {353, 365}}},
};
// decompose.LIT_GUN: a NOT_FLASH frame whose gun is painted over with the flash's light -> where the pre-shot frame sits on it.
struct LitGun { const char *frame; int dy, dx; };
static const LitGun LIT_GUN[] = {{"GCBPD0", 1, -2}, {"GCBPE0", 1, -1}};

// ammo_fx.AMMO: each ammo's recipe. Unset fields keep the Python's defaults.
struct Step
{
	enum Kind { Size, Lance, Colour, RimTint, Fire, Light, Core } kind;
	double size = 1;					// Size
	double hue = 0;						// Colour (target OKLab hue), Light
	double turn = 0, lift = 0, chroma = 1;	// RimTint; Core (lift, chroma); Fire (lift)
	double rim = 0, core = 95, reach = .5, pale = 0;	// Fire
	double strength = 1;				// Light
};
static Step SizeStep(double s) { Step t{Step::Size}; t.size = s; return t; }
static Step ColourStep(double h) { Step t{Step::Colour}; t.hue = h; return t; }
static Step RimTintStep(double turn, double lift, double chroma) { Step t{Step::RimTint}; t.turn = turn; t.lift = lift; t.chroma = chroma; return t; }
static Step CoreStep(double lift, double chroma) { Step t{Step::Core}; t.lift = lift; t.chroma = chroma; return t; }
static Step FireStep(double rim, double lift = 0, double pale = 0, double core = 95, double reach = .5)
{ Step t{Step::Fire}; t.rim = rim; t.lift = lift; t.pale = pale; t.core = core; t.reach = reach; return t; }
static Step LightStep(double hue, double strength) { Step t{Step::Light}; t.hue = hue; t.strength = strength; return t; }

static const vector<Step> AMMO[NAMMO] = {
	/* Regular */    {},
	/* Steel */      {SizeStep(1.10)},
	/* Silver */     {SizeStep(.85), ColourStep(271)},
	/* Moonstone */  {SizeStep(.65), RimTintStep(-14, .05, .8)},
	/* Dwemer */     {SizeStep(1.30), CoreStep(.20, .3), FireStep(50, -.04, .75), LightStep(50, .3)},
	/* Adamantium */ {Step{Step::Lance}, CoreStep(.20, .43), FireStep(92, .26, .5, 96), LightStep(92, .5)},
	/* Orichalcum */ {SizeStep(1.20), CoreStep(-.04, 3), FireStep(28, -.16, 0, 142, 1.6), LightStep(93, .8)},
	/* Mithril */    {SizeStep(.70), FireStep(185)},
	/* Ebony */      {SizeStep(1.40), FireStep(305, -.06)},
	/* Daedric */    {SizeStep(1.50), RimTintStep(-6, -.20, .85)},
};
static const double SMALLEST = .65, BIGGEST = 1.50;	// the recipes' smallest and biggest sizes

// ammo_fx.FLASH_LIMITS: the owner's smallest and biggest flash size on single guns, in % (0: no limit).
struct Limits { const char *gun; int min, max; };
static const Limits FLASH_LIMITS[] = {
	{"RLTrigun", 0, 120}, {"RLAntiMaterielRifle", 0, 100}, {"RLAutocannon", 0, 125}, {"RLBulletstormChaingun", 0, 130},
	{"RLBulletstormRifle", 0, 130}, {"RLBurstCannonChaingun", 80, 0}, {"RLDeathsGaze", 0, 125}, {"RLDemolitionAmmoHandcannon", 0, 130},
	{"RLConquerorShotgun", 0, 130}, {"RLGatlingGun", 0, 120}, {"RLHeavyHuntingShotgun", 0, 125}, {"RLHighPowerHandcannon", 0, 125},
	{"RLHighPowerVanguardRifle", 0, 130}, {"RLMarksmanRifle", 0, 100}, {"RLRCP90", 100, 100}, {"RLSpeedloaderPistol", 0, 120},
	{"RLChaingun", 100, 100}, {"RLDemolitionAmmoChaingun", 100, 100}, {"RLQuadShotgun", 100, 0},
};
// ammo_fx.USE_LIGHT_COLORS: the dark ammos keep their colours but not their darkening.
static const char *const USE_LIGHT_COLORS[] = {"RLHighPowerVanguardRifle", "RLHighPowerMarksmanRifle", "RLMarksmanRifle", "RLAssaultRifleBattleRifle",
	"RLSniperRifle", "RLStealthRifle", "RLStormCombatPistol", "RLStormMarksmanPistol", "RLStormPistol"};
static bool IsDark(int ammo) { return ammo == Orichalcum || ammo == Ebony || ammo == Daedric; }	// ammo_fx.DARK_AMMO
// ammo_fx.COLOURS_OF: on these guns Orichalcum takes Mithril's colours and keeps its own size.
static const char *const ORICHALCUM_AS_MITHRIL[] = {"RLMarksmanRifle", "RLAssaultRifleBattleRifle", "RLSniperRifle"};
// ammo_fx.DRAWN_AS: RLWidowmakerSMG draws these ammos with Steel's whole flash (their colours break up into specks).
static int DrawnAs(const std::string &gun, int ammo)
{
	return gun == "RLWidowmakerSMG" && (ammo == Dwemer || ammo == Adamantium || ammo == Orichalcum || ammo == Mithril) ? Steel : ammo;
}
static const char *const NO_LANCE[] = {"RLRCP90"};	// its flash leaves both sides: no one place for a lance

template <size_t n> static bool Listed(const char *const (&list)[n], const std::string &s)
{
	for (const char *e : list) if (s == e) return true;
	return false;
}

bool IsHaloGun(const char *gun) { return gun && !strcmp(gun, "RLShotgun"); }	// decompose.Settings.halo_guns
bool IsUnmarkedShot(const char *frame) { return frame && !stricmp(frame, "STELC0"); }	// sprites.UNMARKED_SHOTS
bool IsNotShot(const char *frame)	// sprites.NOT_SHOTS: the Widowmaker's screen, Bright because it glows
{
	static const char *const NOT_SHOTS[] = {"WSMX", "WSMS", "WSMF", "WSMN", "WSMQ"};
	if (frame) for (const char *s : NOT_SHOTS) if (!strnicmp(frame, s, 4)) return true;
	return false;
}

const char *SwapFrame(const char *frame, int &down)	// ammo_fx.SWAP_FRAME
{
	if (frame && !strcmp(frame, "JOTDD0")) { down = 14; return "JOTDC0"; }
	return nullptr;
}

// ammo_fx.gun_size: an ammo's size after the gun's FLASH_LIMITS (a straight line through 100%).
static double GunSize(double size, const std::string &gun)
{
	const bool grow = size > 1;
	int limit = 0;
	for (const Limits &l : FLASH_LIMITS) if (gun == l.gun) limit = grow ? l.max : l.min;
	if (!limit || size == 1) return size;
	const double end = grow ? BIGGEST : SMALLEST;
	return 1 + (size - 1) * (limit / 100.0 - 1) / (end - 1);
}

// ammo_fx.recipe: an ammo's steps on this gun, after its limits and tags.
static vector<Step> Recipe(int ammo, const std::string &gun)
{
	ammo = DrawnAs(gun, ammo);
	vector<Step> steps = AMMO[ammo];
	if (ammo == Orichalcum && Listed(ORICHALCUM_AS_MITHRIL, gun))
	{
		vector<Step> own;
		for (const Step &s : steps) if (s.kind == Step::Size) own.push_back(s);
		for (const Step &s : AMMO[Mithril]) if (s.kind != Step::Size) own.push_back(s);
		steps = own;
	}
	if (Listed(NO_LANCE, gun)) steps.erase(std::remove_if(steps.begin(), steps.end(), [](const Step &s) { return s.kind == Step::Lance; }), steps.end());
	if (Listed(USE_LIGHT_COLORS, gun) && IsDark(ammo)) for (Step &s : steps) s.lift = std::max(s.lift, 0.0);
	for (Step &s : steps) if (s.kind == Step::Size) s.size = GunSize(s.size, gun);
	return steps;
}

// ================================================================ pixels and colour (imgops.py, recolour.py)
static bool On(const uint8_t *img, int i) { return img[i * 4 + 3] > 0; }
static bool On(const Image &img, int i) { return img[i * 4 + 3] > 0; }
static double Lin(uint8_t v) { return ddtint::SrgbToLinear(v); }
static double Lightness(const uint8_t *p)	// imgops.lightness: OKLab L
{
	const double lin[3] = {Lin(p[0]), Lin(p[1]), Lin(p[2])}; double lab[3];
	ddtint::LinearToLab(lin, lab);
	return lab[0];
}
static void LabOf(const double *lin, double *lab)	// recolour.lab
{
	const double c[3] = {std::max(lin[0], 0.0), std::max(lin[1], 0.0), std::max(lin[2], 0.0)};
	ddtint::LinearToLab(c, lab);
}
static void LabOf8(const uint8_t *p, double *lab) { const double lin[3] = {Lin(p[0]), Lin(p[1]), Lin(p[2])}; LabOf(lin, lab); }
static double Saturation(const uint8_t *p)	// imgops.saturation: HSV
{
	const double mx = std::max({p[0], p[1], p[2]}), mn = std::min({p[0], p[1], p[2]});
	return mx > 0 ? (mx - mn) / std::max(mx, 1.0) : 0;
}
static double Hue(const uint8_t *p)	// imgops.hue: HSV, degrees
{
	const double r = p[0] / 255.0, g = p[1] / 255.0, b = p[2] / 255.0;
	const double mx = std::max({r, g, b}), mn = std::min({r, g, b}), c = mx - mn + 1e-9;
	return (mx == r ? ddtint::PyMod((g - b) / c, 6) : mx == g ? (b - r) / c + 2 : (r - g) / c + 4) * 60;
}
static bool Differs(const uint8_t *a, const uint8_t *b, int n)	// imgops.differs, one pixel
{
	return std::abs(a[0] - b[0]) >= n || std::abs(a[1] - b[1]) >= n || std::abs(a[2] - b[2]) >= n;
}
static int ColourKey(const uint8_t *p) { return ((p[0] >> 3) << 10) | ((p[1] >> 3) << 5) | (p[2] >> 3); }	// sprites.colour_key
static int Count(const Mask &m) { int n = 0; for (uint8_t v : m) n += v; return n; }
static bool Any(const Mask &m) { for (uint8_t v : m) if (v) return true; return false; }
static Mask Drawn(const uint8_t *img) { Mask m(N); for (int i = 0; i < N; i++) m[i] = On(img, i); return m; }
static Mask Drawn(const Image &img) { return Drawn(img.data()); }

// recolour.fit_gamut: lower chroma (14 halvings) until the colour fits; -> linear RGB clipped to 0..1.
static void FitGamut(const double *lab, double *rgb)
{
	auto in = [](const double *r) { for (int c = 0; c < 3; c++) if (r[c] < -1e-6 || r[c] > 1 + 1e-6) return false; return true; };
	ddtint::LabToLinear(lab, rgb);
	if (!in(rgb))
	{
		double lo = 0, hi = 1, t[3], r[3];
		for (int it = 0; it < 14; it++)
		{
			const double mid = (lo + hi) / 2;
			t[0] = lab[0]; t[1] = lab[1] * mid; t[2] = lab[2] * mid;
			ddtint::LabToLinear(t, r);
			(in(r) ? lo : hi) = mid;
		}
		t[0] = lab[0]; t[1] = lab[1] * lo; t[2] = lab[2] * lo;
		ddtint::LabToLinear(t, rgb);
	}
	for (int c = 0; c < 3; c++) rgb[c] = std::clamp(rgb[c], 0.0, 1.0);
}
static void LabTo8(const double *lab, uint8_t *p) { double rgb[3]; FitGamut(lab, rgb); for (int c = 0; c < 3; c++) p[c] = ddtint::LinearToSrgb8(rgb[c]); }

// imgops.grow: the mask grown by n px (4-neighbour steps).
static Mask Grow(Mask m, int n)
{
	for (int k = 0; k < n; k++)
	{
		Mask g = m;
		for (int y = 0; y < H; y++)
			for (int x = 0; x < W; x++)
			{
				const int i = y * W + x;
				if (m[i]) continue;
				g[i] = (y > 0 && m[i - W]) || (y < H - 1 && m[i + W]) || (x > 0 && m[i - 1]) || (x < W - 1 && m[i + 1]);
			}
		m.swap(g);
	}
	return m;
}
// The 4-connected pixels of `within` reached from the seeds (imgops.flood, for seeds inside `within`).
static void Fill(Mask &out, const Mask &within, vector<int> &stack)
{
	while (!stack.empty())
	{
		const int i = stack.back(); stack.pop_back();
		const int y = i / W, x = i % W;
		const int nb[4] = {y > 0 ? i - W : -1, y < H - 1 ? i + W : -1, x > 0 ? i - 1 : -1, x < W - 1 ? i + 1 : -1};
		for (int j : nb) if (j >= 0 && within[j] && !out[j]) { out[j] = 1; stack.push_back(j); }
	}
}
static Mask Flood(const Mask &seed, const Mask &within)
{
	Mask out = seed; vector<int> stack;
	for (int i = 0; i < N; i++) if (seed[i]) stack.push_back(i);
	Fill(out, within, stack);
	return out;
}
// imgops.biggest_piece: the largest 4-connected piece; the first found (row-major) on a tie. One label per pixel (gunflash
// 04: not a whole mask per piece), the pieces numbered in the order they are found.
static Mask BiggestPiece(const Mask &m)
{
	vector<int> lbl(N, 0), stack; int pieces = 0, best = 0, bestN = 0;
	for (int i = 0; i < N; i++)
	{
		if (!m[i] || lbl[i]) continue;
		const int id = ++pieces; int n = 1;
		lbl[i] = id; stack.push_back(i);
		while (!stack.empty())
		{
			const int c = stack.back(); stack.pop_back();
			const int y = c / W, x = c % W;
			const int nb[4] = {y > 0 ? c - W : -1, y < H - 1 ? c + W : -1, x > 0 ? c - 1 : -1, x < W - 1 ? c + 1 : -1};
			for (int j : nb) if (j >= 0 && m[j] && !lbl[j]) { lbl[j] = id; n++; stack.push_back(j); }
		}
		if (n > bestN) { bestN = n; best = id; }
	}
	Mask out(N, 0);
	if (best) for (int i = 0; i < N; i++) out[i] = lbl[i] == best;
	return out;
}
// imgops.shift: moved by (sy, sx); empty where nothing lands.
static Image Shift(const uint8_t *img, int sy, int sx)
{
	Image out(size_t(N) * 4, 0);
	for (int y = std::max(0, sy); y < std::min(H, H + sy); y++)
		for (int x = std::max(0, sx); x < std::min(W, W + sx); x++)
			memcpy(&out[(size_t(y) * W + x) * 4], img + (size_t(y - sy) * W + x - sx) * 4, 4);
	return out;
}
static Image Layer(const uint8_t *F, const Mask &m)	// decompose._layer: F where m, else empty
{
	Image out(size_t(N) * 4, 0);
	for (int i = 0; i < N; i++) if (m[i]) memcpy(&out[i * 4], F + i * 4, 4);
	return out;
}

// ================================================================ decomposition (decompose.py)
static const int ALIGN_REACH = 12;
static const double MIN_COVERAGE = .5, MATCH_DL = .06, EDGE_MAX_L = .45, OVERLAY_GUN_SAT = .35, OVERLAY_GREY_SAT = .2,
	OVERLAY_GREY_MAX_L = .85, FLAME_SAT = .8, FLAME_MIN_SHARE = .05, REDRAWN_SAT = .1, MAX_UNEXPLAINED = .12,
	HALO_HUE0 = 15, HALO_HUE1 = 65, HALO_MIN_SAT = .3, HALO_MAX_SHARE = .2;
static const int LIGHT_MIN8 = 6, EDGE_REACH = 2, FLAME_MIN8 = 150;

// decompose.align_whole: the one shift of P that makes the most pixels identical to F (the first in (sy, sx) order on a
// tie). Returns that count: pixels drawn in both, with the same colour.
int AlignWhole(const uint8_t *F, const uint8_t *P, int &by, int &bx)
{
	const int reach = ALIGN_REACH;
	int ymin = H, ymax = -1, xmin = W, xmax = -1;
	for (int i = 0; i < N; i++)
		if (On(F, i) || On(P, i)) { const int y = i / W, x = i % W; ymin = std::min(ymin, y); ymax = std::max(ymax, y); xmin = std::min(xmin, x); xmax = std::max(xmax, x); }
	by = bx = 0;
	if (ymax < 0) return 0;
	const int y0 = std::max(ymin - reach, 0), x0 = std::max(xmin - reach, 0);
	const int bh = std::min(ymax + reach + 1, H) - y0, bw = std::min(xmax + reach + 1, W) - x0;
	const int32_t NoF = 1 << 24, NoP = 1 << 25;	// fillers for empty pixels: they never match
	vector<int32_t> f(size_t(bh) * bw), p(size_t(bh) * bw);	// packed colours
	for (int y = 0; y < bh; y++)
		for (int x = 0; x < bw; x++)
		{
			const int i = (y0 + y) * W + x0 + x;
			const uint8_t *a = F + i * 4, *b = P + i * 4;
			f[y * bw + x] = a[3] ? (a[0] << 16 | a[1] << 8 | a[2]) : NoF;
			p[y * bw + x] = b[3] ? (b[0] << 16 | b[1] << 8 | b[2]) : NoP;
		}
	// Only F's drawn pixels can match, so each shift compares only F's runs of drawn pixels, row by row.
	struct Run { int y, x0, x1; };
	vector<Run> runs;
	for (int y = 0; y < bh; y++)
		for (int x = 0; x < bw; x++)
			if (f[y * bw + x] != NoF)
			{
				const int start = x;
				while (x < bw && f[y * bw + x] != NoF) x++;
				runs.push_back({y, start, x});
			}
	int best = -1;
	for (int sy = -reach; sy <= reach; sy++)
		for (int sx = -reach; sx <= reach; sx++)
		{
			int n = 0;
			for (const Run &r : runs)
			{
				if (r.y - sy < 0 || r.y - sy >= bh) continue;
				const int32_t *fr = &f[r.y * bw], *pr = &p[(r.y - sy) * bw - sx];
				for (int x = std::max(r.x0, sx), end = std::min(r.x1, bw + sx); x < end; x++) n += fr[x] == pr[x];
			}
			if (n > best) { best = n; by = sy; bx = sx; }
		}
	return best;
}

Pick PickPre(const uint8_t *F, const vector<const uint8_t *> &candidates)	// decompose.pick_pre
{
	int drawn = 0, best = -1;
	for (int i = 0; i < N; i++) drawn += On(F, i);
	Pick pick;
	for (size_t c = 0; c < candidates.size(); c++)
	{
		int sy, sx;
		const int n = AlignWhole(F, candidates[c], sy, sx);	// the pixels the shifted candidate draws identically
		if (n > best) { best = n; pick = {int(c), sy, sx}; }
	}
	if (best < .3 * drawn) pick.index = -1;
	return pick;
}

// decompose.unlit: F's `own` pixels with the colour (OKLab a, b) of P; where P draws nothing, its nearest.
static Image Unlit(const uint8_t *F, const Mask &own, const Image &P)
{
	VD ab(size_t(N) * 2, 0); Mask have = Drawn(P);
	for (int i = 0; i < N; i++) if (have[i]) { double lab[3]; LabOf8(&P[i * 4], lab); ab[i * 2] = lab[1]; ab[i * 2 + 1] = lab[2]; }
	auto missing = [&] { for (int i = 0; i < N; i++) if (own[i] && !have[i]) return true; return false; };
	while (Any(have) && missing())
	{
		static const int STEPS[4][2] = {{0, 1}, {0, -1}, {1, 0}, {-1, 0}};
		for (const auto &st : STEPS)
		{
			const Mask was = have;
			for (int y = std::max(0, st[0]); y < std::min(H, H + st[0]); y++)
				for (int x = std::max(0, st[1]); x < std::min(W, W + st[1]); x++)
				{
					const int i = y * W + x, j = (y - st[0]) * W + x - st[1];
					if (!was[i] && was[j]) { ab[i * 2] = ab[j * 2]; ab[i * 2 + 1] = ab[j * 2 + 1]; have[i] = 1; }
				}
		}
	}
	Image out = Layer(F, own);
	for (int i = 0; i < N; i++)
		if (own[i]) { const double lab[3] = {Lightness(F + i * 4), ab[i * 2], ab[i * 2 + 1]}; LabTo8(lab, &out[i * 4]); }
	return out;
}

// decompose.redrawn_frame: the frame is its own gun (the `own` pixels); everything else it draws is flash. litGun: the
// pre-shot frame placed on it by a LIT_GUN hint, to take the shot's light off the gun.
static Decomp RedrawnFrame(const uint8_t *F, const Mask &own, const Image *litGun)
{
	Decomp d; d.kind = Decomp::Redrawn;
	Mask fm(N);
	for (int i = 0; i < N; i++) fm[i] = On(F, i) && !own[i];
	d.gun = litGun ? Unlit(F, own, *litGun) : Layer(F, own);
	d.light.assign(N, 0); d.change.assign(size_t(N) * 3, 0.0);
	if (litGun)
		for (int i = 0; i < N; i++)
			if (own[i] && Differs(F + i * 4, &d.gun[i * 4], 1))
			{
				d.light[i] = 1;
				for (int c = 0; c < 3; c++) d.change[i * 3 + c] = Lin(F[i * 4 + c]) - Lin(d.gun[i * 4 + c]);
			}
	d.flash = Layer(F, fm); d.halo.assign(size_t(N) * 4, 0);
	return d;
}

// decompose.find_halo: gold flash pixels touching the gun, plus the gold pixels connected to them.
static Mask FindHalo(const uint8_t *F, const Mask &flash, const Mask &gun)
{
	Mask gold(N);
	for (int i = 0; i < N; i++)
	{
		if (!flash[i]) { gold[i] = 0; continue; }
		const double h = Hue(F + i * 4);
		gold[i] = h >= HALO_HUE0 && h <= HALO_HUE1 && Saturation(F + i * 4) > HALO_MIN_SAT;
	}
	const Mask near = Grow(gun, 1); Mask seed(N);
	for (int i = 0; i < N; i++) seed[i] = gold[i] && near[i];
	Mask halo = Flood(seed, gold);
	if (Count(halo) > HALO_MAX_SHARE * std::max(Count(flash), 1)) halo.assign(N, 0);
	return halo;
}

static Mask NotFlashArea(const char *frame)	// decompose.not_flash_area, or empty without a hint
{
	for (const NotFlash &h : NOT_FLASH)
	{
		if (strcmp(frame, h.frame)) continue;
		Mask m(N, 0);
		for (size_t r = 0; r < h.rows.size(); r++) for (int x = h.rows[r].x0; x <= h.rows[r].x1; x++) m[(h.top + r) * W + x] = 1;
		std::fill(m.begin() + size_t(h.full) * W, m.end(), 1);
		return m;
	}
	return {};
}

Decomp Decompose(const uint8_t *F, const uint8_t *P, int sy, int sx, const ddtint::GunColours &gc, const char *frame, bool haloGun)
{
	Mask drawn(N), gunColour(N);
	VD LF(N, 0), satF(N, 0);
	for (int i = 0; i < N; i++)
	{
		drawn[i] = On(F, i);
		gunColour[i] = gc.t[ColourKey(F + i * 4)];
		if (drawn[i]) { LF[i] = Lightness(F + i * 4); satF[i] = Saturation(F + i * 4); }
	}
	const Image Pa = Shift(P, sy, sx);

	const Mask notFlash = NotFlashArea(frame);
	if (!notFlash.empty())
	{
		Mask own(N); for (int i = 0; i < N; i++) own[i] = drawn[i] && notFlash[i];
		for (const LitGun &l : LIT_GUN)
			if (!strcmp(frame, l.frame)) { const Image lit = Shift(P, l.dy, l.dx); return RedrawnFrame(F, own, &lit); }
		return RedrawnFrame(F, own, nullptr);
	}

	// decompose.frame_kind: baked if the frame draws over at least half of the shifted pre-shot gun
	int covered = 0, inPa = 0;
	for (int i = 0; i < N; i++) { inPa += On(Pa, i); covered += drawn[i] && On(Pa, i); }
	const bool baked = double(covered) / std::max(inPa, 1) >= MIN_COVERAGE;

	Decomp d;
	d.light.assign(N, 0); d.change.assign(size_t(N) * 3, 0.0);
	if (!baked)
	{
		// Overlay: the frame is only the flash, drawn over the gun. Gun parts it redraws (dark or grey gun colours) stay gun.
		Mask parts(N), flame(N), inP = Drawn(P);
		for (int i = 0; i < N; i++)
		{
			if (!drawn[i]) { parts[i] = flame[i] = 0; continue; }
			const uint8_t *f = F + i * 4;
			parts[i] = (gunColour[i] && LF[i] < EDGE_MAX_L && satF[i] < OVERLAY_GUN_SAT)
				|| (gunColour[i] && satF[i] < OVERLAY_GREY_SAT && LF[i] < OVERLAY_GREY_MAX_L)
				|| (inP[i] && !Differs(f, P + i * 4, LIGHT_MIN8));
			flame[i] = satF[i] > FLAME_SAT && std::max({f[0], f[1], f[2]}) > FLAME_MIN8;
		}
		if (Count(flame) < FLAME_MIN_SHARE * std::max(Count(drawn), 1)) parts = drawn;	// no vivid flame: not a flash
		Mask halo(N, 0), rest(N);
		for (int i = 0; i < N; i++) rest[i] = drawn[i] && !parts[i];
		if (haloGun)
		{
			// RLShotgun paints the lit muzzle: the gold bead plus flame down the barrel's edges, both drawn at every size
			halo = FindHalo(F, rest, inP);
			for (int i = 0; i < N; i++) halo[i] |= rest[i] && inP[i];
		}
		Mask fm(N);
		for (int i = 0; i < N; i++) fm[i] = rest[i] && !halo[i];
		d.kind = Decomp::Overlay;
		d.gun.assign(P, P + size_t(N) * 4);
		for (int i = 0; i < N; i++) if (parts[i]) memcpy(&d.gun[i * 4], F + i * 4, 4);
		d.flash = Layer(F, fm); d.halo = Layer(F, halo);
		return d;
	}

	// Baked: the gun with the flash painted in. Inside the shifted pre-shot's outline a change is light; outside, flash.
	const Mask inside = Drawn(Pa), near = Grow(inside, EDGE_REACH);
	Mask gunEdge(N), redrawn(N);
	int unexplained = 0;
	for (int i = 0; i < N; i++)
	{
		gunEdge[i] = drawn[i] && near[i] && !inside[i] && gunColour[i] && LF[i] < EDGE_MAX_L;
		redrawn[i] = 0;
		if (drawn[i] && inside[i] && gunColour[i])	// a part the artist redrew darker (hand pose, spinning barrels)
			redrawn[i] = Lightness(&Pa[i * 4]) - LF[i] > MATCH_DL && satF[i] <= Saturation(&Pa[i * 4]) + REDRAWN_SAT;
		const bool stray = drawn[i] && !inside[i] && !gunEdge[i] && gunColour[i] && LF[i] < .3;	// gun outline outside Pa
		unexplained += redrawn[i] + stray;
	}
	if (unexplained > MAX_UNEXPLAINED * std::max(Count(drawn), 1))
	{
		Mask own(N); for (int i = 0; i < N; i++) own[i] = drawn[i] && gunColour[i];
		return RedrawnFrame(F, own, nullptr);
	}
	d.kind = Decomp::Baked;
	d.gun = Pa;
	Mask fm(N);
	for (int i = 0; i < N; i++)
	{
		fm[i] = drawn[i] && !inside[i] && !gunEdge[i];
		if (gunEdge[i] || redrawn[i]) memcpy(&d.gun[i * 4], F + i * 4, 4);
		if (drawn[i] && inside[i] && !redrawn[i] && Differs(F + i * 4, &Pa[i * 4], LIGHT_MIN8))
		{
			d.light[i] = 1;
			for (int c = 0; c < 3; c++) d.change[i * 3 + c] = Lin(F[i * 4 + c]) - Lin(Pa[i * 4 + c]);
		}
	}
	d.flash = Layer(F, fm); d.halo.assign(size_t(N) * 4, 0);
	return d;
}

// ================================================================ resize (resize.py)
// resize.resize_map's reach: how far past the flash's box a flash s times as big draws.
static int Reach(const Prep &p, double s) { return int(std::ceil(std::max(p.fy1 - p.fy0, p.fx1 - p.fx0) * std::max(s - 1, 0.0))) + 1; }

// resize.resize_map's lookup for every pixel the gun's biggest flash (biggest: its largest size) can reach: Prep::nearest.
static void NearestOutline(Prep &p, double biggest)
{
	const Decomp &d = p.d;
	Mask gun(N);
	for (int i = 0; i < N; i++) gun[i] = On(d.gun, i) && !On(d.flash, i);
	// the gun's outline (gun pixels with a non-gun 4-neighbour), by row, x ascending
	vector<vector<int>> edge(H);
	for (int y = 0; y < H; y++)
		for (int x = 0; x < W; x++)
		{
			const int i = y * W + x;
			if (gun[i] && ((y > 0 && !gun[i - W]) || (y < H - 1 && !gun[i + W]) || (x > 0 && !gun[i - 1]) || (x < W - 1 && !gun[i + 1]))) edge[y].push_back(x);
		}
	const int g = Reach(p, biggest);
	p.ry0 = std::max(p.fy0 - g, 0); p.rx0 = std::max(p.fx0 - g, 0);
	p.rh = std::min(p.fy1 + g, H - 1) + 1 - p.ry0; p.rw = std::min(p.fx1 + g, W - 1) + 1 - p.rx0;
	p.nearest.assign(size_t(p.rh) * p.rw, -1);
	for (int y = p.ry0; y < p.ry0 + p.rh; y++)
		for (int x = p.rx0; x < p.rx0 + p.rw; x++)
		{
			if (gun[y * W + x]) continue;
			// nearest outline pixel by exact squared distance; on a tie the first in row-major order (numpy's argmin)
			long long bestD = -1; int ny = 0, nx = 0;
			for (int dr = 0; dr < H && (bestD < 0 || (long long)dr * dr <= bestD); dr++)
				for (int r : {y - dr, y + dr})
				{
					if (r < 0 || r >= H || edge[r].empty()) continue;
					const vector<int> &row = edge[r];
					const size_t j = std::lower_bound(row.begin(), row.end(), x) - row.begin();
					for (size_t k : {j - 1, j})	// the nearest at or left of x, then right; the left wins a tie
					{
						if (k >= row.size()) continue;
						const long long dd = (long long)dr * dr + (long long)(row[k] - x) * (row[k] - x);
						if (bestD < 0 || dd < bestD || (dd == bestD && (r < ny || (r == ny && row[k] < nx)))) { bestD = dd; ny = r; nx = row[k]; }
					}
				}
			if (bestD >= 0) p.nearest[size_t(y - p.ry0) * p.rw + x - p.rx0] = ny * W + nx;
		}
}

// resize.resize_flash: each pixel at distance r from the visible gun shows what the flash had at r / s, on the line to that
// pixel's nearest gun-outline pixel. -> the new flash; kept = its area / the old area.
// Into out (a reused canvas, gunflash 04); each pixel is written at most once, so the new area is counted as it is drawn.
static void ResizeFlash(const Prep &p, double s, double &kept, Image &out)
{
	kept = 1;
	if (s == 1 || !p.flashPx || !p.anyGun) { out = p.d.flash; return; }
	const int g = Reach(p, s);
	out.assign(size_t(N) * 4, 0);
	int after = 0;
	for (int y = std::max(p.fy0 - g, 0); y <= std::min(p.fy1 + g, H - 1); y++)
		for (int x = std::max(p.fx0 - g, 0); x <= std::min(p.fx1 + g, W - 1); x++)
		{
			const int e = p.nearest[size_t(y - p.ry0) * p.rw + x - p.rx0];
			if (e < 0) continue;
			const int ny = e / W, nx = e % W;
			const int sy = int(std::nearbyint(ny + (y - ny) / s)), sx = int(std::nearbyint(nx + (x - nx) / s));
			if (sy >= 0 && sy < H && sx >= 0 && sx < W)
			{
				const uint8_t *from = &p.d.flash[(size_t(sy) * W + sx) * 4];
				memcpy(&out[(size_t(y) * W + x) * 4], from, 4);
				after += from[3] > 0;
			}
		}
	kept = double(after) / p.flashPx;
}

// ================================================================ ammo steps (ammo_fx.py)

// ammo_fx.rim_weight's frame numbers (Prep::rimLo, rimHi): the 10th and 85th lightness percentiles of the frame's own flash.
struct Rim
{
	double lo = 0, hi = 0; bool ok = false;
	// 0..1: 1 at the darkest band, 0 at the core's lightness; 0 everywhere when the frame has no flash
	double Weight(double L) const { if (!ok) return 0; const double t = std::clamp((hi - L) / std::max(hi - lo, 1e-6), 0.0, 1.0); return t * t * (3 - 2 * t); }
};

// A step that recolours each flash pixel on its own: OKLab in, OKLab out. In place (gunflash 04: no new canvas per step);
// a pixel reads only itself, so this is the same as writing a copy.
// The pixels [rowsFrom, rowsTo) the current frame's steps can touch (ApplyAmmo sets them from Prep::r0, r1; outside them
// every layer is empty, so a step there changes nothing).
static thread_local int rowsFrom = 0, rowsTo = N;
// This thread's canvases, kept from frame to frame (gunflash 04) until FreeScratch.
struct ThreadScratch { Image resized, base; vector<uint8_t> box, done; };
static thread_local ThreadScratch mine;
void FreeScratch() { mine = ThreadScratch(); }
size_t ScratchBytes() { return mine.resized.capacity() + mine.base.capacity() + mine.box.capacity() + mine.done.capacity(); }
template <class Fn> static void EachPixel(Image &img, Fn fn)
{
	for (int i = rowsFrom; i < rowsTo; i++)
		if (On(img, i)) { double lab[3]; LabOf8(&img[i * 4], lab); fn(lab); LabTo8(lab, &img[i * 4]); }
}
template <class Fn> static Image EachPixel(const Image &img, Fn fn) { Image out = img; EachPixel(out, fn); return out; }
static void RimTint(Image &flash, const Rim &rim, const Step &s)	// ammo_fx.rim_tint
{
	EachPixel(flash, [&](double *lab) {
		const double w = rim.Weight(lab[0]);
		const double h = std::atan2(lab[2], lab[1]) + s.turn * D2R * w, C = std::hypot(lab[1], lab[2]) * (1 + (s.chroma - 1) * w);
		lab[0] += s.lift * w; lab[1] = C * std::cos(h); lab[2] = C * std::sin(h);
	});
}
static void Fire(Image &flash, const Rim &rim, const Step &s)	// ammo_fx.fire: hue by heat
{
	const double span = ddtint::PyMod(s.rim - s.core + 180, 360) - 180;
	EachPixel(flash, [&](double *lab) {
		const double r = rim.Weight(lab[0]), w = s.reach == .5 ? std::sqrt(r) : std::pow(r, s.reach);
		const double h = (s.core + span * w) * D2R, C = std::hypot(lab[1], lab[2]) * (1 - s.pale * w);
		lab[0] += s.lift * w; lab[1] = C * std::cos(h); lab[2] = C * std::sin(h);
	});
}
static void HotCore(Image &flash, const Rim &rim, const Step &s)	// ammo_fx.hot_core
{
	EachPixel(flash, [&](double *lab) {
		const double w = 1 - rim.Weight(lab[0]), k = 1 + (s.chroma - 1) * w;
		lab[0] = std::min(lab[0] + s.lift * w, 1.0); lab[1] *= k; lab[2] *= k;
	});
}
// ammo_fx.red_only: a step on the halo's red flame; its gold light on the barrel stays gold.
template <class Fn> static Image RedOnly(const Image &halo, Fn step)
{
	Image red = halo; Mask keep(N, 0);
	for (int i = 0; i < N; i++)
	{
		if (!On(halo, i)) continue;
		double lab[3]; LabOf8(&halo[i * 4], lab);
		keep[i] = std::atan2(lab[2], lab[1]) * R2D < 45;
		if (!keep[i]) red[i * 4 + 3] = 0;
	}
	if (!Any(keep)) return halo;
	const Image done = step(red);
	Image out = halo;
	for (int i = 0; i < N; i++) if (keep[i]) memcpy(&out[i * 4], &done[i * 4], 4);
	return out;
}

// recolour.recolour: the flash, the Decomp's halo and its light on the gun turned so the flash's main hue lands on `target`.
static void Recolour(const Prep &p, const Image &flash, double target, Image *flashOut, Image *haloOut, VD &change)
{
	const Decomp &d = p.d;
	const double spread = .5;
	change = p.change;
	if (flashOut && flashOut != &flash) *flashOut = flash;	// then turned in place
	if (haloOut && p.anyHalo) *haloOut = d.halo;
	if (!p.hasHue) return;
	const double centre = p.hue;
	auto turn = [&](double *lab) {	// recolour.turn
		const double C = std::hypot(lab[1], lab[2]), h = std::atan2(lab[2], lab[1]) * R2D;
		const double nh = (target + spread * (ddtint::PyMod(h - centre + 180, 360) - 180)) * D2R;
		lab[1] = C * std::cos(nh); lab[2] = C * std::sin(nh);
	};
	if (flashOut) EachPixel(*flashOut, turn);
	if (haloOut && p.anyHalo) EachPixel(*haloOut, turn);
	// the shot's light is the change in a, b: that vector turns by the flash's turn
	const double r = (target - centre) * D2R, c = std::cos(r), s = std::sin(r);
	for (size_t k = 0; k < p.lit.size(); k++)
	{
		const int i = p.lit[k];
		double g[3], lit[3], G[3], Lt[3], out[3];
		for (int q = 0; q < 3; q++) { g[q] = Lin(d.gun[i * 4 + q]); lit[q] = std::clamp(g[q] + p.change[k * 3 + q], 0.0, 1.0); }
		LabOf(g, G); LabOf(lit, Lt);
		const double dl[3] = {Lt[0] - G[0], Lt[1] - G[1], Lt[2] - G[2]};
		const double lab[3] = {G[0] + dl[0], G[1] + (c * dl[1] - s * dl[2]), G[2] + (s * dl[1] + c * dl[2])};
		FitGamut(lab, out);
		for (int q = 0; q < 3; q++) change[k * 3 + q] = out[q] - g[q];
	}
}

// ammo_fx.gun_light: the shot's light on the gun turned to `hue`, its chroma scaled by `strength`, its lightness kept.
static VD GunLight(const Prep &p, double hue, double strength)
{
	const Decomp &d = p.d;
	VD change; Recolour(p, d.flash, hue, nullptr, nullptr, change);
	if (strength == 1) return change;
	for (size_t k = 0; k < p.lit.size(); k++)
	{
		const int i = p.lit[k];
		double g[3], lit[3], G[3], Lt[3], out[3];
		for (int q = 0; q < 3; q++) { g[q] = Lin(d.gun[i * 4 + q]); lit[q] = std::clamp(g[q] + change[k * 3 + q], 0.0, 1.0); }
		LabOf(g, G); LabOf(lit, Lt);
		const double lab[3] = {G[0] + (Lt[0] - G[0]), G[1] + (Lt[1] - G[1]) * strength, G[2] + (Lt[2] - G[2]) * strength};
		FitGamut(lab, out);
		for (int q = 0; q < 3; q++) change[k * 3 + q] = out[q] - g[q];
	}
	return change;
}

// ammo_fx.lance: a jet that tapers to a point at the flash's far end, in the flash's own colours, hottest in the middle.
static Image Lance(const Image &flash, const Mask &gun)
{
	const double share = .035, aspect = 3, wmin = 3, wmax = 6, tallest = 17;
	const Mask m = BiggestPiece(Drawn(flash));	// not stray bits of hand or gun outline
	vector<int> ys, xs; VD L;
	for (int i = 0; i < N; i++) if (m[i]) { ys.push_back(i / W); xs.push_back(i % W); L.push_back(Lightness(&flash[i * 4])); }
	if (ys.empty()) return flash;
	const size_t n = ys.size();
	VD Ls = L; std::sort(Ls.begin(), Ls.end());
	const double hot = ddtint::Percentile(Ls, 85);
	double sy = 0, sx = 0, sh = 0; int nh = 0;	// integer sums: exact in any order
	for (size_t k = 0; k < n; k++) { sy += ys[k]; sx += xs[k]; if (L[k] >= hot) { sh += ys[k]; nh++; } }
	const double cy = sh / nh, cx = sx / n;	// it starts inside the bright core
	double dy = -1, dx = 0;	// straight up, or away from the gun on guns drawn at an angle
	const Mask near = Grow(m, 2); double gy = 0, gx = 0; int ng = 0;
	for (int i = 0; i < N; i++) if (gun[i] && near[i]) { gy += i / W; gx += i % W; ng++; }
	if (ng)
	{
		const double vy = sy / n - gy / ng, vx = sx / n - gx / ng, len = std::hypot(vy, vx);
		if (len > 1 && std::abs(std::atan2(vx, -vy) * R2D) > 25) { dy = vy / len; dx = vx / len; }
	}
	auto along = [&](double y, double x) { return (y - cy) * dy + (x - cx) * dx; };
	auto across = [&](double y, double x) { return std::abs((y - cy) * dx - (x - cx) * dy); };
	VD mid; double far = -INFINITY;
	for (size_t k = 0; k < n; k++) { const double a = along(ys[k], xs[k]); far = std::max(far, a); if (across(ys[k], xs[k]) <= 2) mid.push_back(a); }
	std::sort(mid.begin(), mid.end());
	const double end = mid.empty() ? far : ddtint::Percentile(mid, 90);
	const double wide = std::clamp(std::sqrt(2 * share * double(n) / aspect), wmin, wmax);
	const double tall = std::nearbyint(std::min(wide * aspect, tallest));
	// the flash's colours by lightness, darkest first
	vector<int> order(n); for (size_t k = 0; k < n; k++) order[k] = int(k);
	std::stable_sort(order.begin(), order.end(), [&](int p, int q) { return L[p] < L[q]; });
	Image out = flash;
	for (int i = 0; i < N; i++)
	{
		const int y = i / W, x = i % W;
		const double a = along(y, x), t = (a - end) / tall;
		if (!(a >= 0) || !(t <= 1) || gun[i]) continue;
		const double up = std::clamp(t, 0.0, 1.0);
		const double half = std::max(wide / 2 * (t < 0 ? 1 + .9 * std::clamp(-1.5 * t, 0.0, 1.0) : std::pow(1 - up, .8)), .5);	// widens into the core
		const double side = across(y, x) / half;
		if (!(side <= 1)) continue;
		const double sc = std::clamp(side, 0.0, 1.0);
		const double heat = std::clamp(.98 - .64 * (sc * sc) - .47 * std::pow(up, 1.5), 0.0, 1.0);
		const int k = order[size_t(heat * double(n - 1))];
		const uint8_t *colour = &flash[(size_t(ys[k]) * W + xs[k]) * 4];
		if (On(flash, i) && !(L[k] > Lightness(&flash[i * 4]))) continue;
		memcpy(&out[i * 4], colour, 3); out[i * 4 + 3] = 255;
	}
	return out;
}

void ApplyAmmo(const Prep &p, int ammo, const char *gunName, Shot &s)	// ammo_fx.apply, up to the metal
{
	const Decomp &d = p.d;
	const std::string gun = gunName ? gunName : "";
	s.flash = d.flash; s.change = p.change; s.kept = 1;	// assigned, so a reused Shot keeps its canvases' memory
	if (p.anyHalo) s.halo = d.halo; else s.halo.clear();
	Image &scratch = mine.resized;
	struct Rows { Rows(const Prep &p) { rowsFrom = p.r0 * W; rowsTo = p.r1 * W; } ~Rows() { rowsFrom = 0; rowsTo = N; } } rows(p);
	const Rim rim{p.rimLo, p.rimHi, p.rimOk};
	for (const Step &st : Recipe(ammo, gun))
		switch (st.kind)
		{
		case Step::Size: ResizeFlash(p, st.size, s.kept, scratch); s.flash.swap(scratch); break;
		case Step::Lance:
		{
			Mask gunOnly(N); for (int i = 0; i < N; i++) gunOnly[i] = On(d.gun, i) && !On(s.flash, i);
			s.flash = Lance(s.flash, gunOnly);
			break;
		}
		case Step::Colour: Recolour(p, s.flash, st.hue, &s.flash, &s.halo, s.change); break;
		case Step::RimTint:
		{
			RimTint(s.flash, rim, st);
			if (p.anyHalo) s.halo = RedOnly(s.halo, [&](const Image &x) { Image y = x; RimTint(y, rim, st); return y; });
			break;
		}
		case Step::Fire:
		{
			Fire(s.flash, rim, st);
			if (p.anyHalo) s.halo = RedOnly(s.halo, [&](const Image &x) { Image y = x; Fire(y, rim, st); return y; });
			s.change = GunLight(p, st.rim, 1);
			break;
		}
		case Step::Light: s.change = GunLight(p, st.hue, st.strength); break;
		case Step::Core: HotCore(s.flash, rim, st); break;
		}
}

// ================================================================ the gun in a metal (gun_metal.py)

// gun_metal.tint: the approved weapon tint (method.tint_normal: F14, lights left alone, highlights kept) on the gun's box.
// It is TintNormal through the prepared path: the analysis (F14's masks and whole-gun figures) comes from `analyses` when
// these pixels were analysed before, so only the colouring runs per metal.
// Into out, a whole canvas (gunflash 04: the thread's own buffers, no new canvases).
// rgba is empty outside rows [r0, r1).
static void Tint(const Image &rgba, int metal, ddtint::Cache *analyses, uint8_t *out, int r0, int r1)
{
	memcpy(out, rgba.data(), size_t(N) * 4);
	int y0 = H, y1 = -1, x0 = W, x1 = -1;
	for (int i = r0 * W; i < r1 * W; i++) if (On(rgba, i)) { const int y = i / W, x = i % W; y0 = std::min(y0, y); y1 = std::max(y1, y); x0 = std::min(x0, x); x1 = std::max(x1, x); }
	if (y1 < 0) return;
	const int w = x1 + 1 - x0, h = y1 + 1 - y0;
	vector<uint8_t> &box = mine.box, &done = mine.done;
	box.resize(size_t(w) * h * 4); done.resize(box.size());
	for (int y = 0; y < h; y++) memcpy(&box[size_t(y) * w * 4], &rgba[(size_t(y0 + y) * W + x0) * 4], size_t(w) * 4);
	ddtint::TintPrepared(*ddtint::PrepareFrame(box.data(), nullptr, w, h, nullptr, ddtint::GunOptions{}, analyses), box.data(), metal, done.data());
	for (int y = 0; y < h; y++) memcpy(&out[(size_t(y0 + y) * W + x0) * 4], &done[size_t(y) * w * 4], size_t(w) * 4);
}

// gun_metal.lit_gun: the gun in this metal with the shot's light (scale x `change`, linear) on it. Lit grey metal is tinted
// as grey and the coloured rest, the flash's own light, goes back on top. Into out, a whole canvas.
static void LitGun(const Prep &p, const VD &change, double scale, int metal, ddtint::Cache *analyses, uint8_t *out)
{
	const Decomp &d = p.d;
	if (!p.anyLight) { Tint(d.gun, metal, analyses, out, p.r0, p.r1); return; }
	const size_t n = p.lit.size();
	VD lit(n * 3), grey(n);
	Image &base = mine.base;
	base = d.gun;
	for (size_t k = 0; k < n; k++)
	{
		const int i = p.lit[k];
		for (int q = 0; q < 3; q++) lit[k * 3 + q] = std::clamp(Lin(d.gun[i * 4 + q]) + scale * change[k * 3 + q], 0.0, 1.0);
		grey[k] = std::min({lit[k * 3], lit[k * 3 + 1], lit[k * 3 + 2]});
		if (p.greyMetal[k]) for (int q = 0; q < 3; q++) base[i * 4 + q] = ddtint::LinearToSrgb8(grey[k]);
	}
	Tint(base, metal, analyses, out, p.r0, p.r1);
	for (size_t k = 0; k < n; k++)
	{
		const int i = p.lit[k];
		const double white = ddtint::SmoothStep(.80, .98, std::max({lit[k * 3], lit[k * 3 + 1], lit[k * 3 + 2]}));	// blown out: stays so
		for (int q = 0; q < 3; q++)
		{
			const double now = Lin(out[i * 4 + q]), l = lit[k * 3 + q];
			const double v = p.greyMetal[k] ? (now + l - grey[k]) * (1 - white) + l * white : now + scale * change[k * 3 + q];
			out[i * 4 + q] = ddtint::LinearToSrgb8(v);
		}
	}
}

void Compose(const Prep &p, const Shot &s, int metal, ddtint::Cache *analyses, uint8_t *out)	// the end of ammo_fx.apply, and recolour.rebuild
{
	const Decomp &d = p.d;
	const double scale = std::min(s.kept, 1.0);	// a smaller flash throws less light
	if (metal >= 0)	// the light is drawn into the metal gun
		LitGun(p, s.change, scale, metal, analyses, out);
	else
	{
		memcpy(out, d.gun.data(), size_t(N) * 4);
		for (size_t k = 0; k < p.lit.size(); k++)
		{
			const int i = p.lit[k];
			for (int q = 0; q < 3; q++) out[i * 4 + q] = ddtint::LinearToSrgb8(Lin(d.gun[i * 4 + q]) + scale * s.change[k * 3 + q]);
		}
	}
	for (int i = p.r0 * W; i < p.r1 * W; i++)	// the flash and halo are empty outside the frame's rows
	{
		if (On(s.flash, i)) memcpy(out + i * 4, &s.flash[i * 4], 4);
		if (!s.halo.empty() && On(s.halo, i)) memcpy(out + i * 4, &s.halo[i * 4], 4);
	}
}

// ================================================================ the per-frame precalculation (Prep)
static double BiggestSize(const std::string &gun)	// the largest size any ammo's recipe gives this gun
{
	double big = 1;
	for (int a = 0; a < NAMMO; a++) for (const Step &s : Recipe(a, gun)) if (s.kind == Step::Size) big = std::max(big, s.size);
	return big;
}

static void PrepRows(Prep &p);	// below
Prep MakePrep(Decomp d, const char *gun)
{
	Prep p; p.d = std::move(d);
	Decomp &D = p.d;
	p.anyLight = Any(D.light);
	if (p.anyLight)
	{
		const VD mw = ddtint::MetalWeight(D.gun.data(), W, H);
		for (int i = 0; i < N; i++)
			if (D.light[i])
			{
				p.lit.push_back(i);
				p.change.insert(p.change.end(), &D.change[size_t(i) * 3], &D.change[size_t(i) * 3 + 3]);
				p.greyMetal.push_back(mw[i] > .5);
			}
	}
	Mask().swap(D.light); VD().swap(D.change);	// kept as the lists above
	for (int i = 0; i < N && !p.anyHalo; i++) p.anyHalo = On(D.halo, i);
	int fy0 = H, fy1 = -1, fx0 = W, fx1 = -1;
	VD L;
	for (int i = 0; i < N; i++)
	{
		p.anyGun |= On(D.gun, i);
		if (!On(D.flash, i)) continue;
		const int y = i / W, x = i % W;
		fy0 = std::min(fy0, y); fy1 = std::max(fy1, y); fx0 = std::min(fx0, x); fx1 = std::max(fx1, x);
		p.flashPx++;
		L.push_back(Lightness(&D.flash[i * 4]));
	}
	if (p.flashPx) { p.fy0 = fy0; p.fy1 = fy1; p.fx0 = fx0; p.fx1 = fx1; }
	if (!L.empty())
	{
		std::sort(L.begin(), L.end());
		p.rimLo = ddtint::Percentile(L, 10); p.rimHi = ddtint::Percentile(L, 85); p.rimOk = true;
	}
	VD a, b;	// recolour.main_hue
	for (const Image *layer : {&D.flash, &D.halo})
		for (int i = 0; i < N; i++) if (On(*layer, i)) { double lab[3]; LabOf8(&(*layer)[i * 4], lab); a.push_back(lab[1]); b.push_back(lab[2]); }
	if (!a.empty()) { p.hasHue = true; p.hue = std::atan2(ddtint::PairwiseSum(b.data(), b.size()), ddtint::PairwiseSum(a.data(), a.size())) * R2D; }
	if (p.flashPx && p.anyGun) NearestOutline(p, BiggestSize(gun ? gun : ""));
	PrepRows(p);
	return p;
}

// Prep::r0, r1: rows holding any layer pixel or the resize box, padded for a lance (it reaches at most `tallest` 17 px
// past the flash, 6 px wide) and kept whole when the frame is empty.
static void PrepRows(Prep &p)
{
	int a = H, b = -1;
	for (const Image *img : {&p.d.gun, &p.d.flash, &p.d.halo})
		for (int i = 0; i < N; i++)	// any byte, not only alpha: a transparent pixel's colour is copied too
		{
			uint32_t v; memcpy(&v, &(*img)[size_t(i) * 4], 4);
			if (v) { a = std::min(a, i / W); b = std::max(b, i / W); }
		}
	if (p.rh > 0) { a = std::min(a, p.ry0); b = std::max(b, p.ry0 + p.rh - 1); }
	if (b < 0) { p.r0 = 0; p.r1 = H; return; }
	p.r0 = std::max(a - 32, 0); p.r1 = std::min(b + 33, H);
}

ddtint::Key PrepVersion()
{
	static const char stamp[] = "ddflash Prep 1";	// VersionKey covers this file's code (DD_GUNDRAW_SOURCES)
	static const ddtint::Key k = ddtint::HashBytes(stamp, sizeof stamp, ddtint::VersionKey());
	return k;
}

// The box of a whole canvas's non-zero bytes (a transparent pixel keeps its colour): y0, x0, h, w; all 0 when it has none.
// Only rows [r0, r1) are searched: the caller knows the rest is zero (Prep::r0, r1).
static void BoxOf(const Image &img, int32_t box[4], int r0 = 0, int r1 = H)
{
	int y0 = H, y1 = -1, x0 = W, x1 = -1;
	for (int y = r0; y < r1; y++)
		for (int x = 0; x < W; x++)
		{
			uint32_t v; memcpy(&v, &img[(size_t(y) * W + x) * 4], 4);
			if (v) { y0 = std::min(y0, y); y1 = std::max(y1, y); x0 = std::min(x0, x); x1 = std::max(x1, x); }
		}
	if (y1 < 0) y0 = x0 = 0;
	box[0] = y0; box[1] = x0; box[2] = y1 + 1 - y0; box[3] = x1 + 1 - x0;
}

Packed Pack(Prep p)
{
	Packed k;
	Image *layers[3] = {&p.d.gun, &p.d.flash, &p.d.halo};
	Packed::Box *boxes[3] = {&k.gun, &k.flash, &k.halo};
	for (int l = 0; l < 3; l++)
	{
		const Image &img = *layers[l];
		Packed::Box &b = *boxes[l];
		int32_t box[4]; BoxOf(img, box, p.r0, p.r1);	// PrepRows: every non-zero byte is in these rows
		b.y0 = box[0]; b.x0 = box[1]; b.h = box[2]; b.w = box[3];
		b.px.resize(size_t(b.h) * b.w * 4);
		for (int y = 0; y < b.h; y++) memcpy(&b.px[size_t(y) * b.w * 4], &img[(size_t(b.y0 + y) * W + b.x0) * 4], size_t(b.w) * 4);
		Image().swap(*layers[l]);
	}
	k.rest = std::move(p);
	return k;
}

void Unpack(const Packed &k, Prep &p)
{
	Image *layers[3] = {&p.d.gun, &p.d.flash, &p.d.halo};
	const Packed::Box *boxes[3] = {&k.gun, &k.flash, &k.halo};
	const int c0 = p.r0, c1 = p.r1;	// every non-zero byte the last Unpack drew is in these rows (PrepRows)
	Image keep[3];
	for (int l = 0; l < 3; l++) keep[l].swap(*layers[l]);
	p = k.rest;	// the lists reuse p's memory
	for (int l = 0; l < 3; l++)
	{
		Image &img = *layers[l];
		img.swap(keep[l]);
		if (img.size() != size_t(N) * 4) img.assign(size_t(N) * 4, 0);
		else std::fill(img.begin() + size_t(c0) * W * 4, img.begin() + size_t(c1) * W * 4, 0);
		const Packed::Box &b = *boxes[l];
		for (int y = 0; y < b.h; y++) memcpy(&img[(size_t(b.y0 + y) * W + b.x0) * 4], &b.px[size_t(y) * b.w * 4], size_t(b.w) * 4);
	}
}

size_t PrepBytes(const Prep &p)
{
	return p.d.gun.capacity() + p.d.flash.capacity() + p.d.halo.capacity() + p.d.light.capacity() + p.d.change.capacity() * sizeof(double)
		+ p.lit.capacity() * sizeof(int32_t) + p.change.capacity() * sizeof(double) + p.greyMetal.capacity() + p.nearest.capacity() * sizeof(int32_t);
}

size_t Packed::Bytes() const
{
	return sizeof *this + gun.px.size() + flash.px.size() + halo.px.size() + rest.lit.size() * sizeof(int32_t)
		+ rest.change.size() * sizeof(double) + rest.greyMetal.size() + rest.nearest.size() * sizeof(int32_t);
}

// Stored form: whole canvases as the box of their non-zero bytes (a transparent pixel keeps its colour), the light as a
// list of its pixels with their change and metal flag, the lookup as runs of one value.
namespace
{
struct Out
{
	vector<uint8_t> &o;
	template <class T> void Pod(const T &v) { const uint8_t *q = (const uint8_t *)&v; o.insert(o.end(), q, q + sizeof v); }
	void Box(const Image &img)
	{
		int32_t box[4]; BoxOf(img, box);
		const int y0 = box[0], x0 = box[1];
		for (int32_t v : box) Pod(v);
		for (int y = 0; y < box[2]; y++) { const uint8_t *row = &img[(size_t(y0 + y) * W + x0) * 4]; o.insert(o.end(), row, row + size_t(box[3]) * 4); }
	}
};
struct In
{
	const uint8_t *p, *e; bool bad = false;
	template <class T> T Pod() { T v{}; if (size_t(e - p) < sizeof v) { bad = true; return v; } memcpy(&v, p, sizeof v); p += sizeof v; return v; }
	void Box(Image &img)
	{
		img.assign(size_t(N) * 4, 0);
		const int32_t y0 = Pod<int32_t>(), x0 = Pod<int32_t>(), h = Pod<int32_t>(), w = Pod<int32_t>();
		if (bad || y0 < 0 || x0 < 0 || h < 0 || w < 0 || y0 + h > H || x0 + w > W || size_t(e - p) < size_t(h) * w * 4) { bad = true; return; }
		for (int y = 0; y < h; y++, p += size_t(w) * 4) memcpy(&img[(size_t(y0 + y) * W + x0) * 4], p, size_t(w) * 4);
	}
};
}

void WritePrep(const Prep &p, vector<uint8_t> &out)
{
	out.clear();
	Out w{out};
	const Decomp &d = p.d;
	w.Pod(uint8_t(d.kind)); w.Box(d.gun); w.Box(d.flash); w.Box(d.halo);
	w.Pod(int32_t(p.lit.size()));
	for (size_t k = 0; k < p.lit.size(); k++) { w.Pod(p.lit[k]); for (int q = 0; q < 3; q++) w.Pod(p.change[k * 3 + q]); w.Pod(p.greyMetal[k]); }
	w.Pod(p.anyGun); w.Pod(int32_t(p.flashPx));
	for (int v : {p.fy0, p.fy1, p.fx0, p.fx1}) w.Pod(int32_t(v));
	w.Pod(p.rimOk); w.Pod(p.rimLo); w.Pod(p.rimHi); w.Pod(p.hasHue); w.Pod(p.hue);
	for (int v : {p.ry0, p.rx0, p.rh, p.rw}) w.Pod(int32_t(v));
	vector<int32_t> runs;	// value, length
	for (int32_t v : p.nearest)
		if (!runs.empty() && runs[runs.size() - 2] == v) runs.back()++;
		else { runs.push_back(v); runs.push_back(1); }
	w.Pod(uint32_t(runs.size() / 2));
	for (int32_t v : runs) w.Pod(v);
}

bool ReadPrep(const uint8_t *data, size_t n, Prep &p)
{
	In r{data, data + n};
	Decomp &d = p.d;
	const uint8_t kind = r.Pod<uint8_t>();
	if (kind > Decomp::Redrawn) return false;
	d.kind = Decomp::Kind(kind);
	r.Box(d.gun); r.Box(d.flash); r.Box(d.halo);
	const int32_t lit = r.Pod<int32_t>();
	if (r.bad || lit < 0 || lit > N) return false;
	p.lit.resize(lit); p.change.resize(size_t(lit) * 3); p.greyMetal.resize(lit);
	for (int k = 0; k < lit && !r.bad; k++)
	{
		const int32_t i = r.Pod<int32_t>();
		if (i < 0 || i >= N || (k && i <= p.lit[k - 1])) return false;
		p.lit[k] = i;
		for (int q = 0; q < 3; q++) p.change[size_t(k) * 3 + q] = r.Pod<double>();
		p.greyMetal[k] = r.Pod<uint8_t>();
	}
	p.anyLight = lit > 0;
	for (int i = 0; i < N && !p.anyHalo; i++) p.anyHalo = On(d.halo, i);
	p.anyGun = r.Pod<bool>(); p.flashPx = r.Pod<int32_t>();
	for (int *v : {&p.fy0, &p.fy1, &p.fx0, &p.fx1}) *v = r.Pod<int32_t>();
	p.rimOk = r.Pod<bool>(); p.rimLo = r.Pod<double>(); p.rimHi = r.Pod<double>(); p.hasHue = r.Pod<bool>(); p.hue = r.Pod<double>();
	for (int *v : {&p.ry0, &p.rx0, &p.rh, &p.rw}) *v = r.Pod<int32_t>();
	if (r.bad || p.ry0 < 0 || p.rx0 < 0 || p.rh < 0 || p.rw < 0 || p.ry0 + p.rh > H || p.rx0 + p.rw > W) return false;
	const uint32_t runs = r.Pod<uint32_t>();
	p.nearest.clear(); p.nearest.reserve(size_t(p.rh) * p.rw);
	for (uint32_t k = 0; k < runs && !r.bad; k++)
	{
		const int32_t v = r.Pod<int32_t>(), len = r.Pod<int32_t>();
		if (v < -1 || v >= N || len <= 0 || p.nearest.size() + len > size_t(p.rh) * p.rw) return false;
		p.nearest.insert(p.nearest.end(), size_t(len), v);
	}
	const bool ok = !r.bad && r.p == r.e && p.nearest.size() == size_t(p.rh) * p.rw && (!p.flashPx || !p.anyGun || p.rh > 0);
	if (ok) PrepRows(p);
	return ok;
}

void SwapShift(const Decomp &other, int down, uint8_t *canvas)	// the rest of ammo_fx.draw
{
	const Image moved = Shift(canvas, down, 0);
	int bottom = -1;
	for (int i = 0; i < N; i++) if (On(other.gun, i)) bottom = i / W;
	memcpy(canvas, moved.data(), size_t(N) * 4);
	std::fill(canvas + size_t(bottom + 1) * W * 4, canvas + size_t(N) * 4, 0);	// below the sprite's bottom is off the screen
}
}
