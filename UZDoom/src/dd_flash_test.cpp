// [Doomerfall] Test only: the ammo flashes as the game draws them (dd_tint.cpp's flash path), against the Python.
//
// -ddflashtest <folder>: the folder is tools/flash_layers/flash_check.py's WORKDIR, run with --keep. Each gun folder holds
// frames.txt ("F LUMP PRE" per firing frame) and LUMP.ref (box x0 y0 w h, then the reference frames cropped to the box:
// for each of the ten ammos, the gun's own look then the eight metals). For every ammo and look, this converts the gun's
// in-hand set as the game does (DD_TintLoadedAmmo's sets), takes each firing frame's texture pixels, and counts the
// pixels that differ from the reference (transparent pixels count as black). It writes LUMP.game beside each reference,
// in the same layout, logs "DDFLASH ..." lines and a final "DDFLASH PASS" or "DDFLASH FAIL", and quits. An optional
// guns.txt in the folder ("NAME 0|1" per gun, 1 when viewer.takes_ammo_types) is checked against the game's choice too.
//
// -ddflashammo <tier>: the gun in hand shows this loaded ammo's flash (0 Regular .. 9 Daedric) without Daggerfall, and
// -ddflashexec <cfg> runs a console script once the map is running: for screenshots of the flash in the game.
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

#include "c_dispatch.h"
#include "dd_flash.h"
#include "dd_tint.h"
#include "dd_tint_core.h"
#include "g_levellocals.h"
#include "m_argv.h"
#include "texturemanager.h"
#include "playsim/dd_log.h"

FARG_ADVANCED(ddflashtest, "Doomerfall", "folder", "Ammo flash test only: compares the game's firing frames with the reference in this folder, then quits.");

FARG_ADVANCED(ddflashammo, "Doomerfall", "tier", "Ammo flash test only: the gun in hand shows this loaded ammo's flash (0-9) without Daggerfall.");

FARG_ADVANCED(ddflashrepeat, "Doomerfall", "count", "Ammo flash test only: runs -ddflashtest's comparison this many times (to catch a rare wrong frame).");

FARG_ADVANCED(ddflashexec,"Doomerfall", "file", "Ammo flash test only: runs this console script once the map is running (screenshots).");

namespace
{
std::vector<uint8_t> ReadAll(const std::filesystem::path &p)
{
	std::ifstream f(p, std::ios::binary);
	return std::vector<uint8_t>((std::istreambuf_iterator<char>(f)), {});
}

// One gun: every firing frame, every ammo, own look and the eight metals. Returns the differing pixel count, or -1.
long long RunGun(const std::filesystem::path &dir)
{
	const std::string gun = dir.filename().string();
	std::ifstream list(dir / "frames.txt");
	std::vector<std::string> firing;
	std::string kind, lump, pre;
	while (list >> kind >> lump)
		if (kind == "F" && list >> pre) firing.push_back(lump);
	struct Ref { FTextureID src; std::vector<uint8_t> ref; int x0, y0, w, h; std::ofstream game; };
	std::vector<Ref> refs(firing.size());
	for (size_t i = 0; i < firing.size(); i++)
	{
		Ref &r = refs[i];
		r.src = TexMan.CheckForTexture(firing[i].c_str(), ETextureType::Sprite);
		r.ref = ReadAll(dir / (firing[i] + ".ref"));
		if (!r.src.isValid() || r.ref.size() < 16) { DD_DebugPrintf("DDFLASH %s %s: no texture or reference\n", gun.c_str(), firing[i].c_str()); return -1; }
		const int32_t *box = (const int32_t *)r.ref.data();
		r.x0 = box[0]; r.y0 = box[1]; r.w = box[2]; r.h = box[3];
		if (r.ref.size() != 16 + size_t(ddflash::NAMMO) * (ddtint::NMAT + 1) * r.w * r.h * 4) { DD_DebugPrintf("DDFLASH %s %s: reference size\n", gun.c_str(), firing[i].c_str()); return -1; }
		r.game.open(dir / (firing[i] + ".game"), std::ios::binary);
		r.game.write((const char *)box, 16);
	}
	long long total = 0;
	double ms = 0;
	for (int a = 0; a < ddflash::NAMMO; a++)
		for (int mat = -1; mat < ddtint::NMAT; mat++)
		{
			int frames = 0;
			const double t = DD_TintTestConvert(gun.c_str(), mat + 2, frames, a);
			if (t < 0) { DD_DebugPrintf("DDFLASH %s: cannot convert\n", gun.c_str()); return -1; }
			ms += t;
			for (size_t i = 0; i < refs.size(); i++)
			{
				Ref &r = refs[i];
				int w = 0, h = 0;
				const uint32_t *px = DD_TintTestPixels(gun.c_str(), mat + 2, r.src, w, h, a);
				if (!px || w != ddtint::CanvasW || h != ddtint::CanvasH) { DD_DebugPrintf("DDFLASH %s %s: not a flash canvas\n", gun.c_str(), firing[i].c_str()); return -1; }
				const uint8_t *ref = r.ref.data() + 16 + (size_t(a) * (ddtint::NMAT + 1) + mat + 1) * r.w * r.h * 4;
				long long n = 0;
				std::vector<uint8_t> crop(size_t(r.w) * r.h * 4);
				for (int y = 0; y < h; y++)
					for (int x = 0; x < w; x++)
					{
						const uint32_t c = px[size_t(y) * w + x];
						uint8_t p[4] = { uint8_t(c >> 16), uint8_t(c >> 8), uint8_t(c), uint8_t(c >> 24) };
						if (!p[3]) p[0] = p[1] = p[2] = 0;
						const bool in = x >= r.x0 && x < r.x0 + r.w && y >= r.y0 && y < r.y0 + r.h;
						static const uint8_t zero[4] = {};
						const size_t at = in ? (size_t(y - r.y0) * r.w + x - r.x0) * 4 : 0;
						n += memcmp(p, in ? ref + at : zero, 4) != 0;
						if (in) memcpy(&crop[at], p, 4);
					}
				r.game.write((const char *)crop.data(), crop.size());
				if (n) DD_DebugPrintf("DDFLASH DIFF %s %s %s %s %lld\n", gun.c_str(), firing[i].c_str(), ddflash::AmmoNames[a], mat < 0 ? "Normal" : ddtint::Names[mat], n);
				total += n;
			}
			DD_TintTestFree(gun.c_str(), mat + 2, a);
		}
	DD_DebugPrintf("DDFLASH %s: %d firing frames x 10 ammos x 9 looks, worker %.0f ms, %lld differing px\n", gun.c_str(), int(firing.size()), ms, total);
	return total;
}

// guns.txt: which guns the game gives the new flashes, against viewer.takes_ammo_types.
int CheckChoice(const std::filesystem::path &file, int &takes)
{
	std::ifstream f(file);
	std::string name;
	int want, wrong = 0;
	takes = 0;
	while (f >> name >> want)
	{
		const bool got = DD_TintTestTakesFlashes(name.c_str());
		takes += got;
		if (got != (want != 0)) { wrong++; DD_DebugPrintf("DDFLASH %s: game %s new flashes, Python %s\n", name.c_str(), got ? "gives" : "does not give", want ? "does" : "does not"); }
	}
	return wrong;
}
}

