// Standalone C++ port of material_tint_F14.py (prototype for Phase 1 timing and pixel diff; not game code).
// usage: tint_f14 DIR MATERIAL [threads] [reps]   DIR has list.txt ("LUMP W H" lines), LUMP.in.rgba, optional LUMP.ref.rgba
#include <algorithm>
#include <atomic>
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
static double s2l(double c) { c /= 255.0; return c <= 0.04045 ? c / 12.92 : std::pow((c + 0.055) / 1.055, 2.4); }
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
	// window ops over (2r+1)^2, NaN outside the image or where the value is NaN
	template <class F> void window(const vector<double> &X, int r, F f) const
	{
		double buf[25];
		for (int y = 0; y < H; y++)
			for (int x = 0; x < W; x++)
			{
				int n = 0;
				for (int dy = -r; dy <= r; dy++)
				{
					int yy = y + dy;
					if (yy < 0 || yy >= H) continue;
					for (int dx = -r; dx <= r; dx++)
					{
						int xx = x + dx;
						if (xx < 0 || xx >= W) continue;
						double v = X[yy * W + xx];
						if (!std::isnan(v)) buf[n++] = v;
					}
				}
				f(y * W + x, buf, n);
			}
	}
	vector<double> nanmean(const vector<double> &X, int r) const
	{
		vector<double> o(N);
		window(X, r, [&](int i, double *b, int n) { double s = 0; for (int j = 0; j < n; j++) s += b[j]; o[i] = n ? s / n : NaN; });
		return o;
	}
	vector<double> nanmedian(const vector<double> &X, int r) const
	{
		vector<double> o(N);
		window(X, r, [&](int i, double *b, int n) {
			if (!n) { o[i] = NaN; return; }
			std::sort(b, b + n);
			o[i] = n & 1 ? b[n / 2] : (b[n / 2 - 1] + b[n / 2]) / 2;
		});
		return o;
	}
	// any true in 3x3 (incl. self); count excluding self
	vector<uint8_t> any3(const vector<uint8_t> &M) const
	{
		vector<uint8_t> o(N, 0);
		for (int y = 0; y < H; y++)
			for (int x = 0; x < W; x++)
			{
				bool a = false;
				for (int dy = -1; dy <= 1 && !a; dy++)
					for (int dx = -1; dx <= 1; dx++)
					{
						int yy = y + dy, xx = x + dx;
						if (yy >= 0 && yy < H && xx >= 0 && xx < W && M[yy * W + xx]) { a = true; break; }
					}
				o[y * W + x] = a;
			}
		return o;
	}
	vector<int> count3x(const vector<uint8_t> &M) const
	{
		vector<int> o(N, 0);
		for (int y = 0; y < H; y++)
			for (int x = 0; x < W; x++)
			{
				int c = 0;
				for (int dy = -1; dy <= 1; dy++)
					for (int dx = -1; dx <= 1; dx++)
					{
						int yy = y + dy, xx = x + dx;
						if ((dy || dx) && yy >= 0 && yy < H && xx >= 0 && xx < W) c += M[yy * W + xx];
					}
				o[y * W + x] = c;
			}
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
bool Tint(const uint8_t *in, int W, int H, int mat, uint8_t *out)
{
	memcpy(out, in, size_t(W) * H * 4);
	Img I(W, H);
	const int N = I.N;
	const MatT &P = MT[mat];
	vector<uint8_t> al(N);
	vector<double> L(N), A1(N), B1(N), C(N), h(N), s(N);
	for (int i = 0; i < N; i++)
	{
		const uint8_t *p = in + i * 4;
		al[i] = p[3] > 0;
		double lin[3] = {s2l(p[0]), s2l(p[1]), s2l(p[2])}, lab[3];
		lin2lab(lin, lab);
		L[i] = lab[0]; A1[i] = lab[1]; B1[i] = lab[2];
		C[i] = std::hypot(lab[1], lab[2]);
		h[i] = pymod(std::atan2(lab[2], lab[1]) / DEG, 360);
		double mx = std::max({p[0], p[1], p[2]}), mn = std::min({p[0], p[1], p[2]});
		s[i] = mx > 0 ? (mx - mn) / std::max(mx, 1.0) : 0;
	}
	// ---- analyse
	vector<double> m0(N); vector<uint8_t> met0(N), emc(N), em(N, 0);
	for (int i = 0; i < N; i++)
	{
		m0[i] = al[i] ? 1 - ss(.18, .32, s[i]) : 0; met0[i] = m0[i] > .5;
		emc[i] = al[i] && C[i] > .08 && !(h[i] > 40 && h[i] < 110);
	}
	vector<int> lbl;
	int n = I.label(emc, lbl);
	{
		vector<double> mxL(n + 1, -1e9), mxC(n + 1, -1e9);
		for (int i = 0; i < N; i++) if (lbl[i]) { mxL[lbl[i]] = std::max(mxL[lbl[i]], L[i]); mxC[lbl[i]] = std::max(mxC[lbl[i]], C[i]); }
		for (int i = 0; i < N; i++) if (lbl[i] && (mxL[lbl[i]] > .5 || mxC[lbl[i]] > .18)) em[i] = 1;
	}
	vector<double> hb(N), w0(N), wd(N, 0);
	vector<uint8_t> tmp(N);
	for (int i = 0; i < N; i++)
	{
		hb[i] = ss(25, 35, h[i]) * (1 - ss(95, 110, h[i]));
		w0[i] = (al[i] && !met0[i] && !em[i]) ? hb[i] * ss(.03, .05, C[i]) * (1 - ss(.13, .17, C[i])) : 0;
		tmp[i] = w0[i] > .5;
	}
	n = I.label(tmp, lbl);
	{
		vector<vector<double>> reg(n + 1);
		for (int i = 0; i < N; i++) if (lbl[i]) reg[lbl[i]].push_back(L[i]);
		vector<uint8_t> keep(n + 1, 0);
		for (int r = 1; r <= n; r++)
		{
			auto &v = reg[r];
			if (v.size() < 20) continue;
			double mean = 0; for (double x : v) mean += x; mean /= v.size();
			double var = 0; for (double x : v) var += (x - mean) * (x - mean); var /= v.size();
			keep[r] = median(v) < .46 && std::sqrt(var) < .115;
		}
		for (int i = 0; i < N; i++) if (lbl[i] && keep[lbl[i]]) wd[i] = w0[i];
	}
	vector<uint8_t> acc(N);
	for (int i = 0; i < N; i++) acc[i] = wd[i] > .5;
	vector<uint8_t> nbw = I.any3(acc);
	for (int i = 0; i < N; i++)
		if (al[i] && !met0[i] && !em[i] && L[i] < .25 && hb[i] > .5 && C[i] > .02 && nbw[i] && !acc[i]) wd[i] = 1;
	vector<int> nmet = I.count3x(met0);
	vector<double> m(N); vector<uint8_t> mstat(N);
	for (int i = 0; i < N; i++)
	{
		bool fill = al[i] && !met0[i] && !em[i] && wd[i] <= .5 && C[i] < .08 && nmet[i] >= 5;
		m[i] = fill ? 1.0 : m0[i]; mstat[i] = m[i] > .5;
	}
	// wood shadows
	vector<uint8_t> amb(N);
	vector<int> dW(N, 99), dM(N, 99);
	for (int i = 0; i < N; i++)
	{
		amb[i] = al[i] && m[i] > .5 && !em[i] && L[i] < WSL && (hb[i] > .5 || C[i] < .03);
		if (wd[i] > .5) dW[i] = 0;
		if (al[i] && m[i] > .5 && !amb[i]) dM[i] = 0;
	}
	for (int it = 1; it <= 3; it++)
		for (vector<int> *dd : {&dW, &dM})
		{
			for (int i = 0; i < N; i++) tmp[i] = (*dd)[i] == it - 1;
			vector<uint8_t> fr = I.any3(tmp);
			for (int i = 0; i < N; i++) if (amb[i] && fr[i] && (*dd)[i] == 99) (*dd)[i] = it;
		}
	for (int i = 0; i < N; i++)
		if (amb[i] && dW[i] < dM[i] && dW[i] <= 3) { wd[i] = 1; m[i] = 0; }
	// wood feather
	vector<uint8_t> core(N), ok(N), d1(N), d2(N);
	for (int i = 0; i < N; i++) { core[i] = wd[i] > .5; ok[i] = al[i] && m[i] <= .5 && !em[i]; }
	{
		vector<uint8_t> a = I.any3(core);
		for (int i = 0; i < N; i++) { d1[i] = a[i] && !core[i]; tmp[i] = core[i] || d1[i]; }
		a = I.any3(tmp);
		for (int i = 0; i < N; i++) d2[i] = a[i] && !core[i] && !d1[i];
	}
	vector<double> wv(N);
	for (int i = 0; i < N; i++) wv[i] = ok[i] ? (core[i] ? 1.0 : d1[i] ? WF1 : d2[i] ? WF2 : 0.0) : NaN;
	vector<double> wf = I.nanmean(wv, 1), wds(N);
	for (int i = 0; i < N; i++)
	{
		double v = ok[i] ? (std::isnan(wf[i]) ? 0 : wf[i]) : 0;
		wds[i] = (core[i] ? std::max(v, .75) : v) * ok[i];
	}
	// ---- tint
	vector<uint8_t> metal(N);
	int nstat = 0;
	for (int i = 0; i < N; i++) { metal[i] = m[i] > .5; nstat += mstat[i]; }
	if (nstat < 8) return false;
	vector<double> Lmetal(N);
	for (int i = 0; i < N; i++) Lmetal[i] = metal[i] ? L[i] : NaN;
	auto mmean = [&](int r) { vector<double> mu = I.nanmean(Lmetal, r); for (int i = 0; i < N; i++) if (std::isnan(mu[i])) mu[i] = L[i]; return mu; };
	vector<double> Lm; for (int i = 0; i < N; i++) if (mstat[i]) Lm.push_back(L[i]);
	double g = std::clamp(.70 / percentile(Lm, 90), .85, 1.25);
	double D = 0; for (double v : Lm) D += v < .25; D /= Lm.size();
	double A = ss(.52, .60, D);
	vector<double> base = mmean(1), detail(N), t(N), tm;
	for (int i = 0; i < N; i++) { detail[i] = L[i] - base[i]; t[i] = std::clamp(base[i] * g, 0.0, 1.0); if (mstat[i]) tm.push_back(t[i]); }
	double tb, eta;
	otsu_eta(tm, tb, eta);
	tb = std::clamp(tb, percentile(tm, 40), percentile(tm, 75));
	double tu = percentile(tm, 85);
	double tau = tu + (tb - tu) * ss(.45, .70, eta) * (1 - A);
	vector<double> kin(N);
	for (int i = 0; i < N; i++) kin[i] = al[i] ? ss(tau - KW, tau + KW, t[i]) : NaN;
	vector<double> k = I.nanmedian(kin, 1);
	for (int i = 0; i < N; i++) k[i] = al[i] ? (std::isnan(k[i]) ? 0 : k[i]) : 0;
	// F14 smooth_class: union-find over 4-neighbour steps |dL| < SD between metal pixels
	{
		vector<int> par(N);
		std::iota(par.begin(), par.end(), 0);
		auto find = [&](int a) { while (par[a] != a) a = par[a] = par[par[a]]; return a; };
		auto unite = [&](int a, int b) { a = find(a); b = find(b); if (a != b) par[std::max(a, b)] = std::min(a, b); };
		for (int y = 0; y < H; y++)
			for (int x = 0; x < W; x++)
			{
				int i = y * W + x;
				if (!metal[i]) continue;
				if (x + 1 < W && metal[i + 1] && std::fabs(L[i + 1] - L[i]) < SD) unite(i, i + 1);
				if (y + 1 < H && metal[i + W] && std::fabs(L[i + W] - L[i]) < SD) unite(i, i + W);
			}
		vector<int> cnt(N, 0), hi(N, 0);
		vector<double> sum(N, 0);
		for (int i = 0; i < N; i++) if (metal[i]) { int r = find(i); cnt[r]++; hi[r] += k[i] > .5; sum[r] += k[i]; }
		for (int i = 0; i < N; i++)
		{
			if (!metal[i]) continue;
			int r = find(i);
			if (cnt[r] < SMIN) continue;
			double f = double(hi[r]) / cnt[r];
			if (std::min(f, 1 - f) >= SMIX) k[i] = sum[r] / cnt[r];
		}
	}
	vector<double> mm2 = mmean(2), edge(N), cav(N), Lmat(N);
	for (int i = 0; i < N; i++)
	{
		double c = std::clamp((L[i] - mm2[i]) / .08, -1.0, 1.0);
		edge[i] = ss(.3, 1, c); cav[i] = ss(.3, 1, -c) * ss(.25, .5, t[i]) * (1 - A);
		Lmat[i] = P.Lmin + (P.Lmax - P.Lmin) * std::pow(t[i], P.gam) + detail[i] + .06 * edge[i] * k[i] - .04 * cav[i];
		Lmat[i] = Lmat[i] - A * k[i] * .5 * std::max(Lmat[i] - .50, 0.0);
	}
	vector<double> sa(N), sb(N), ca(N), cb(N);
	if (mat == Daedric)
	{
		for (int i = 0; i < N; i++) Lmat[i] = Lmat[i] * (1 - DK * ss(.22, .50, t[i]) * k[i]);
		vector<double> lm(N);
		for (int i = 0; i < N; i++) lm[i] = metal[i] ? Lmat[i] : NaN;
		vector<double> Ls = I.nanmean(lm, 1);
		for (int i = 0; i < N; i++)
		{
			double ls = std::isnan(Ls[i]) ? Lmat[i] : Ls[i];
			double up = std::max(ss(DL0, DL1, ls), ss(DL0, DL1, Lmat[i]));
			double Cd = std::min(DC, DR * ls) * (1 - up) + DS * up, hh = (DH0 + (DH1 - DH0) * up) * DEG;
			sa[i] = ca[i] = Cd * std::cos(hh); sb[i] = cb[i] = Cd * std::sin(hh);
		}
	}
	else
	{
		double cca = P.Cc * std::cos(P.hc * DEG), ccb = P.Cc * std::sin(P.hc * DEG);
		for (int i = 0; i < N; i++)
		{
			double ti = t[i];
			double hump = ti < P.tp ? .3 + .7 * ss(0, P.tp, ti) : 1 + (P.f - 1) * ss(P.tp, 1, ti) * (1 - A);
			double hs = ti < P.tp ? P.h0 + arc(P.h1 - P.h0) * std::clamp(ti / P.tp, 0.0, 1.0)
			                      : P.h0 + arc(P.h1 - P.h0) + arc(P.h2 - P.h1) * std::clamp((ti - P.tp) / (1 - P.tp), 0.0, 1.0);
			double Cs = P.Cpk * hump * (1 + P.ew * edge[i]);
			sa[i] = Cs * std::cos(hs * DEG); sb[i] = Cs * std::sin(hs * DEG);
			ca[i] = cca; cb[i] = ccb;
		}
	}
	const double pa = .04 * std::cos(P.hpat * DEG), pb = .04 * std::sin(P.hpat * DEG);
	double mo = 0, mt = 0; int nm = 0;
	for (int i = 0; i < N; i++) if (metal[i]) { mo += L[i]; mt += std::clamp(Lmat[i], 0.0, 1.0); nm++; }
	mo /= nm; mt /= nm;
	double ex = mt - mo - BC, dim = ex > 0 ? (mt - BK * ex) / mt : 1;
	const double wh = WD[mat][0], wc = WD[mat][1], wl = WD[mat][2];
	for (int i = 0; i < N; i++)
	{
		if (!al[i]) continue;
		double ki = k[i];
		double aa = ca[i] * (1 - ki) + sa[i] * ki, bb = cb[i] * (1 - ki) + sb[i] * ki;
		aa += (pa - aa) * (.3 * cav[i]); bb += (pb - bb) * (.3 * cav[i]);
		aa += .5 * A1[i]; bb += .5 * B1[i];
		double lmat = std::clamp(Lmat[i] * dim, 0.0, 1.0);
		double S = (1 - .8 * A) + .8 * A * ki, w = m[i] * S;
		double o[3] = {L[i] * (1 - w) + lmat * w, A1[i] * (1 - w) + aa * w, B1[i] * (1 - w) + bb * w};
		double Co = std::hypot(o[1], o[2]), ho = std::atan2(o[2], o[1]) / DEG;
		double wh2 = (ho + .8 * arc(wh - ho)) * DEG, f = .7 * wds[i];
		double wood[3] = {o[0] * wl, Co * wc * std::cos(wh2), Co * wc * std::sin(wh2)};
		for (int c = 0; c < 3; c++) o[c] += (wood[c] - o[c]) * f;
		if (em[i] && !std::isnan(LIGHT[mat])) { o[0] = L[i]; o[1] = C[i] * std::cos(LIGHT[mat] * DEG); o[2] = C[i] * std::sin(LIGHT[mat] * DEG); }
		double rgb[3];
		gamut(o, rgb);
		for (int c = 0; c < 3; c++) out[i * 4 + c] = (uint8_t)std::floor(l2s(std::clamp(rgb[c], 0.0, 1.0)) + .5);
	}
	return true;
}
void Init() { inv3(M1, iM1); inv3(M2, iM2); }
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
	// whole set with N threads, frames shared out (best of reps)
	double par = 1e9;
	for (int r = 0; r < reps; r++)
	{
		std::atomic<int> next{0};
		auto t0 = std::chrono::high_resolution_clock::now();
		std::vector<std::thread> ts;
		for (int t = 0; t < threads; t++)
			ts.emplace_back([&] { std::vector<uint8_t> o; for (int i; (i = next++) < (int)jobs.size();) { o.resize(jobs[i].in.size()); tint::Tint(jobs[i].in.data(), jobs[i].w, jobs[i].h, mat, o.data()); } });
		for (auto &t : ts) t.join();
		par = std::min(par, std::chrono::duration<double, std::milli>(std::chrono::high_resolution_clock::now() - t0).count());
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
	for (auto &j : jobs) printf("  %-8s %4dx%-4d %7.2f ms\n", j.k.c_str(), j.w, j.h, j.ms);
	printf("%s %s: %zu sprites, %ld px; serial %.1f ms (%.0f ns/px); %d threads %.1f ms\n", dir.c_str(), argv[2], jobs.size(), px, serial, serial * 1e6 / px, threads, par);
	printf("diff vs Python: %ld of %ld opaque px differ (%.3f%%), %ld by more than 1, max channel diff %d\n", diffPx, opaque, 100.0 * diffPx / std::max(opaque, 1L), over1, maxd);
	return 0;
}
