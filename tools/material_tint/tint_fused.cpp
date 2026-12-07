// Standalone C++ port of material_tint_F14.py (prototype for Phase 1 timing and pixel diff; not game code).
// usage: tint_f14 DIR MATERIAL [threads] [reps]   DIR has list.txt ("LUMP W H" lines), LUMP.in.rgba, optional LUMP.ref.rgba
#include <algorithm>
#include <atomic>
#include <barrier>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <map>
#include <numeric>
#include <string>
#include <thread>
#include <vector>

namespace tint {
double stageMs[8]; static const char *stageName[8]={"colour in","masks","shadow+feather","tone+k(median)","smooth_class","Lmat+chroma","output+gamut",""};
#define STAGE(n) { auto _t=std::chrono::high_resolution_clock::now(); stageMs[n]+=std::chrono::duration<double,std::milli>(_t-_t0).count(); _t0=_t; }
using std::vector;
const double NaN = std::nan("");

// ---- OKLab
static const double M1[3][3] = {{0.4122214708, 0.5363325363, 0.0514459929}, {0.2119034982, 0.6806995451, 0.1073969566}, {0.0883024619, 0.2817188376, 0.6299787005}};
static const double M2[3][3] = {{0.2104542553, 0.7936177850, -0.0040720468}, {1.9779984951, -2.4285922050, 0.4505937099}, {0.0259040371, 0.7827717662, -0.8086757660}};
static double iM1[3][3], iM2[3][3];
static void inv3(const double m[3][3], double o[3][3])
{
	double d = m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]);
	for (int i = 0; i < 3; i++)
		for (int j = 0; j < 3; j++)
		{
			int a = (j + 1) % 3, b = (j + 2) % 3, c = (i + 1) % 3, e = (i + 2) % 3;
			o[i][j] = (m[a][c] * m[b][e] - m[a][e] * m[b][c]) / d;
		}
}
static double s2l_(double c) { c /= 255.0; return c <= 0.04045 ? c / 12.92 : std::pow((c + 0.055) / 1.055, 2.4); }
static double S2L[256]; static uint8_t ToByte(double c); static double s2l(double c) { return S2L[(int)c]; }
static double l2s(double c) { c = std::clamp(c, 0.0, 1.0); return (c <= 0.0031308 ? 12.92 * c : 1.055 * std::pow(c, 1 / 2.4) - 0.055) * 255; }
static void mul(const double m[3][3], const double *x, double *y) { for (int i = 0; i < 3; i++) y[i] = m[i][0] * x[0] + m[i][1] * x[1] + m[i][2] * x[2]; }
static void lin2lab(const double *x, double *o) { double t[3]; mul(M1, x, t); for (double &v : t) v = std::cbrt(v); mul(M2, t, o); }
static void lab2lin(const double *x, double *o) { double t[3]; mul(iM2, x, t); for (double &v : t) v = v * v * v; mul(iM1, t, o); }
static bool inGamut(const double *r) { for (int i = 0; i < 3; i++) if (r[i] < -1e-6 || r[i] > 1 + 1e-6) return false; return true; }
static void gamut(const double *lab, double *rgb)
{
	lab2lin(lab, rgb);
	if (inGamut(rgb)) return;
	double lo = 0, hi = 1;
	for (int i = 0; i < 30; i++)
	{
		double k = (lo + hi) / 2, t[3] = {lab[0], lab[1] * k, lab[2] * k}, r[3];
		lab2lin(t, r);
		if (inGamut(r)) lo = k; else hi = k;
	}
	double t[3] = {lab[0], lab[1] * lo, lab[2] * lo};
	lab2lin(t, rgb);
}

// ---- helpers
static double ss(double a, double b, double x) { double t = std::clamp((x - a) / (b - a), 0.0, 1.0); return t * t * (3 - 2 * t); }
static double pymod(double a, double m) { double r = std::fmod(a, m); return r < 0 ? r + m : r; }
static double arc(double d) { return pymod(d + 180, 360) - 180; }
static const double DEG = 3.14159265358979323846 / 180;