void DD_FlashTimeTick(FLevelLocals *Level);

// From DD_TintTestTick, every tic. Does nothing without -ddflashtest or -ddflashammo.
void DD_FlashTestTick(FLevelLocals *Level)
{
	static int state = -1;
	if (state == -1)
	{
		if (const char *t = Args->CheckValue(FArg_ddflashammo)) DD_TintLoadedAmmo(atoi(t));
		state = Args->CheckValue(FArg_ddflashtest) ? 0 : 1;
	}
	static bool execDone;	// one command string, so its "wait"s count tics (they do not inside an exec'd file)
	if (!execDone && Level->maptime >= 5 && (execDone = true))
		if (const char *cfg = Args->CheckValue(FArg_ddflashexec))
		{
			std::ifstream f(cfg);
			std::string line, all;
			while (std::getline(f, line)) if (!line.empty()) all += line + "; ";
			AddCommandString(all.c_str());
		}
	DD_FlashTimeTick(Level);	// dd_flash_time.cpp: -ddflashtime
	if (state != 0 || Level->maptime < 5) return;
	state = 1;
	const std::filesystem::path root = Args->CheckValue(FArg_ddflashtest);
	bool ok = true;
	int guns = 0;
	long long total = 0;
	std::error_code ec;
	if (std::filesystem::exists(root / "guns.txt"))
	{
		int takes = 0;
		const int wrong = CheckChoice(root / "guns.txt", takes);
		DD_DebugPrintf("DDFLASH choice: %d guns take the new flashes, %d differ from Python\n", takes, wrong);
		ok &= !wrong;
	}
	const char *rep = Args->CheckValue(FArg_ddflashrepeat);
	for (int r = 0, reps = rep ? std::max(atoi(rep), 1) : 1; r < reps; r++)
		for (const auto &d : std::filesystem::directory_iterator(root, ec))
			if (d.is_directory() && std::filesystem::exists(d.path() / "frames.txt"))
			{
				const long long n = RunGun(d.path());
				guns++;
				ok &= n == 0;
				if (n > 0) total += n;
			}
	DD_DebugPrintf("DDFLASH %s (%d guns, %lld differing px)\n", ok && guns ? "PASS" : "FAIL", guns, total);
	AddCommandString("wait 5; quit");
}
