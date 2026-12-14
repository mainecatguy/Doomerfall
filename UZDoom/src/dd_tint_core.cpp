// [Doomerfall] Material tint (gamedesign: weapon materials): exact C++ port of the final Python method in
// tools/material_tint/final (material_tint_F14.py, f14split.py, method.py, nano.py, run.py's per-gun choices).
// Pure pixel maths with no engine types (runs on the tint worker thread).
//
// Exactness notes (each matches what numpy does on this machine, checked 2026-12-08):
//  - small matrix products are numpy matmul's FMA chain: fma(m2, v2, fma(m1, v1, m0 * v0));
//  - x ** 3 is pow(x, 3), not x * x * x; np.degrees / np.radians multiply by 180/pi and pi/180;
//  - sums and means of 1-D arrays use numpy's pairwise summation (PairSum); sums along a stacked axis are sequential;
//  - percentiles use numpy's linear method (index (n - 1) q, lerp from the nearer end); medians average the middle two;
//  - the inverse OKLab matrices are numpy's np.linalg.inv results, copied bit for bit.
// Stages are plain functions over whole images so each can be sped up or replaced on its own (materialtint 05/06).
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <string>
#include <unordered_map>
#include <vector>
#include "dd_tint_core.h"
namespace ddtint {
using std::vector;
typedef vector<double> VD;
typedef vector<uint8_t> VB;
static const double NaN = std::nan("");
static const double PI = 3.141592653589793238462643383279502884;
static const double R2D = 180.0 / PI, D2R = PI / 180.0;

// ================================================================ colour space (OKLab)
static const double M1[3][3] = {{0.4122214708, 0.5363325363, 0.0514459929}, {0.2119034982, 0.6806995451, 0.1073969566}, {0.0883024619, 0.2817188376, 0.6299787005}};
static const double M2[3][3] = {{0.2104542553, 0.7936177850, -0.0040720468}, {1.9779984951, -2.4285922050, 0.4505937099}, {0.0259040371, 0.7827717662, -0.8086757660}};
static const double iM1[3][3] = {{4.076741661347994, -3.3077115904081933, 0.2309699287294279}, {-1.2684380040921763, 2.6097574006633715, -0.3413193963102196}, {-0.004196086541837079, -0.7034186144594495, 1.7076147009309446}};
static const double iM2[3][3] = {{0.9999999984505197, 0.3963377921737678, 0.21580375806075877}, {1.0000000088817607, -0.10556134232365633, -0.0638541747717059}, {1.0000000546724108, -0.08948418209496574, -1.2914855378640917}};
static double S2L[256];
static double s2l_(double c) { c /= 255.0; return c <= 0.04045 ? c / 12.92 : std::pow((c + 0.055) / 1.055, 2.4); }
static double l2s(double c) { c = std::clamp(c, 0.0, 1.0); return (c <= 0.0031308 ? 12.92 * c : 1.055 * std::pow(c, 1 / 2.4) - 0.055) * 255; }
static uint8_t to8(double lin) { return (uint8_t)std::floor(l2s(lin) + .5); }	// method.to_srgb8
static void mul(const double m[3][3], const double *x, double *y) { for (int i = 0; i < 3; i++) y[i] = std::fma(m[i][2], x[2], std::fma(m[i][1], x[1], m[i][0] * x[0])); }
static void lin2lab(const double *x, double *o) { double t[3]; mul(M1, x, t); for (double &v : t) v = std::cbrt(v); mul(M2, t, o); }
static void lab2lin(const double *x, double *o) { double t[3]; mul(iM2, x, t); for (double &v : t) v = std::pow(v, 3.0); mul(iM1, t, o); }
static bool inGamut(const double *r) { for (int i = 0; i < 3; i++) if (r[i] < -1e-6 || r[i] > 1 + 1e-6) return false; return true; }
// inGamut(lab2lin(x)), decided first with v*v*v in place of pow(v, 3.0) (materialtint 06). The two differ by a few ulp
// (under 1e-13 after iM1), so when every channel is more than GE from both bounds the answer is the same; otherwise the
// exact pow decides. Same result, far fewer pow calls in the bisection below.
static const double GE = 1e-10;
// 1 surely in, 0 surely out, -1 too near a bound to tell (then the exact pow decides). No branches, so several
// bisections can run interleaved (GamutPending).
// The band scales with the terms (materialtint 07): v*v*v is within 4 ulp of pow(v, 3), and both go through the same
// fma chain, so each channel differs by under 1.3e-15 * S, S = sum |iM1| |v^3| <= 8 max |v^3|. The band is 1e-13 * that
// bound (75 times the error), plus GE's old fixed width only as a cap, so dark colours (values near 1e-6) are not all
// "unsure".
static int FastIn(const double *x)
{
	double t[3], r[3]; mul(iM2, x, t); for (double &v : t) v = v * v * v; mul(iM1, t, r);
	const double a0 = std::fabs(t[0]), a1 = std::fabs(t[1]), a2 = std::fabs(t[2]), m01 = a0 > a1 ? a0 : a1;	// not std::max({}): slow here
	const double S = 8 * (m01 > a2 ? m01 : a2), ge = (1e-13 * S < GE ? 1e-13 * S : GE) + 1e-300;
	bool out = false, unsure = false;
	for (int i = 0; i < 3; i++)
	{
		out |= (r[i] < -1e-6 - ge) | (r[i] > 1 + 1e-6 + ge);
		unsure |= (r[i] < -1e-6 + ge) | (r[i] > 1 + 1e-6 - ge);
	}
	return out ? 0 : unsure ? -1 : 1;
}
static bool inGamutLab(const double *x)
{
	const int f = FastIn(x);
	if (f >= 0) return f != 0;
	double r[3]; lab2lin(x, r);
	return inGamut(r);
}
static void gamut(const double *lab, double *rgb)
{
	if (inGamutLab(lab)) { lab2lin(lab, rgb); return; }
	double lo = 0, hi = 1;
	for (int i = 0; i < 30; i++)
	{
		double k = (lo + hi) / 2, t[3] = {lab[0], lab[1] * k, lab[2] * k};
		if (inGamutLab(t)) lo = k; else hi = k;
	}
	double t[3] = {lab[0], lab[1] * lo, lab[2] * lo};
	lab2lin(t, rgb);
}
// to8 by table (materialtint 07). Thr[v] is the smallest double x with to8(x) >= v, found once by a search over the
// doubles' bit patterns; each 1/65536 bucket of [0, 1] holds at most one threshold (checked in Init), so the byte is
// TB[bucket] or one more. Within 1e-11 of a threshold the exact to8 decides, as it does outside [0, 1] and for NaN.
static double Thr[257]; static uint8_t TB[65537]; static bool TabOk;
static uint8_t To8(double x)
{
	if (!(x >= 0 && x <= 1) || !TabOk) return to8(x);
	int v = TB[int(x * 65536)];
	v += x >= Thr[v + 1];
	if (x - Thr[v] < 1e-11 || Thr[v + 1] - x < 1e-11) return to8(x);
	return (uint8_t)v;
}
static void InitTo8()
{
	Thr[0] = -1; Thr[256] = 2;
	uint64_t one; const double d1 = 1.0; memcpy(&one, &d1, 8);
	for (int v = 1; v < 256; v++)
	{
		uint64_t lo = 0, hi = one;	// to8(0) = 0 < v, to8(1) = 255 >= v
		while (hi - lo > 1) { const uint64_t mid = lo + (hi - lo) / 2; double x; memcpy(&x, &mid, 8); (to8(x) >= v ? hi : lo) = mid; }
		memcpy(&Thr[v], &hi, 8);
	}
	TabOk = true;
	for (int j = 0, v = 0; j <= 65536; j++)
	{
		const double x = j / 65536.0;
		while (v < 255 && Thr[v + 1] <= x) v++;
		TB[j] = (uint8_t)v;
		if (j < 65536 && Thr[std::min(v + 2, 256)] <= (j + 1) / 65536.0) TabOk = false;
	}
}
// The bisection of gamut() for many colours at once: the same steps on each colour, interleaved 8 at a time.
// Each step's test inGamut(lab2lin({L, a k, b k})) is first decided on a cubic per channel (materialtint 07): along the
// ray, lab2lin's cube roots are linear in k, t_j = t0_j + k t1_j, so channel c is r_c(k) = sum_j iM1[c][j] t_j(k)^3,
// evaluated by Horner (3 fma). It differs from the exact test's value by roundings only: t_j by a few ulp of
// T = |L| + |a| + 1.3 |b| (iM2's row sums), the cube and pow by 3 t^2 of that plus 1 ulp, iM1's chain and the cubic's
// coefficients and Horner by a few ulp of 8 M^3, M = max_j (|t0_j| + |t1_j|). In all under 1e-14 M^3 + 1.2e-14 M^2 T;
// the band below is 100 times that. Outside the band the answer is the exact test's; inside it the exact test decides.
struct Pend { int oi; double L, a, b; };
struct Ray
{
	double p[3][4], ge;
	void Set(double L, double a, double b)
	{
		double t0[3], t1[3], M = 0;
		for (int j = 0; j < 3; j++) { t0[j] = iM2[j][0] * L; t1[j] = iM2[j][1] * a + iM2[j][2] * b; M = std::max(M, std::fabs(t0[j]) + std::fabs(t1[j])); }
		for (int c = 0; c < 3; c++)
		{
			double q[4] = {0, 0, 0, 0};
			for (int j = 0; j < 3; j++)
			{
				const double m = iM1[c][j], u = t0[j], w = t1[j];
				q[0] += m * (u * u * u); q[1] += m * (3 * u * u * w); q[2] += m * (3 * u * w * w); q[3] += m * (w * w * w);
			}
			for (int i = 0; i < 4; i++) p[c][i] = q[i];
		}
		const double T = std::fabs(L) + std::fabs(a) + 1.3 * std::fabs(b);
		ge = 1e-12 * M * M * M + 1.2e-12 * M * M * T + 1e-300;
	}
	int In(double k) const	// as FastIn
	{
		bool out = false, unsure = false;
		for (int c = 0; c < 3; c++)
		{
			const double r = std::fma(std::fma(std::fma(p[c][3], k, p[c][2]), k, p[c][1]), k, p[c][0]);
			out |= (r < -1e-6 - ge) | (r > 1 + 1e-6 + ge);
			unsure |= (r < -1e-6 + ge) | (r > 1 + 1e-6 - ge);
		}
		return int(!out) * (1 - 2 * int(unsure));	// as FastIn's answer, without branches
	}
};
static void GamutPending(const vector<Pend> &v, uint8_t *out)
{
	const int G = 8;
	for (size_t s = 0; s < v.size(); s += G)
	{
		const int n = int(std::min<size_t>(G, v.size() - s));
		double lo[G], hi[G], L[G], A[G], B[G]; Ray ray[G];
		for (int j = 0; j < G; j++) { const Pend &e = v[s + std::min(j, n - 1)]; L[j] = e.L; A[j] = e.a; B[j] = e.b; lo[j] = 0; hi[j] = 1; ray[j].Set(e.L, e.a, e.b); }
		for (int it = 0; it < 30; it++)
			for (int j = 0; j < G; j++)
			{
				const double k = (lo[j] + hi[j]) / 2;
				int r = ray[j].In(k);
				if (r < 0) { const double t[3] = {L[j], A[j] * k, B[j] * k}; double o[3]; lab2lin(t, o); r = inGamut(o); }
				const double f = r; lo[j] += (k - lo[j]) * f; hi[j] += (k - hi[j]) * (1 - f);	// k, lo, hi dyadic (31 bits): exact
			}
		for (int j = 0; j < n; j++)
		{
			const double t[3] = {L[j], A[j] * lo[j], B[j] * lo[j]}; double rgb[3]; lab2lin(t, rgb);
			uint8_t *q = out + size_t(v[s + j].oi) * 4;
			for (int c = 0; c < 3; c++) q[c] = To8(std::clamp(rgb[c], 0.0, 1.0));
		}
	}
}
static double dot3(const double *a, const double *b) { return std::fma(a[2], b[2], std::fma(a[1], b[1], a[0] * b[0])); }
static const double LUMA[3] = {.2126, .7152, .0722};

// ================================================================ numpy-exact helpers
static double PairSum(const double *a, size_t n)
{
	if (n < 8) { double r = 0.; for (size_t i = 0; i < n; i++) r += a[i]; return r; }
	if (n <= 128)
	{
		double r[8]; for (int j = 0; j < 8; j++) r[j] = a[j];
		size_t i = 8;
		for (; i < n - (n % 8); i += 8) for (int j = 0; j < 8; j++) r[j] += a[i + j];
		double res = ((r[0] + r[1]) + (r[2] + r[3])) + ((r[4] + r[5]) + (r[6] + r[7]));
		for (; i < n; i++) res += a[i];
		return res;
	}
	size_t n2 = n / 2; n2 -= n2 % 8;
	return PairSum(a, n2) + PairSum(a + n2, n - n2);
}
static double Mean(const VD &v) { return PairSum(v.data(), v.size()) / v.size(); }
static double Var(const VD &v)
{
	const double m = Mean(v); VD d(v.size());
	for (size_t i = 0; i < v.size(); i++) { double x = v[i] - m; d[i] = x * x; }
	return PairSum(d.data(), d.size()) / v.size();
}
static double MedianSorted(const VD &v) { size_t n = v.size(); return n & 1 ? v[n / 2] : (v[n / 2 - 1] + v[n / 2]) / 2; }
static double Median(VD v)
{
	const size_t n = v.size(), h = n / 2;
	std::nth_element(v.begin(), v.begin() + h, v.end());
	if (n & 1) return v[h];
	const double hi = v[h], lo = *std::max_element(v.begin(), v.begin() + h);
	return (lo + hi) / 2;
}
static double Pct(const VD &s, double p)	// s sorted
{
	const size_t n = s.size(); const double q = p / 100, vi = (n - 1) * q;
	if (vi >= double(n - 1)) return s[n - 1];
	const double fl = std::floor(vi); const size_t lo = (size_t)fl; const double g = vi - fl, a = s[lo], b = s[lo + 1], d = b - a;
	return g >= .5 ? b - d * (1 - g) : a + d * g;
}
static double ss(double a, double b, double x) { double t = std::clamp((x - a) / (b - a), 0.0, 1.0); return t * t * (3 - 2 * t); }
static double pymod(double a, double m) { double r = std::fmod(a, m); if (r != 0 && ((m < 0) != (r < 0))) r += m; return r; }
static double arc(double d) { return pymod(d + 180, 360) - 180; }
static void otsu_eta(const VD &x, double &thr, double &eta)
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
			v = w0 * w1 * ((m0 - m1) * (m0 - m1)) / (W * W);
		}
		if (v > best) { best = v; bi = i; }
	}
	const double tot = Var(x);
	thr = (bi + 1) / double(B);
	eta = tot > 0 ? best / tot : 0;
}

