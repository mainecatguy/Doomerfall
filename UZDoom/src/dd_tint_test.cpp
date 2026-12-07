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

// From DDTreadmill_Tick, every tic. Does nothing without -ddtinttest.
void DD_TintTestTick(FLevelLocals *Level)
{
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
	for (const auto &d : std::filesystem::directory_iterator(Args->CheckValue(FArg_ddtinttest), ec))
		if (d.is_directory()) { ok &= RunSet(d.path()); sets++; }
	DD_DebugPrintf("DDTINT %s (%d sets)\n", ok && sets ? "PASS" : "FAIL", sets);
	C_DoCommand("wait 5; quit");
}
