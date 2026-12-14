// [Doomerfall] Test only: -ddflashtime <guns> times drawing guns in hand as the game does (dd_tint.cpp's sets), with
// nothing of the gun in memory, and logs "DDTIME ..." lines, then quits.
//
// guns: "all" (every gun that takes the ammo flashes) times each gun once in the Daedric metal: equipping with
// Adamantium loaded, nothing in memory or on disk ("cold"), again with nothing in memory but the disk cache ("disk"),
// then a reload to Daedric ammo ("reload": the Adamantium
// set's prepared frames and layers still in memory, as after a real equip). A comma list of gun classes times those in
// more detail: in their own look and the Daedric metal, every ammo equipped cold, Adamantium equipped again from the
// disk cache only ("disk"), the reload from Regular to every other ammo, and that ammo's set built again with everything
// of the gun in memory ("memory").
//
// Each line: wall (the game thread's wait), read (wall - worker: reading the sources on the game thread, plus handing
// over), worker (all the worker's time on the set), and how the worker's time divides: tint (the normal frames' material
// tint and copies), layers (splitting the firing frames into layers, decompose.py: pick and split) and draw (the ammo's
// flash and the gun in its metal, ammo_fx.apply and gun_metal.py).
// The tint cache folder should be a scratch one (-ddtintcache), since cold runs delete the gun's cache file. The gun's
// colour table (Set::gc) is kept when a gun is forgotten; it is small next to the rest.
#include <chrono>
#include <cstring>
#include <filesystem>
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