// ================================================================ image helpers
struct Img
{
	int W, H, N;
	Img(int w, int h) : W(w), H(h), N(w * h) {}
	// (2r+1)^2 window over the values that are not NaN, visited dy outer, dx inner (numpy's stacked nb order)
	// Rows are shared out (ForRanges): each pixel's window is read and written on its own.
	template <class F> void window(const VD &X, int r, const uint8_t *only, F f) const
	{
		ForRanges(H, std::max(1, 8192 / std::max(W, 1)), [&](int ya, int yb) { window(X, r, only, f, ya, yb); });
	}
	template <class F> void window(const VD &X, int r, const uint8_t *only, F f, int ya, int yb) const
	{
		double buf[49];
		for (int y = ya; y < yb; y++)
			for (int x = 0; x < W; x++)
			{
				const int i = y * W + x;
				if (only && !only[i]) continue;
				int n = 0;
				if (y >= r && y < H - r && x >= r && x < W - r)	// interior: no clipping, same visiting order
				{
					for (int dy = -r; dy <= r; dy++)
					{
						const double *row = &X[size_t(y + dy) * W + x];
						for (int dx = -r; dx <= r; dx++) { const double v = row[dx]; if (v == v) buf[n++] = v; }
					}
					f(i, buf, n);
					continue;
				}
				for (int dy = -r; dy <= r; dy++)
				{
					const int yy = y + dy;
					if (yy < 0 || yy >= H) continue;
					for (int dx = -r; dx <= r; dx++)
					{
						const int xx = x + dx;
						if (xx < 0 || xx >= W) continue;
						const double v = X[yy * W + xx];
						if (v == v) buf[n++] = v;
					}
				}
				f(i, buf, n);
			}
	}
	VD nanmean(const VD &X, int r, const uint8_t *only = nullptr) const
	{
		VD o(N, NaN);
		window(X, r, only, [&](int i, double *b, int n) { double s = 0; for (int j = 0; j < n; j++) s += b[j]; if (n) o[i] = s / n; });
		return o;
	}
	VD nanmedian(const VD &X, int r, const uint8_t *only = nullptr) const
	{
		VD o(N, NaN);
		window(X, r, only, [&](int i, double *b, int n) {
			if (!n) return;
			std::sort(b, b + n);
			o[i] = n & 1 ? b[n / 2] : (b[n / 2 - 1] + b[n / 2]) / 2;
		});
		return o;
	}
	// 3x3 sums of a 0/1 mask (incl. self, clipped at the edges), as a row pass then a column pass (integers: exact).
	vector<int> count3(const VB &M) const	// true pixels in 3x3, incl. self
	{
		vector<int> r(N), o(N);
		for (int y = 0; y < H; y++)
		{
			const uint8_t *m = &M[size_t(y) * W]; int *d = &r[size_t(y) * W];
			for (int x = 0; x < W; x++) d[x] = (m[x] != 0) + (x > 0 && m[x - 1] != 0) + (x + 1 < W && m[x + 1] != 0);
		}
		for (int y = 0; y < H; y++)
			for (int x = 0; x < W; x++) { const int i = y * W + x; o[i] = r[i] + (y > 0 ? r[i - W] : 0) + (y + 1 < H ? r[i + W] : 0); }
		return o;
	}
	VB any3(const VB &M) const	// any true in 3x3, incl. self (nansum(nb(M, 1)) > 0)
	{
		const vector<int> c = count3(M);
		VB o(N); for (int i = 0; i < N; i++) o[i] = c[i] > 0;
		return o;
	}
	int label(const VB &M, vector<int> &lbl) const	// 8-connected (f14.label); 0 = none
	{
		lbl.assign(N, 0);
		int n = 0; vector<int> st;
		for (int i = 0; i < N; i++)
		{
			if (!M[i] || lbl[i]) continue;
			lbl[i] = ++n; st.push_back(i);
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
	VB grow(VB m, int n) const	// method.grow: 4-neighbour dilation, n times
	{
		for (int it = 0; it < n; it++)
		{
			VB o(m);
			for (int y = 0; y < H; y++)
				for (int x = 0; x < W; x++)
				{
					int i = y * W + x;
					if (m[i]) continue;
					o[i] = (y > 0 && m[i - W]) || (y + 1 < H && m[i + W]) || (x > 0 && m[i - 1]) || (x + 1 < W && m[i + 1]);
				}
			m.swap(o);
		}
		return m;
	}
	VB shrink(const VB &m, int n) const { VB inv(N); for (int i = 0; i < N; i++) inv[i] = !m[i]; VB g = grow(inv, n); for (int i = 0; i < N; i++) g[i] = !g[i]; return g; }
	VD box_sum(const VD &x, int r) const	// method.box_sum (cumulative sums, same rounding)
	{
		const int PW = W + 2 * r + 1, PH = H + 2 * r + 1, k = 2 * r + 1;
		VD c(size_t(PW) * PH, 0.0);
		for (int y = 0; y < H; y++) for (int xx = 0; xx < W; xx++) c[size_t(y + r + 1) * PW + xx + r + 1] = x[y * W + xx];
		for (int y = 1; y < PH; y++) for (int xx = 0; xx < PW; xx++) c[size_t(y) * PW + xx] += c[size_t(y - 1) * PW + xx];
		for (int y = 0; y < PH; y++) for (int xx = 1; xx < PW; xx++) c[size_t(y) * PW + xx] += c[size_t(y) * PW + xx - 1];
		VD o(N);
		for (int y = 0; y < H; y++)
			for (int xx = 0; xx < W; xx++)
				o[y * W + xx] = c[size_t(y + k) * PW + xx + k] - c[size_t(y) * PW + xx + k] - c[size_t(y + k) * PW + xx] + c[size_t(y) * PW + xx];
		return o;
	}
	VD box_mean(const VD &v, const VB &known, int r) const
	{
		VD kf(N), kv(N);
		for (int i = 0; i < N; i++) { kf[i] = known[i] ? 1.0 : 0.0; kv[i] = known[i] ? v[i] : 0.0; }
		VD den = box_sum(kf, r), num = box_sum(kv, r), o(N);
		for (int i = 0; i < N; i++) o[i] = den[i] > 0 ? num[i] / std::max(den[i], 1e-9) : 0;
		return o;
	}
	VD spread_out(const VD &v0, VB known, int n) const
	{
		VD v(N);
		for (int i = 0; i < N; i++) v[i] = known[i] ? v0[i] : 0.0;
		for (int it = 0; it < n; it++)
		{
			VD nv(v); VB nk(known);
			for (int y = 0; y < H; y++)
				for (int x = 0; x < W; x++)
				{
					const int i = y * W + x;
					if (known[i]) continue;
					double s = 0, c = 0;
					const double qu = y > 0 && known[i - W], qd = y + 1 < H && known[i + W], ql = x > 0 && known[i - 1], qr = x + 1 < W && known[i + 1];
					const double pu = y > 0 ? v[i - W] : 0, pd = y + 1 < H ? v[i + W] : 0, pl = x > 0 ? v[i - 1] : 0, pr = x + 1 < W ? v[i + 1] : 0;
					s = pu * qu + pd * qd + pl * ql + pr * qr;
					c = qu + qd + ql + qr;
					if (c > 0) { nv[i] = s / c; nk[i] = 1; }
				}
			v.swap(nv); known.swap(nk);
		}
		return v;
	}
};

// Per-pixel colour of an RGBA image, computed once per distinct colour.
struct Colour { double lin[3], L, a, b, C, h, s; };
struct Lab	// a palette of the distinct colours and an index per pixel (index 0: all zero, for pixels not needed)
{
	vector<Colour> pal; vector<int> idx;
	const Colour &operator[](int i) const { return pal[idx[i]]; }
	// Large images in parts (ForRanges), each with its own palette, then joined: the colours are the same, only their
	// order in pal differs.
	Lab(const uint8_t *a, int N, const uint8_t *need = nullptr)
	{
		idx.assign(N, 0);
		const int P = std::clamp(N / 16384, 1, 32);
		if (P == 1) { pal.push_back(Colour{}); Part(a, 0, N, need, pal); return; }
		vector<vector<Colour>> pals(P);
		ForRanges(P, 1, [&](int k0, int k1) { for (int k = k0; k < k1; k++) Part(a, int(int64_t(N) * k / P), int(int64_t(N) * (k + 1) / P), need, pals[k]); });
		pal.push_back(Colour{});
		vector<int> base(P);
		for (int k = 0; k < P; k++) { base[k] = int(pal.size()) - 1; pal.insert(pal.end(), pals[k].begin(), pals[k].end()); }
		ForRanges(P, 1, [&](int k0, int k1) {
			for (int k = k0; k < k1; k++)
				for (int i = int(int64_t(N) * k / P), e = int(int64_t(N) * (k + 1) / P); i < e; i++) if (idx[i]) idx[i] += base[k];
		});
	}
	// Pixels [i0, i1): idx as 1 + their colour's place in own (own's first entry, when given, is the "none" colour 0).
	void Part(const uint8_t *a, int i0, int i1, const uint8_t *need, vector<Colour> &own)
	{
		const int off = own.empty() ? 1 : 0;	// own without the "none" entry: its colours count from 1
		std::unordered_map<uint32_t, int> memo;
		vector<Colour> &pal = own;	// shadows the member on purpose: this part's palette
		uint32_t lastKey = ~0u; int last = 0;
		for (int i = i0; i < i1; i++)
		{
			if (need && !need[i]) continue;
			const uint8_t *p = a + i * 4;
			const uint32_t key = p[0] | p[1] << 8 | p[2] << 16;
			if (key != lastKey)
			{
				auto it = memo.find(key);
				if (it == memo.end())
				{
					Colour c;
					for (int k = 0; k < 3; k++) c.lin[k] = S2L[p[k]];
					double o[3]; lin2lab(c.lin, o);
					c.L = o[0]; c.a = o[1]; c.b = o[2]; c.C = std::hypot(o[1], o[2]); c.h = pymod(std::atan2(o[2], o[1]) * R2D, 360);
					const double mx = std::max({p[0], p[1], p[2]}), mn = std::min({p[0], p[1], p[2]});
					c.s = mx > 0 ? (mx - mn) / std::max(mx, 1.0) : 0;
					it = memo.emplace(key, (int)pal.size() + off).first;
					pal.push_back(c);
				}
				lastKey = key; last = it->second;
			}
			idx[i] = last;
		}
	}
};
static double LightnessOf(const double *lin) { double c[3], o[3]; for (int k = 0; k < 3; k++) c[k] = std::clamp(lin[k], 0.0, 1.0); lin2lab(c, o); return o[0]; }

// ================================================================ F14 tables (final values, owner 2026-12-07)
struct MatT { double Lmin, Lmax, gam, h0, h1, h2, Cpk, tp, f, ew, hc, Cc, hpat; };
const char *const Names[NMAT] = {"Silver", "Elven", "Dwarven", "Mithril", "Adamantium", "Ebony", "Orcish", "Daedric"};
static const MatT MT[NMAT] = {
	{.10, 1.00, 0.85, 80, 80, 80, .012, .45, .25, -.5, 255, .012, 255},
	{.08, .97, 0.90, 150, 125, 105, .050, .45, .25, -.5, 195, .030, 195},
	{.06, .85, 1.15, 45, 60, 62, .068, .45, .08, -.5, 50, .020, 165},
	{.08, .98, 0.95, 270, 250, 220, .055, .45, .25, -.5, 265, .030, 265},
	{.06, .80, 1.40, 240, 215, 195, .040, .45, .25, -.5, 250, .015, 250},
	{.09, .79, 2.02, 305, 292, 275, .038, .30, .50, -.5, 298, .015, 295},
	{.06, .72, 1.15, 150, 130, 112, .065, .45, .25, -.5, 55, .035, 50},
	{.08, .69, 1.50, 20, 20, 60, .100, .22, 1.0, -.5, 20, .075, 15}};
static const double WD[NMAT][3] = {{75, .45, 1.05}, {95, .70, 1.15}, {35, 1.10, .80}, {80, .25, 1.20}, {55, .60, .65}, {300, .25, .40}, {85, .80, .75}, {20, 1.00, .45}};
// method.py clears f14.LIGHT (no recolouring of lights), so there is no LIGHT table here.
static const double WF1 = .6, WF2 = .25, DK = .25, WSL = .30;
static const double DC = .100, DS = .022, DR = .45, DL0 = .20, DL1 = .42, DH0 = 16, DH1 = 28;
static const double BC = .10, BK = .5, KW = .03;
static const double SD = .035; static const int SMIN = 40; static const double SMIX = .10;

// ================================================================ F14 decide (f14split.decide)
struct Decision { VD m, wd, k; double g = 1, A = 0, factor = 1; };

// f14split._mmean, computed at the `only` pixels (the ones the caller reads); elsewhere it is L.
static VD MetalMean(const Img &I, const VD &L, const VB &metal, int r, const uint8_t *only)
{
	VD X(I.N, NaN);
	for (int i = 0; i < I.N; i++) if (metal[i]) X[i] = L[i];
	VD mu = I.nanmean(X, r, only);
	for (int i = 0; i < I.N; i++) if (std::isnan(mu[i])) mu[i] = L[i];
	return mu;
}

// factors: when given, the brightness factor of every material (factors[mat]), and d.factor is factors[mat].
// metalOut: when given, Decide only fills it with the metal weight (F14.analyse's m) and returns false.
static bool Decide(const uint8_t *a, int W, int H, int mat, Decision &d, double *factors = nullptr, VD *metalOut = nullptr)
{
	const Img I(W, H); const int N = I.N;
	VB al(N); for (int i = 0; i < N; i++) al[i] = a[i * 4 + 3] > 0;
	const Lab lab(a, N, al.data());
	VD L(N, 0), C(N, 0), h(N, 0), hb(N, 0), m0(N, 0);
	VB met0(N, 0), emc(N, 0), em(N, 0);
	for (int i = 0; i < N; i++)
	{
		if (!al[i]) continue;
		const Colour &c = lab[i];
		L[i] = c.L; C[i] = c.C; h[i] = c.h;
		m0[i] = 1 - ss(.18, .32, c.s); met0[i] = m0[i] > .5;
		emc[i] = c.C > .08 && !(c.h > 40 && c.h < 110);
		hb[i] = ss(25, 35, c.h) * (1 - ss(95, 110, c.h));
	}
	vector<int> lbl;
	// lights: saturated regions with a bright or very saturated pixel
	int n = I.label(emc, lbl);
	if (n)
	{
		VD mxL(n + 1, -1e9), mxC(n + 1, -1e9);
		for (int i = 0; i < N; i++) if (lbl[i]) { mxL[lbl[i]] = std::max(mxL[lbl[i]], L[i]); mxC[lbl[i]] = std::max(mxC[lbl[i]], C[i]); }
		for (int i = 0; i < N; i++) if (lbl[i] && (mxL[lbl[i]] > .5 || mxC[lbl[i]] > .18)) em[i] = 1;
	}
	// wood: warm band, big dark-to-mid smooth regions
	VD w0(N, 0), wd(N, 0); VB tmp(N, 0);
	for (int i = 0; i < N; i++)
	{
		w0[i] = (al[i] && !met0[i] && !em[i]) ? hb[i] * ss(.03, .05, C[i]) * (1 - ss(.13, .17, C[i])) : 0;
		tmp[i] = w0[i] > .5;
	}
	n = I.label(tmp, lbl);
	if (n)
	{
		vector<VD> reg(n + 1);
		for (int i = 0; i < N; i++) if (lbl[i]) reg[lbl[i]].push_back(L[i]);
		VB keep(n + 1, 0);
		for (int r = 1; r <= n; r++)
			if (reg[r].size() >= 20) keep[r] = Median(reg[r]) < .46 && std::sqrt(Var(reg[r])) < .115;
		for (int i = 0; i < N; i++) if (lbl[i] && keep[lbl[i]]) wd[i] = w0[i];
	}
	VB acc(N); for (int i = 0; i < N; i++) acc[i] = wd[i] > .5;
	const VB nbw = I.any3(acc);
	const vector<int> c3 = I.count3(met0);
	VD m(N, 0); VB mstat(N, 0), amb(N, 0);
	vector<int> dW(N, 99), dM(N, 99);
	for (int i = 0; i < N; i++)
	{
		if (al[i] && !met0[i] && !em[i] && L[i] < .25 && hb[i] > .5 && C[i] > .02 && nbw[i] && !acc[i]) wd[i] = 1;
		const bool fill = al[i] && !met0[i] && !em[i] && wd[i] <= .5 && C[i] < .08 && (c3[i] - met0[i]) >= 5;
		m[i] = fill ? 1.0 : m0[i]; mstat[i] = m[i] > .5;
	}
	for (int i = 0; i < N; i++)
	{
		amb[i] = al[i] && m[i] > .5 && !em[i] && L[i] < WSL && (hb[i] > .5 || C[i] < .03);
		if (wd[i] > .5) dW[i] = 0;
		if (al[i] && m[i] > .5 && !amb[i]) dM[i] = 0;
	}
	// steps from wood / clear metal, for ambiguous pixels only (a 3x3 test per ambiguous pixel; this step's new values
	// are `it`, never the `it - 1` being tested, so updating in place gives the same result as the whole-image any3)
	vector<int> ambi; for (int i = 0; i < N; i++) if (amb[i]) ambi.push_back(i);
	for (int it = 1; it <= 3; it++)
		for (vector<int> *dd : {&dW, &dM})
			for (int i : ambi)
			{
				if ((*dd)[i] != 99) continue;
				const int y = i / W, x = i % W; bool fr = false;
				for (int yy = std::max(y - 1, 0); yy <= std::min(y + 1, H - 1) && !fr; yy++)
					for (int xx = std::max(x - 1, 0); xx <= std::min(x + 1, W - 1); xx++) if ((*dd)[yy * W + xx] == it - 1) { fr = true; break; }
				if (fr) (*dd)[i] = it;
			}
	for (int i = 0; i < N; i++) if (amb[i] && dW[i] < dM[i] && dW[i] <= 3) { wd[i] = 1; m[i] = 0; }
	// wood feather
	VB core(N), ok(N);
	for (int i = 0; i < N; i++) { core[i] = wd[i] > .5; ok[i] = al[i] && m[i] <= .5 && !em[i]; }
	const VB a1 = I.any3(core); VB d1(N), cd(N);
	for (int i = 0; i < N; i++) { d1[i] = a1[i] && !core[i]; cd[i] = core[i] || d1[i]; }
	const VB a2 = I.any3(cd);
	VD wv(N, NaN);
	for (int i = 0; i < N; i++) if (ok[i]) wv[i] = core[i] ? 1.0 : d1[i] ? WF1 : (a2[i] && !core[i] && !d1[i]) ? WF2 : 0.0;
	const VD wf = I.nanmean(wv, 1, ok.data());	// read at ok pixels only
	d.wd.assign(N, 0);
	for (int i = 0; i < N; i++)
	{
		if (!ok[i]) continue;
		const double v = std::isnan(wf[i]) ? 0 : wf[i];
		d.wd[i] = core[i] ? std::max(v, .75) : v;
	}
	if (metalOut) { *metalOut = m; return false; }
	// metal stats
	VB metal(N); VD Lm;
	for (int i = 0; i < N; i++) { metal[i] = m[i] > .5; if (mstat[i]) Lm.push_back(L[i]); }
	if (Lm.size() < 8) return false;
	VD Ls = Lm; std::sort(Ls.begin(), Ls.end());
	const double g = std::clamp(.70 / Pct(Ls, 90), .85, 1.25);
	double D = 0; for (double v : Lm) D += v < .25; D /= Lm.size();
	const double A = ss(.52, .60, D);
	const VD mm1 = MetalMean(I, L, metal, 1, al.data());	// t is read at opaque pixels only
	VD t(N), tm;
	for (int i = 0; i < N; i++) { t[i] = std::clamp(mm1[i] * g, 0.0, 1.0); if (mstat[i]) tm.push_back(t[i]); }
	double tb, eta; otsu_eta(tm, tb, eta);
	std::sort(tm.begin(), tm.end());
	tb = std::clamp(tb, Pct(tm, 40), Pct(tm, 75));
	const double tu = Pct(tm, 85);
	const double tau = tu + (tb - tu) * ss(.45, .70, eta) * (1 - A);
	VD kin(N, NaN); for (int i = 0; i < N; i++) if (al[i]) kin[i] = ss(tau - KW, tau + KW, t[i]);
	VD k = I.nanmedian(kin, 1, al.data());
	for (int i = 0; i < N; i++) k[i] = al[i] ? (std::isnan(k[i]) ? 0 : k[i]) : 0;
	// F14 smooth surfaces: 4-connected metal through steps < SD; mean class on mixed surfaces
	{
		vector<int> par(N); for (int i = 0; i < N; i++) par[i] = i;
		auto find = [&](int x) { while (par[x] != x) x = par[x] = par[par[x]]; return x; };
		auto unite = [&](int x, int y) { x = find(x); y = find(y); if (x != y) par[std::max(x, y)] = std::min(x, y); };
		for (int i = 0; i < N; i++)
		{
			if (!metal[i]) continue;
			if (i % W + 1 < W && metal[i + 1] && std::fabs(L[i + 1] - L[i]) < SD) unite(i, i + 1);
			if (i + W < N && metal[i + W] && std::fabs(L[i + W] - L[i]) < SD) unite(i, i + W);
		}
		std::unordered_map<int, VD> surf;
		for (int i = 0; i < N; i++) if (metal[i]) surf[find(i)].push_back(k[i]);
		std::unordered_map<int, double> newk;
		for (auto &kv : surf)
		{
			const VD &v = kv.second;
			if ((int)v.size() < SMIN) continue;
			double hi = 0; for (double x : v) hi += x > .5; hi /= v.size();
			if (std::min(hi, 1 - hi) >= SMIX) newk[kv.first] = Mean(v);
		}
		if (!newk.empty())
			for (int i = 0; i < N; i++) if (metal[i]) { auto it = newk.find(find(i)); if (it != newk.end()) k[i] = it->second; }
	}
	d.m = m; d.k = k; d.g = g; d.A = A; d.factor = 1.0;
	// F11 brightness correction, kept as a number
	const VD mm2 = MetalMean(I, L, metal, 2, metal.data());
	VD mo; for (int i = 0; i < N; i++) if (metal[i]) mo.push_back(L[i]);
	const double mo_ = Mean(mo);
	for (int q = factors ? 0 : mat; q < (factors ? int(NMAT) : mat + 1); q++)
	{
		const MatT &P = MT[q];
		VD mt;
		for (int i = 0; i < N; i++)
		{
			if (!metal[i]) continue;
			const double ti = t[i], c = std::clamp((L[i] - mm2[i]) / .08, -1.0, 1.0), edge = ss(.3, 1, c), cav = ss(.3, 1, -c) * ss(.25, .5, ti) * (1 - A);
			double lm = P.Lmin + (P.Lmax - P.Lmin) * std::pow(ti, P.gam) + (L[i] - mm1[i]) + .06 * edge * k[i] - .04 * cav;
			lm = lm - A * k[i] * .5 * std::max(lm - .50, 0.0);
			if (q == Daedric) lm = lm * (1 - DK * ss(.22, .50, ti) * k[i]);
			mt.push_back(std::clamp(lm, 0.0, 1.0));
		}
		const double mt_ = Mean(mt), ex = mt_ - mo_ - BC, f = ex > 0 ? (mt_ - BK * ex) / mt_ : 1.0;
		if (factors) factors[q] = f;
		if (q == mat) d.factor = f;
	}
	return true;
}

// ================================================================ F14 apply (f14split.apply)
static void Apply(const uint8_t *a, int W, int H, int mat, const Decision &d, uint8_t *out)
{
	const Img I(W, H); const int N = I.N;
	memcpy(out, a, size_t(N) * 4);
	VB al(N), metal(N), need(N);
	for (int i = 0; i < N; i++) { al[i] = a[i * 4 + 3] > 0; metal[i] = d.m[i] > .5; need[i] = al[i] || metal[i]; }
	const Lab lab(a, N, need.data());
	VD L(N, 0); for (int i = 0; i < N; i++) if (need[i]) L[i] = lab[i].L;
	const VD mm1 = MetalMean(I, L, metal, 1, need.data()), mm2 = MetalMean(I, L, metal, 2, need.data());
	const MatT &P = MT[mat]; const double A = d.A, g = d.g; const VD &k = d.k;
	VD t(N, 0), Lmat(N, 0), edge(N, 0), cav(N, 0);
	for (int i = 0; i < N; i++)
	{
		if (!need[i]) continue;
		t[i] = std::clamp(mm1[i] * g, 0.0, 1.0);
		const double c = std::clamp((L[i] - mm2[i]) / .08, -1.0, 1.0);
		edge[i] = ss(.3, 1, c); cav[i] = ss(.3, 1, -c) * ss(.25, .5, t[i]) * (1 - A);
		double lm = P.Lmin + (P.Lmax - P.Lmin) * std::pow(t[i], P.gam) + (L[i] - mm1[i]) + .06 * edge[i] * k[i] - .04 * cav[i];
		Lmat[i] = lm - A * k[i] * .5 * std::max(lm - .50, 0.0);
	}
	VD sa(N, 0), sb(N, 0);
	const double cca = P.Cc * std::cos(P.hc * D2R), ccb = P.Cc * std::sin(P.hc * D2R);
	const bool daed = mat == Daedric;
	if (daed)
	{
		VD X(N, NaN);
		for (int i = 0; i < N; i++) if (need[i]) { Lmat[i] = Lmat[i] * (1 - DK * ss(.22, .50, t[i]) * k[i]); if (metal[i]) X[i] = Lmat[i]; }
		const VD Ls = I.nanmean(X, 1, al.data());
		for (int i = 0; i < N; i++)
		{
			if (!al[i]) continue;
			const double ls = std::isnan(Ls[i]) ? Lmat[i] : Ls[i];
			const double up = std::max(ss(DL0, DL1, ls), ss(DL0, DL1, Lmat[i]));
			const double Cd = std::min(DC, DR * ls) * (1 - up) + DS * up, hh = (DH0 + (DH1 - DH0) * up) * D2R;
			sa[i] = Cd * std::cos(hh); sb[i] = Cd * std::sin(hh);
		}
	}
	else
	{
		const double a10 = arc(P.h1 - P.h0), a21 = arc(P.h2 - P.h1);
		for (int i = 0; i < N; i++)
		{
			if (!al[i]) continue;
			const double ti = t[i];
			const double hump = ti < P.tp ? .3 + .7 * ss(0, P.tp, ti) : 1 + (P.f - 1) * ss(P.tp, 1, ti) * (1 - A);
			const double hs = ti < P.tp ? P.h0 + a10 * std::clamp(ti / P.tp, 0.0, 1.0) : P.h0 + a10 + a21 * std::clamp((ti - P.tp) / (1 - P.tp), 0.0, 1.0);
			const double Cs = P.Cpk * hump * (1 + P.ew * edge[i]);
			sa[i] = Cs * std::cos(hs * D2R); sb[i] = Cs * std::sin(hs * D2R);
		}
	}
	const double pa = .04 * std::cos(P.hpat * D2R), pb = .04 * std::sin(P.hpat * D2R);
	const double wh = WD[mat][0], wc = WD[mat][1], wl = WD[mat][2];
	for (int i = 0; i < N; i++)
	{
		if (!al[i]) continue;
		const Colour &c = lab[i];
		const double ki = k[i], cv = cav[i];
		const double ca = daed ? sa[i] : cca, cb = daed ? sb[i] : ccb;
		double aa = ca * (1 - ki) + sa[i] * ki, bb = cb * (1 - ki) + sb[i] * ki;
		aa = aa + (pa - aa) * (.3 * cv); bb = bb + (pb - bb) * (.3 * cv);
		aa = aa + .5 * c.a; bb = bb + .5 * c.b;
		const double lmat = std::clamp(Lmat[i] * d.factor, 0.0, 1.0);
		const double Sw = (1 - .8 * A) + .8 * A * ki, w = d.m[i] * Sw;
		double o[3] = {c.L * (1 - w) + lmat * w, c.a * (1 - w) + aa * w, c.b * (1 - w) + bb * w}, rgb[3];
		const double f = .7 * d.wd[i];
		const double Co = std::hypot(o[1], o[2]), ho = std::atan2(o[2], o[1]) * R2D;
		const double wh2 = (ho + .8 * arc(wh - ho)) * D2R;
		const double wood[3] = {o[0] * wl, Co * wc * std::cos(wh2), Co * wc * std::sin(wh2)};
		for (int q = 0; q < 3; q++) o[q] = o[q] + (wood[q] - o[q]) * f;
		gamut(o, rgb);
		for (int q = 0; q < 3; q++) out[i * 4 + q] = to8(std::clamp(rgb[q], 0.0, 1.0));
	}
}

// ================================================================ Decide / Apply on a canvas, cropped (materialtint 05)
// Both read nothing outside the box of the pixels they use: Decide uses only opaque pixels (its decisions are 0
// elsewhere), Apply only opaque or metal pixels (it copies the rest). Raster order inside the box is the canvas order, so
// the sums and medians see the same values in the same order and the results are identical.
struct Crop
{
	int x0 = 0, y0 = 0, w = 0, h = 0;
	template <class P> Crop(int W, int H, P use)
	{
		int x1 = -1, y1 = -1; x0 = W; y0 = H;
		for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) if (use(y * W + x)) { x0 = std::min(x0, x); x1 = std::max(x1, x); y0 = std::min(y0, y); y1 = std::max(y1, y); }
		if (x1 < 0) x0 = y0 = 0;
		w = x1 + 1 - x0; h = y1 + 1 - y0;
	}
	template <class T> vector<T> Cut(const T *a, int W, int ch) const
	{
		vector<T> o(size_t(w) * h * ch);
		for (int y = 0; y < h; y++) memcpy(&o[size_t(y) * w * ch], a + (size_t(y0 + y) * W + x0) * ch, sizeof(T) * w * ch);
		return o;
	}
	template <class T> void Paste(const T *b, T *a, int W, int ch) const { for (int y = 0; y < h; y++) memcpy(a + (size_t(y0 + y) * W + x0) * ch, b + size_t(y) * w * ch, sizeof(T) * w * ch); }
	template <class T> vector<T> Full(const vector<T> &b, int W, int H) const { vector<T> a(size_t(W) * H, T(0)); Paste(b.data(), a.data(), W, 1); return a; }
};
// Decide, remembering the last few results per worker thread (materialtint 06). Decide depends only on the image bytes,
// its size and the material, so an identical input gives the identical decision. This removes repeated work: firing
// frames that share a pre-shot frame (BFG 9000: all four use BFGGA0) decide on the same cropped pre-shot frame, which is
// also that frame's own normal conversion when the set's frames are cropped the same way.
struct Decided { int W = 0, H = 0, mat = -1; bool ok = false; vector<uint8_t> px; Decision d; };
static thread_local Decided cache[4];
static thread_local int decidedNext = 0;
size_t ScratchBytes()
{
	size_t n = 0;
	for (const Decided &e : cache) n += e.px.capacity() + (e.d.m.capacity() + e.d.wd.capacity() + e.d.k.capacity()) * sizeof(e.d.m[0]);
	return n;
}
void FreeScratch() { for (Decided &e : cache) e = Decided(); decidedNext = 0; }
static bool DecideCached(const uint8_t *a, int W, int H, int mat, Decision &d)
{
	using Entry = Decided;
	const size_t bytes = size_t(W) * H * 4;
	for (const Entry &e : cache)
		if (e.mat == mat && e.W == W && e.H == H && !memcmp(e.px.data(), a, bytes)) { if (e.ok) d = e.d; return e.ok; }
	const bool ok = Decide(a, W, H, mat, d);
	Entry &e = cache[decidedNext]; decidedNext = (decidedNext + 1) % 4;
	e.W = W; e.H = H; e.mat = mat; e.ok = ok; e.px.assign(a, a + bytes); e.d = ok ? d : Decision{};
	return ok;
}
static bool DecideCropped(const uint8_t *a, int W, int H, int mat, Decision &d)
{
	const Crop b(W, H, [&](int i) { return a[i * 4 + 3] > 0; });
	if (b.w <= 0) return Decide(a, W, H, mat, d);
	const vector<uint8_t> c = b.Cut(a, W, 4);
	Decision s;
	// On false Decide stops before filling every array (k stays empty), and every caller discards d.
	if (!DecideCached(c.data(), b.w, b.h, mat, s)) return false;
	d.g = s.g; d.A = s.A; d.factor = s.factor;
	d.m = b.Full(s.m, W, H); d.wd = b.Full(s.wd, W, H); d.k = b.Full(s.k, W, H);
	return true;
}
static void ApplyCropped(const uint8_t *a, int W, int H, int mat, const Decision &d, uint8_t *out)
{
	const Crop b(W, H, [&](int i) { return a[i * 4 + 3] > 0 || d.m[i] > .5; });
	if (b.w <= 0) { Apply(a, W, H, mat, d, out); return; }
	memcpy(out, a, size_t(W) * H * 4);
	Decision s; s.g = d.g; s.A = d.A; s.factor = d.factor;
	s.m = b.Cut(d.m.data(), W, 1); s.wd = b.Cut(d.wd.data(), W, 1); s.k = b.Cut(d.k.data(), W, 1);
	const vector<uint8_t> c = b.Cut(a, W, 4);
	vector<uint8_t> o(c.size());
	Apply(c.data(), b.w, b.h, mat, s, o.data());
	b.Paste(o.data(), out, W, 4);
}

// ================================================================ highlight keep (method.speck_factor, glint_lin, keep_rule)
static const double SPECK_SMALL = 8, SPECK_BIG = 30, GLINT_C = .07, GLINT_DIM = .06;

static VD SpeckFactor(const Img &I, const VD &L, const VB &al)
{
	VB w(I.N); for (int i = 0; i < I.N; i++) w[i] = al[i] && L[i] > .91;
	vector<int> lbl; const int n = I.label(w, lbl);
	VD f(I.N, 1.0);
	if (!n) return f;
	vector<int> size(n + 1, 0); for (int i = 0; i < I.N; i++) size[lbl[i]]++;
	size[0] = 1000000;
	for (int i = 0; i < I.N; i++) f[i] = ss(SPECK_SMALL, SPECK_BIG, double(size[lbl[i]]));
	return f;
}
// orig, tint: linear RGB per pixel (3 per pixel). Returns the highlight colour, linear, at the pixels in use (the only
// ones the callers read; others are left 0).
static VD GlintLin(const VD &orig, const VD &tint, const VB &al, const VB &use)
{
	const int N = (int)al.size();
	VD A1, B1;
	for (int i = 0; i < N; i++)
	{
		if (!al[i]) continue;
		double c[3], o[3]; for (int q = 0; q < 3; q++) c[q] = std::clamp(tint[i * 3 + q], 0.0, 1.0);
		lin2lab(c, o);
		if (std::hypot(o[1], o[2]) > .02) { A1.push_back(o[1]); B1.push_back(o[2]); }
	}
	if (A1.empty()) return orig;
	const double h = std::atan2(Median(B1), Median(A1)), ga = GLINT_C * std::cos(h), gb = GLINT_C * std::sin(h);
	// The result depends only on the pixel's original colour: computed once per distinct colour (exact bit patterns).
	struct K { uint64_t v[3]; bool operator==(const K &o) const { return v[0] == o.v[0] && v[1] == o.v[1] && v[2] == o.v[2]; } };
	struct KH { size_t operator()(const K &k) const { return std::hash<uint64_t>()(k.v[0] * 0x9E3779B97F4A7C15ull ^ k.v[1] * 0xC2B2AE3D27D4EB4Full ^ k.v[2]); } };
	std::unordered_map<K, std::array<double, 3>, KH> memo;
	VD out(size_t(N) * 3, 0.0);
	for (int i = 0; i < N; i++)
	{
		if (!use[i]) continue;
		K key; memcpy(key.v, &orig[i * 3], 24);
		auto it = memo.find(key);
		if (it == memo.end())
		{
			const double L0 = LightnessOf(&orig[i * 3]);
			const double lab[3] = {L0 - GLINT_DIM * (1 - ss(.985, 1.0, L0)), ga, gb};
			double rgb[3]; gamut(lab, rgb);
			it = memo.emplace(key, std::array<double, 3>{std::clamp(rgb[0], 0.0, 1.0), std::clamp(rgb[1], 0.0, 1.0), std::clamp(rgb[2], 0.0, 1.0)}).first;
		}
		for (int q = 0; q < 3; q++) out[i * 3 + q] = it->second[q];
	}
	return out;
}
static VD LinOf(const uint8_t *a, int N) { VD o(size_t(N) * 3); for (int i = 0; i < N; i++) for (int q = 0; q < 3; q++) o[i * 3 + q] = S2L[a[i * 4 + q]]; return o; }
static VD LightnessMap(const uint8_t *a, int N, const VB *need = nullptr)
{
	const Lab lab(a, N, need ? need->data() : nullptr); VD L(N, 0);
	for (int i = 0; i < N; i++) if (!need || (*need)[i]) L[i] = lab[i].L;
	return L;
}

// ================================================================ normal frames (method.tint_normal)
bool TintNormal(const uint8_t *in, int W, int H, int mat, const GunOptions &o, uint8_t *out)
{
	const Img I(W, H); const int N = I.N;
	Decision d;
	if (DecideCached(in, W, H, mat, d)) Apply(in, W, H, mat, d, out);
	else memcpy(out, in, size_t(N) * 4);
	VB al(N); for (int i = 0; i < N; i++) al[i] = in[i * 4 + 3] > 0;
	const VD L = LightnessMap(in, N, &al);
	VD k(N, 0); for (int i = 0; i < N; i++) if (al[i]) k[i] = ss(.85, .97, L[i]);
	if (o.glint) { const VD f = SpeckFactor(I, L, al); for (int i = 0; i < N; i++) k[i] *= f[i]; }
	VD keep(size_t(N) * 3);
	for (int i = 0; i < N; i++) for (int q = 0; q < 3; q++) keep[i * 3 + q] = in[i * 4 + q];
	if (o.glint)
	{
		const VD g = GlintLin(LinOf(in, N), LinOf(out, N), al, al);
		for (int i = 0; i < N; i++) if (al[i]) for (int q = 0; q < 3; q++) keep[i * 3 + q] = l2s(g[i * 3 + q]);
	}
	bool changed = false;
	for (int i = 0; i < N; i++)
	{
		if (!al[i]) continue;
		for (int q = 0; q < 3; q++)
		{
			const uint8_t v = (uint8_t)std::floor(out[i * 4 + q] * (1 - k[i]) + keep[i * 3 + q] * k[i] + .5);
			out[i * 4 + q] = v; changed |= v != in[i * 4 + q];
		}
	}
	return changed;
}

// ================================================================ nano (nano.convert)
static const double ENERGY_HUE[NMAT] = {200, 354, 250, 155, 75, 235, NaN, 305};
bool Nano(const uint8_t *in, int W, int H, int mat, uint8_t *out)
{
	const int N = W * H;
	memcpy(out, in, size_t(N) * 4);
	if (std::isnan(ENERGY_HUE[mat])) return false;
	VB al(N); for (int i = 0; i < N; i++) al[i] = in[i * 4 + 3] > 0;
	const Lab lab(in, N, al.data());
	bool changed = false;
	for (int i = 0; i < N; i++)
	{
		if (!al[i]) continue;
		const Colour &c = lab[i];
		const double w = ss(160, 175, c.h) * (1 - ss(235, 250, c.h)) * ss(.015, .03, c.C);
		if (!(w > 0)) continue;
		const double hn = (c.h + w * arc(ENERGY_HUE[mat] - c.h)) * D2R;
		const double o[3] = {c.L, c.C * std::cos(hn), c.C * std::sin(hn)};
		double rgb[3]; gamut(o, rgb);
		for (int q = 0; q < 3; q++) { out[i * 4 + q] = to8(std::clamp(rgb[q], 0.0, 1.0)); changed |= out[i * 4 + q] != in[i * 4 + q]; }
	}
	return changed;
}

// ================================================================ gun colours
static int ColourKey(const uint8_t *p) { return ((p[0] >> 3) << 10) | ((p[1] >> 3) << 5) | (p[2] >> 3); }
void GunColours::Add(const uint8_t *rgba, int W, int H)
{
	for (int i = 0; i < W * H; i++)
	{
		if (!rgba[i * 4 + 3]) continue;
		const int kk = ColourKey(rgba + i * 4);
		for (int d : {0, 1, -1, 32, -32, 1024, -1024}) t[std::clamp(kk + d, 0, (1 << 15) - 1)] = 1;
	}
}

// ================================================================ firing frames, 1: align (method.align_pre_frame)
static VD Detail(const Img &I, const VD &L, const VB &m)
{
	VD X(I.N, NaN); for (int i = 0; i < I.N; i++) if (m[i]) X[i] = L[i];
	const VD mu = I.nanmean(X, 2, m.data());
	VD o(I.N, 0.0); for (int i = 0; i < I.N; i++) if (m[i]) o[i] = L[i] - mu[i];
	return o;
}
static int Wrap(int v, int n) { v %= n; return v < 0 ? v + n : v; }

// The alignment as its block fields after the 3x3 median (empty when both frames are clear: no shift); AlignPixels
// turns them into per-pixel shifts. Split so the fields can be cached (materialtint 07).
static void AlignFields(const Img &I, const uint8_t *F, const uint8_t *P, const GunColours &gc, VD &mfy, VD &mfx)
{
	const int W = I.W, H = I.H, N = I.N;
	VB of(N), op(N), ofb(N);
	for (int i = 0; i < N; i++) { of[i] = F[i * 4 + 3] > 0; op[i] = P[i * 4 + 3] > 0; ofb[i] = of[i] && gc.t[ColourKey(F + i * 4)]; }
	const VD df = Detail(I, LightnessMap(F, N, &of), of), dp = Detail(I, LightnessMap(P, N, &op), op);
	int ymin = H, ymax = -1, xmin = W, xmax = -1;
	for (int i = 0; i < N; i++) if (of[i] || op[i]) { int y = i / W, x = i % W; ymin = std::min(ymin, y); ymax = std::max(ymax, y); xmin = std::min(xmin, x); xmax = std::max(xmax, x); }
	if (ymax < 0) { mfy.clear(); mfx.clear(); return; }
	const int y0 = std::max(ymin - 32, 0), y1 = std::min(ymax + 33, H), x0 = std::max(xmin - 32, 0), x1 = std::min(xmax + 33, W);
	const int h = y1 - y0, w = x1 - x0;
	// Whole-frame shift (np.roll over the crop): the median of |df - dp| over the overlap. One pass over F's opaque
	// pixels per shift, with the crop's P detail stored contiguously (NaN where P is clear) and the wraps tabled. The
	// median is the same value as before (it does not depend on the visiting order). A shift is skipped without its median
	// when it cannot win: e < best needs more than (n - 1) / 2 differences below best, so with fewer it keeps the old best.
	int pcount = 0; for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) pcount += op[(y0 + y) * W + x0 + x];
	// P's detail rows are stored three times over (row y at [w, 2w)), so the column wrap of a shift |sx| <= 30 < w is a
	// plain offset; F's opaque pixels are walked as runs per row, and rows whose wrapped P row is clear are skipped.
	// The first pass only counts (overlap n, and differences below best); the differences are gathered for the median
	// only when the shift can win.
	const int w3 = 3 * w;
	VD dpc(size_t(h) * w3), dfc(size_t(h) * w);
	vector<uint8_t> pAny(h, 0);
	for (int y = 0; y < h; y++)
		for (int x = 0; x < w; x++)
		{
			const int pi = (y0 + y) * W + x0 + x, fi = pi;
			const double v = op[pi] ? dp[pi] : NaN;
			for (int c = 0; c < 3; c++) dpc[size_t(y) * w3 + c * w + x] = v;
			pAny[y] |= op[pi];
			dfc[size_t(y) * w + x] = df[fi];
		}
	struct Run { int y, a, b; };
	vector<Run> runs;
	for (int y = 0; y < h; y++)
		for (int x = 0; x < w;)
		{
			if (!of[(y0 + y) * W + x0 + x]) { x++; continue; }
			int b = x; while (b < w && of[(y0 + y) * W + x0 + b]) b++;
			runs.push_back({y, x, b}); x = b;
		}
	size_t total = 0; for (const Run &r : runs) total += r.b - r.a;
	vector<int> rowOf(h);
	double best = 1e9; int Ry = 0, Rx = 0; VD diff; diff.reserve(total);
	for (int sy = -30; sy <= 30; sy++)
	{
		for (int y = 0; y < h; y++) rowOf[y] = Wrap(y - sy, h);
		for (int sx = -30; sx <= 30; sx++)
		{
			size_t n = 0, below = 0;
			for (const Run &r : runs)
			{
				const int py = rowOf[r.y];
				if (!pAny[py]) continue;
				const double *f = &dfc[size_t(r.y) * w], *p = &dpc[size_t(py) * w3 + w - sx];
				for (int x = r.a; x < r.b; x++) { const double v = std::fabs(f[x] - p[x]); n += v == v; below += v < best; }
			}
			if (n < .3 * pcount) continue;
			if (2 * below < n) continue;	// median >= best: no change (odd n needs 2 * below > n, even n needs 2 * below >= n)
			diff.clear();
			for (const Run &r : runs)
			{
				const int py = rowOf[r.y];
				if (!pAny[py]) continue;
				const double *f = &dfc[size_t(r.y) * w], *p = &dpc[size_t(py) * w3 + w - sx];
				for (int x = r.a; x < r.b; x++) { const double v = std::fabs(f[x] - p[x]); if (v == v) diff.push_back(v); }
			}
			const double e = Median(diff);
			if (e < best) { best = e; Ry = sy; Rx = sx; }
		}
	}
	const int B = 12, R = 10, NY = (H + B - 1) / B, NX = (W + B - 1) / B;
	VD fy(size_t(NY) * NX, double(Ry)), fx(size_t(NY) * NX, double(Rx)); VB searched(size_t(NY) * NX, 0);
	VD vals; vals.reserve(B * B);
	for (int i = 0; i < NY; i++)
		for (int j = 0; j < NX; j++)
		{
			const int by = i * B, bx = j * B, bh = std::min(B, H - by), bw = std::min(B, W - bx);
			int fo = 0;
			for (int y = 0; y < bh; y++) for (int x = 0; x < bw; x++) fo += ofb[(by + y) * W + bx + x];
			if (fo < 20) continue;
			double be = 1e9;
			for (int a = -R; a <= R; a++)
				for (int b = -R; b <= R; b++)
				{
					const int cy = Ry + a, cx = Rx + b;
					int mc = 0; vals.clear();
					for (int y = 0; y < bh; y++)
						for (int x = 0; x < bw; x++)
						{
							const int fi = (by + y) * W + bx + x;
							if (!ofb[fi]) continue;
							const int pi = Wrap(by + y - cy, H) * W + Wrap(bx + x - cx, W);
							if (!op[pi]) continue;
							mc++; vals.push_back(std::fabs(df[fi] - dp[pi]));
						}
					if (mc < .6 * fo) continue;
					const double e = PairSum(vals.data(), vals.size()) / vals.size() + .002 * (std::abs(cy - Ry) + std::abs(cx - Rx));
					if (e < be) { be = e; fy[i * NX + j] = cy; fx[i * NX + j] = cx; }
				}
			searched[i * NX + j] = be < 1e9;
		}
	bool any = false; for (uint8_t s : searched) any |= s != 0;
	if (any)
		for (;;)
		{
			bool all = true; for (uint8_t s : searched) all &= s != 0;
			if (all) break;
			VD nf(fy), nx(fx); VB ns(searched); bool grew = false;
			for (int i = 0; i < NY; i++)
				for (int j = 0; j < NX; j++)
				{
					if (searched[i * NX + j]) continue;
					double n = 0, sy = 0, sx = 0;
					for (int a = -1; a <= 1; a++)
						for (int b = -1; b <= 1; b++)
						{
							const int ii = i + a, jj = j + b;
							const bool in = ii >= 0 && ii < NY && jj >= 0 && jj < NX && searched[ii * NX + jj];
							n += in ? 1.0 : 0.0; sy += in ? fy[ii * NX + jj] : 0.0; sx += in ? fx[ii * NX + jj] : 0.0;
						}
					if (n > 0) { nf[i * NX + j] = sy / n; nx[i * NX + j] = sx / n; ns[i * NX + j] = 1; grew = true; }
				}
			if (!grew) break;
			fy.swap(nf); fx.swap(nx); searched.swap(ns);
		}
	auto median3 = [&](const VD &f) {
		VD o(f.size()); double b[9];
		for (int i = 0; i < NY; i++)
			for (int j = 0; j < NX; j++)
			{
				int n = 0;
				for (int a = -1; a <= 1; a++) for (int c = -1; c <= 1; c++) b[n++] = f[std::clamp(i + a, 0, NY - 1) * NX + std::clamp(j + c, 0, NX - 1)];
				std::sort(b, b + 9); o[i * NX + j] = b[4];
			}
		return o;
	};
	mfy = median3(fy); mfx = median3(fx);
}
static void AlignPixels(const Img &I, const VD &mfy, const VD &mfx, vector<int> &DY, vector<int> &DX)
{
	const int W = I.W, H = I.H, B = 12, NY = (H + B - 1) / B, NX = (W + B - 1) / B;
	if (mfy.empty()) { DY.assign(I.N, 0); DX.assign(I.N, 0); return; }
	auto toPixels = [&](const VD &f, vector<int> &o) {
		o.resize(I.N);
		for (int y = 0; y < H; y++)
		{
			const double iy = std::clamp((y - B / 2.0) / B, 0.0, double(NY - 1)); const int ya = (int)std::floor(iy), yb = std::min(ya + 1, NY - 1); const double wy = iy - ya;
			for (int x = 0; x < W; x++)
			{
				const double ix = std::clamp((x - B / 2.0) / B, 0.0, double(NX - 1)); const int xa = (int)std::floor(ix), xb = std::min(xa + 1, NX - 1); const double wx = ix - xa;
				const double v = f[ya * NX + xa] * (1 - wy) * (1 - wx) + f[ya * NX + xb] * (1 - wy) * wx + f[yb * NX + xa] * wy * (1 - wx) + f[yb * NX + xb] * wy * wx;
				o[y * W + x] = (int)std::nearbyint(v);
			}
		}
	};
	toPixels(mfy, DY); toPixels(mfx, DX);
}
static void Align(const Img &I, const uint8_t *F, const uint8_t *P, const GunColours &gc, vector<int> &DY, vector<int> &DX)
{
	VD mfy, mfx; AlignFields(I, F, P, gc, mfy, mfx); AlignPixels(I, mfy, mfx, DY, DX);
}

