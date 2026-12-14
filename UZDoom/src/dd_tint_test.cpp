// [Doomerfall] Test only: -ddtinttest <folder> checks the runtime material tint (dd_tint.cpp) against the Python
// reference. The folder holds one subfolder per set, named <GunClass>_<Material>, each written by
// tools/material_tint/pyref.py (list.txt, LUMP.in.rgba, LUMP.ref.rgba). For each set this converts the gun's whole set on
// the tint worker, as the game does, logs the worker's time, and compares every listed frame with the reference by the
// owner's tolerance (alpha identical; 99.9% of opaque pixels within 2/255; no 8-connected group of more than 4 pixels
// off by more than 2). It writes LUMP.new.rgba beside each reference, logs "DDTINT ..." lines and a final
// "DDTINT PASS" or "DDTINT FAIL", and quits.
//
// -ddtintids (paired test only, tools/material_tint/paired.py): gives every floor gun without a lasting id one each
// tic, as a monster drop has, so a script-spawned gun goes through the drop path (Doom asks Daggerfall its material).
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

#include "actor.h"
#include "bitmap.h"
#include "gametexture.h"
#include "c_dispatch.h"
#include "dd_lootrng.h"
#include "dd_tint.h"
#include "dd_tint_core.h"
#include "g_levellocals.h"
#include "m_argv.h"
#include "texturemanager.h"
#include "playsim/dd_log.h"

FARG_ADVANCED(ddtinttest, "Doomerfall", "folder", "Material tint test only: compares tinted gun frames with the reference in this folder, then quits.");

FARG_ADVANCED(ddtintids, "Doomerfall", "", "Material tint paired test only: gives floor guns without a lasting id one, as a monster drop has.");

FARG_ADVANCED(ddtintcache, "Doomerfall", "folder", "Material tint test only: keeps the tint cache files in this folder instead of the local cache folder.");

const char *DD_TintTestCacheDir() { return Args->CheckValue(FArg_ddtintcache); }

FARG_ADVANCED(ddtintthreads, "Doomerfall", "count", "Material tint test only: converts gun frames on this many threads in all (to time an ordinary machine).");

// The tint's thread count: the -ddtintthreads value when given, else `usual`.
unsigned DD_TintTestThreads(unsigned usual) { const char *t = Args->CheckValue(FArg_ddtintthreads); return t && atoi(t) > 0 ? unsigned(atoi(t)) : usual; }

