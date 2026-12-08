// Stage profile of UZDoom/src/dd_tint_core.cpp on one gun from port_ref.py's reference (materialtint 05).
// usage: port_prof REFDIR GUN [MAT]   prints ms per stage for one material (default 0 = Silver).
// build (VS x64 prompt): cl /std:c++20 /O2 /EHsc /fp:precise port_prof.cpp
#include <chrono>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <map>
#include <sstream>
#include <string>
#include <vector>
#include "../../UZDoom/src/dd_tint_core.cpp"
namespace fs = std::filesystem;
using namespace ddtint;
typedef std::chrono::steady_clock Clk;
static double Ms(Clk::time_point a) { return std::chrono::duration<double, std::milli>(Clk::now() - a).count(); }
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
int main(int argc, char **argv)
{
	Init();
	const fs::path d = fs::path(argv[1]) / argv[2];
	const int mat = argc > 3 ? atoi(argv[3]) : 0;
	std::ifstream gt(d / "gun.txt");
	std::vector<Fr> fr; std::map<std::string, int> idx; std::vector<std::string> gcl; std::string line;
	while (std::getline(gt, line))
	{
		std::istringstream s(line); std::string k; s >> k;
		if (k == "gc") { std::string l; s >> l; gcl.push_back(l); }
		else if (k == "frame") { Fr f; std::string kind; s >> f.lump >> f.w >> f.h >> f.gx >> f.gy >> kind >> f.pre; f.firing = kind == "firing"; f.px = ReadAll(d / (f.lump + ".in.rgba")); idx[f.lump] = (int)fr.size(); fr.push_back(std::move(f)); }
	}
	const GunOptions o = OptionsFor(argv[2]);
	GunColours gc; for (auto &l : gcl) if (idx.count(l)) { auto &f = fr[idx[l]]; gc.Add(f.px.data(), f.w, f.h); }
	double tNDecide = 0, tNApply = 0, tNormal = 0, tAlign = 0, tDecide = 0, tPrepare = 0, tRest = 0, tConvert = 0; int nN = 0, nF = 0;
	const Img I(CanvasW, CanvasH);
	for (auto &f : fr)
	{
		if (f.firing && o.conv != GunOptions::NanoOnly && idx.count(f.pre))
		{
			auto F = Canvas(f), P = Canvas(fr[idx[f.pre]]);
			auto t = Clk::now(); vector<int> DY, DX; Align(I, F.data(), P.data(), gc, DY, DX); tAlign += Ms(t);
			t = Clk::now(); Decision dd; Decide(P.data(), CanvasW, CanvasH, mat, dd); tDecide += Ms(t);
			t = Clk::now(); Firing s(I, F.data()); const bool ok = Prepare(s, P.data(), mat, gc); tPrepare += Ms(t);
			std::vector<uint8_t> R(F);
			t = Clk::now(); if (ok) { if (o.glow) FiringGlow(s, mat, o, R.data()); else FiringSplit(s, mat, o, R.data()); } tRest += Ms(t);
			t = Clk::now(); Convert(F.data(), P.data(), CanvasW, CanvasH, mat, &gc, o, R.data()); tConvert += Ms(t);
			nF++;
		}
		else
		{
			std::vector<uint8_t> out(f.px.size());
			auto t = Clk::now(); Convert(f.px.data(), nullptr, f.w, f.h, mat, nullptr, o, out.data()); tNormal += Ms(t); nN++;
			t = Clk::now(); Decision dd; const bool ok = Decide(f.px.data(), f.w, f.h, mat, dd); tNDecide += Ms(t);
			t = Clk::now(); if (ok) Apply(f.px.data(), f.w, f.h, mat, dd, out.data()); tNApply += Ms(t);
		}
	}
	printf("%s %s: normal %d frames %.0f ms (Decide %.0f, Apply %.0f) | firing %d frames: Convert %.0f ms; stages: Align %.0f, Decide(pre) %.0f, Prepare (incl. both) %.0f, split/glow+finish %.0f\n",
		argv[2], Names[mat], nN, tNormal, tNDecide, tNApply, nF, tConvert, tAlign, tDecide, tPrepare, tRest);
}