template <class T> static vector<T> Move(const Img &I, const vector<T> &img, int ch, const vector<int> &DY, const vector<int> &DX)
{
	vector<T> o(img.size(), T(0));
	for (int y = 0; y < I.H; y++)
		for (int x = 0; x < I.W; x++)
		{
			const int i = y * I.W + x, sy = y - DY[i], sx = x - DX[i];
			if (sy < 0 || sy >= I.H || sx < 0 || sx >= I.W) continue;
			for (int c = 0; c < ch; c++) o[size_t(i) * ch + c] = img[size_t(sy * I.W + sx) * ch + c];
		}
	return o;
}

// ================================================================ firing frames, 2-5 (classify, move decisions, tint, finish)
struct Firing
{
	const Img &I; const uint8_t *F; vector<uint8_t> Pa; VB of, pa, gun, flame; Decision dec;
	Firing(const Img &img, const uint8_t *f) : I(img), F(f) {}
};

// The canvas-wide part: the alignment, the moved pre-shot frame, and F14's decisions on the pre-shot frame, moved
// (move_decisions before its spread). False when the pre-shot frame has too little metal.
static bool MovePre(const Img &I, const uint8_t *F, const uint8_t *P, int mat, const GunColours &gc, vector<uint8_t> &Pa, Decision &d)
{
	vector<int> DY, DX; Align(I, F, P, gc, DY, DX);
	Pa = Move(I, vector<uint8_t>(P, P + size_t(I.N) * 4), 4, DY, DX);
	if (!DecideCropped(P, I.W, I.H, mat, d)) return false;
	d.m = Move(I, d.m, 1, DY, DX); d.wd = Move(I, d.wd, 1, DY, DX); d.k = Move(I, d.k, 1, DY, DX);
	return true;
}
// The local part, on s.I (the canvas or a crop of it): classify_pixels (FLAME_ON_GUN off: both firing methods turn it
// off) and the moved decisions spread past the pre-shot frame's outline. s.Pa set; d from MovePre (same image).
static void Classify(Firing &s, const GunColours &gc, const Decision &d)
{
	const Img &I = s.I; const int N = I.N;
	s.of.resize(N); s.pa.resize(N);
	for (int i = 0; i < N; i++) { s.of[i] = s.F[i * 4 + 3] > 0; s.pa[i] = s.Pa[i * 4 + 3] > 0; }
	const VB g2 = I.grow(s.pa, 2);
	s.gun.resize(N); s.flame.resize(N);
	for (int i = 0; i < N; i++) { s.gun[i] = s.of[i] && g2[i] && (s.pa[i] || gc.t[ColourKey(s.F + i * 4)]); s.flame[i] = s.of[i] && !s.gun[i]; }
	s.dec = d;
	s.dec.m = I.spread_out(d.m, s.pa, 3);
	s.dec.wd = I.spread_out(d.wd, s.pa, 3);
	s.dec.k = I.spread_out(d.k, s.pa, 3);
}
static bool Prepare(Firing &s, const uint8_t *P, int mat, const GunColours &gc)	// the whole canvas (port_check --stages)
{
	Decision d;
	if (!MovePre(s.I, s.F, P, mat, gc, s.Pa, d)) return false;
	Classify(s, gc, d);
	return true;
}
static vector<uint8_t> TintGun(const Firing &s, const uint8_t *U, int mat)
{
	const int N = s.I.N;
	vector<uint8_t> G(U, U + size_t(N) * 4), T(size_t(N) * 4);
	for (int i = 0; i < N; i++) if (!s.gun[i]) G[i * 4 + 3] = 0;
	ApplyCropped(G.data(), s.I.W, s.I.H, mat, s.dec, T.data());
	return T;
}
// keep_rule: k *= speck factor (judged on Lsize over al), keep = original or tinted glint. Writes keep (linear), valid
// at the pixels in use.
static void KeepRule(const Img &I, VD &k, const VD &Lsize, const VB &al, const VD &orig, const VD &tint, const GunOptions &o, const VB &use, VD &keep)
{
	if (o.glint) { const VD f = SpeckFactor(I, Lsize, al); for (int i = 0; i < I.N; i++) k[i] *= f[i]; }
	keep = o.glint ? GlintLin(orig, tint, al, use) : orig;
}
static VD Luma(const VD &lin, int N) { VD y(N); for (int i = 0; i < N; i++) y[i] = dot3(&lin[i * 3], LUMA); return y; }