struct Img
{
	int W, H, N;
	explicit Img(int w, int h) : W(w), H(h), N(w * h) {}
	// window ops over (2r+1)^2, NaN outside the image or where the value is NaN. Same visiting order as numpy's
	// stacked nb() (dy outer, dx inner), so sums round identically. only: compute just these pixels (others NaN).
	template <class F> void window(const vector<double> &X, int r, const uint8_t *only, F f) const
	{
		double buf[25];
		const int S = 2 * r + 1;
		for (int y = 0; y < H; y++)
		{
			const bool rowIn = y >= r && y < H - r;
			for (int x = 0; x < W; x++)
			{
				const int i = y * W + x;
				if (only && !only[i]) continue;
				int n = 0;
				if (rowIn && x >= r && x < W - r)
				{
					const double *p = &X[(y - r) * W + x - r];
					for (int dy = 0; dy < S; dy++, p += W)
						for (int dx = 0; dx < S; dx++) { double v = p[dx]; if (v == v) buf[n++] = v; }
				}
				else
					for (int dy = -r; dy <= r; dy++)
					{
						int yy = y + dy;
						if (yy < 0 || yy >= H) continue;
						for (int dx = -r; dx <= r; dx++)
						{
							int xx = x + dx;
							if (xx < 0 || xx >= W) continue;
							double v = X[yy * W + xx];
							if (v == v) buf[n++] = v;
						}
					}
				f(i, buf, n);
			}
		}
	}
	vector<double> nanmean(const vector<double> &X, int r, const uint8_t *only) const
	{
		vector<double> o(N, NaN);
		window(X, r, only, [&](int i, double *b, int n) { double s = 0; for (int j = 0; j < n; j++) s += b[j]; o[i] = n ? s / n : NaN; });
		return o;
	}
	vector<double> nanmedian(const vector<double> &X, int r, const uint8_t *only) const
	{
		vector<double> o(N, NaN);
		window(X, r, only, [&](int i, double *b, int n) {
			if (!n) return;
			for (int a = 1; a < n; a++) { double v = b[a]; int c = a; while (c > 0 && b[c - 1] > v) { b[c] = b[c - 1]; c--; } b[c] = v; }
			o[i] = n & 1 ? b[n / 2] : (b[n / 2 - 1] + b[n / 2]) / 2;
		});
		return o;
	}
	// any true in 3x3 (incl. self): separable OR, exact
	void any3(const vector<uint8_t> &M, vector<uint8_t> &o) const
	{
		static thread_local vector<uint8_t> h;
		h.resize(N); o.resize(N);
		for (int y = 0; y < H; y++)
		{
			const uint8_t *m = &M[y * W]; uint8_t *d = &h[y * W];
			for (int x = 0; x < W; x++) d[x] = m[x] | (x > 0 ? m[x - 1] : 0) | (x + 1 < W ? m[x + 1] : 0);
		}
		for (int y = 0; y < H; y++)
		{
			const uint8_t *c = &h[y * W], *u = y > 0 ? c - W : nullptr, *dn = y + 1 < H ? c + W : nullptr; uint8_t *d = &o[y * W];
			for (int x = 0; x < W; x++) d[x] = (c[x] | (u ? u[x] : 0) | (dn ? dn[x] : 0)) != 0;
		}
	}
	vector<uint8_t> any3(const vector<uint8_t> &M) const { vector<uint8_t> o; any3(M, o); return o; }
	// count of true neighbours in 3x3, excluding self: separable integer sums, exact
	vector<int> count3x(const vector<uint8_t> &M) const
	{
		vector<int> h(N), o(N);
		for (int y = 0; y < H; y++)
			for (int x = 0; x < W; x++) { int i = y * W + x; h[i] = M[i] + (x > 0 ? M[i - 1] : 0) + (x + 1 < W ? M[i + 1] : 0); }
		for (int y = 0; y < H; y++)
			for (int x = 0; x < W; x++) { int i = y * W + x; o[i] = h[i] + (y > 0 ? h[i - W] : 0) + (y + 1 < H ? h[i + W] : 0) - M[i]; }
		return o;
	}
	// 8-connected labelling; returns count, lbl 0 = none
	int label(const vector<uint8_t> &M, vector<int> &lbl) const
	{
		lbl.assign(N, 0);
		int n = 0;
		vector<int> st;
		for (int i = 0; i < N; i++)
		{
			if (!M[i] || lbl[i]) continue;
			lbl[i] = ++n;
			st.push_back(i);
			while (!st.empty())
			{
				int c = st.back(); st.pop_back();
				int cy = c / W, cx = c % W;
				for (int dy = -1; dy <= 1; dy++)
					for (int dx = -1; dx <= 1; dx++)
					{
						int yy = cy + dy, xx = cx + dx;
						if (yy < 0 || yy >= H || xx < 0 || xx >= W) continue;
						int j = yy * W + xx;
						if (M[j] && !lbl[j]) { lbl[j] = n; st.push_back(j); }
					}
			}
		}
		return n;
	}
};

