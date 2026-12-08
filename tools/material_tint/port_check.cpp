// Standalone check of UZDoom/src/dd_tint_core.cpp against port_ref.py's reference (no engine needed).
// usage: port_check REFDIR [GUN ...]   prints differing pixels per gun and material, and a total.
// build (VS x64 prompt): cl /std:c++20 /O2 /EHsc /fp:precise port_check.cpp ..\..\UZDoom\src\dd_tint_core.cpp
#include <chrono>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <map>
#include <sstream>
#include <string>
#include <vector>
#include "../../UZDoom/src/dd_tint_core.cpp"	// included, so stage functions can be called one at a time
namespace fs = std::filesystem;
using namespace ddtint;
static std::vector<uint8_t> ReadAll(const fs::path &p);
// port_check --stages GUNDIR FIRE PRE OUT: writes the alignment (dy, dx int32) and the gun mask for one pair
static int Stages(char **argv);

static std::vector<uint8_t> ReadAll(const fs::path &p) { std::ifstream f(p, std::ios::binary); return std::vector<uint8_t>((std::istreambuf_iterator<char>(f)), {}); }
struct Fr { std::string lump, pre; int w, h, gx, gy; bool firing; std::vector<uint8_t> px; };
static std::vector<uint8_t> Canvas(const Fr &f)
{
	std::vector<uint8_t> c(size_t(CanvasW) * CanvasH * 4, 0);
	const int y0 = CanvasY - f.gy, x0 = CanvasX - f.gx;
	for (int y = 0; y < f.h; y++)
		for (int x = 0; x < f.w; x++)
		{
			const int cy = y0 + y, cx = x0 + x;
			if (cy < 0 || cy >= CanvasH || cx < 0 || cx >= CanvasW) continue;
			memcpy(&c[(size_t(cy) * CanvasW + cx) * 4], &f.px[(size_t(y) * f.w + x) * 4], 4);
		}
	return c;
}
static std::vector<uint8_t> Box(const std::vector<uint8_t> &c, const Fr &f)
{
	std::vector<uint8_t> o(size_t(f.w) * f.h * 4, 0);
	const int y0 = CanvasY - f.gy, x0 = CanvasX - f.gx;
	for (int y = 0; y < f.h; y++)
		for (int x = 0; x < f.w; x++)
		{
			const int cy = y0 + y, cx = x0 + x;
			if (cy < 0 || cy >= CanvasH || cx < 0 || cx >= CanvasW) continue;
			memcpy(&o[(size_t(y) * f.w + x) * 4], &c[(size_t(cy) * CanvasW + cx) * 4], 4);
		}
	return o;
}

static Fr LoadFr(const fs::path &dir, const std::string &lump)
{
	std::ifstream gt(dir / "gun.txt"); std::string line;
	while (std::getline(gt, line))
	{
		std::istringstream s(line); std::string k; Fr f; std::string kind; s >> k >> f.lump;
		if (k != "frame" || f.lump != lump) continue;
		s >> f.w >> f.h >> f.gx >> f.gy >> kind >> f.pre; f.px = ReadAll(dir / (lump + ".in.rgba")); return f;
	}
	return Fr();
}
static int Stages(char **argv)
{
	const fs::path dir = argv[2];
	const Fr f = LoadFr(dir, argv[3]), p = LoadFr(dir, argv[4]);
	GunColours gc; std::ifstream gt(dir / "gun.txt"); std::string line;
	while (std::getline(gt, line)) if (line.rfind("gc ", 0) == 0) { Fr g = LoadFr(dir, line.substr(3)); gc.Add(g.px.data(), g.w, g.h); }
	auto F = Canvas(f), P = Canvas(p);
	const Img I(CanvasW, CanvasH);
	Firing s(I, F.data());
	Prepare(s, P.data(), 0, gc);
	vector<int> DY, DX; Align(I, F.data(), P.data(), gc, DY, DX);
	std::ofstream o(argv[5], std::ios::binary);
	o.write((const char *)DY.data(), DY.size() * 4); o.write((const char *)DX.data(), DX.size() * 4); o.write((const char *)s.gun.data(), s.gun.size());
	const auto T = TintGun(s, F.data(), 0);	// Silver, the firing frame's own pixels (no split)
	o.write((const char *)T.data(), T.size());
	for (const VD *v : {&s.dec.m, &s.dec.wd, &s.dec.k}) o.write((const char *)v->data(), v->size() * 8);
	std::vector<uint8_t> R(F); Finish(s, T, s.gun, GunOptions(), R.data());
	o.write((const char *)R.data(), R.size());
	double c[3]; const VB lasso = SplitLasso(s, LinOf(F.data(), I.N), c);
	o.write((const char *)lasso.data(), lasso.size()); o.write((const char *)c, 24);
	const VD fl = LinOf(F.data(), I.N);
	const int rows = int(std::count_if(lasso.begin(), lasso.end(), [](auto v) { return v != 0; }));
	for (int i = 0; i < I.N; i++) { double g = 0, sv = 0; if (lasso[i]) Split(&fl[i * 3], c, rows, g, sv); o.write((const char *)&g, 8); o.write((const char *)&sv, 8); }
	std::vector<uint8_t> R2(F); FiringSplit(s, 0, GunOptions(), R2.data());
	o.write((const char *)R2.data(), R2.size());
	return 0;
}