static void Finish(const Firing &s, const vector<uint8_t> &T, const VB &where, const GunOptions &o, uint8_t *R)
{
	const Img &I = s.I; const int N = I.N;
	const VD f = LinOf(s.F, N), t = LinOf(T.data(), N), pl = LinOf(s.Pa.data(), N);
	VB need(N); for (int i = 0; i < N; i++) need[i] = s.pa[i] || s.gun[i];
	const VD LP = LightnessMap(s.Pa.data(), N, &s.pa), LF = LightnessMap(s.F, N, &s.gun);
	const VD Lpre = I.spread_out(LP, s.pa, 3);
	VD k(N); for (int i = 0; i < N; i++) k[i] = ss(.85, .97, std::min(Lpre[i], LF[i]));
	VD keep; KeepRule(I, k, Lpre, s.pa, f, t, o, where, keep);
	const VD Yf = Luma(f, N); VD Yp0 = Luma(pl, N); for (int i = 0; i < N; i++) if (!s.pa[i]) Yp0[i] = 0;
	const VD Yp = I.spread_out(Yp0, s.pa, 3);
	VD wash(N); for (int i = 0; i < N; i++) { double v = std::clamp((Yf[i] - Yp[i]) / std::max(1 - Yp[i], 1e-3), 0.0, 1.0); wash[i] = v * v; }
	wash = I.box_mean(wash, where, 1);	// finish's own mask (gun minus the split lasso), as in Python
	for (int i = 0; i < N; i++)
	{
		if (!where[i]) continue;
		for (int q = 0; q < 3; q++)
		{
			const double v = t[i * 3 + q] * (1 - k[i]) + keep[i * 3 + q] * k[i];
			R[i * 4 + q] = to8(v * (1 - wash[i]) + f[i * 3 + q] * wash[i]);
		}
	}
}