static double percentile(vector<double> v, double q)
{
	std::sort(v.begin(), v.end());
	double idx = q / 100 * (v.size() - 1);
	size_t lo = (size_t)std::floor(idx), hi = std::min(lo + 1, v.size() - 1);
	double f = idx - lo;
	return v[lo] + (v[hi] - v[lo]) * f;
}
static double sortedPct(const vector<double> &v, double q)
{
	double idx = q / 100 * (v.size() - 1);
	size_t lo = (size_t)std::floor(idx), hi = std::min(lo + 1, v.size() - 1);
	return v[lo] + (v[hi] - v[lo]) * (idx - lo);
}
static double median(vector<double> v) { return percentile(std::move(v), 50); }
static void otsu_eta(const vector<double> &x, double &thr, double &eta)
{
	const int B = 256;
	double h[B] = {0};
	for (double v : x) if (v >= 0 && v <= 1) h[std::min(B - 1, (int)(v * B))]++;
	double w[B], mu[B], acc = 0, accm = 0;
	for (int i = 0; i < B; i++) { acc += h[i]; accm += h[i] * ((i + 0.5) / B); w[i] = acc; mu[i] = accm; }
	double W = w[B - 1], best = -2; int bi = 0;
	for (int i = 0; i < B - 1; i++)
	{
		double w0 = w[i], w1 = W - w0, v = -1;
		if (w0 > 0 && w1 > 0)
		{
			double m0 = mu[i] / std::max(w0, 1.0), m1 = (mu[B - 1] - mu[i]) / std::max(w1, 1.0);
			v = w0 * w1 * (m0 - m1) * (m0 - m1) / (W * W);
		}
		if (v > best) { best = v; bi = i; }
	}
	double mean = 0; for (double v : x) mean += v; mean /= x.size();
	double var = 0; for (double v : x) var += (v - mean) * (v - mean); var /= x.size();
	thr = (bi + 1) / double(B);
	eta = var > 0 ? best / var : 0;
}

// ---- tables
struct MatT { double Lmin, Lmax, gam, h0, h1, h2, Cpk, tp, f, ew, hc, Cc, hpat; };
enum { Silver, Elven, Dwarven, Mithril, Adamantium, Ebony, Orcish, Daedric, NMAT };
static const char *Names[NMAT] = {"Silver", "Elven", "Dwarven", "Mithril", "Adamantium", "Ebony", "Orcish", "Daedric"};
static const MatT MT[NMAT] = {
	{.10, 1.00, 0.85, 80, 80, 80, .012, .45, .25, -.5, 255, .012, 255},
	{.08, .97, 0.90, 150, 125, 105, .050, .45, .25, -.5, 195, .030, 195},
	{.06, .85, 1.15, 45, 60, 62, .068, .45, .08, -.5, 50, .020, 165},
	{.08, .98, 0.95, 270, 250, 220, .055, .45, .25, -.5, 265, .030, 265},
	{.06, .80, 1.40, 240, 215, 195, .040, .45, .25, -.5, 250, .015, 250},
	{.08, .78, 2.40, 300, 285, 265, .030, .30, .50, -.5, 290, .010, 290},
	{.06, .72, 1.15, 150, 130, 112, .065, .45, .25, -.5, 55, .035, 50},
	{.04, .60, 1.50, 20, 20, 60, .100, .22, 1.0, -.5, 20, .075, 15}};
static const double WD[NMAT][3] = {{75, .45, 1.05}, {95, .70, 1.15}, {35, 1.10, .80}, {80, .25, 1.20}, {55, .60, .65}, {300, .25, .40}, {85, .80, .75}, {20, 1.00, .45}};
static const double LIGHT[NMAT] = {200, 354, 250, 155, 75, 235, NaN, 305};
const double WF1 = .6, WF2 = .25, DK = .35, WSL = .30;
const double DC = .070, DS = .022, DR = .45, DL0 = .20, DL1 = .42, DH0 = 16, DH1 = 28;
const double BC = .10, BK = .5, KW = .03;
const double SD = .035; const int SMIN = 40; const double SMIX = .10;

// in/out: RGBA8, W*H*4. Returns false when nothing was tinted (out = in).
// Fused version: per-pixel steps between two barriers (labelling, window passes, global statistics) run as one loop
// over the opaque pixels only; buffers are reused per thread. The arithmetic of every step is unchanged.
struct Scratch
{
	vector<uint8_t> al, met0, emc, em, tmp, acc, nbw, amb, core, ok, d1, d2, metal, mstat, a;
	vector<int> idx, lbl, nmet, dW, dM, par, cnt, hi;
	vector<double> L, A1, B1, C, h, s, m0, hb, w0, wd, m, wv, wf, wds, Lmetal, mm1, mm2, t, kin, k, Lmat, sa, sb, lm, Ls, sum, cav, edge, Lm, tm, mxL, mxC;
};
template <class T> static void fit(vector<T> &v, int n) { if ((int)v.size() < n) v.resize(n); }
template <class T> static void fill(vector<T> &v, int n, T x) { fit(v, n); std::fill(v.begin(), v.begin() + n, x); }