namespace
{
std::vector<uint8_t> ReadAll(const std::filesystem::path &p)
{
	std::ifstream f(p, std::ios::binary);
	return std::vector<uint8_t>((std::istreambuf_iterator<char>(f)), {});
}

// Largest 8-connected group of marked pixels.
int LargestGroup(std::vector<uint8_t> m, int w, int h)
{
	int best = 0;
	std::vector<int> st;
	for (int i = 0; i < w * h; i++)
	{
		if (!m[i]) continue;
		int n = 0;
		m[i] = 0;
		st.push_back(i);
		while (!st.empty())
		{
			const int c = st.back();
			st.pop_back();
			n++;
			for (int dy = -1; dy <= 1; dy++)
				for (int dx = -1; dx <= 1; dx++)
				{
					const int x = c % w + dx, y = c / w + dy;
					if (x < 0 || y < 0 || x >= w || y >= h || !m[y * w + x]) continue;
					m[y * w + x] = 0;
					st.push_back(y * w + x);
				}
		}
		best = std::max(best, n);
	}
	return best;
}

// The exact check (materialtint 03): one folder per gun from tools/material_tint/port_ref.py (gun.txt, LUMP.in.rgba,
// <Material>/LUMP.ref.rgba). Every frame in every tinted material must match to the pixel, and every firing frame must
// pair with the same pre-shot frame. Writes <Material>/LUMP.new.rgba for tools/material_tint/recolour_check.py.
bool RunGun(const std::filesystem::path &dir, double &bfgUzi)
{
	const std::string gun = dir.filename().string();
	std::ifstream gt(dir / "gun.txt");
	struct Fr { std::string lump, kind, pre; int w, h, gx, gy; };
	std::vector<Fr> frs;
	std::string key;
	while (gt >> key)
	{
		Fr f;
		if (key == "frame" && gt >> f.lump >> f.w >> f.h >> f.gx >> f.gy >> f.kind >> f.pre) frs.push_back(f);
		else { std::string rest; std::getline(gt, rest); }
	}
	bool ok = true;
	long allDiff = 0;
	for (int mat = 0; mat < ddtint::NMAT; mat++)
	{
		int frames = 0;
		const double ms = DD_TintTestConvert(gun.c_str(), mat + 2, frames);
		if (ms < 0) { DD_DebugPrintf("DDTINT %s %s: cannot convert\n", gun.c_str(), ddtint::Names[mat]); return false; }
		long diff = 0, opaque = 0; int missing = 0, alpha = 0, pairing = 0, inDiff = 0;
		for (const Fr &f : frs)
		{
			const FTextureID src = TexMan.CheckForTexture(f.lump.c_str(), ETextureType::Sprite);
			int tw = 0, th = 0;
			const uint32_t *px = src.isValid() ? DD_TintTestPixels(gun.c_str(), mat + 2, src, tw, th) : nullptr;
			const auto ref = ReadAll(dir / ddtint::Names[mat] / (f.lump + ".ref.rgba"));
			if (!px || tw != f.w || th != f.h || (int)ref.size() != f.w * f.h * 4) { missing++; continue; }
			const FTextureID pre = DD_TintTestPre(gun.c_str(), mat + 2, src);
			const std::string preName = pre.isValid() ? TexMan.GetGameTexture(pre)->GetName().GetChars() : "-";
			if (stricmp(preName.c_str(), f.kind == "firing" ? f.pre.c_str() : "-")) { pairing++; if (!mat) DD_DebugPrintf("DDTINT %s: %s pairs with %s, reference %s\n", gun.c_str(), f.lump.c_str(), preName.c_str(), f.pre.c_str()); }
			if (!mat)	// the engine's source pixels against the ones Python read (opaque pixels and alpha)
			{
				const auto in = ReadAll(dir / (f.lump + ".in.rgba"));
				FGameTexture *gtex = TexMan.GetGameTexture(src);
				const int ox = gtex->GetTexelLeftOffset(0), oy = gtex->GetTexelTopOffset(0);
				if (ox != f.gx || oy != f.gy) DD_DebugPrintf("DDTINT %s: %s offsets %d,%d, reference %d,%d\n", gun.c_str(), f.lump.c_str(), ox, oy, f.gx, f.gy);
				FBitmap b = gtex->GetTexture()->GetBgraBitmap(nullptr, nullptr);
				for (int i = 0; i < f.w * f.h && (int)in.size() == f.w * f.h * 4; i++)
				{
					const uint8_t *q = b.GetPixels() + size_t(i / f.w) * b.GetPitch() + (i % f.w) * 4;
					if (q[3] != in[i * 4 + 3] || (q[3] && (q[2] != in[i * 4] || q[1] != in[i * 4 + 1] || q[0] != in[i * 4 + 2]))) inDiff++;
				}
			}
			std::vector<uint8_t> out(size_t(f.w) * f.h * 4);
			for (int i = 0; i < f.w * f.h; i++)
			{
				const uint32_t c = px[i];
				out[i * 4] = uint8_t(c >> 16); out[i * 4 + 1] = uint8_t(c >> 8); out[i * 4 + 2] = uint8_t(c); out[i * 4 + 3] = uint8_t(c >> 24);
				if (out[i * 4 + 3] != ref[i * 4 + 3]) alpha++;
				if (!ref[i * 4 + 3]) continue;
				opaque++;
				diff += out[i * 4] != ref[i * 4] || out[i * 4 + 1] != ref[i * 4 + 1] || out[i * 4 + 2] != ref[i * 4 + 2];
			}
			std::ofstream(dir / ddtint::Names[mat] / (f.lump + ".new.rgba"), std::ios::binary).write((const char *)out.data(), out.size());
		}
		const bool exact = !missing && !alpha && !diff && !pairing;
		ok &= exact;
		allDiff += diff;
		if (gun == "RLBFG9000" || gun == "RLStormUzi") bfgUzi += ms;
		DD_DebugPrintf("DDTINT %s %s: %d frames in the set, %d compared, %d missing; worker %.1f ms; %ld of %ld opaque px differ; alpha differs at %d px; %d pairings differ; %d source px differ: %s\n",
			gun.c_str(), ddtint::Names[mat], frames, int(frs.size()), missing, ms, diff, opaque, alpha, pairing, inDiff, exact ? "EXACT" : "FAIL");
	}
	return ok;
}

bool RunSet(const std::filesystem::path &dir)
{
	const std::string name = dir.filename().string();
	const size_t us = name.rfind('_');
	if (us == std::string::npos) return true;
	const std::string gun = name.substr(0, us), matName = name.substr(us + 1);
	int material = -1;
	for (int i = 0; i < ddtint::NMAT; i++)
		if (matName == ddtint::Names[i]) material = i + 2;
	int frames = 0;
	const double ms = material < 0 ? -1 : DD_TintTestConvert(gun.c_str(), material, frames);
	if (ms < 0) { DD_DebugPrintf("DDTINT %s: cannot convert\n", name.c_str()); return false; }
	std::ifstream list(dir / "list.txt");
	std::string lump;
	int w, h, listed = 0, missing = 0, alphaDiff = 0, worstGroup = 0;
	long opaque = 0, differ = 0, over2 = 0, maxd = 0;
	while (list >> lump >> w >> h)
	{
		listed++;
		const FTextureID src = TexMan.CheckForTexture(lump.c_str(), ETextureType::Sprite);
		int tw = 0, th = 0;
		const uint32_t *px = src.isValid() ? DD_TintTestPixels(gun.c_str(), material, src, tw, th) : nullptr;
		if (!px || tw != w || th != h) { missing++; DD_DebugPrintf("DDTINT %s: frame %s not in the set (or another size)\n", name.c_str(), lump.c_str()); continue; }
		const auto in = ReadAll(dir / (lump + ".in.rgba")), ref = ReadAll(dir / (lump + ".ref.rgba"));
		if ((int)ref.size() != w * h * 4 || in.size() != ref.size()) { missing++; continue; }
		std::vector<uint8_t> out(size_t(w) * h * 4), bad(size_t(w) * h, 0);
		for (int i = 0; i < w * h; i++)
		{
			const uint32_t c = px[i];
			out[i * 4] = uint8_t(c >> 16); out[i * 4 + 1] = uint8_t(c >> 8); out[i * 4 + 2] = uint8_t(c); out[i * 4 + 3] = uint8_t(c >> 24);
			if (out[i * 4 + 3] != ref[i * 4 + 3]) alphaDiff++;
			if (!ref[i * 4 + 3]) continue;
			opaque++;
			int d = 0;
			for (int k = 0; k < 3; k++) d = std::max(d, std::abs(int(out[i * 4 + k]) - int(ref[i * 4 + k])));
			differ += d > 0;
			over2 += d > 2;
			bad[i] = d > 2;
			maxd = std::max<long>(maxd, d);
		}
		worstGroup = std::max(worstGroup, LargestGroup(bad, w, h));
		std::ofstream(dir / (lump + ".new.rgba"), std::ios::binary).write((const char *)out.data(), out.size());
	}
	const bool exact = !missing && !alphaDiff && !differ;
	const bool within = !missing && !alphaDiff && over2 * 1000 <= opaque && worstGroup <= 4;
	DD_DebugPrintf("DDTINT %s: %d frames in the set, %d listed, %d missing; worker %.1f ms; %ld of %ld opaque px differ, %ld by more than 2, max %ld, largest group over 2: %d, alpha differs at %d px: %s\n",
		name.c_str(), frames, listed, missing, ms, differ, opaque, over2, maxd, worstGroup, alphaDiff, exact ? "EXACT" : within ? "WITHIN TOLERANCE" : "FAIL");
	return within;
}
}