// split method (method.tint_firing_split)
static const double SPLIT_HUE = 35, SPLIT_MIN_C = .03;
// rows: how many pixels Python splits in one call (the lasso size). numpy's OpenBLAS rounds a one-row product
// differently from a product of several rows (measured on this machine's numpy, tools/material_tint/README.md):
// (f @ A) @ inv.T sums the second product the other way round for one row, and f @ c (gemv) for two or more rows
// takes the terms in the order 1, 0, 2.
static void Split(const double *f, const double *c, int rows, double &g, double &s)
{
	// numpy: A = [1 c], inv(A.T A) by OpenBLAS dgesv against the identity (LU with the 3 as pivot, then triangular
	// solves that multiply by the pivots' reciprocals), gs = (f @ A) @ inv.T. Matched bit for bit on 4001 flash colours.
	const double one[3] = {1, 1, 1};
	const double a00 = dot3(one, one), a01 = dot3(one, c), a11 = dot3(c, c);
	const double l = a01 * (1 / a00), u = a11 - l * a01, r00 = 1 / a00, r11 = 1 / u;
	const double i10 = -l * r11, i00 = std::fma(-a01, i10, 1.0) * r00;
	const double i11 = 1.0 * r11, i01 = std::fma(-a01, i11, 0.0) * r00;
	const double fa0 = dot3(f, one), fa1 = dot3(f, c);
	if (rows == 1) { g = std::fma(fa0, i00, fa1 * i01); s = std::fma(fa0, i10, fa1 * i11); }
	else { g = std::fma(fa1, i01, fa0 * i00); s = std::fma(fa1, i11, fa0 * i10); }
	if (s < 0) { g = ((0. + f[0]) + f[1] + f[2]) / 3; s = 0; }
	if (g < 0) { s = (rows == 1 ? dot3(f, c) : std::fma(f[2], c[2], std::fma(f[0], c[0], f[1] * c[1]))) / dot3(c, c); g = 0; }
}
// flash_colour and the lasso: gun metal next to the flame that carries the flash colour. c: the flash colour.
static VB SplitLasso(const Firing &s, const VD &f, double *c)
{
	const Img &I = s.I; const int N = I.N;
	VB lasso(N, 0); bool coloured = false;
	{
		const Lab lab(s.F, N, s.of.data());
		VD ch[3], A1, B1;
		for (int i = 0; i < N; i++)
			if (s.flame[i] && lab[i].C > .08) { for (int q = 0; q < 3; q++) ch[q].push_back(f[i * 3 + q]); A1.push_back(lab[i].a); B1.push_back(lab[i].b); }
		if (A1.size() >= 20)
		{
			for (int q = 0; q < 3; q++) c[q] = Median(ch[q]);
			const double mx = std::max({c[0], c[1], c[2]}); for (int q = 0; q < 3; q++) c[q] = c[q] / std::max(mx, 1e-6);
			const double hf = pymod(std::atan2(Median(B1), Median(A1)) * R2D, 360);
			coloured = std::max({c[0], c[1], c[2]}) - std::min({c[0], c[1], c[2]}) > .3;
			if (coloured)
			{
				VB tl(N, 0);
				for (int i = 0; i < N; i++) tl[i] = s.gun[i] && s.dec.m[i] > .5 && lab[i].C > SPLIT_MIN_C && std::fabs(arc(lab[i].h - hf)) < SPLIT_HUE;
				VB area = I.shrink(I.grow(tl, 3), 3);
				for (int i = 0; i < N; i++) area[i] = area[i] && s.gun[i] && s.dec.m[i] > .5;
				vector<int> lbl; const int n = I.label(area, lbl);
				const VB near = I.grow(s.flame, 3);
				VB touch(n + 1, 0);
				for (int i = 0; i < N; i++) if (lbl[i] && near[i]) touch[lbl[i]] = 1;
				for (int i = 0; i < N; i++) lasso[i] = lbl[i] && touch[lbl[i]];
			}
		}
	}
	return lasso;
}
static void FiringSplit(Firing &s, int mat, const GunOptions &o, uint8_t *out)
{
	const Img &I = s.I; const int N = I.N;
	const VD f = LinOf(s.F, N);
	double c[3] = {0, 0, 0};
	const VB lasso = SplitLasso(s, f, c);
	vector<uint8_t> U(s.F, s.F + size_t(N) * 4); VD flash(size_t(N) * 3, 0.0);
	const int rows = int(std::count_if(lasso.begin(), lasso.end(), [](auto v) { return v != 0; }));	// numpy's rounding depends on it (see Split)
	for (int i = 0; i < N; i++)
	{
		if (!lasso[i]) continue;
		double g, sv; Split(&f[i * 3], c, rows, g, sv);
		const uint8_t gb = to8(g); U[i * 4] = U[i * 4 + 1] = U[i * 4 + 2] = gb;
		for (int q = 0; q < 3; q++) flash[i * 3 + q] = sv * c[q];
	}
	const vector<uint8_t> T = TintGun(s, U.data(), mat);
	VB rest(N); for (int i = 0; i < N; i++) rest[i] = s.gun[i] && !lasso[i];
	Finish(s, T, rest, o, out);
	for (int i = 0; i < N; i++)
	{
		if (!lasso[i]) continue;
		const double fm = std::max({f[i * 3], f[i * 3 + 1], f[i * 3 + 2]}), white = ss(.80, .98, fm);
		for (int q = 0; q < 3; q++)
		{
			const double tv = std::clamp(S2L[T[i * 4 + q]] + flash[i * 3 + q], 0.0, 1.0);
			out[i * 4 + q] = to8(tv * (1 - white) + f[i * 3 + q] * white);
		}
	}
}

