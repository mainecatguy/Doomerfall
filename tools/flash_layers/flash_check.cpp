// The game's ammo flashes (UZDoom/src/dd_flash.cpp) on one gun, against flash_check.py's reference frames.
// usage: flash_check GUNDIR GUNCLASS [dump]   dump also writes GUNDIR/<frame>.eng; prints "DIFF <frame> <ammo> <metal> <pixels>" per drawing and a total.
// Built by flash_check.py --build (cl /std:c++20 /O2 /EHsc /fp:precise), with the engine's maths files included.
#include <cstdio>
#include <fstream>
#include <map>
#include <sstream>
#include <string>
#include <vector>
#include "../../UZDoom/src/dd_tint_core.cpp"
#include "../../UZDoom/src/dd_flash.cpp"

static std::vector<uint8_t> ReadAll(const std::string &p)
{
	std::ifstream f(p, std::ios::binary);
	return std::vector<uint8_t>((std::istreambuf_iterator<char>(f)), {});
}

int main(int argc, char **argv)
{
	if (argc < 3) { fprintf(stderr, "usage: flash_check GUNDIR GUNCLASS\n"); return 2; }
	const std::string dir = argv[1], gun = argv[2];
	ddtint::Init();
	const size_t bytes = size_t(ddtint::CanvasW) * ddtint::CanvasH * 4;
	std::map<std::string, std::vector<uint8_t>> img;
	auto frame = [&](const std::string &k) -> const std::vector<uint8_t> & {
		auto it = img.find(k);
		if (it == img.end()) it = img.emplace(k, ReadAll(dir + "/" + k + ".rgba")).first;
		if (it->second.size() != bytes) { fprintf(stderr, "bad frame %s\n", k.c_str()); exit(3); }
		return it->second;
	};
	ddtint::GunColours gc; gc.t = ReadAll(dir + "/gc.bin");
	std::vector<std::string> normal; std::vector<std::pair<std::string, std::string>> firing;
	std::ifstream list(dir + "/frames.txt"); std::string line;
	while (std::getline(list, line))
	{
		std::istringstream s(line); std::string t, a, b; s >> t >> a >> b;
		if (t == "N") normal.push_back(a); else if (t == "F") firing.push_back({a, b});
	}
	// decompose.decompose_gun: each firing frame with the best-matching normal frame of its sprite set
	std::map<std::string, ddflash::Prep> decomps;
	for (auto &[k, pre] : firing)
	{
		std::vector<std::string> names;
		for (auto &m : normal) if (m.compare(0, 4, k, 0, 4) == 0) names.push_back(m);
		if (names.empty()) names = normal;
		std::vector<const uint8_t *> cands;
		for (auto &m : names) cands.push_back(frame(m).data());
		ddflash::Pick pick = ddflash::PickPre(frame(k).data(), cands);
		const std::string &P = pick.index >= 0 ? names[pick.index] : pre;
		if (pick.index < 0) ddflash::AlignWhole(frame(k).data(), frame(P).data(), pick.sy, pick.sx);
		decomps[k] = ddflash::MakePrep(ddflash::Decompose(frame(k).data(), frame(P).data(), pick.sy, pick.sx, gc, k.c_str(), ddflash::IsHaloGun(gun.c_str())), gun.c_str());
	}
	long long total = 0;
	std::vector<uint8_t> out(bytes);
	for (auto &[k, pre] : firing)
	{
		const std::vector<uint8_t> ref = ReadAll(dir + "/" + k + ".ref");
		if (ref.size() < 16) { fprintf(stderr, "no reference for %s\n", k.c_str()); return 3; }
		const int32_t *box = (const int32_t *)ref.data();
		const int x0 = box[0], y0 = box[1], w = box[2], h = box[3];
		size_t at = 16;
		std::ofstream eng;	// dump: the engine's frames, in the reference's layout (flash_check.py --review)
		if (argc > 3) { eng.open(dir + "/" + k + ".eng", std::ios::binary); eng.write((const char *)box, 16); }
		for (int a = 0; a < ddflash::NAMMO; a++)
		{
			int down = 0;
			const char *swap = a == ddflash::Regular ? nullptr : ddflash::SwapFrame(k.c_str(), down);
			const ddflash::Prep &d = decomps.at(swap ? std::string(swap) : k);
			ddflash::Shot shot;
			ddflash::ApplyAmmo(d, a, gun.c_str(), shot);
			for (int metal = -1; metal < ddtint::NMAT; metal++, at += size_t(w) * h * 4)
			{
				ddflash::Compose(d, shot, metal, nullptr, out.data());
				if (swap) ddflash::SwapShift(d.d, down, out.data());
				long long n = 0;
				for (int y = 0; y < ddtint::CanvasH; y++)
					for (int x = 0; x < ddtint::CanvasW; x++)
					{
						uint8_t p[4]; memcpy(p, &out[(size_t(y) * ddtint::CanvasW + x) * 4], 4);
						if (!p[3]) p[0] = p[1] = p[2] = 0;
						const bool inBox = x >= x0 && x < x0 + w && y >= y0 && y < y0 + h;
						const uint8_t zero[4] = {0, 0, 0, 0};
						const uint8_t *r = inBox ? &ref[at + (size_t(y - y0) * w + x - x0) * 4] : zero;
						n += memcmp(p, r, 4) != 0;
					}
				if (eng.is_open())
					for (int y = y0; y < y0 + h; y++)
						for (int x = x0; x < x0 + w; x++)
						{
							uint8_t p[4]; memcpy(p, &out[(size_t(y) * ddtint::CanvasW + x) * 4], 4);
							if (!p[3]) p[0] = p[1] = p[2] = 0;
							eng.write((const char *)p, 4);
						}
				if (n) printf("DIFF %s %s %s %lld\n", k.c_str(), ddflash::AmmoNames[a], metal < 0 ? "Normal" : ddtint::Names[metal], n);
				total += n;
			}
		}
	}
	printf("TOTAL %lld\n", total);
	return 0;
}