bool Tint(const uint8_t *in, int W, int H, int mat, uint8_t *out)
{
	auto _t0 = std::chrono::high_resolution_clock::now();
	memcpy(out, in, size_t(W) * H * 4);
	static thread_local Scratch S;
	Img I(W, H);
	const int N = I.N;
	const MatT &P = MT[mat];
	for (auto *v : {&S.L, &S.A1, &S.B1, &S.C, &S.h, &S.s, &S.m0, &S.hb, &S.w0, &S.m, &S.wds, &S.t, &S.Lmat, &S.sa, &S.sb, &S.cav, &S.edge}) fit(*v, N);
	fill(S.al, N, uint8_t(0)); fill(S.met0, N, uint8_t(0)); fill(S.emc, N, uint8_t(0)); fill(S.em, N, uint8_t(0));
	fill(S.wd, N, 0.0);
	S.idx.clear();
	// ---- P0: colour (each distinct colour once), metal-ness, light candidates, wood hue band
	{
		struct CC { double L, a, b, C, h, s; };
		static thread_local vector<uint32_t> keys; static thread_local vector<int> slot; static thread_local vector<CC> cache;
		const int HB = 1 << 14; keys.assign(HB, 0xFFFFFFFFu); slot.assign(HB, -1); cache.clear();
		for (int i = 0; i < N; i++)
		{
			const uint8_t *p = in + i * 4;
			if (!p[3]) continue;   // transparent pixels are never read below
			S.al[i] = 1; S.idx.push_back(i);
			const uint32_t key = uint32_t(p[0]) | uint32_t(p[1]) << 8 | uint32_t(p[2]) << 16;
			uint32_t hsh = (key * 2654435761u) >> 18;
			while (keys[hsh] != key && keys[hsh] != 0xFFFFFFFFu) hsh = (hsh + 1) & (HB - 1);
			if (keys[hsh] != key)
			{
				double lin[3] = {s2l(p[0]), s2l(p[1]), s2l(p[2])}, lab[3];
				lin2lab(lin, lab);
				double mx = std::max({p[0], p[1], p[2]}), mn = std::min({p[0], p[1], p[2]});
				cache.push_back({lab[0], lab[1], lab[2], std::hypot(lab[1], lab[2]), pymod(std::atan2(lab[2], lab[1]) / DEG, 360), mx > 0 ? (mx - mn) / std::max(mx, 1.0) : 0});
				keys[hsh] = key; slot[hsh] = int(cache.size()) - 1;
			}
			const CC &c = cache[slot[hsh]];
			S.L[i] = c.L; S.A1[i] = c.a; S.B1[i] = c.b; S.C[i] = c.C; S.h[i] = c.h; S.s[i] = c.s;
			S.m0[i] = 1 - ss(.18, .32, c.s); S.met0[i] = S.m0[i] > .5;
			S.emc[i] = c.C > .08 && !(c.h > 40 && c.h < 110);
			S.hb[i] = ss(25, 35, c.h) * (1 - ss(95, 110, c.h));
		}
	}
	const vector<int> &idx = S.idx;
	auto &al = S.al; auto &L = S.L; auto &C = S.C; auto &hb = S.hb; auto &met0 = S.met0; auto &em = S.em; auto &wd = S.wd; auto &m = S.m;
	// ---- B1: light regions
	int n = I.label(S.emc, S.lbl);
	if (n)
	{
		fill(S.mxL, n + 1, -1e9); fill(S.mxC, n + 1, -1e9);
		for (int i : idx) if (int l = S.lbl[i]) { S.mxL[l] = std::max(S.mxL[l], L[i]); S.mxC[l] = std::max(S.mxC[l], C[i]); }
		for (int i : idx) if (int l = S.lbl[i]) if (S.mxL[l] > .5 || S.mxC[l] > .18) em[i] = 1;
	}
	// ---- P1: wood candidates
	fill(S.tmp, N, uint8_t(0));
	for (int i : idx)
	{
		S.w0[i] = (!met0[i] && !em[i]) ? hb[i] * ss(.03, .05, C[i]) * (1 - ss(.13, .17, C[i])) : 0;
		S.tmp[i] = S.w0[i] > .5;
	}
	// ---- B2: wood regions (big, dark-to-mid, smooth)
	n = I.label(S.tmp, S.lbl);
	if (n)
	{
		vector<vector<double>> reg(n + 1);
		for (int i : idx) if (S.lbl[i]) reg[S.lbl[i]].push_back(L[i]);
		vector<uint8_t> keep(n + 1, 0);
		for (int r = 1; r <= n; r++)
		{
			auto &v = reg[r];
			if (v.size() < 20) continue;
			double mean = 0; for (double x : v) mean += x; mean /= v.size();
			double var = 0; for (double x : v) var += (x - mean) * (x - mean); var /= v.size();
			keep[r] = median(v) < .46 && std::sqrt(var) < .115;
		}
		for (int i : idx) if (S.lbl[i] && keep[S.lbl[i]]) wd[i] = S.w0[i];
	}
	// ---- B3: neighbourhoods of wood and metal
	fill(S.acc, N, uint8_t(0));
	for (int i : idx) S.acc[i] = wd[i] > .5;
	I.any3(S.acc, S.nbw);
	S.nmet = I.count3x(met0);
	// ---- P3: dark wood grain, metal fill, wood-shadow seeds
	fill(S.amb, N, uint8_t(0)); fill(S.dW, N, 99); fill(S.dM, N, 99); fill(S.mstat, N, uint8_t(0));
	bool anyAmb = false;
	for (int i : idx)
	{
		if (!met0[i] && !em[i] && L[i] < .25 && hb[i] > .5 && C[i] > .02 && S.nbw[i] && !S.acc[i]) wd[i] = 1;
		bool fl = !met0[i] && !em[i] && wd[i] <= .5 && C[i] < .08 && S.nmet[i] >= 5;
		m[i] = fl ? 1.0 : S.m0[i]; S.mstat[i] = m[i] > .5;
		S.amb[i] = m[i] > .5 && !em[i] && L[i] < WSL && (hb[i] > .5 || C[i] < .03);
		anyAmb |= S.amb[i];
		if (wd[i] > .5) S.dW[i] = 0;
		if (m[i] > .5 && !S.amb[i]) S.dM[i] = 0;
	}
	STAGE(1)
	// ---- B4: wood shadows (only when some pixel is ambiguous)
	if (anyAmb)
	{
		for (int it = 1; it <= 3; it++)
			for (vector<int> *dd : {&S.dW, &S.dM})
			{
				for (int i = 0; i < N; i++) S.tmp[i] = (*dd)[i] == it - 1;
				I.any3(S.tmp, S.a);
				for (int i : idx) if (S.amb[i] && S.a[i] && (*dd)[i] == 99) (*dd)[i] = it;
			}
		for (int i : idx) if (S.amb[i] && S.dW[i] < S.dM[i] && S.dW[i] <= 3) { wd[i] = 1; m[i] = 0; }
	}
	// ---- P4 + B5: wood feather rings
	fill(S.core, N, uint8_t(0)); fill(S.ok, N, uint8_t(0));
	bool anyCore = false;
	for (int i : idx) { S.core[i] = wd[i] > .5; S.ok[i] = m[i] <= .5 && !em[i]; anyCore |= S.core[i]; }
	fill(S.wv, N, NaN);
	if (anyCore)
	{
		I.any3(S.core, S.a);
		fill(S.d1, N, uint8_t(0));
		for (int i = 0; i < N; i++) { S.d1[i] = S.a[i] && !S.core[i]; S.tmp[i] = S.core[i] || S.d1[i]; }
		I.any3(S.tmp, S.a);
		for (int i : idx) if (S.ok[i]) S.wv[i] = S.core[i] ? 1.0 : S.d1[i] ? WF1 : (S.a[i] && !S.core[i] && !S.d1[i]) ? WF2 : 0.0;
		// ---- B6: feather smoothing
		S.wf = I.nanmean(S.wv, 1, S.ok.data());
		for (int i : idx)
		{
			double v = S.ok[i] ? (std::isnan(S.wf[i]) ? 0 : S.wf[i]) : 0;
			S.wds[i] = (S.core[i] ? std::max(v, .75) : v) * S.ok[i];
		}
	}
	else
		for (int i : idx) S.wds[i] = 0;   // no wood core: every weight is 0, and so is their mean
	STAGE(2)
	// ---- P6: metal set and its stats
	fill(S.metal, N, uint8_t(0)); fill(S.Lmetal, N, NaN);
	S.Lm.clear();
	for (int i : idx)
	{
		S.metal[i] = m[i] > .5;
		if (S.metal[i]) S.Lmetal[i] = L[i];
		if (S.mstat[i]) S.Lm.push_back(L[i]);
	}
	if (S.Lm.size() < 8) return false;
	auto &metal = S.metal;
	// ---- B7: 3x3 and 5x5 metal means in one sweep, each summed in numpy's own order
	fit(S.mm1, N); fit(S.mm2, N);
	{
		const vector<double> &X = S.Lmetal;
		for (int i : idx)
		{
			const int y = i / W, x = i % W;
			double s3 = 0, s5 = 0; int n3 = 0, n5 = 0;
			const bool in5 = y >= 2 && y < H - 2 && x >= 2 && x < W - 2;
			for (int dy = -2; dy <= 2; dy++)
			{
				const int yy = y + dy;
				if (!in5 && (yy < 0 || yy >= H)) continue;
				for (int dx = -2; dx <= 2; dx++)
				{
					const int xx = x + dx;
					if (!in5 && (xx < 0 || xx >= W)) continue;
					const double v = X[yy * W + xx];
					if (v != v) continue;
					s5 += v; n5++;
					if (dy >= -1 && dy <= 1 && dx >= -1 && dx <= 1) { s3 += v; n3++; }
				}
			}
			S.mm1[i] = n3 ? s3 / n3 : L[i];
			S.mm2[i] = n5 ? s5 / n5 : L[i];
		}
	}
	std::sort(S.Lm.begin(), S.Lm.end());
	const double g = std::clamp(.70 / sortedPct(S.Lm, 90), .85, 1.25);
	double D = 0; for (double v : S.Lm) D += v < .25; D /= S.Lm.size();
	const double A = ss(.52, .60, D);
	// ---- P7: tone
	S.tm.clear();
	for (int i : idx) { S.t[i] = std::clamp(S.mm1[i] * g, 0.0, 1.0); if (S.mstat[i]) S.tm.push_back(S.t[i]); }
	// ---- B8: light/dark split
	double tb, eta;
	otsu_eta(S.tm, tb, eta);
	std::sort(S.tm.begin(), S.tm.end());
	tb = std::clamp(tb, sortedPct(S.tm, 40), sortedPct(S.tm, 75));
	const double tu = sortedPct(S.tm, 85);
	const double tau = tu + (tb - tu) * ss(.45, .70, eta) * (1 - A);
	// ---- P8 + B9: class, 3x3 median
	fill(S.kin, N, NaN);
	for (int i : idx) S.kin[i] = ss(tau - KW, tau + KW, S.t[i]);
	S.k = I.nanmedian(S.kin, 1, al.data());
	auto &k = S.k;
	for (int i : idx) if (std::isnan(k[i])) k[i] = 0;
	STAGE(3)
	// ---- B10: F14 smooth surfaces
	{
		fit(S.par, N); fill(S.cnt, N, 0); fill(S.hi, N, 0); fill(S.sum, N, 0.0);
		auto &par = S.par;
		for (int i : idx) par[i] = i;
		auto find = [&](int a) { while (par[a] != a) a = par[a] = par[par[a]]; return a; };
		auto unite = [&](int a, int b) { a = find(a); b = find(b); if (a != b) par[std::max(a, b)] = std::min(a, b); };
		for (int i : idx)
		{
			if (!metal[i]) continue;
			const int x = i % W;
			if (x + 1 < W && metal[i + 1] && std::fabs(L[i + 1] - L[i]) < SD) unite(i, i + 1);
			if (i + W < N && metal[i + W] && std::fabs(L[i + W] - L[i]) < SD) unite(i, i + W);
		}
		for (int i : idx) if (metal[i]) { int r = find(i); S.cnt[r]++; S.hi[r] += k[i] > .5; S.sum[r] += k[i]; }
		for (int i : idx)
		{
			if (!metal[i]) continue;
			int r = find(i);
			if (S.cnt[r] < SMIN) continue;
			double f = double(S.hi[r]) / S.cnt[r];
			if (std::min(f, 1 - f) >= SMIX) k[i] = S.sum[r] / S.cnt[r];
		}
	}
	STAGE(4)
	// ---- P10: material lightness and chroma, plus the brightness sums
	const bool daed = mat == Daedric, hasLight = !std::isnan(LIGHT[mat]);
	const double cca = P.Cc * std::cos(P.hc * DEG), ccb = P.Cc * std::sin(P.hc * DEG);
	const double a10 = arc(P.h1 - P.h0), a21 = arc(P.h2 - P.h1);
	double mo = 0, mt = 0; int nm = 0;
	for (int i : idx)
	{
		const double ti = S.t[i], ki = k[i];
		const double c = std::clamp((L[i] - S.mm2[i]) / .08, -1.0, 1.0);
		const double edge = ss(.3, 1, c);
		S.cav[i] = ss(.3, 1, -c) * ss(.25, .5, ti) * (1 - A);
		double lm = P.Lmin + (P.Lmax - P.Lmin) * std::pow(ti, P.gam) + (L[i] - S.mm1[i]) + .06 * edge * ki - .04 * S.cav[i];
		lm = lm - A * ki * .5 * std::max(lm - .50, 0.0);
		if (daed) lm = lm * (1 - DK * ss(.22, .50, ti) * ki);
		S.Lmat[i] = lm;
		if (metal[i]) { mo += L[i]; mt += std::clamp(lm, 0.0, 1.0); nm++; }
		if (!daed && !(em[i] && hasLight))
		{
			const double hump = ti < P.tp ? .3 + .7 * ss(0, P.tp, ti) : 1 + (P.f - 1) * ss(P.tp, 1, ti) * (1 - A);
			const double hs = ti < P.tp ? P.h0 + a10 * std::clamp(ti / P.tp, 0.0, 1.0) : P.h0 + a10 + a21 * std::clamp((ti - P.tp) / (1 - P.tp), 0.0, 1.0);
			const double Cs = P.Cpk * hump * (1 + P.ew * edge);
			S.sa[i] = Cs * std::cos(hs * DEG); S.sb[i] = Cs * std::sin(hs * DEG);
		}
	}
	if (daed)   // one red family: needs the 3x3 mean of the material lightness first
	{
		fill(S.lm, N, NaN);
		for (int i : idx) if (metal[i]) S.lm[i] = S.Lmat[i];
		S.Ls = I.nanmean(S.lm, 1, al.data());
		for (int i : idx)
		{
			const double ls = std::isnan(S.Ls[i]) ? S.Lmat[i] : S.Ls[i];
			const double up = std::max(ss(DL0, DL1, ls), ss(DL0, DL1, S.Lmat[i]));
			const double Cd = std::min(DC, DR * ls) * (1 - up) + DS * up, hh = (DH0 + (DH1 - DH0) * up) * DEG;
			S.sa[i] = Cd * std::cos(hh); S.sb[i] = Cd * std::sin(hh);
		}
	}
	STAGE(5)
	// ---- P11: output
	mo /= nm; mt /= nm;
	const double ex = mt - mo - BC, dim = ex > 0 ? (mt - BK * ex) / mt : 1;
	const double pa = .04 * std::cos(P.hpat * DEG), pb = .04 * std::sin(P.hpat * DEG);
	const double wh = WD[mat][0], wc = WD[mat][1], wl = WD[mat][2];
	const double lc = hasLight ? std::cos(LIGHT[mat] * DEG) : 0, ls_ = hasLight ? std::sin(LIGHT[mat] * DEG) : 0;
	for (int i : idx)
	{
		double o[3], rgb[3];
		if (em[i] && hasLight) { o[0] = L[i]; o[1] = C[i] * lc; o[2] = C[i] * ls_; }
		else
		{
			const double ki = k[i], cv = S.cav[i];
			const double ca = daed ? S.sa[i] : cca, cb = daed ? S.sb[i] : ccb;
			double aa = ca * (1 - ki) + S.sa[i] * ki, bb = cb * (1 - ki) + S.sb[i] * ki;
			aa += (pa - aa) * (.3 * cv); bb += (pb - bb) * (.3 * cv);
			aa += .5 * S.A1[i]; bb += .5 * S.B1[i];
			const double lmat = std::clamp(S.Lmat[i] * dim, 0.0, 1.0);
			const double Sw = (1 - .8 * A) + .8 * A * ki, w = m[i] * Sw;
			o[0] = L[i] * (1 - w) + lmat * w; o[1] = S.A1[i] * (1 - w) + aa * w; o[2] = S.B1[i] * (1 - w) + bb * w;
			const double f = .7 * S.wds[i];
			if (f != 0)
			{
				const double Co = std::hypot(o[1], o[2]), ho = std::atan2(o[2], o[1]) / DEG;
				const double wh2 = (ho + .8 * arc(wh - ho)) * DEG;
				const double wood[3] = {o[0] * wl, Co * wc * std::cos(wh2), Co * wc * std::sin(wh2)};
				for (int c = 0; c < 3; c++) o[c] += (wood[c] - o[c]) * f;
			}
		}
		gamut(o, rgb);
		for (int c = 0; c < 3; c++) out[i * 4 + c] = ToByte(rgb[c]);
	}
	STAGE(6)
	return true;
}