// glow-map method (method.tint_firing_glow with GLOW_DENOISE 4 and GLOW_FOLLOW_SURFACE, as tint_firing_for sets)
static void FiringGlow(Firing &s, int mat, const GunOptions &o, uint8_t *out)
{
	const Img &I = s.I; const int N = I.N;
	VD f = LinOf(s.F, N); const VD pl = LinOf(s.Pa.data(), N);
	VB both(N), lit(N);
	VD raw(size_t(N) * 3, 0.0);
	for (int i = 0; i < N; i++)
	{
		both[i] = s.of[i] && s.pa[i];
		if (both[i]) for (int q = 0; q < 3; q++) raw[i * 3 + q] = std::max(f[i * 3 + q] - pl[i * 3 + q], 0.0);
		lit[i] = both[i] && std::max({raw[i * 3], raw[i * 3 + 1], raw[i * 3 + 2]}) > .03;
	}
	const vector<int> n9 = I.count3(lit);
	VB clean(N); for (int i = 0; i < N; i++) clean[i] = lit[i] && (n9[i] - lit[i]) >= 4;
	{
		vector<int> lbl; const int n = I.label(clean, lbl);
		vector<int> sz(n + 1, 0); for (int i = 0; i < N; i++) sz[lbl[i]]++;
		for (int i = 0; i < N; i++) if (lbl[i] && sz[lbl[i]] < 12) clean[i] = 0;
	}
	VB dropped(N); for (int i = 0; i < N; i++) { dropped[i] = lit[i] && !clean[i]; if (dropped[i]) for (int q = 0; q < 3; q++) raw[i * 3 + q] = 0; }
	VB lasso = I.shrink(I.grow(clean, 4), 4);
	for (int i = 0; i < N; i++) lasso[i] = lasso[i] && s.of[i];
	{
		const VB near = I.grow(s.flame, 3);
		vector<int> lbl; const int n = I.label(lasso, lbl);
		VB touch(n + 1, 0); for (int i = 0; i < N; i++) if (lbl[i] && near[i]) touch[lbl[i]] = 1;
		for (int i = 0; i < N; i++) lasso[i] = lbl[i] && touch[lbl[i]];
	}
	VB lb(N), lob(N), ones(N, 1); VD lf(N);
	for (int i = 0; i < N; i++) { lb[i] = lasso[i] && both[i]; lob[i] = lasso[i] || both[i]; lf[i] = lasso[i] ? 1.0 : 0.0; }
	VD glow(size_t(N) * 3);
	for (int q = 0; q < 3; q++) { VD ch(N); for (int i = 0; i < N; i++) ch[i] = raw[i * 3 + q]; const VD m = I.box_mean(ch, lb, 3); for (int i = 0; i < N; i++) glow[i * 3 + q] = m[i]; }
	const VD soft = I.box_mean(lf, ones, 2);
	for (int i = 0; i < N; i++) for (int q = 0; q < 3; q++) glow[i * 3 + q] *= soft[i];
	{
		const VD Yp = Luma(pl, N), Yf = Luma(f, N); VD Ys(N);
		for (int i = 0; i < N; i++) Ys[i] = (both[i] ? Yp[i] : Yf[i]) + .01;
		const VD bm = I.box_mean(Ys, lob, 3);
		for (int i = 0; i < N; i++) { const double w = std::clamp(Ys[i] / std::max(bm[i], 1e-3), 0.0, 3.0); for (int q = 0; q < 3; q++) glow[i * 3 + q] *= w; }
	}
	for (int i = 0; i < N; i++) if (dropped[i]) for (int q = 0; q < 3; q++) glow[i * 3 + q] = 0;
	vector<uint8_t> U(s.F, s.F + size_t(N) * 4);
	for (int i = 0; i < N; i++) for (int q = 0; q < 3; q++) U[i * 4 + q] = to8(std::clamp(f[i * 3 + q] - glow[i * 3 + q], 0.0, 1.0));
	for (int i = 0; i < N; i++) if (dropped[i]) for (int q = 0; q < 3; q++) { U[i * 4 + q] = s.Pa[i * 4 + q]; f[i * 3 + q] = pl[i * 3 + q]; }
	const vector<uint8_t> T = TintGun(s, U.data(), mat);
	const VD ul = LinOf(U.data(), N), tl = LinOf(T.data(), N);
	VB all(N, 1);
	const VD LU = LightnessMap(U.data(), N), LP = LightnessMap(s.Pa.data(), N);
	VD k(N); for (int i = 0; i < N; i++) k[i] = ss(.85, .97, LU[i]);
	VD keep; KeepRule(I, k, LP, s.pa, ul, tl, o, s.gun, keep);
	for (int i = 0; i < N; i++)
	{
		if (!s.gun[i]) continue;
		double unexp = -1e300, fm = -1e300, ov[3];
		for (int q = 0; q < 3; q++)
		{
			const double tv = tl[i * 3 + q] * (1 - k[i]) + keep[i * 3 + q] * k[i];
			ov[q] = std::clamp(tv + glow[i * 3 + q], 0.0, 1.0);
			unexp = std::max(unexp, f[i * 3 + q] - std::clamp(ul[i * 3 + q] + glow[i * 3 + q], 0.0, 1.0));
			fm = std::max(fm, f[i * 3 + q]);
		}
		const double white = ss(.80, .98, fm) * std::clamp(unexp / .25, 0.0, 1.0);
		for (int q = 0; q < 3; q++) out[i * 4 + q] = to8(ov[q] * (1 - white) + f[i * 3 + q] * white);
	}
}

bool TintFiring(const uint8_t *F, const uint8_t *P, int mat, const GunColours &gc, const GunOptions &o, uint8_t *out)
{
	const Img C(CanvasW, CanvasH);
	memcpy(out, F, size_t(C.N) * 4);
	vector<uint8_t> Pa; Decision d;
	if (!MovePre(C, F, P, mat, gc, Pa, d)) return false;
	// Everything after the move is local (windows of radius 4 at most, grow/shrink up to 4, spread 3) or ignores pixel
	// order (medians, region sizes), and box_sum's running sums only add zeros outside the gun. So it runs on the box of
	// the firing and moved pre-shot frames plus a margin, with identical results.
	const int M = 16;
	Crop b(C.W, C.H, [&](int i) { return F[i * 4 + 3] > 0 || Pa[i * 4 + 3] > 0; });
	if (b.w <= 0) b = Crop(C.W, C.H, [](int) { return true; });
	const int x1 = std::min(C.W, b.x0 + b.w + M), y1 = std::min(C.H, b.y0 + b.h + M);
	b.x0 = std::max(0, b.x0 - M); b.y0 = std::max(0, b.y0 - M); b.w = x1 - b.x0; b.h = y1 - b.y0;
	const Img I(b.w, b.h);
	const vector<uint8_t> Fc = b.Cut(F, C.W, 4);
	Firing s(I, Fc.data());
	s.Pa = b.Cut(Pa.data(), C.W, 4);
	Decision dc = d; dc.m = b.Cut(d.m.data(), C.W, 1); dc.wd = b.Cut(d.wd.data(), C.W, 1); dc.k = b.Cut(d.k.data(), C.W, 1);
	Classify(s, gc, dc);
	vector<uint8_t> oc(Fc);
	if (o.glow) FiringGlow(s, mat, o, oc.data());
	else FiringSplit(s, mat, o, oc.data());
	b.Paste(oc.data(), out, C.W, 4);
	return true;
}

// ================================================================ cache keys and values (materialtint 07)
// The method version names the Python method this ports. DD_GUNDRAW_SOURCES is a hash of the gun drawing's source files
// (dd_gundraw_hash.cmake), so a build that changes them never reads entries an older one wrote, and any other build keeps
// them. Raise "picture reading 1" when something outside those files changes the pictures they are given (UZDoom's
// ReadBitmap for non-PNG sprites, for example). Standalone tools that include this file have no hash.
#ifdef DD_GUNDRAW_HEADER
#include "dd_gundraw_version.h"
#else
#define DD_GUNDRAW_SOURCES "standalone"
#endif
static const char MethodVersion[] = "F14 final 2026-12-07; port materialtint 07; picture reading 1; sources " DD_GUNDRAW_SOURCES;
static uint64_t Rotl(uint64_t x, int r) { return (x << r) | (x >> (64 - r)); }
static uint64_t Fmix(uint64_t h) { h ^= h >> 33; h *= 0xFF51AFD7ED558CCDull; h ^= h >> 33; h *= 0xC4CEB9FE1A85EC53ull; return h ^ (h >> 33); }
Key HashBytes(const void *p, size_t n, Key s)
{
	const uint8_t *q = (const uint8_t *)p;
	uint64_t a = s.a ^ (n * 0x9E3779B97F4A7C15ull), b = s.b ^ 0xC2B2AE3D27D4EB4Full;
	auto step = [&](uint64_t x, uint64_t y) { a = Rotl((a ^ x) * 0x87C37B91114253D5ull, 31) + b; b = Rotl((b ^ y) * 0x4CF5AD432745937Full, 33) + a; };
	size_t i = 0;
	for (; i + 16 <= n; i += 16) { uint64_t x, y; memcpy(&x, q + i, 8); memcpy(&y, q + i + 8, 8); step(x, y); }
	uint8_t t[16] = {0}; memcpy(t, q + i, n - i);
	uint64_t x, y; memcpy(&x, t, 8); memcpy(&y, t + 8, 8); step(x, y);
	a = Fmix(a ^ Rotl(b, 17)); b = Fmix(b ^ a);
	return {a, b};
}
Key VersionKey() { static const Key v = HashBytes(MethodVersion, sizeof MethodVersion, Key{0x6464, 0x74696E74}); return v; }
static Key Seed(const char *what, int W, int H)
{
	const Key k = HashBytes(what, strlen(what), VersionKey());
	const int wh[2] = {W, H};
	return HashBytes(wh, sizeof wh, k);
}
struct Wr
{
	vector<uint8_t> o;
	template <class T> void Pod(const T &v) { const uint8_t *p = (const uint8_t *)&v; o.insert(o.end(), p, p + sizeof v); }
	void Vals(const VD &v)	// a code per value (0: +0.0, 1: 1.0, 2: the 8 bytes follow the codes), exact
	{
		Pod(uint32_t(v.size()));
		static const uint64_t one = 0x3FF0000000000000ull;
		vector<uint8_t> raw;
		for (double d : v)
		{
			uint64_t u; memcpy(&u, &d, 8);
			o.push_back(u == 0 ? 0 : u == one ? 1 : 2);
			if (u != 0 && u != one) raw.insert(raw.end(), (uint8_t *)&u, (uint8_t *)&u + 8);
		}
		o.insert(o.end(), raw.begin(), raw.end());
	}
};
struct Rd
{
	const uint8_t *p, *e; bool bad = false;
	template <class T> T Pod() { T v{}; if (size_t(e - p) < sizeof v) { bad = true; return v; } memcpy(&v, p, sizeof v); p += sizeof v; return v; }
	void Vals(VD &v)
	{
		const uint32_t n = Pod<uint32_t>();
		if (bad || size_t(e - p) < n) { bad = true; return; }
		const uint8_t *codes = p; p += n;
		v.resize(n);
		for (uint32_t i = 0; i < n; i++)
		{
			if (codes[i] == 0) v[i] = 0.0;
			else if (codes[i] == 1) v[i] = 1.0;
			else if (size_t(e - p) < 8) { bad = true; return; }
			else { memcpy(&v[i], p, 8); p += 8; }
		}
	}
};

// ================================================================ cached analysis and alignment (materialtint 07)
// Decide on the opaque box (as DecideCropped), for every material at once (they differ only in the factor).
struct Analysis { bool ok = false; Decision d; double factor[NMAT] = {}; };
static Analysis Analyse(const uint8_t *a, int W, int H, Cache *c)
{
	Analysis r;
	const Crop b(W, H, [&](int i) { return a[i * 4 + 3] > 0; });
	if (b.w <= 0) return r;	// no opaque pixel: too little metal
	const vector<uint8_t> cut = b.Cut(a, W, 4);
	const size_t n = size_t(b.w) * b.h;
	const Key key = HashBytes(cut.data(), cut.size(), Seed("decide", b.w, b.h));
	Analysis s; vector<uint8_t> v; bool have = false;
	if (c && c->Get(key, v))
	{
		Rd rd{v.data(), v.data() + v.size()};
		s.ok = rd.Pod<uint8_t>() != 0;
		if (s.ok)
		{
			s.d.g = rd.Pod<double>(); s.d.A = rd.Pod<double>();
			for (double &f : s.factor) f = rd.Pod<double>();
			rd.Vals(s.d.m); rd.Vals(s.d.wd); rd.Vals(s.d.k);
		}
		have = !rd.bad && rd.p == rd.e && (!s.ok || (s.d.m.size() == n && s.d.wd.size() == n && s.d.k.size() == n));
	}
	if (!have)
	{
		s = Analysis();
		s.ok = Decide(cut.data(), b.w, b.h, 0, s.d, s.factor);
		if (c)
		{
			Wr w; w.Pod(uint8_t(s.ok));
			if (s.ok) { w.Pod(s.d.g); w.Pod(s.d.A); for (double f : s.factor) w.Pod(f); w.Vals(s.d.m); w.Vals(s.d.wd); w.Vals(s.d.k); }
			c->Put(key, std::move(w.o));
		}
	}
	if (!s.ok) return r;
	r.ok = true; r.d.g = s.d.g; r.d.A = s.d.A;
	memcpy(r.factor, s.factor, sizeof r.factor);
	r.d.m = b.Full(s.d.m, W, H); r.d.wd = b.Full(s.d.wd, W, H); r.d.k = b.Full(s.d.k, W, H);
	return r;
}
static void AlignCached(const Img &I, const uint8_t *F, const uint8_t *P, const GunColours &gc, Cache *c, vector<int> &DY, vector<int> &DX)
{
	Key key = HashBytes(F, size_t(I.N) * 4, Seed("align", I.W, I.H));
	key = HashBytes(P, size_t(I.N) * 4, key);
	key = HashBytes(gc.t.data(), gc.t.size(), key);
	VD fy, fx; vector<uint8_t> v; bool have = false;
	if (c && c->Get(key, v)) { Rd rd{v.data(), v.data() + v.size()}; rd.Vals(fy); rd.Vals(fx); have = !rd.bad && rd.p == rd.e && fy.size() == fx.size(); }
	if (!have)
	{
		AlignFields(I, F, P, gc, fy, fx);
		if (c) { Wr w; w.Vals(fy); w.Vals(fx); c->Put(key, std::move(w.o)); }
	}
	AlignPixels(I, fy, fx, DY, DX);
}