void DD_FlashTestTick(FLevelLocals *Level);	// dd_flash_test.cpp

// From DDTreadmill_Tick, every tic. Does nothing without -ddtinttest (or dd_flash_test.cpp's flags).
void DD_TintTestTick(FLevelLocals *Level)
{
	DD_FlashTestTick(Level);
	static const bool ids = Args->CheckParm(FArg_ddtintids) != 0;
	if (ids)
	{
		auto it = Level->GetThinkerIterator<AActor>(NAME_Inventory);
		while (AActor *mo = it.Next())
			if (!mo->PointerVar<AActor>(NAME_Owner) && !DD_LootItemId(mo) && DD_LootIsGunClass(mo->GetClass()->TypeName)) DD_LootFixItemId(mo);
	}
	static int state = -1;
	if (state == -1) state = Args->CheckValue(FArg_ddtinttest) ? 0 : 1;
	if (state != 0 || Level->maptime < 5) return;
	state = 1;
	bool ok = true;
	int sets = 0;
	std::error_code ec;
	double bfgUzi = 0;
	for (const auto &d : std::filesystem::directory_iterator(Args->CheckValue(FArg_ddtinttest), ec))
		if (d.is_directory()) { ok &= std::filesystem::exists(d.path() / "gun.txt") ? RunGun(d.path(), bfgUzi) : RunSet(d.path()); sets++; }
	if (bfgUzi > 0) DD_DebugPrintf("DDTINT BFG 9000 + Storm Uzi, all 8 materials: worker %.1f ms\n", bfgUzi);
	DD_DebugPrintf("DDTINT %s (%d sets)\n", ok && sets ? "PASS" : "FAIL", sets);
	AddCommandString("wait 5; quit");	// C_DoCommand does not know "wait" (the run never quit)
}