namespace ddflash	// the stage clocks dd_tint.cpp starts (dd_flash.h)
{
std::atomic<int64_t> stageNs[NSTAGE];
static int64_t NowNs() { return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
StageClock::StageClock(Stage s) : stage(s), t0(NowNs()) {}
StageClock::~StageClock() { stageNs[stage] += NowNs() - t0; }
}

const char *DD_TintTestCacheDir();	// dd_tint_test.cpp (-ddtintcache)
void DD_TintTestMemory(size_t &pictures, size_t &kept);	// dd_tint.cpp

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <psapi.h>
#pragma comment(lib, "psapi.lib")
#endif

namespace
{
// "mem: ..." for a DDTIME line: the gun drawing's own counts (finished pictures in sets; kept layers and analysis; cache
// files on disk, all guns) and the process's private memory, in MB.
std::string Memory()
{
	size_t pictures, kept, files = 0;
	DD_TintTestMemory(pictures, kept);
	std::error_code ec;	// the cache files on disk: what the game holds of them in memory
	if (DD_TintTestCacheDir())
		for (const auto &f : std::filesystem::directory_iterator(DD_TintTestCacheDir(), ec)) files += f.is_regular_file() ? size_t(f.file_size()) : 0;
	double priv = 0;
#ifdef _WIN32
	PROCESS_MEMORY_COUNTERS_EX pmc{};
	if (GetProcessMemoryInfo(GetCurrentProcess(), (PROCESS_MEMORY_COUNTERS *)&pmc, sizeof pmc)) priv = pmc.PrivateUsage / 1048576.0;
#endif
	char s[160];
	snprintf(s, sizeof s, "pictures=%.1fMB kept=%.1fMB files=%.1fMB private=%.0fMB", pictures / 1048576.0, kept / 1048576.0, files / 1048576.0, priv);
	return s;
}

const int Daedric = 7 + 2;	// Daggerfall material number (ddtint index + 2)

double Ms(std::chrono::steady_clock::time_point t0) { return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count(); }

// Forgets the gun: its sets, prepared frames and layers, and unless keepFile its tint cache file.
void Forget(const std::string &gun, bool keepFile)
{
	if (!DD_TintTestTakesFlashes(gun.c_str())) return;	// not a gun with flashes (or no such class): Time logs it
	DD_TintTestForget(gun.c_str());
	std::error_code ec;
	if (!keepFile && DD_TintTestCacheDir()) for (const char *ext : {".ddtc", ".ddfl"}) std::filesystem::remove(std::filesystem::path(DD_TintTestCacheDir()) / (gun + ext), ec);
}

// Converts the gun's in-hand set and logs its times. material: Daggerfall's number, or 1 for the gun's own look.
double Time(const std::string &gun, const char *what, int material, int ammo)
{
	for (auto &s : ddflash::stageNs) s = 0;
	int frames = 0;
	const auto t0 = std::chrono::steady_clock::now();
	const double worker = DD_TintTestConvert(gun.c_str(), material, frames, ammo);
	const double wall = Ms(t0);
	if (worker < 0) { DD_DebugPrintf("DDTIME %s: cannot convert\n", gun.c_str()); return -1; }
	const double flash = ddflash::stageNs[ddflash::StageFlash] / 1e6, layers = ddflash::stageNs[ddflash::StageLayers] / 1e6;
	DD_DebugPrintf("DDTIME %s %s %s %s frames=%d wall=%.1f read=%.1f worker=%.1f tint=%.1f layers=%.1f draw=%.1f %s\n", gun.c_str(), what,
		material >= 2 ? ddtint::Names[material - 2] : "Own", ddflash::AmmoNames[ammo], frames, wall, wall - worker, worker,
		worker - flash, layers, flash - layers, Memory().c_str());
	return wall;
}

// "switch=A,B": as a player who only switches guns, metals and ammo: each gun in every look with every ammo, one after
// another, nothing forgotten. Logs the memory after each, then the most the finished pictures held.
void Switch(const std::vector<std::string> &guns)
{
	size_t most = 0;
	for (int material = 1; material <= Daedric; material++)
		for (int a = 0; a < ddflash::NAMMO; a++)
			for (const std::string &gun : guns)
			{
				Time(gun, "switch", material, a);
				size_t pictures, kept;
				DD_TintTestMemory(pictures, kept);
				most = std::max(most, pictures);
			}
	DD_DebugPrintf("DDTIME switch: pictures at most %.1f MB; now %s\n", most / 1048576.0, Memory().c_str());
}

void Sweep(const std::string &gun)
{
	Forget(gun, false);
	Time(gun, "cold", Daedric, ddflash::Adamantium);
	Forget(gun, true);
	Time(gun, "disk", Daedric, ddflash::Adamantium);
	Time(gun, "reload", Daedric, ddflash::Daedric);
	Forget(gun, false);
}

void Detail(const std::string &gun)
{
	for (int material : {1, Daedric})
	{
		for (int a = 0; a < ddflash::NAMMO; a++)
		{
			Forget(gun, false);
			Time(gun, "cold", material, a);
		}
		Forget(gun, true);
		Time(gun, "disk", material, ddflash::Adamantium);
		for (int a = 1; a < ddflash::NAMMO; a++)
		{
			Forget(gun, true);
			Time(gun, "equip", material, ddflash::Regular);
			Time(gun, "reload", material, a);
			DD_TintTestFree(gun.c_str(), material, a);
			Time(gun, "memory", material, a);
		}
		Forget(gun, false);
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
	else	// "sweep=A,B": those guns as "all" times them; "switch=A,B": Switch; else each listed gun in detail
	{
		const bool sweep = !strncmp(arg, "sweep=", 6), swap = !strncmp(arg, "switch=", 7);
		std::stringstream list(sweep ? arg + 6 : swap ? arg + 7 : arg);
		std::string gun;
		std::vector<std::string> guns;
		while (std::getline(list, gun, ',')) if (!gun.empty()) { if (sweep) Sweep(gun); else if (swap) guns.push_back(gun); else Detail(gun); }
		if (swap) Switch(guns);
	}
	DD_DebugPrintf("DDTIME DONE in %.0f s\n", Ms(t0) / 1000);
	AddCommandString("wait 5; quit");
}