// ================================================================ prepared frames (materialtint 07)
// Apply split in two. ApplyPrepare does everything that does not depend on the material, on the box ApplyCropped uses,
// and keeps one entry per pixel Apply reads (opaque or metal), in raster order. ApplyMat is the rest of Apply, with the
// same expressions in the same order.
struct ApplyPrep
{
	bool any = false;
	int cw = 0, ch = 0;
	double A = 0;
	VB alc;					// the box: opaque (Daedric's window is read at these)
	vector<int> ci, oi;		// per entry: index in the box, index in the image
	VB al, metal;
	VD t, lmm1, e6, c4, edge, cav, k, m, wd, L, a, b;
	size_t Bytes() const { return alc.size() + ci.size() * (8 + 2 + 13 * 8); }
};
static void ApplyPrepare(const uint8_t *a0, int W0, int H0, const Decision &d0, ApplyPrep &p)
{
	const Crop bx(W0, H0, [&](int i) { return a0[i * 4 + 3] > 0 || d0.m[i] > .5; });
	if (bx.w <= 0) return;	// nothing opaque or metal: Apply copies
	p.any = true; p.cw = bx.w; p.ch = bx.h; p.A = d0.A;
	const vector<uint8_t> a = bx.Cut(a0, W0, 4);
	const VD dm = bx.Cut(d0.m.data(), W0, 1), dwd = bx.Cut(d0.wd.data(), W0, 1), dk = bx.Cut(d0.k.data(), W0, 1);
	const Img I(bx.w, bx.h); const int N = I.N;
	VB metal(N), need(N); p.alc.resize(N);
	for (int i = 0; i < N; i++) { p.alc[i] = a[i * 4 + 3] > 0; metal[i] = dm[i] > .5; need[i] = p.alc[i] || metal[i]; }
	const Lab lab(a.data(), N, need.data());
	VD L(N, 0); for (int i = 0; i < N; i++) if (need[i]) L[i] = lab[i].L;
	const VD mm1 = MetalMean(I, L, metal, 1, need.data()), mm2 = MetalMean(I, L, metal, 2, need.data());
	const double A = d0.A, g = d0.g;
	for (int i = 0; i < N; i++) if (need[i]) p.ci.push_back(i);
	const int n = int(p.ci.size());
	p.oi.resize(n); p.al.resize(n); p.metal.resize(n);
	for (VD *v : {&p.t, &p.lmm1, &p.e6, &p.c4, &p.edge, &p.cav, &p.k, &p.m, &p.wd, &p.L, &p.a, &p.b}) v->resize(n);
	ForRanges(n, 4096, [&](int j0, int j1) {	// each entry on its own
		for (int j = j0; j < j1; j++)
		{
			const int i = p.ci[j];
			const double t = std::clamp(mm1[i] * g, 0.0, 1.0);
			const double c = std::clamp((L[i] - mm2[i]) / .08, -1.0, 1.0);
			const double edge = ss(.3, 1, c), cav = ss(.3, 1, -c) * ss(.25, .5, t) * (1 - A);
			p.oi[j] = (bx.y0 + i / bx.w) * W0 + bx.x0 + i % bx.w;
			p.al[j] = p.alc[i]; p.metal[j] = metal[i];
			p.t[j] = t; p.lmm1[j] = L[i] - mm1[i]; p.e6[j] = .06 * edge * dk[i]; p.c4[j] = .04 * cav;
			p.edge[j] = edge; p.cav[j] = cav; p.k[j] = dk[i]; p.m[j] = dm[i]; p.wd[j] = dwd[i];
			const Colour &cc = lab[i]; p.L[j] = cc.L; p.a[j] = cc.a; p.b[j] = cc.b;
		}
	});
}
// out holds the image ApplyPrepare saw; writes its opaque pixels.
static void ApplyMat(const ApplyPrep &p, int mat, double factor, uint8_t *out)
{
	if (!p.any) return;
	const MatT &P = MT[mat]; const double A = p.A; const size_t n = p.ci.size();
	const bool daed = mat == Daedric;
	VD Lmat(n), sa(n, 0), sb(n, 0);
	// Every loop below works on each entry on its own (the window mean reads the finished Lmat), so they are shared out.
	const int ni = int(n), per = 4096;
	ForRanges(ni, per, [&](int j0, int j1) {
		for (int j = j0; j < j1; j++)
		{
			const double lm = P.Lmin + (P.Lmax - P.Lmin) * std::pow(p.t[j], P.gam) + p.lmm1[j] + p.e6[j] - p.c4[j];
			Lmat[j] = lm - A * p.k[j] * .5 * std::max(lm - .50, 0.0);
		}
	});
	if (daed)
	{
		const Img I(p.cw, p.ch);
		VD X(I.N, NaN);
		ForRanges(ni, per, [&](int j0, int j1) { for (int j = j0; j < j1; j++) { Lmat[j] = Lmat[j] * (1 - DK * ss(.22, .50, p.t[j]) * p.k[j]); if (p.metal[j]) X[p.ci[j]] = Lmat[j]; } });
		const VD Ls = I.nanmean(X, 1, p.alc.data());
		ForRanges(ni, per, [&](int j0, int j1) {
			for (int j = j0; j < j1; j++)
			{
				if (!p.al[j]) continue;
				const double lv = Ls[p.ci[j]], ls = std::isnan(lv) ? Lmat[j] : lv;
				const double up = std::max(ss(DL0, DL1, ls), ss(DL0, DL1, Lmat[j]));
				const double Cd = std::min(DC, DR * ls) * (1 - up) + DS * up, hh = (DH0 + (DH1 - DH0) * up) * D2R;
				sa[j] = Cd * std::cos(hh); sb[j] = Cd * std::sin(hh);
			}
		});
	}
	else
	{
		const double a10 = arc(P.h1 - P.h0), a21 = arc(P.h2 - P.h1);
		ForRanges(ni, per, [&](int j0, int j1) {
		for (int j = j0; j < j1; j++)
		{
			if (!p.al[j]) continue;
			const double ti = p.t[j];
			const double hump = ti < P.tp ? .3 + .7 * ss(0, P.tp, ti) : 1 + (P.f - 1) * ss(P.tp, 1, ti) * (1 - A);
			const double hs = ti < P.tp ? P.h0 + a10 * std::clamp(ti / P.tp, 0.0, 1.0) : P.h0 + a10 + a21 * std::clamp((ti - P.tp) / (1 - P.tp), 0.0, 1.0);
			const double Cs = P.Cpk * hump * (1 + P.ew * p.edge[j]);
			sa[j] = Cs * std::cos(hs * D2R); sb[j] = Cs * std::sin(hs * D2R);
		}
		});
	}
	const double cca = P.Cc * std::cos(P.hc * D2R), ccb = P.Cc * std::sin(P.hc * D2R);
	const double pa = .04 * std::cos(P.hpat * D2R), pb = .04 * std::sin(P.hpat * D2R);
	const double wh = WD[mat][0], wc = WD[mat][1], wl = WD[mat][2];
	ForRanges(ni, per, [&](int j0, int j1) {	// each range fits its own out-of-gamut pixels (each on its own)
	vector<Pend> pend;
	for (int j = j0; j < j1; j++)
	{
		if (!p.al[j]) continue;
		const double ki = p.k[j], cv = p.cav[j];
		const double ca = daed ? sa[j] : cca, cb = daed ? sb[j] : ccb;
		double aa = ca * (1 - ki) + sa[j] * ki, bb = cb * (1 - ki) + sb[j] * ki;
		aa = aa + (pa - aa) * (.3 * cv); bb = bb + (pb - bb) * (.3 * cv);
		aa = aa + .5 * p.a[j]; bb = bb + .5 * p.b[j];
		const double lmat = std::clamp(Lmat[j] * factor, 0.0, 1.0);
		const double Sw = (1 - .8 * A) + .8 * A * ki, w = p.m[j] * Sw;
		double o[3] = {p.L[j] * (1 - w) + lmat * w, p.a[j] * (1 - w) + aa * w, p.b[j] * (1 - w) + bb * w};
		const double f = .7 * p.wd[j];
		if (f != 0)	// with f = 0 the wood step adds 0 to each channel: skipped
		{
			const double Co = std::hypot(o[1], o[2]), ho = std::atan2(o[2], o[1]) * R2D;
			const double wh2 = (ho + .8 * arc(wh - ho)) * D2R;
			const double wood[3] = {o[0] * wl, Co * wc * std::cos(wh2), Co * wc * std::sin(wh2)};
			for (int q = 0; q < 3; q++) o[q] = o[q] + (wood[q] - o[q]) * f;
		}
		if (inGamutLab(o))
		{
			double rgb[3]; lab2lin(o, rgb);
			uint8_t *q = out + size_t(p.oi[j]) * 4;
			for (int c = 0; c < 3; c++) q[c] = To8(std::clamp(rgb[c], 0.0, 1.0));
		}
		else pend.push_back({p.oi[j], o[0], o[1], o[2]});
	}
	GamutPending(pend, out);
	});
}

// Highlight keep (keep_rule) split the same way: the pixels with a keep weight above 0 (elsewhere the blend gives the
// tinted value back exactly), their weight, and for the tinted glint their original colour and target lightness.
struct Keep
{
	vector<int> i; VD k, Lg; vector<uint32_t> key;
	size_t Bytes() const { return i.size() * 28; }
	void Add(int px, double kv, const uint8_t *orig, bool glint)
	{
		i.push_back(px); k.push_back(kv); key.push_back(orig[0] | orig[1] << 8 | orig[2] << 16);
		if (glint) { const double lin[3] = {S2L[orig[0]], S2L[orig[1]], S2L[orig[2]]}, L0 = LightnessOf(lin); Lg.push_back(L0 - GLINT_DIM * (1 - ss(.985, 1.0, L0))); }
	}
	// GlintLin's hue (the median tinted a, b over the mask) and its colour per kept pixel (linear, 3 per entry). False when
	// no tinted pixel is coloured enough: then GlintLin keeps the original.
	bool Glint(const uint8_t *T, int N, const VB &mask, VD &out) const
	{
		const Lab lab(T, N, mask.data());
		VD A1, B1;
		for (int q = 0; q < N; q++) if (mask[q] && lab[q].C > .02) { A1.push_back(lab[q].a); B1.push_back(lab[q].b); }
		if (A1.empty()) return false;
		const double h = std::atan2(Median(B1), Median(A1)), ga = GLINT_C * std::cos(h), gb = GLINT_C * std::sin(h);
		std::unordered_map<uint32_t, std::array<double, 3>> memo;
		out.resize(i.size() * 3);
		for (size_t j = 0; j < i.size(); j++)
		{
			auto it = memo.find(key[j]);
			if (it == memo.end())
			{
				const double lab3[3] = {Lg[j], ga, gb}; double rgb[3]; gamut(lab3, rgb);
				it = memo.emplace(key[j], std::array<double, 3>{std::clamp(rgb[0], 0.0, 1.0), std::clamp(rgb[1], 0.0, 1.0), std::clamp(rgb[2], 0.0, 1.0)}).first;
			}
			for (int q = 0; q < 3; q++) out[j * 3 + q] = it->second[q];
		}
		return true;
	}
};

struct FiringPrep
{
	Crop b{0, 0, [](int) { return false; }};	// the local box on the canvas (TintFiring's crop with margin)
	bool glow = false;
	vector<uint8_t> Fc, G;	// the firing frame and TintGun's input, on the box
	VB pa;					// the moved pre-shot frame's opaque pixels (the glint hue is judged on these)
	ApplyPrep ap;
	Keep keep;				// over the pixels the finish writes (split: gun minus lasso; glow: gun)
	vector<int> wi; VD wk, wv, wf, wg;	// those pixels: keep weight, wash (split) or white (glow), original linear, glow
	vector<int> li; VD lflash, lwhite, lf;	// split: lasso pixels, flash colour, white, original linear
	size_t Bytes() const { return Fc.size() * 2 + pa.size() + ap.Bytes() + keep.Bytes() + wi.size() * 76 + li.size() * 60; }
};
struct Prepared
{
	enum Kind { Copy, NanoOnly, Normal, Firing } kind = Copy;
	GunOptions o; int W = 0, H = 0;
	double factor[NMAT] = {};
	bool decided = false; ApplyPrep ap; Keep keep; VB al;	// normal frames
	std::unique_ptr<FiringPrep> fp;
};
void PreparedFree::operator()(Prepared *p) const { delete p; }
size_t PreparedBytes(const Prepared &p) { return sizeof p + p.ap.Bytes() + p.keep.Bytes() + p.al.size() + (p.fp ? p.fp->Bytes() : 0); }

static void PrepareNormal(Prepared &p, const uint8_t *in, Cache *c)
{
	const int W = p.W, H = p.H, N = W * H;
	const Img I(W, H);
	const Analysis an = Analyse(in, W, H, c);
	p.decided = an.ok;
	if (an.ok) { memcpy(p.factor, an.factor, sizeof p.factor); ApplyPrepare(in, W, H, an.d, p.ap); }
	p.al.resize(N); for (int i = 0; i < N; i++) p.al[i] = in[i * 4 + 3] > 0;
	const VD L = LightnessMap(in, N, &p.al);
	VD k(N, 0); for (int i = 0; i < N; i++) if (p.al[i]) k[i] = ss(.85, .97, L[i]);
	if (p.o.glint) { const VD f = SpeckFactor(I, L, p.al); for (int i = 0; i < N; i++) k[i] *= f[i]; }
	for (int i = 0; i < N; i++) if (p.al[i] && k[i] > 0) p.keep.Add(i, k[i], in + i * 4, p.o.glint);
}
static bool TintNormalMat(const Prepared &p, const uint8_t *in, int mat, uint8_t *out)
{
	const int N = p.W * p.H;
	memcpy(out, in, size_t(N) * 4);
	if (p.decided) ApplyMat(p.ap, mat, p.factor[mat], out);
	const Keep &kp = p.keep;
	VD g; const bool tg = p.o.glint && !kp.i.empty() && kp.Glint(out, N, p.al, g);
	for (size_t j = 0; j < kp.i.size(); j++)
	{
		const int i = kp.i[j]; const double k = kp.k[j];
		for (int q = 0; q < 3; q++)
		{
			const double keep = tg ? l2s(g[j * 3 + q]) : p.o.glint ? l2s(S2L[in[i * 4 + q]]) : double(in[i * 4 + q]);
			out[i * 4 + q] = (uint8_t)std::floor(out[i * 4 + q] * (1 - k) + keep * k + .5);
		}
	}
	for (int i = 0; i < N; i++) if (p.al[i] && memcmp(out + i * 4, in + i * 4, 3)) return true;
	return false;
}