int main(int argc, char **argv)
{
	Init();
	if (argc > 1 && !strcmp(argv[1], "--stages")) return Stages(argv);
	fs::path ref = argv[1];
	std::vector<std::string> only(argv + 2, argv + argc);
	long total = 0, frames = 0;
	for (auto &d : fs::directory_iterator(ref))
	{
		if (!d.is_directory()) continue;
		const std::string gun = d.path().filename().string();
		if (!only.empty() && std::find(only.begin(), only.end(), gun) == only.end()) continue;
		std::ifstream gt(d.path() / "gun.txt");
		if (!gt) continue;
		std::vector<Fr> fr; std::map<std::string, int> idx; std::vector<std::string> gcl; std::string line, conv; int glint = 0, glow = 0;
		while (std::getline(gt, line))
		{
			std::istringstream s(line); std::string k; s >> k;
			if (k == "conv") s >> conv;
			else if (k == "glint") s >> glint;
			else if (k == "glow") s >> glow;
			else if (k == "gc") { std::string l; s >> l; gcl.push_back(l); }
			else if (k == "frame") { Fr f; std::string kind; s >> f.lump >> f.w >> f.h >> f.gx >> f.gy >> kind >> f.pre; f.firing = kind == "firing"; f.px = ReadAll(d.path() / (f.lump + ".in.rgba")); idx[f.lump] = (int)fr.size(); fr.push_back(std::move(f)); }
		}
		const GunOptions o = OptionsFor(gun.c_str());
		const char *myConv = o.conv == GunOptions::NanoOnly ? "nano" : o.conv == GunOptions::TintThenNano ? "nanotint" : "normal";
		if (conv != myConv || glint != (int)o.glint || glow != (int)o.glow) printf("%s: OPTIONS DIFFER (ref %s %d %d, port %s %d %d)\n", gun.c_str(), conv.c_str(), glint, glow, myConv, o.glint, o.glow);
		GunColours gc;
		for (auto &l : gcl) if (idx.count(l)) { auto &f = fr[idx[l]]; gc.Add(f.px.data(), f.w, f.h); }
		// materialtint 07: prepare every frame once (cold, filling a memory cache; then again from the warm cache), then
		// colour each material from the prepared frames. Times: prepare cold, prepare warm, and per material below.
		struct Mem : Cache
		{
			std::map<std::pair<uint64_t, uint64_t>, std::vector<uint8_t>> m; size_t bytes = 0;
			bool Get(const Key &k, std::vector<uint8_t> &v) override { auto it = m.find({k.a, k.b}); if (it == m.end()) return false; v = it->second; return true; }
			void Put(const Key &k, std::vector<uint8_t> &&v) override { bytes += v.size(); m[{k.a, k.b}] = std::move(v); }
		} mem;
		std::vector<std::vector<uint8_t>> ins(fr.size());
		std::vector<PreparedPtr> prep(fr.size());
		double prepMs[2] = {0, 0}; size_t prepBytes = 0;
		for (int pass = 0; pass < 2; pass++)
		{
			const auto t0 = std::chrono::steady_clock::now();
			for (size_t j = 0; j < fr.size(); j++)
			{
				auto &f = fr[j];
				if (f.firing && o.conv != GunOptions::NanoOnly && idx.count(f.pre))
				{
					ins[j] = Canvas(f); const auto P = Canvas(fr[idx[f.pre]]);
					prep[j] = PrepareFrame(ins[j].data(), P.data(), CanvasW, CanvasH, &gc, o, &mem);
				}
				else { ins[j] = f.px; prep[j] = PrepareFrame(f.px.data(), nullptr, f.w, f.h, nullptr, o, &mem); }
			}
			prepMs[pass] = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
		}
		for (auto &p : prep) prepBytes += PreparedBytes(*p);
		printf("%s: prepare cold %.0f ms, warm %.0f ms; cache %.1f MB, prepared %.1f MB\n", gun.c_str(), prepMs[0], prepMs[1], mem.bytes / 1048576.0, prepBytes / 1048576.0);
		for (int mat = 0; mat < NMAT; mat++)
		{
			long diff = 0; std::string worst; long worstN = 0;
			double tintMs = 0;
			for (size_t j = 0; j < fr.size(); j++)
			{
				auto &f = fr[j];
				std::vector<uint8_t> out(ins[j].size());
				const auto t0 = std::chrono::steady_clock::now(); TintPrepared(*prep[j], ins[j].data(), mat, out.data()); tintMs += std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
				if (out.size() != f.px.size()) out = Box(out, f);
				const auto r = ReadAll(d.path() / Names[mat] / (f.lump + ".ref.rgba"));
				if (r.size() != out.size()) { printf("%s %s %s: no reference\n", gun.c_str(), Names[mat], f.lump.c_str()); continue; }
				long n = 0;
				for (size_t i = 0; i < out.size() / 4; i++)
					if (r[i * 4 + 3] && (out[i * 4] != r[i * 4] || out[i * 4 + 1] != r[i * 4 + 1] || out[i * 4 + 2] != r[i * 4 + 2])) n++;
				if (n > worstN) { worstN = n; worst = f.lump; }
				diff += n; frames++;
				if (n)std::ofstream(d.path() / Names[mat] / (f.lump + ".new.rgba"), std::ios::binary).write((const char *)out.data(), out.size());
			}
			const double ms = tintMs;
			printf("%s %s: %zu frames, %ld px differ%s%s (%ld) %.0f ms\n", gun.c_str(), Names[mat], fr.size(), diff, diff ? ", worst " : "", worst.c_str(), worstN, ms);
			total += diff;
			fflush(stdout);
		}
	}
	printf("TOTAL %ld differing px over %ld frames\n", total, frames);
	return total != 0;
}