static double T8[256];
static uint8_t ByteRef(double c) { return (uint8_t)std::floor(l2s(std::clamp(c, 0.0, 1.0)) + .5); }
static uint8_t ToByte(double c)
{
	c = std::clamp(c, 0.0, 1.0);
	int lo = 0, hi = 255;   // largest k with T8[k] <= c (T8[0] = -inf)
	while (lo < hi) { int mid = (lo + hi + 1) / 2; if (T8[mid] <= c) lo = mid; else hi = mid - 1; }
	return (uint8_t)lo;
}
static void InitBytes()
{
	T8[0] = -1;
	for (int k = 1; k < 256; k++)
	{
		double lo = 0, hi = 1;   // ByteRef(lo) < k <= ByteRef(hi)
		while (true) { double mid = lo + (hi - lo) / 2; if (mid <= lo || mid >= hi) break; if (ByteRef(mid) >= k) hi = mid; else lo = mid; }
		T8[k] = hi;
	}
	for (int i = 0; i <= 1000000; i++) { double c = i / 1e6; if (ToByte(c) != ByteRef(c)) { printf("byte table mismatch at %g\n", c); break; } }
}
void Init() { InitBytes(); inv3(M1, iM1); inv3(M2, iM2); for (int i = 0; i < 256; i++) S2L[i] = s2l_(i); }
} // namespace tint

