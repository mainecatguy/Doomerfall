// [Doomerfall] Test only: -ddflashtime <guns> times drawing guns in hand as the game does (dd_tint.cpp's sets), with
// nothing of the gun in memory, and logs "DDTIME ..." lines, then quits.
//
// guns: "all" (every gun that takes the ammo flashes) times each gun once in the Daedric metal: equipping with
// Adamantium loaded, nothing in memory or on disk ("cold"), then a reload to Daedric ammo ("reload": the Adamantium
// set's prepared frames and layers still in memory, as after a real equip). A comma list of gun classes times those in
// more detail: in their own look and the Daedric metal, every ammo equipped cold, Adamantium equipped again from the
// disk cache only ("disk"), and the reload from Regular to every other ammo.
//
// Each line: wall (the game thread's wait, reading the sources included), read (reading the sources), worker (all the
// worker's time on the set) and the worker's stages (ddflash::StageNames; metal is inside compose).
// The tint cache folder should be a scratch one (-ddtintcache), since cold runs delete the gun's cache file.
#include <chrono>
#include <cstring>
#include <sstream>
#include <string>
#include <vector>

#include "c_dispatch.h"
#include "dd_flash.h"
#include "dd_tint.h"
#include "dd_tint_core.h"
#include "g_levellocals.h"
#include "info.h"
#include "m_argv.h"
#include "playsim/dd_log.h"

FARG_ADVANCED(ddflashtime, "Doomerfall", "guns", "Ammo flash test only: times drawing these guns (or all) with nothing in memory, then quits.");

namespace
{
const int Daedric = 7 + 2;	// Daggerfall material number (ddtint index + 2)

double Ms(std::chrono::steady_clock::time_point t0) { return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count(); }

// Converts the gun's in-hand set and logs its times. material: Daggerfall's number, or 1 for the gun's own look.
double Time(const std::string &gun, const char *what, int material, int ammo)
{
	for (auto &s : ddflash::stageNs) s = 0;
	int frames = 0;
	const auto t0 = std::chrono::steady_clock::now();
	const double worker = DD_TintTestConvert(gun.c_str(), material, frames, ammo);
	const double wall = Ms(t0);
	if (worker < 0) { DD_DebugPrintf("DDTIME %s: cannot convert\n", gun.c_str()); return -1; }
	std::string stages;
	for (int i = 0; i < ddflash::NSTAGE; i++) stages += FStringf(" %s=%.1f", ddflash::StageNames[i], ddflash::stageNs[i] / 1e6).GetChars();
	DD_DebugPrintf("DDTIME %s %s %s %s frames=%d wall=%.1f read=%.1f worker=%.1f%s\n", gun.c_str(), what,
		material >= 2 ? ddtint::Names[material - 2] : "Own", ddflash::AmmoNames[ammo], frames, wall,
		DD_TintTestReadMs(gun.c_str(), material, ammo), worker, stages.c_str());
	return wall;
}

void Sweep(const std::string &gun)
{
	DD_TintTestForget(gun.c_str(), false);
	Time(gun, "cold", Daedric, ddflash::Adamantium);
	Time(gun, "reload", Daedric, ddflash::Daedric);
	DD_TintTestForget(gun.c_str(), false);
}

void Detail(const std::string &gun)
{
	for (int material : {1, Daedric})
	{
		for (int a = 0; a < ddflash::NAMMO; a++)
		{
			DD_TintTestForget(gun.c_str(), false);
			Time(gun, "cold", material, a);
		}
		DD_TintTestForget(gun.c_str(), true);
		Time(gun, "disk", material, ddflash::Adamantium);
		for (int a = 1; a < ddflash::NAMMO; a++)
		{
			DD_TintTestForget(gun.c_str(), true);
			Time(gun, "equip", material, ddflash::Regular);
			Time(gun, "reload", material, a);
		}
		DD_TintTestForget(gun.c_str(), false);
	}
}
}

// From DD_FlashTestTick, every tic. Does nothing without -ddflashtime.
void DD_FlashTimeTick(FLevelLocals *Level)
{
	static bool done;
	const char *arg = Args->CheckValue(FArg_ddflashtime);
	if (done || !arg || Level->maptime < 5) return;
	done = true;
	const auto t0 = std::chrono::steady_clock::now();
	if (!strcmp(arg, "all"))
	{
		int guns = 0;
		for (PClassActor *cls : PClassActor::AllActorClasses)
			if (DD_TintTestTakesFlashes(cls->TypeName.GetChars())) { Sweep(cls->TypeName.GetChars()); guns++; }
		DD_DebugPrintf("DDTIME swept %d guns\n", guns);
	}
	else
	{
		std::stringstream list(arg);
		std::string gun;
		while (std::getline(list, gun, ',')) if (!gun.empty()) Detail(gun);
	}
	DD_DebugPrintf("DDTIME DONE in %.0f s\n", Ms(t0) / 1000);
	AddCommandString("wait 5; quit");
}