static bool PrepareFiring(Prepared &p, const uint8_t *F, const uint8_t *P, const GunColours &gc, Cache *c)
{
	const Img C(CanvasW, CanvasH);
	vector<int> DY, DX; AlignCached(C, F, P, gc, c, DY, DX);
	const vector<uint8_t> Pa = Move(C, vector<uint8_t>(P, P + size_t(C.N) * 4), 4, DY, DX);
	const Analysis an = Analyse(P, CanvasW, CanvasH, c);
	if (!an.ok) return false;
	Decision d = an.d;
	d.m = Move(C, d.m, 1, DY, DX); d.wd = Move(C, d.wd, 1, DY, DX); d.k = Move(C, d.k, 1, DY, DX);
	memcpy(p.factor, an.factor, sizeof p.factor);
	// TintFiring's local box
	const int M = 16;
	Crop b(C.W, C.H, [&](int i) { return F[i * 4 + 3] > 0 || Pa[i * 4 + 3] > 0; });
	if (b.w <= 0) b = Crop(C.W, C.H, [](int) { return true; });
	const int x1 = std::min(C.W, b.x0 + b.w + M), y1 = std::min(C.H, b.y0 + b.h + M);
	b.x0 = std::max(0, b.x0 - M); b.y0 = std::max(0, b.y0 - M); b.w = x1 - b.x0; b.h = y1 - b.y0;
	const Img I(b.w, b.h); const int N = I.N;
	p.fp.reset(new FiringPrep);
	FiringPrep &fp = *p.fp;
	fp.b = b; fp.glow = p.o.glow;
	fp.Fc = b.Cut(F, C.W, 4);
	Firing s(I, fp.Fc.data());
	s.Pa = b.Cut(Pa.data(), C.W, 4);
	Decision dc = d; dc.m = b.Cut(d.m.data(), C.W, 1); dc.wd = b.Cut(d.wd.data(), C.W, 1); dc.k = b.Cut(d.k.data(), C.W, 1);
	Classify(s, gc, dc);
	fp.pa = s.pa;
	const bool glint = p.o.glint;
	if (!fp.glow)	// FiringSplit and Finish, up to the tint
	{
		const VD f = LinOf(s.F, N);
		double cc[3] = {0, 0, 0};
		const VB lasso = SplitLasso(s, f, cc);
		vector<uint8_t> U(s.F, s.F + size_t(N) * 4); VD flash(size_t(N) * 3, 0.0);
		const int rows = int(std::count_if(lasso.begin(), lasso.end(), [](auto v) { return v != 0; }));
		for (int i = 0; i < N; i++)
		{
			if (!lasso[i]) continue;
			double g, sv; Split(&f[i * 3], cc, rows, g, sv);
			const uint8_t gb = to8(g); U[i * 4] = U[i * 4 + 1] = U[i * 4 + 2] = gb;
			for (int q = 0; q < 3; q++) flash[i * 3 + q] = sv * cc[q];
		}
		fp.G = U; for (int i = 0; i < N; i++) if (!s.gun[i]) fp.G[i * 4 + 3] = 0;
		ApplyPrepare(fp.G.data(), I.W, I.H, s.dec, fp.ap);
		VB rest(N); for (int i = 0; i < N; i++) rest[i] = s.gun[i] && !lasso[i];
		// Finish, up to the tinted pixels
		const VD pl = LinOf(s.Pa.data(), N);
		const VD LP = LightnessMap(s.Pa.data(), N, &s.pa), LF = LightnessMap(s.F, N, &s.gun);
		const VD Lpre = I.spread_out(LP, s.pa, 3);
		VD k(N); for (int i = 0; i < N; i++) k[i] = ss(.85, .97, std::min(Lpre[i], LF[i]));
		if (glint) { const VD sf = SpeckFactor(I, Lpre, s.pa); for (int i = 0; i < N; i++) k[i] *= sf[i]; }
		const VD Yf = Luma(f, N); VD Yp0 = Luma(pl, N); for (int i = 0; i < N; i++) if (!s.pa[i]) Yp0[i] = 0;
		const VD Yp = I.spread_out(Yp0, s.pa, 3);
		VD wash(N); for (int i = 0; i < N; i++) { double v = std::clamp((Yf[i] - Yp[i]) / std::max(1 - Yp[i], 1e-3), 0.0, 1.0); wash[i] = v * v; }
		wash = I.box_mean(wash, rest, 1);
		for (int i = 0; i < N; i++)
		{
			if (!rest[i]) continue;
			fp.wi.push_back(i); fp.wk.push_back(k[i]); fp.wv.push_back(wash[i]);
			for (int q = 0; q < 3; q++) fp.wf.push_back(f[i * 3 + q]);
			if (k[i] > 0) fp.keep.Add(int(fp.wi.size()) - 1, k[i], s.F + i * 4, glint);
		}
		for (int i = 0; i < N; i++)
		{
			if (!lasso[i]) continue;
			const double fm = std::max({f[i * 3], f[i * 3 + 1], f[i * 3 + 2]});
			fp.li.push_back(i); fp.lwhite.push_back(ss(.80, .98, fm));
			for (int q = 0; q < 3; q++) { fp.lflash.push_back(flash[i * 3 + q]); fp.lf.push_back(f[i * 3 + q]); }
		}
		return true;
	}
	// FiringGlow, up to the tint
	VD f = LinOf(s.F, N); const VD pl = LinOf(s.Pa.data(), N);
	VB both(N), lit(N);
	VD raw(size_t(N) * 3, 0.0);
	for (int i = 0; i < N; i++)
	{
		both[i] = s.of[i] && s.pa[i];
		if (both[i]) for (int q = 0; q < 3; q++) raw[i * 3 + q] = std::max(f[i * 3 + q] - pl[i * 3 + q], 0.0);
		lit[i] = both[i] && std::max({raw[i * 3], raw[i * 3 + 1], raw[i * 3 + 2]}) > .03;
	}
	const vector<int> n9 = I.count3(lit);
	VB clean(N); for (int i = 0; i < N; i++) clean[i] = lit[i] && (n9[i] - lit[i]) >= 4;
	{
		vector<int> lbl; const int n = I.label(clean, lbl);
		vector<int> sz(n + 1, 0); for (int i = 0; i < N; i++) sz[lbl[i]]++;
		for (int i = 0; i < N; i++) if (lbl[i] && sz[lbl[i]] < 12) clean[i] = 0;
	}
	VB dropped(N); for (int i = 0; i < N; i++) { dropped[i] = lit[i] && !clean[i]; if (dropped[i]) for (int q = 0; q < 3; q++) raw[i * 3 + q] = 0; }
	VB lasso = I.shrink(I.grow(clean, 4), 4);
	for (int i = 0; i < N; i++) lasso[i] = lasso[i] && s.of[i];
	{
		const VB near = I.grow(s.flame, 3);
		vector<int> lbl; const int n = I.label(lasso, lbl);
		VB touch(n + 1, 0); for (int i = 0; i < N; i++) if (lbl[i] && near[i]) touch[lbl[i]] = 1;
		for (int i = 0; i < N; i++) lasso[i] = lbl[i] && touch[lbl[i]];
	}
	VB lb(N), lob(N), ones(N, 1); VD lf(N);
	for (int i = 0; i < N; i++) { lb[i] = lasso[i] && both[i]; lob[i] = lasso[i] || both[i]; lf[i] = lasso[i] ? 1.0 : 0.0; }
	VD glow(size_t(N) * 3);
	for (int q = 0; q < 3; q++) { VD ch(N); for (int i = 0; i < N; i++) ch[i] = raw[i * 3 + q]; const VD m = I.box_mean(ch, lb, 3); for (int i = 0; i < N; i++) glow[i * 3 + q] = m[i]; }
	const VD soft = I.box_mean(lf, ones, 2);
	for (int i = 0; i < N; i++) for (int q = 0; q < 3; q++) glow[i * 3 + q] *= soft[i];
	{
		const VD Yp = Luma(pl, N), Yf = Luma(f, N); VD Ys(N);
		for (int i = 0; i < N; i++) Ys[i] = (both[i] ? Yp[i] : Yf[i]) + .01;
		const VD bm = I.box_mean(Ys, lob, 3);
		for (int i = 0; i < N; i++) { const double w = std::clamp(Ys[i] / std::max(bm[i], 1e-3), 0.0, 3.0); for (int q = 0; q < 3; q++) glow[i * 3 + q] *= w; }
	}
	for (int i = 0; i < N; i++) if (dropped[i]) for (int q = 0; q < 3; q++) glow[i * 3 + q] = 0;
	vector<uint8_t> U(s.F, s.F + size_t(N) * 4);
	for (int i = 0; i < N; i++) for (int q = 0; q < 3; q++) U[i * 4 + q] = to8(std::clamp(f[i * 3 + q] - glow[i * 3 + q], 0.0, 1.0));
	for (int i = 0; i < N; i++) if (dropped[i]) for (int q = 0; q < 3; q++) { U[i * 4 + q] = s.Pa[i * 4 + q]; f[i * 3 + q] = pl[i * 3 + q]; }
	fp.G = U; for (int i = 0; i < N; i++) if (!s.gun[i]) fp.G[i * 4 + 3] = 0;
	ApplyPrepare(fp.G.data(), I.W, I.H, s.dec, fp.ap);
	const VD ul = LinOf(U.data(), N);
	const VD LU = LightnessMap(U.data(), N), LP = LightnessMap(s.Pa.data(), N);
	VD k(N); for (int i = 0; i < N; i++) k[i] = ss(.85, .97, LU[i]);
	if (glint) { const VD sf = SpeckFactor(I, LP, s.pa); for (int i = 0; i < N; i++) k[i] *= sf[i]; }
	for (int i = 0; i < N; i++)
	{
		if (!s.gun[i]) continue;
		double unexp = -1e300, fm = -1e300;
		for (int q = 0; q < 3; q++) { unexp = std::max(unexp, f[i * 3 + q] - std::clamp(ul[i * 3 + q] + glow[i * 3 + q], 0.0, 1.0)); fm = std::max(fm, f[i * 3 + q]); }
		fp.wi.push_back(i); fp.wk.push_back(k[i]); fp.wv.push_back(ss(.80, .98, fm) * std::clamp(unexp / .25, 0.0, 1.0));
		for (int q = 0; q < 3; q++) { fp.wf.push_back(f[i * 3 + q]); fp.wg.push_back(glow[i * 3 + q]); }
		if (k[i] > 0) fp.keep.Add(int(fp.wi.size()) - 1, k[i], U.data() + i * 4, glint);
	}
	return true;
}
static void TintFiringMat(const Prepared &p, const uint8_t *F, int mat, uint8_t *out)
{
	const FiringPrep &fp = *p.fp;
	const int N = fp.b.w * fp.b.h;
	memcpy(out, F, size_t(CanvasW) * CanvasH * 4);
	vector<uint8_t> T(fp.G); ApplyMat(fp.ap, mat, p.factor[mat], T.data());
	vector<uint8_t> R(fp.Fc);
	// keep: the tinted glint, else the original (the firing frame for split; U for glow, which G equals at gun pixels)
	VD g; const bool tg = p.o.glint && !fp.keep.i.empty() && fp.keep.Glint(T.data(), N, fp.pa, g);
	VD keep(fp.wi.size() * 3, 0.0); vector<uint8_t> kept(fp.wi.size(), 0);
	for (size_t j = 0; j < fp.keep.i.size(); j++)
	{
		const int w = fp.keep.i[j]; kept[w] = 1;
		for (int q = 0; q < 3; q++) keep[w * 3 + q] = tg ? g[j * 3 + q] : fp.glow ? S2L[fp.G[fp.wi[w] * 4 + q]] : fp.wf[w * 3 + q];
	}
	for (size_t w = 0; w < fp.wi.size(); w++)
	{
		const int i = fp.wi[w]; const double k = fp.wk[w], x = fp.wv[w];
		for (int q = 0; q < 3; q++)
		{
			const double t = S2L[T[i * 4 + q]], tv = kept[w] ? t * (1 - k) + keep[w * 3 + q] * k : t, fq = fp.wf[w * 3 + q];
			if (fp.glow) { const double ov = std::clamp(tv + fp.wg[w * 3 + q], 0.0, 1.0); R[i * 4 + q] = To8(ov * (1 - x) + fq * x); }
			else R[i * 4 + q] = To8(tv * (1 - x) + fq * x);
		}
	}
	for (size_t j = 0; j < fp.li.size(); j++)
	{
		const int i = fp.li[j]; const double white = fp.lwhite[j];
		for (int q = 0; q < 3; q++)
		{
			const double tv = std::clamp(S2L[T[i * 4 + q]] + fp.lflash[j * 3 + q], 0.0, 1.0);
			R[i * 4 + q] = To8(tv * (1 - white) + fp.lf[j * 3 + q] * white);
		}
	}
	fp.b.Paste(R.data(), out, CanvasW, 4);
}

PreparedPtr PrepareFrame(const uint8_t *in, const uint8_t *P, int W, int H, const GunColours *gc, const GunOptions &o, Cache *c)
{
	PreparedPtr p(new Prepared);
	p->o = o; p->W = W; p->H = H;
	if (o.conv == GunOptions::NanoOnly) p->kind = Prepared::NanoOnly;
	else if (P && gc) p->kind = PrepareFiring(*p, in, P, *gc, c) ? Prepared::Firing : Prepared::Copy;
	else { p->kind = Prepared::Normal; PrepareNormal(*p, in, c); }
	return p;
}
bool TintPrepared(const Prepared &p, const uint8_t *in, int mat, uint8_t *out)
{
	const size_t bytes = size_t(p.W) * p.H * 4;
	if (p.kind == Prepared::NanoOnly) return Nano(in, p.W, p.H, mat, out);
	if (p.o.conv != GunOptions::TintThenNano)	// straight into out: no scratch copy
	{
		if (p.kind == Prepared::Firing) { TintFiringMat(p, in, mat, out); return true; }
		const bool t = p.kind == Prepared::Normal ? TintNormalMat(p, in, mat, out) : (memcpy(out, in, bytes), false);
		return t || memcmp(in, out, bytes) != 0;
	}
	vector<uint8_t> tmp(bytes);
	bool t = false;
	if (p.kind == Prepared::Normal) t = TintNormalMat(p, in, mat, tmp.data());
	else if (p.kind == Prepared::Firing) { TintFiringMat(p, in, mat, tmp.data()); t = true; }
	else memcpy(tmp.data(), in, bytes);
	if (p.o.conv == GunOptions::TintThenNano) return Nano(tmp.data(), p.W, p.H, mat, out) | t;
	memcpy(out, tmp.data(), bytes);
	return t || memcmp(in, out, bytes) != 0;
}

// ================================================================ per-gun choices (run.py, method.py lists)
GunOptions OptionsFor(const char *cls)
{
	static const char *const glint[] = {"RLHighPowerBFG9000", "RLBFG9000", "RLHighPowerTristarBlaster", "RLZeusCannon", "RLTriadCannon",
		"RLTristarBlaster", "RLCombatTranslocator", "RLHeavyPlasmaShotgun", "RLEnergysaw", "RLLightweaver", "RLMIRVLauncher",
		"RLNanoManufactureAmmoTristarBlaster", "RLNanoShrapnelPlasmaShotgun"};
	static const char *const notNano[] = {"RLNanoShrapnelPlasmaShotgun"};	// run.NOT_NANO (owner 2026-12-07)
	GunOptions o;
	for (const char *g : glint) o.glint |= !strcmp(g, cls);
	o.glow = !strcmp(cls, "RLTristarBlaster");
	std::string low(cls); for (char &ch : low) ch = (char)tolower((unsigned char)ch);
	bool nano = low.find("nano") != std::string::npos;
	for (const char *g : notNano) nano &= strcmp(g, cls) != 0;
	if (nano) o.conv = o.glint ? GunOptions::TintThenNano : GunOptions::NanoOnly;
	return o;
}

bool Convert(const uint8_t *in, const uint8_t *P, int W, int H, int mat, const GunColours *gc, const GunOptions &o, uint8_t *out)
{
	return TintPrepared(*PrepareFrame(in, P, W, H, gc, o, nullptr), in, mat, out);
}

// ================================================================ shared with the flash layer (dd_flash.cpp)
static PartRunner partRunner;
void SetPartRunner(PartRunner r) { partRunner = r; }
void ForRanges(int n, int minPer, const std::function<void(int, int)> &fn)
{
	const int parts = std::min(32, n / std::max(minPer, 1));
	if (!partRunner || parts <= 1) { if (n > 0) fn(0, n); return; }
	partRunner(parts, [&](int k) { fn(int(int64_t(n) * k / parts), int(int64_t(n) * (k + 1) / parts)); });
}

double SrgbToLinear(uint8_t v) { return S2L[v]; }
void LinearToLab(const double *lin, double *lab) { lin2lab(lin, lab); }
void LabToLinear(const double *lab, double *lin) { lab2lin(lab, lin); }
uint8_t LinearToSrgb8(double lin) { return To8(std::clamp(lin, 0.0, 1.0)); }
double PairwiseSum(const double *a, size_t n) { return PairSum(a, n); }
double Percentile(const VD &sorted, double p) { return Pct(sorted, p); }
double SmoothStep(double a, double b, double x) { return ss(a, b, x); }
double PyMod(double a, double m) { return pymod(a, m); }
VD MetalWeight(const uint8_t *a, int W, int H)
{
	const Crop b(W, H, [&](int i) { return a[i * 4 + 3] > 0; });
	if (b.w <= 0) return VD(size_t(W) * H, 0);
	const vector<uint8_t> c = b.Cut(a, W, 4);
	Decision d; VD m;
	Decide(c.data(), b.w, b.h, 0, d, nullptr, &m);
	return b.Full(m, W, H);
}

bool Init()
{
	for (int i = 0; i < 256; i++) S2L[i] = s2l_(i);
	InitTo8();
	return true;
}
} // namespace ddtint