static std::vector<uint8_t> readAll(const std::string &p)
{
	std::ifstream f(p, std::ios::binary);
	return std::vector<uint8_t>((std::istreambuf_iterator<char>(f)), {});
}

int main(int argc, char **argv)
{
	if (argc < 3) { printf("usage: tint_f14 DIR MATERIAL [threads] [reps]\n"); return 2; }
	tint::Init();
	std::string dir = argv[1];
	int mat = -1;
	for (int i = 0; i < tint::NMAT; i++) if (!strcmp(argv[2], tint::Names[i])) mat = i;
	int threads = argc > 3 ? atoi(argv[3]) : 1, reps = argc > 4 ? atoi(argv[4]) : 5;
	struct Job { std::string k; int w, h; std::vector<uint8_t> in, ref, out; double ms = 1e9; };
	std::vector<Job> jobs;
	std::ifstream lf(dir + "/list.txt");
	std::string k; int w, h;
	while (lf >> k >> w >> h) { Job j{k, w, h}; j.in = readAll(dir + "/" + k + ".in.rgba"); j.ref = readAll(dir + "/" + k + ".ref.rgba"); j.out.resize(j.in.size()); jobs.push_back(std::move(j)); }
	long px = 0; for (auto &j : jobs) px += long(j.w) * j.h;
	// per-sprite single-thread time (best of reps)
	for (auto &j : jobs)
		for (int r = 0; r < reps; r++)
		{
			auto t0 = std::chrono::high_resolution_clock::now();
			tint::Tint(j.in.data(), j.w, j.h, mat, j.out.data());
			j.ms = std::min(j.ms, std::chrono::duration<double, std::milli>(std::chrono::high_resolution_clock::now() - t0).count());
		}
	double serial = 0; for (auto &j : jobs) serial += j.ms;
	// whole set with N persistent threads (as an in-game worker pool would be): best round of reps
	double par = 1e9;
	{
		std::barrier sync(threads + 1);
		std::atomic<int> next{0};
		std::vector<std::thread> ts;
		for (int t = 0; t < threads; t++)
			ts.emplace_back([&] { std::vector<uint8_t> o; for (int r = 0; r < reps + 1; r++) { sync.arrive_and_wait(); for (int i; (i = next++) < (int)jobs.size();) { o.resize(jobs[i].in.size()); tint::Tint(jobs[i].in.data(), jobs[i].w, jobs[i].h, mat, o.data()); } sync.arrive_and_wait(); } });
		for (int r = 0; r < reps + 1; r++)
		{
			next = 0;
			auto t0 = std::chrono::high_resolution_clock::now();
			sync.arrive_and_wait(); sync.arrive_and_wait();
			double ms = std::chrono::duration<double, std::milli>(std::chrono::high_resolution_clock::now() - t0).count();
			if (r) par = std::min(par, ms);   // round 0 warms each thread's buffers
		}
		for (auto &t : ts) t.join();
	}
	// diff against the reference
	long diffPx = 0, opaque = 0, over1 = 0; int maxd = 0;
	for (auto &j : jobs)
	{
		if (j.ref.size() != j.out.size()) continue;
		for (size_t i = 0; i < j.out.size(); i += 4)
		{
			if (!j.in[i + 3]) continue;
			opaque++;
			int d = 0;
			for (int c = 0; c < 3; c++) d = std::max(d, std::abs(int(j.out[i + c]) - int(j.ref[i + c])));
			diffPx += d > 0; over1 += d > 1; maxd = std::max(maxd, d);
		}
		FILE *f = fopen((dir + "/" + j.k + ".cpp.rgba").c_str(), "wb"); fwrite(j.out.data(), 1, j.out.size(), f); fclose(f);
	}
	double tot=0; for(int i=0;i<7;i++) tot+=tint::stageMs[i]; for(int i=0;i<7;i++) printf("  stage %-16s %5.1f%%\n", tint::stageName[i], 100*tint::stageMs[i]/tot);
	{ std::vector<double> v; for (auto &j : jobs) v.push_back(j.ms); std::sort(v.begin(), v.end()); printf("  per frame: median %.2f ms, max %.2f ms\n", v[v.size()/2], v.back()); }
	if (0) for (auto &j : jobs) printf("  %-8s %4dx%-4d %7.2f ms\n", j.k.c_str(), j.w, j.h, j.ms);
	printf("%s %s: %zu sprites, %ld px; serial %.1f ms (%.0f ns/px); %d threads %.1f ms\n", dir.c_str(), argv[2], jobs.size(), px, serial, serial * 1e6 / px, threads, par);
	printf("diff vs Python: %ld of %ld opaque px differ (%.3f%%), %ld by more than 1, max channel diff %d\n", diffPx, opaque, 100.0 * diffPx / std::max(opaque, 1L), over1, maxd);
	return 0;
}

