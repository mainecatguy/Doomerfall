// [Doomerfall] Material tint F14 at run time (goal materialtint 02; design in work/notes/20261206-material-tint-runtime.md).
//
// Where it hooks: the two places the hardware renderer turns an actor's sprite frame into a texture (hw_sprites.cpp for
// world sprites, hw_weapon.cpp for the player's weapon sprites). Each asks DD_Tint*Sprite for the texture to draw. For a
// gun that carries a tinted DoomerfallGunMaterial (on the floor item, or on the player for the gun in hand) the answer is
// a tinted copy, registered with the texture manager like any other texture. Everything else gets its own texture back.
//
// A gun's "set" is every frame its weapon and pickup classes can show, in one material. One background worker thread
// converts sets, frame by frame, in FIFO order: pickup frames first, then the first-person frames. A set is shown only
// whole: a floor item stays hidden until its pickup frames are done, and the weapon sprite waits (blocks the frame) until
// the whole first-person set is done, after moving that set to the front of the queue. Source frames are read on the
// game thread when a set is queued, because UZDoom's file system is not thread safe. Each frame's material-independent
// work is cached per gun (memory and a local cache file, see GunPrep), so only the colouring runs per material.
//
// Memory (gun memory, 2026-12-14: "memory leaks are not acceptable"): everything the gun drawing keeps is counted in one
// total (Held) and kept under MemoryCap together: the sets' pictures, their records and textures, what the graphics card
// holds of them, the guns' analysis and layers, their cache files' contents, and the drawing threads' scratch. Above it,
// the sets not drawn lately are deleted whole (Evict, game thread) and the guns not in use lately are unloaded (PrepFor,
// worker), least recently used first; both come back from the cache files when wanted again.
#include <algorithm>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <cstdio>
#include <deque>
#include <filesystem>
#include <functional>
#include <map>
#include <string>
#include <memory>
#include <mutex>
#include <random>
#include <thread>
#include <tuple>
#include <unordered_map>
#include <vector>

#include "actor.h"
#include "bitmap.h"
#include "d_player.h"
#include "dd_tint.h"
#include "dd_tint_core.h"
#include "dd_flash.h"
#include "filesystem.h"
#include "gametexture.h"
#include "i_specialpaths.h"
#include "p_pspr.h"
#include "r_data/sprites.h"
#include "r_state.h"
#include "texturemanager.h"
#include "textures.h"
#include "v_video.h"
#include "playsim/dd_log.h"
#include "dd_lootrng.h"

bool DD_ItemsAskGunMaterial(uint32_t request, uint64_t id, const char *cls);	// dd_items.cpp
bool DD_TintRawPng(int lump, int w, int h, std::vector<uint8_t> &rgba);		// dd_tint_png.cpp
bool DD_TintPngBytes(const uint8_t *data, size_t n, int w, int h, std::vector<uint8_t> &rgba);	// dd_tint_png.cpp
unsigned DD_TintTestThreads(unsigned usual);	// dd_tint_test.cpp (-ddtintthreads)
const char *DD_TintTestCacheDir();											// dd_tint_test.cpp (-ddtintcache)

namespace
{
// All the gun drawing keeps (Held), before sets and guns are freed. The owner's limit is 500 MB; the rest is room for what
// cannot be freed while it is worked out: the set being drawn, its gun's analysis and the threads' scratch growing (at
// most 113 MB over the cap measured, Storm Uzi in a metal: work/notes/20261214-134426.md).
constexpr size_t MemoryCap = size_t(384) << 20;
constexpr int64_t ShownMs = 1000;				// a set drawn within this long may be on screen: never evicted
constexpr const char *MaterialToken = "DoomerfallGunMaterial";	// Daggerfall material + 1 (DoomerfallGuns.zs)

int64_t NowNs() { return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count(); }

// When the frame being drawn began. The same for the whole frame however long it takes, so a set drawn in it is never
// deleted before the frame is finished, even after a long wait for another gun (WaitSet): its textures are in the draw list.
int64_t NowMs() { return int64_t(screen->FrameTime); }

struct Set;
struct Entry
{
	Set *set = nullptr;
	FGameTexture *src = nullptr;
	bool pickup = false;
	int w = 0, h = 0, cx = 0, cy = 0, cw = 0, ch = 0;	// canvas, and the crop to its opaque box
	int ox = 0, oy = 0;				// the source's sprite offsets (where it sits on the firing-frame canvas)
	Entry *pre = nullptr;			// a firing frame's pre-shot frame (run.firing_pairs), converted from both
	bool keepIn = false;			// a pre-shot or gun-colour frame: its source stays until the set is done
	bool onCanvas = false;			// a firing or pre-shot frame: also read whole, into full
	bool flashOut = false;			// a firing frame redrawn with the loaded ammo's flash: its texture is a whole canvas
	bool keyed = false;				// flashOut frames: key is its Prep's key in the gun's flash file (FlashKey)
	bool cached = false;			// flashOut frames: that Prep is stored, so the frame's source is not read (PlanReads)
	ddtint::Key key;
	std::vector<uint8_t> raw;		// the source's PNG bytes, until the worker decodes them into in and full
	std::vector<uint8_t> in;		// cropped RGBA source, freed once converted
	std::vector<uint8_t> full;		// onCanvas frames: the whole RGBA source, transparent pixels with the PNG's own colour
	std::vector<uint32_t> px;		// the tinted picture, BGRA: only the box below (PlaceBox gives the whole texture)
	int bx = 0, by = 0, bw = 0, bh = 0;	// the box of the texture's non-zero pixels that px holds
	FTextureID id;					// the tinted texture
	std::atomic<bool> done{false};
	std::atomic<bool> onCard{false};	// its texture is on the graphics card (counted in Set::card)
};

struct GunPrep;
struct Set
{
	GunPrep *gun = nullptr;			// the gun's caches (never deleted; unloaded when not in use)
	FString name;
	int mat = 0;					// ddtint index (Daggerfall material - 2), or -1: the gun's own look
	int ammo = -1;					// the loaded ammo whose flash the firing frames show (ddflash::Ammo), or -1: as drawn
	std::vector<Entry *> entries;	// game thread only: a late frame is added while the worker draws others (AddLate)
	std::vector<Entry *> kept;		// the entries with keepIn, flashOut ones among them: fixed once SetFor built the set, so the worker may go through it
	std::unordered_map<int, Entry *> bySource;	// source texture index -> entry
	ddtint::GunOptions opt;			// run.py's choices for this gun
	std::vector<Entry *> gcFrames;	// the normal frames the gun colour table comes from (firing guns only)
	std::unique_ptr<ddtint::GunColours> gc;	// worker only, built at the set's first firing frame
	std::vector<Entry *> unread;	// queued frames whose sources Feed has not read yet
	std::atomic<int> left{0}, pickupLeft{0};
	bool queued = false;			// game thread only: sources read and frames handed to the worker
	bool inHand = false;			// drawn as the gun in hand at least once (for the log)
	int64_t lastDrawMs = 0, queuedNs = 0;
	std::atomic<int64_t> workNs{0}, doneNs{0};
	std::atomic<size_t> bytes{0};	// the pixels its frames hold (the worker adds each batch's)
	std::atomic<size_t> card{0};	// what its frames' textures take on the graphics card
	size_t records = 0;				// its own memory: the set, its entries, their textures, the gun colour table
	// The worker's unfinished rounds of work on it, 1 from each time left leaves 0 until the worker's last use of the set
	// after that round's last frame (its gun's files saved). Two can overlap: a frame added late (AddLate) while the worker
	// ends the round before. Only at 0 may the set be deleted.
	std::atomic<int> rounds{0};
};

// The tinted frame: its pixels are the entry's, and a draw before they exist waits for them.
class DDTintTexture : public FTexture
{
public:
	Entry *e;
	DDTintTexture(Entry *entry, int w, int h) : e(entry) { SetSize(w, h); }
	FBitmap GetBgraBitmap(const PalEntry *, int *) override;
};

std::mutex mtx;
std::condition_variable workCv, doneCv;
std::deque<Entry *> queue;
std::deque<Set *> feeding;	// game thread: queued sets with sources still to read
std::thread worker;
bool started, initOk;
std::map<std::tuple<FName, int, int>, Set *> sets;			// (gun base name, material, ammo) -> set
std::unordered_map<const PClass *, FName> baseOf;				// class -> gun base name
std::atomic<size_t> bytesTotal{0};			// Set::bytes of every set
std::atomic<size_t> recordsTotal{0}, cardTotal{0};	// Set::records, Set::card of every set
std::atomic<size_t> prepBytes{0};				// the guns' analysis and layers (GunPrep::bytes)
std::atomic<size_t> fileBytes{0};				// the cache files' contents in memory (FileCache::held)
std::atomic<size_t> scratchBytes{0};			// the drawing threads' scratch (CountScratch)
size_t Held() { return bytesTotal + recordsTotal + cardTotal + prepBytes + fileBytes + scratchBytes; }
PClassActor *tokenClass;
bool tokenLooked;
int loadedAmmo = -1;	// the ready gun's loaded ammo tier, from Daggerfall (DD_TintLoadedAmmo), or -1

const char *Label(const Set *s) { return s->mat >= 0 ? ddtint::Names[s->mat] : "own look"; }
const char *AmmoLabel(const Set *s) { return s->ammo >= 0 ? ddflash::AmmoNames[s->ammo] : "as drawn"; }
// A frame's texture size: a flashOut frame's is the whole firing-frame canvas.
int TexW(const Entry *e) { return e->flashOut ? ddtint::CanvasW : e->w; }
int TexH(const Entry *e) { return e->flashOut ? ddtint::CanvasH : e->h; }

// A frame's picture on its whole texture (out: TexW x TexH, zero): its box put back in place.
void PlaceBox(const Entry *e, uint32_t *out)
{
	for (int y = 0; y < e->bh; y++) memcpy(out + size_t(e->by + y) * TexW(e) + e->bx, e->px.data() + size_t(y) * e->bw, size_t(e->bw) * 4);
}

// Keeps only the box of a whole picture's non-zero pixels (gun memory, 2026-12-14: whole canvases cost up to 100x the gun).
// whole: TexW x TexH BGRA.
void KeepBox(Entry *e, const std::vector<uint32_t> &whole)
{
	const int W = TexW(e), H = TexH(e);
	int y0 = H, y1 = -1, x0 = W, x1 = -1;
	for (int y = 0; y < H; y++)
		for (int x = 0; x < W; x++)
			if (whole[size_t(y) * W + x]) { y0 = std::min(y0, y); y1 = std::max(y1, y); x0 = std::min(x0, x); x1 = std::max(x1, x); }
	std::vector<uint32_t>().swap(e->px);
	e->bx = e->by = e->bw = e->bh = 0;
	if (y1 < 0) return;
	e->bx = x0; e->by = y0; e->bw = x1 + 1 - x0; e->bh = y1 + 1 - y0;
	e->px.resize(size_t(e->bw) * e->bh);
	for (int y = 0; y < e->bh; y++) memcpy(&e->px[size_t(y) * e->bw], &whole[size_t(y0 + y) * W + x0], size_t(e->bw) * 4);
}

// A whole source placed on the firing-frame canvas (offset point at CanvasX, CanvasY), as the Python reference does
// (drla.on_canvas): the sprite's transparent pixels keep their colour, which the method reads.
void PlaceOnCanvas(const Entry *e, std::vector<uint8_t> &c)
{
	c.assign(size_t(ddtint::CanvasW) * ddtint::CanvasH * 4, 0);
	const int x0 = ddtint::CanvasX - e->ox, y0 = ddtint::CanvasY - e->oy;
	for (int y = 0; y < e->h; y++)
		for (int x = 0; x < e->w; x++)
		{
			const int cx = x0 + x, cy = y0 + y;
			if (cx >= 0 && cy >= 0 && cx < ddtint::CanvasW && cy < ddtint::CanvasH) memcpy(&c[(size_t(cy) * ddtint::CanvasW + cx) * 4], &e->full[(size_t(y) * e->w + x) * 4], 4);
		}
}

// The material-independent part of each frame (materialtint 07), per gun, worker thread only. A frame's analysis and
// alignment are kept in a file per gun in the local cache folder (cacheDir), so a gun seen before skips them; the file
// is thrown away whole when the gun drawing code differs (VersionKey), and each entry is keyed by a hash of its pixels.
// Prepared frames stay in memory, keyed by a hash of their input, so the gun's other materials only colour; above
// MemoryCap the least recently used guns not in use are unloaded (PrepFor).
constexpr uint32_t StaleDays = 30;	// an entry no session has used for this long is left out when its file is next saved
std::string cacheDir;	// set in Start (game thread); empty: no file cache
uint32_t Today() { return uint32_t(std::chrono::duration_cast<std::chrono::hours>(std::chrono::system_clock::now().time_since_epoch()).count() / 24); }
// A cache file: the version key, then per entry its head (key, length, the day it was last used), a check, and its bytes.
// The check is HashBytes over the head and the bytes, so every stored byte is covered: a damaged entry is noticed when
// the file is loaded and left out, so it is worked out again as if it were missing, and the file is saved without it.
// Each save writes a temporary file of its own and renames it over the file, so games sharing the folder never mix
// their writes; the last save wins.
struct FileCache : ddtint::Cache
{
	struct KH { size_t operator()(const ddtint::Key &k) const { return size_t(k.a ^ k.b); } };
	struct Head { ddtint::Key k; uint32_t n, day; };
	static_assert(sizeof(Head) == 24, "Head is stored as is");
	struct Value { std::vector<uint8_t> v; uint32_t day; };
	std::unordered_map<ddtint::Key, Value, KH> m;
	std::string path; bool dirty = false;
	size_t held = 0;	// the entries' bytes, also counted in fileBytes (a copy made to save from is not counted)
	ddtint::Key version = ddtint::VersionKey();	// a file written under another version is discarded whole
	static ddtint::Key Check(const Head &h, const uint8_t *v) { return ddtint::HashBytes(v, h.n, ddtint::HashBytes(&h, sizeof h, ddtint::Key{})); }
	bool Has(const ddtint::Key &k) const { return m.count(k) != 0; }
	bool Get(const ddtint::Key &k, std::vector<uint8_t> &v) override { auto it = m.find(k); if (it == m.end()) return false; it->second.day = Today(); v = it->second.v; return true; }
	void Put(const ddtint::Key &k, std::vector<uint8_t> &&v) override { Drop(k); Count(v.size()); m[k] = {std::move(v), Today()}; dirty = true; }
	void Count(size_t n) { held += n; fileBytes += n; }
	void Drop(const ddtint::Key &k) { auto it = m.find(k); if (it == m.end()) return; held -= it->second.v.size(); fileBytes -= it->second.v.size(); m.erase(it); }
	void Clear() { fileBytes -= held; held = 0; decltype(m)().swap(m); dirty = false; }	// after saving: frees the contents
	void Load()
	{
		FILE *f = path.empty() ? nullptr : fopen(path.c_str(), "rb");
		if (!f) return;
		const auto t0 = std::chrono::steady_clock::now();
		ddtint::Key ver; size_t bytes = 0; int damaged = 0;
		if (fread(&ver, sizeof ver, 1, f) == 1 && ver == version)
			for (;;)
			{
				Head h; ddtint::Key c;
				const size_t got = fread(&h, 1, sizeof h, f);
				if (got == 0 && feof(f)) break;	// the end
				std::vector<uint8_t> v;
				if (got != sizeof h || h.n >= (64u << 20) || fread(&c, sizeof c, 1, f) != 1 || (v.resize(h.n), h.n && fread(v.data(), h.n, 1, f) != 1))
				{
					damaged++; break;	// cut short, or a length no entry has: the rest cannot be found
				}
				if (!(Check(h, v.data()) == c)) { damaged++; continue; }
				bytes += h.n;
				Drop(h.k); Count(h.n);
				m[h.k] = {std::move(v), h.day};
			}
		fclose(f);
		if (damaged) dirty = true;	// saved again without the damaged entries
		DD_DebugPrintf("tint: loaded %s: %d entries, %zu kB, read and checked in %.2f ms, %d damaged left out\n", path.c_str(), int(m.size()),
			bytes >> 10, std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count(), damaged);
	}
	void Save()
	{
		if (!dirty || path.empty()) return;
		dirty = false;
		// This game's own temporary name: a random start per process, counted up per save.
		static std::atomic<uint64_t> saves{(uint64_t(std::random_device{}()) << 32) ^ uint64_t(std::chrono::steady_clock::now().time_since_epoch().count())};
		char own[32]; snprintf(own, sizeof own, ".%016llx.tmp", (unsigned long long)saves++);
		const std::string tmp = path + own;
		FILE *f = fopen(tmp.c_str(), "wb");
		if (!f) return;
		const uint32_t today = Today();
		bool ok = fwrite(&version, sizeof version, 1, f) == 1;
		for (auto &kv : m)
		{
			if (today > kv.second.day + StaleDays) continue;	// not used for a month: a changed sprite's old entry, most likely
			const Head h{kv.first, uint32_t(kv.second.v.size()), kv.second.day};
			const ddtint::Key c = Check(h, kv.second.v.data());
			ok = ok && fwrite(&h, sizeof h, 1, f) == 1 && fwrite(&c, sizeof c, 1, f) == 1 && (!h.n || fwrite(kv.second.v.data(), h.n, 1, f) == 1);
		}
		ok = fclose(f) == 0 && ok;
		std::error_code ec;
		if (ok) std::filesystem::rename(tmp, path, ec);
		if (!ok || ec) { std::filesystem::remove(tmp, ec); DD_DebugPrintf("tint: could not write %s\n", path.c_str()); }
	}
};
// The frames of one set are converted on several threads at once (Work), so a gun's caches are shared: prepMtx guards the
// maps below (their structure, and the byte counts) and the flash file; a frame's analysis cache file is reached through
// Shared, which locks.
std::mutex prepMtx;
ddtint::Key FlashVersion();
// Everything kept for one gun, whatever its look: one per gun used this session (a small record), its contents freed by
// Unload when the gun is not in use and the total is over the cap.
struct GunPrep
{
	std::string name;
	bool loaded = false, flashLoaded = false;	// file and flashFile hold the files' contents
	std::atomic<int> inFlight{0};	// its sets queued and not finished: their plans read the flash file, so it stays
	FileCache flashFile;			// <gun>.ddfl, the firing frames' Preps (see LoadFlashFile)
	FileCache file;					// <gun>.ddtc, the frames' analysis
	struct Shared : ddtint::Cache
	{
		FileCache &f; std::mutex m;
		explicit Shared(FileCache &file) : f(file) {}
		bool Get(const ddtint::Key &k, std::vector<uint8_t> &v) override { std::lock_guard<std::mutex> l(m); return f.Get(k, v); }
		void Put(const ddtint::Key &k, std::vector<uint8_t> &&v) override { std::lock_guard<std::mutex> l(m); f.Put(k, std::move(v)); }
	} shared{file};
	std::unordered_map<ddtint::Key, ddtint::PreparedPtr, FileCache::KH> frames;
	std::unordered_map<const FGameTexture *, std::unique_ptr<ddflash::Packed>> flash;	// firing frame -> its Prep, layers cropped
	size_t bytes = 0; int64_t used = 0;	// frames' and flash's bytes (in prepBytes); the last PrepFor
	void Unload()	// under prepMtx, nothing of the gun in use: saved first, so nothing worked out is lost
	{
		file.Save(); flashFile.Save();
		file.Clear(); flashFile.Clear();
		loaded = flashLoaded = false;
		prepBytes -= bytes; bytes = 0;
		decltype(frames)().swap(frames); decltype(flash)().swap(flash);
	}
};
std::map<std::string, std::unique_ptr<GunPrep>> preps;	// under prepMtx

GunPrep *GunFor(const char *name)	// any thread
{
	std::lock_guard<std::mutex> lock(prepMtx);
	auto &g = preps[name];
	if (!g) { g = std::make_unique<GunPrep>(); g->name = name; }
	return g.get();
}

// Each gun's firing-frame Preps (ddflash::Prep in WritePrep's form, a few hundred kB each), kept in memory and in
// <gun>.ddfl beside the tint cache, so a firing frame's layers, metal mask and lookups are worked out once, ever. Keyed by
// FlashKey, which hashes the frame's sprite file and those of its pre-shot and normal frames, so a changed sprite misses;
// a file from other gun drawing code is discarded whole. The game thread loads a gun's file when an ammo set is queued
// (LoadFlashFile); the worker adds to it and saves it. GunPrep::flashFile, under prepMtx.
ddtint::Key FlashVersion()	// the Prep's own code, and the planning here that picks a firing frame's pre-shot and candidate frames
{
	static const char stamp[] = "dd_tint flash plan 2";	// PrepVersion covers this file's code (DD_GUNDRAW_SOURCES)
	static const ddtint::Key k = ddtint::HashBytes(stamp, sizeof stamp, ddflash::PrepVersion());
	return k;
}

// Deletes the cache files this game cannot read (written by other gun drawing code, or not cache files at all) and
// temporary files a day old (left by a game that stopped while saving). Run by the worker before its first set, so no
// save of this game races it. Another game on the same folder with other code has its files deleted here and writes
// them again; nothing is mixed.
void CleanCacheDir()
{
	if (cacheDir.empty()) return;
	int gone = 0, kept = 0;
	try
	{
		const auto now = std::filesystem::file_time_type::clock::now();
		for (const auto &f : std::filesystem::directory_iterator(cacheDir))
		{
			std::error_code ec;
			const std::string ext = f.path().extension().string(), path = cacheDir + "/" + f.path().filename().string();
			bool drop = false;
			if (ext == ".tmp") drop = now - f.last_write_time(ec) > std::chrono::hours(24) && !ec;
			else if (ext == ".ddtc" || ext == ".ddfl")
			{
				ddtint::Key have{};
				if (FILE *h = fopen(path.c_str(), "rb"))
				{
					drop = fread(&have, sizeof have, 1, h) != 1 || !(have == (ext == ".ddtc" ? ddtint::VersionKey() : FlashVersion()));
					fclose(h);
				}
				kept += !drop;
			}
			if (drop && std::filesystem::remove(f.path(), ec)) gone++;
		}
	}
	catch (const std::exception &) {}	// a folder that cannot be listed: nothing to clean
	DD_DebugPrintf("tint: cache folder %s: %d files kept, %d old ones deleted\n", cacheDir.c_str(), kept, gone);
}

// A frame's fingerprint: its sprite file's bytes, size and offsets, hashed without decoding the picture (game thread).
// None for a frame not drawn from one file (a TEXTURES composite).
std::unordered_map<const FGameTexture *, std::pair<bool, ddtint::Key>> prints;
bool Print(const Entry *e, ddtint::Key &k)
{
	auto it = prints.find(e->src);
	if (it == prints.end())
	{
		std::pair<bool, ddtint::Key> p{false, {}};
		if (const int lump = e->src->GetSourceLump(); lump >= 0)
		{
			const auto data = fileSystem.ReadFile(lump);
			const int where[4] = {int(e->src->GetTexelWidth()), int(e->src->GetTexelHeight()), e->src->GetTexelLeftOffset(0), e->src->GetTexelTopOffset(0)};
			p = {true, ddtint::HashBytes(data.data(), data.size(), ddtint::HashBytes(where, sizeof where, ddtint::Key{}))};
		}
		it = prints.emplace(e->src, p).first;
	}
	k = it->second.second;
	return it->second.first;
}

// The gun's caches for the worker, its analysis file loaded; above the cap, the guns not in use are unloaded, least
// recently used first. Worker (and its helpers, for the set's own gun).
GunPrep &PrepFor(Set *s)
{
	std::lock_guard<std::mutex> lock(prepMtx);
	static int64_t clock;
	GunPrep &g = *s->gun;
	if (!g.loaded)
	{
		g.loaded = true;
		if (!cacheDir.empty()) g.file.path = cacheDir + "/" + g.name + ".ddtc";
		g.file.Load();
	}
	g.used = ++clock;
	while (Held() > MemoryCap)
	{
		GunPrep *old = nullptr;
		for (auto &kv : preps)
		{
			GunPrep *o = kv.second.get();
			if (o != &g && o->inFlight == 0 && (o->bytes || o->file.held || o->flashFile.held) && (!old || o->used < old->used)) old = o;
		}
		if (!old) break;
		old->Unload();
	}
	return g;
}

// Loads the gun's flash file if it is not in memory (game thread, while one of the gun's sets is in flight, so the worker
// does not unload it). Read outside prepMtx, so the worker is not held up meanwhile.
void LoadFlashFile(GunPrep &g)
{
	{
		std::lock_guard<std::mutex> lock(prepMtx);
		if (g.flashLoaded) return;
	}
	FileCache f;
	f.version = FlashVersion();
	if (!cacheDir.empty()) f.path = cacheDir + "/" + g.name + ".ddfl";
	f.Load();
	std::lock_guard<std::mutex> lock(prepMtx);
	g.flashFile = std::move(f);
	g.flashLoaded = true;
}

// The prepared frame for this entry's source (and pre-shot source), made on first use. Keyed by the source textures,
// which every set of the gun shares; the file cache below it is keyed by the pixels themselves.
const ddtint::Prepared &Prepared(Entry *e, const uint8_t *in, const uint8_t *P, int w, int h)
{
	Set *s = e->set;
	GunPrep &g = PrepFor(s);
	const ddtint::Key key{uint64_t(uintptr_t(e->src)), uint64_t(uintptr_t(P && e->pre ? e->pre->src : nullptr))};
	{
		std::lock_guard<std::mutex> lock(prepMtx);
		if (auto it = g.frames.find(key); it != g.frames.end() && it->second) return *it->second;
	}
	ddtint::PreparedPtr made = ddtint::PrepareFrame(in, P, w, h, P ? s->gc.get() : nullptr, s->opt, &g.shared);
	std::lock_guard<std::mutex> lock(prepMtx);
	auto &p = g.frames[key];	// node-based: the reference stays valid while other threads add frames
	if (!p)
	{
		p = std::move(made);
		const size_t b = ddtint::PreparedBytes(*p);
		g.bytes += b; prepBytes += b;
	}
	return *p;
}

void BuildGunColours(Set *s)
{
	static std::mutex m;
	std::lock_guard<std::mutex> lock(m);
	if (s->gc) return;
	s->gc = std::make_unique<ddtint::GunColours>();
	for (Entry *g : s->gcFrames) s->gc->Add(g->in.data(), g->cw, g->ch);
}

// The normal frames a firing frame may be split against (decompose.decompose_gun): those of its own sprite set (the
// same four letters), or all of them when it has none.
std::vector<Entry *> PreCandidates(const Set *s, const Entry *firing)
{
	std::vector<Entry *> same;
	for (Entry *n : s->gcFrames) if (!strnicmp(n->src->GetName().GetChars(), firing->src->GetName().GetChars(), 4)) same.push_back(n);
	return same.empty() ? s->gcFrames : same;
}

// The key of a firing frame's Prep in its gun's flash file: everything the Prep is worked out from (the frame, its planned
// pre-shot frame, and the normal frames that give the candidates and the gun colour table, in order). Game thread.
bool FlashKey(const Set *s, const Entry *e, ddtint::Key &key)
{
	key = ddtint::HashBytes(s->name.GetChars(), s->name.Len(), FlashVersion());
	const FString frame = e->src->GetName();
	key = ddtint::HashBytes(frame.GetChars(), frame.Len(), key);
	std::vector<const Entry *> from{e, e->pre};
	from.insert(from.end(), s->gcFrames.begin(), s->gcFrames.end());
	for (const Entry *f : from)
	{
		ddtint::Key k;
		if (!f || !Print(f, k)) return false;
		key = ddtint::HashBytes(&k, sizeof k, key);
	}
	return true;
}

// A texture's name in capitals, on any thread. Not FString::MakeUpper: it goes through MakeUTF8's one shared buffer, so
// two workers naming frames at once could read each other's letters (gunflash 04: JOTDD0 lost its swap now and then).
std::string UpperName(const FGameTexture *t)
{
	std::string s = t->GetName().GetChars();
	for (char &c : s) if (c >= 'a' && c <= 'z') c = char(c - 'a' + 'A');
	return s;
}

// Works out a firing frame's layers (decompose.decompose_gun: the frame split against the candidate normal frame that
// matches it best, or else its planned pre-shot frame) and the rest of its Prep, from the sources read whole.
ddflash::Prep MakeFlashPrep(Set *s, Entry *e)
{
	BuildGunColours(s);
	std::vector<uint8_t> F, P;
	PlaceOnCanvas(e, F);
	const std::string name = UpperName(e->src);
	const std::vector<Entry *> same = PreCandidates(s, e);
	std::vector<std::vector<uint8_t>> canvases(same.size());
	std::vector<const uint8_t *> candidates;
	for (size_t i = 0; i < same.size(); i++) { PlaceOnCanvas(same[i], canvases[i]); candidates.push_back(canvases[i].data()); }
	ddflash::Pick pick = ddflash::PickPre(F.data(), candidates);
	if (pick.index >= 0) P.swap(canvases[pick.index]);
	else { PlaceOnCanvas(e->pre, P); ddflash::AlignWhole(F.data(), P.data(), pick.sy, pick.sx); }
	return ddflash::MakePrep(ddflash::Decompose(F.data(), P.data(), pick.sy, pick.sx, *s->gc, name.c_str(), ddflash::IsHaloGun(s->name.GetChars())), s->name.GetChars());
}

// A firing frame's Prep, shared by every set of the gun: from memory, else from the gun's flash file, else worked out and
// stored there. Kept with its layers cropped (ddflash::Packed); FlashFrame unpacks it.
const ddflash::Packed &FlashPrep(Set *s, Entry *e)
{
	const ddflash::StageClock clock(ddflash::StageLayers);
	GunPrep &g = PrepFor(s);
	{
		std::lock_guard<std::mutex> lock(prepMtx);
		if (auto it = g.flash.find(e->src); it != g.flash.end() && it->second) return *it->second;
	}
	auto p = std::make_unique<ddflash::Prep>();	// worked out here, then kept unless another thread kept the same frame's first
	std::vector<uint8_t> bytes;
	bool have = false;
	if (e->keyed)
	{
		std::lock_guard<std::mutex> lock(prepMtx);
		have = g.flashFile.Get(e->key, bytes);
	}
	if (have && !ddflash::ReadPrep(bytes.data(), bytes.size(), *p)) have = false;
	if (!have && e->full.empty())
	{
		// Stored, so its source was not read, yet unreadable though its check passed: only a fault in the code that wrote it
		// can do that (a damaged entry is left out when the file is loaded, and worked out as missing). This set shows the
		// frame empty; it is not kept, and the entry is dropped from the file, so the next set of the gun and the next
		// session read the sources and work it out.
		DD_DebugPrintf("tint: stored flash layers of %s unreadable, dropped; empty in this set\n", e->src->GetName().GetChars());
		ddflash::Decomp none;
		none.gun.assign(size_t(ddtint::CanvasW) * ddtint::CanvasH * 4, 0); none.flash = none.halo = none.gun;
		none.light.assign(size_t(ddtint::CanvasW) * ddtint::CanvasH, 0); none.change.assign(none.light.size() * 3, 0.0);
		thread_local ddflash::Packed empty;
		empty = ddflash::Pack(ddflash::MakePrep(std::move(none), s->name.GetChars()));
		std::lock_guard<std::mutex> lock(prepMtx);
		g.flashFile.Drop(e->key); g.flashFile.dirty = true;
		return empty;
	}
	else if (!have)
	{
		*p = MakeFlashPrep(s, e);
		if (e->keyed)
		{
			ddflash::WritePrep(*p, bytes);
			std::lock_guard<std::mutex> lock(prepMtx);
			g.flashFile.Put(e->key, std::move(bytes));
		}
	}
	auto packed = std::make_unique<ddflash::Packed>(ddflash::Pack(std::move(*p)));
	const size_t b = packed->Bytes();
	std::lock_guard<std::mutex> lock(prepMtx);
	auto &kept = g.flash[e->src];
	if (!kept) { kept = std::move(packed); g.bytes += b; prepBytes += b; }
	return *kept;
}

// Saves the gun's analysis file if it was added to (worker; written from a copy, outside the lock other sets of the gun
// use for it while converting).
void SaveAnalysisFile(Set *s)
{
	GunPrep &g = PrepFor(s);
	FileCache copy;
	{
		std::lock_guard<std::mutex> lock(g.shared.m);
		if (!g.file.dirty) return;
		g.file.dirty = false;
		copy = g.file;
	}
	copy.dirty = true;
	copy.Save();
}

// Saves the gun's flash file if the worker added to it (worker; written from a copy, outside the lock).
void SaveFlashFile(const Set *s)
{
	FileCache copy;
	{
		std::lock_guard<std::mutex> lock(prepMtx);
		if (!s->gun->flashFile.dirty) return;
		s->gun->flashFile.dirty = false;
		copy = s->gun->flashFile;
	}
	copy.dirty = true;
	copy.Save();
}

// The canvases each drawing thread keeps from frame to frame (gunflash 04), with ddflash's own. Freed when the drawing has
// been idle for IdleFreeMs (FreeScratch): about 8 MB a thread, so 14 threads would otherwise keep over 100 MB for good.
struct ThreadScratch
{
	ddflash::Prep prep;							// FlashFrame: the frame's layers, unpacked
	ddflash::Shot shot;							// FlashFrame: the ammo's flash
	std::vector<uint8_t> drawn, F, P, R, out;	// FlashFrame's frame; Convert's canvases; ConvertOne's crop
	size_t counted = 0;							// this thread's share of scratchBytes
	size_t Bytes() const
	{
		size_t n = ddflash::PrepBytes(prep) + shot.flash.capacity() + shot.halo.capacity() + shot.change.capacity() * sizeof(double);
		for (const auto *v : {&drawn, &F, &P, &R, &out}) n += v->capacity();
		return n;
	}
};
thread_local ThreadScratch mine;
constexpr int IdleFreeMs = 2000;
// Counts what this thread's scratch holds now (with ddflash's and ddtint's own) in the total.
void CountScratch()
{
	const size_t now = mine.Bytes() + ddflash::ScratchBytes() + ddtint::ScratchBytes();
	scratchBytes += now - mine.counted;	// unsigned: a smaller scratch wraps round to a subtraction
	mine.counted = now;
}

// A firing frame of a shell or bullet gun (ammo_fx.draw): the loaded ammo's flash, on the gun in the set's metal or its own look.
void FlashFrame(Entry *e)
{
	const ddflash::StageClock clock(ddflash::StageFlash);
	Set *s = e->set;
	int down = 0;
	const char *swap = s->ammo == ddflash::Regular ? nullptr : ddflash::SwapFrame(UpperName(e->src).c_str(), down);
	Entry *drawn = e;
	if (swap) for (Entry *o : s->kept) if (o->flashOut && !o->src->GetName().CompareNoCase(swap)) drawn = o;
	if (drawn == e) swap = nullptr;
	ddflash::Prep &p = mine.prep;
	ddflash::Unpack(FlashPrep(s, drawn), p);
	std::vector<uint8_t> &R = mine.drawn;
	ddflash::Shot &shot = mine.shot;
	R.resize(size_t(ddtint::CanvasW) * ddtint::CanvasH * 4);
	ddflash::ApplyAmmo(p, s->ammo, s->name.GetChars(), shot);
	ddflash::Compose(p, shot, s->mat, &PrepFor(s).shared, R.data());
	if (swap) ddflash::SwapShift(p.d, down, R.data());
	// px keeps the box of the frame's non-zero pixels, within the frame's rows (outside them R is empty; a swapped frame
	// moves down: all rows). The texture is still the whole canvas: PlaceBox puts the box back when it is uploaded.
	const int from = swap ? 0 : p.r0, to = swap ? ddtint::CanvasH : p.r1;
	int y0 = ddtint::CanvasH, y1 = -1, x0 = ddtint::CanvasW, x1 = -1;
	for (int y = from; y < to; y++)
		for (int x = 0; x < ddtint::CanvasW; x++)
		{
			uint32_t v; memcpy(&v, &R[(size_t(y) * ddtint::CanvasW + x) * 4], 4);
			if (v) { y0 = std::min(y0, y); y1 = std::max(y1, y); x0 = std::min(x0, x); x1 = std::max(x1, x); }
		}
	if (y1 < 0) return;	// nothing drawn: an empty box
	e->bx = x0; e->by = y0; e->bw = x1 + 1 - x0; e->bh = y1 + 1 - y0;
	e->px.resize(size_t(e->bw) * e->bh);
	for (int y = 0; y < e->bh; y++)
		for (int x = 0; x < e->bw; x++)
		{
			const uint8_t *c = &R[(size_t(y0 + y) * ddtint::CanvasW + x0 + x) * 4];
			e->px[size_t(y) * e->bw + x] = uint32_t(c[3]) << 24 | uint32_t(c[0]) << 16 | uint32_t(c[1]) << 8 | c[2];
		}
}

// Converts one frame on the worker (not a flash frame): a firing frame on the canvas with its pre-shot frame, any other
// frame on its crop.
void Convert(Entry *e, std::vector<uint8_t> &out)
{
	Set *s = e->set;
	if (s->mat < 0)	// the gun's own look: only its firing frames change
	{
		for (int y = 0; y < e->ch; y++)
		{
			const uint8_t *p = e->in.data() + size_t(y) * e->cw * 4;
			uint32_t *d = e->px.data() + size_t(e->cy + y) * e->w + e->cx;
			for (int x = 0; x < e->cw; x++, p += 4) d[x] = uint32_t(p[3]) << 24 | uint32_t(p[0]) << 16 | uint32_t(p[1]) << 8 | p[2];
		}
		return;
	}
	if (e->pre && !e->pre->full.empty() && !e->full.empty() && s->opt.conv != ddtint::GunOptions::NanoOnly)
	{
		BuildGunColours(s);
		std::vector<uint8_t> &F = mine.F, &P = mine.P, &R = mine.R;
		PlaceOnCanvas(e, F);
		PlaceOnCanvas(e->pre, P);
		R.resize(F.size());
		ddtint::TintPrepared(Prepared(e, F.data(), P.data(), ddtint::CanvasW, ddtint::CanvasH), F.data(), s->mat, R.data());
		const int x0 = ddtint::CanvasX - e->ox, y0 = ddtint::CanvasY - e->oy;	// back to the texture's own canvas
		for (int y = 0; y < e->h; y++)
			for (int x = 0; x < e->w; x++)
			{
				const int cx = x0 + x, cy = y0 + y;
				if (cx < 0 || cy < 0 || cx >= ddtint::CanvasW || cy >= ddtint::CanvasH) continue;
				const uint8_t *p = &R[(size_t(cy) * ddtint::CanvasW + cx) * 4];
				e->px[size_t(y) * e->w + x] = uint32_t(p[3]) << 24 | uint32_t(p[0]) << 16 | uint32_t(p[1]) << 8 | p[2];
			}
		return;
	}
	out.resize(e->in.size());
	ddtint::TintPrepared(Prepared(e, e->in.data(), nullptr, e->cw, e->ch), e->in.data(), s->mat, out.data());
	for (int y = 0; y < e->ch; y++)
	{
		const uint8_t *p = out.data() + size_t(y) * e->cw * 4;
		uint32_t *d = e->px.data() + size_t(e->cy + y) * e->w + e->cx;
		for (int x = 0; x < e->cw; x++, p += 4) d[x] = uint32_t(p[3]) << 24 | uint32_t(p[0]) << 16 | uint32_t(p[1]) << 8 | p[2];
	}
}

// The frames are independent once their set's gun colours exist, so the worker shares each batch (queued frames of one
// set, pickup or not) with helper threads: every core but two, so the game thread keeps one to itself. A batch is marked
// done as a whole, as one frame was before. A frame's own per-pixel loops (ddtint::ForRanges) are shared the same way:
// a job is a count of independent parts; idle threads take parts from the newest job (a frame's rows before the batch's
// next frame); the thread that posted a job runs its parts too, then waits for the ones others took.
struct Job { const std::function<void(int)> *fn; int n, next = 0; std::atomic<int> left; };
std::mutex poolMtx;
std::condition_variable poolCv, poolDoneCv;
std::vector<Job *> jobs;	// under poolMtx: jobs with parts not yet taken
int poolThreads = 1;

bool TakePart(Job *&j, int &i)	// under poolMtx
{
	while (!jobs.empty())
	{
		j = jobs.back();
		if (j->next < j->n) { i = j->next++; return true; }
		jobs.pop_back();
	}
	return false;
}
void RunPart(Job *j, int i)
{
	(*j->fn)(i);
	if (--j->left == 0) { std::lock_guard<std::mutex> lock(poolMtx); poolDoneCv.notify_all(); }
}
void Help()
{
	for (;;)
	{
		Job *j; int i;
		{
			std::unique_lock<std::mutex> lock(poolMtx);
			poolCv.wait(lock, [&] { return TakePart(j, i); });
		}
		RunPart(j, i);
	}
}
// Runs fn(0) .. fn(n - 1), each part once, on the pool; returns when all are done.
void RunParts(int n, const std::function<void(int)> &fn)
{
	if (n <= 1 || poolThreads <= 1) { for (int i = 0; i < n; i++) fn(i); return; }
	Job j{&fn, n}; j.left = n;
	{
		std::lock_guard<std::mutex> lock(poolMtx);
		jobs.push_back(&j);
	}
	poolCv.notify_all();
	for (;;)
	{
		int i;
		{
			std::lock_guard<std::mutex> lock(poolMtx);
			if (j.next >= n) { jobs.erase(std::remove(jobs.begin(), jobs.end(), &j), jobs.end()); break; }
			i = j.next++;
		}
		RunPart(&j, i);
	}
	std::unique_lock<std::mutex> lock(poolMtx);
	poolDoneCv.wait(lock, [&] { return j.left == 0; });
}
void RunAll(const std::vector<Entry *> &es, void (*fn)(Entry *)) { RunParts(int(es.size()), [&](int i) { fn(es[i]); }); }

void DecodeSource(Entry *e);	// below, by the reading of sources

void ConvertOne(Entry *e)
{
	if (e->flashOut)	// px gets the box of what is drawn
	{
		std::vector<uint32_t>().swap(e->px);
		e->bx = e->by = e->bw = e->bh = 0;
		if (e->cached || e->cw > 0) FlashFrame(e);
		return;
	}
	std::vector<uint32_t> whole(size_t(e->w) * e->h, 0);
	e->px.swap(whole);
	if (e->cw > 0) Convert(e, mine.out);	// into px, the whole texture
	e->px.swap(whole);
	KeepBox(e, whole);
}
void ConvertCounted(Entry *e) { ConvertOne(e); CountScratch(); }

// Every pool thread frees its scratch (ThreadScratch, ddflash::FreeScratch). Each part waits until all have started, so
// each of the poolThreads threads runs exactly one. Worker only, with nothing else on the pool.
void FreeScratch()
{
	std::atomic<int> started{0};
	RunParts(poolThreads, [&](int) {
		scratchBytes -= mine.counted;
		mine = ThreadScratch();
		ddflash::FreeScratch();
		ddtint::FreeScratch();
		started++;
		while (started < poolThreads) std::this_thread::yield();
	});
}

// A round of work on the set (Set::rounds), its gun in flight with it.
void BeginRound(Set *s) { s->gun->inFlight++; s->rounds++; }
void EndRound(Set *s) { s->gun->inFlight--; s->rounds--; }

void Work()
{
	CleanCacheDir();
	bool scratchHeld = false;
	for (;;)
	{
		std::vector<Entry *> es;
		{
			std::unique_lock<std::mutex> lock(mtx);
			if (!workCv.wait_for(lock, std::chrono::milliseconds(IdleFreeMs), [] { return !queue.empty(); }))
			{
				lock.unlock();
				if (scratchHeld) FreeScratch();
				scratchHeld = false;
				continue;
			}
			scratchHeld = true;
			const Entry *first = queue.front();
			for (auto it = queue.begin(); it != queue.end();)
				if ((*it)->set == first->set && (*it)->pickup == first->pickup) { es.push_back(*it); it = queue.erase(it); }
				else ++it;
		}
		Set *s = es.front()->set;
		const int64_t t0 = NowNs();
		PrepFor(s);			// makes the gun's caches (and evicts others') before the helpers look them up
		RunAll(es, DecodeSource);	// every source first: a frame reads its pre-shot and gun-colour frames' sources
		std::vector<Entry *> order(es);	// the biggest frames first, so one slow frame does not start last
		auto cost = [](const Entry *e) { return size_t(e->w) * e->h * (e->flashOut ? 4 : 1); };
		std::stable_sort(order.begin(), order.end(), [&](const Entry *a, const Entry *b) { return cost(a) > cost(b); });
		RunAll(order, ConvertCounted);
		size_t bytes = 0;
		for (Entry *e : es)	// freed after the batch: a swapped firing frame may read another's source (FlashFrame)
		{
			if (!e->keepIn) { std::vector<uint8_t>().swap(e->in); std::vector<uint8_t>().swap(e->full); }
			bytes += e->px.size() * 4;
		}
		s->bytes += bytes;
		bytesTotal += bytes;
		const int64_t t1 = NowNs();
		bool last;
		{
			std::lock_guard<std::mutex> lock(mtx);
			s->workNs += t1 - t0;
			for (Entry *e : es) { e->done = true; if (e->pickup) s->pickupLeft--; }
			s->left -= int(es.size());
			last = s->left == 0;
			if (last) s->doneNs = t1;
		}
		if (last)	// the kept sources are no longer needed; new cache entries go to the gun's file
		{
			for (Entry *k : s->kept) if (k->done) { std::vector<uint8_t>().swap(k->in); std::vector<uint8_t>().swap(k->full); }
			SaveAnalysisFile(s);
			SaveFlashFile(s);
			EndRound(s);	// the last use of s here: from now on the game thread may delete it
		}
		doneCv.notify_all();
	}
}

void Start()
{
	if (started) return;
	started = true;
	if (const char *d = DD_TintTestCacheDir()) cacheDir = d;
	else if (FString c = M_GetCachePath(true); c.Len()) cacheDir = std::string(c.GetChars()) + "/doomerfall-tint";
	std::error_code ec;
	if (!cacheDir.empty() && !std::filesystem::create_directories(cacheDir, ec) && ec) cacheDir.clear();
	initOk = ddtint::Init();
	if (!initOk) DD_DebugPrintf("tint: byte table check failed, tint disabled\n");
	else
	{
		worker = std::thread(Work);
		poolThreads = int(DD_TintTestThreads(std::max(std::thread::hardware_concurrency(), 3u) - 2));	// every core but two
		for (int i = 1; i < poolThreads; i++) std::thread(Help).detach();	// with the worker
		ddtint::SetPartRunner(RunParts);
	}
	if (worker.joinable()) worker.detach();	// lives for the whole process; it only ever waits on the queue
}

// Crops whole RGBA pixels (a decoded PNG) to their opaque box as ReadBitmap does: transparent pixels inside the box
// are left black, as UZDoom's bitmaps leave them; full keeps the PNG's own colour there. Any thread.
void CropDecoded(Entry *e, std::vector<uint8_t> &rgba)
{
	const int w = e->w, h = e->h;
	int x0 = w, y0 = h, x1 = -1, y1 = -1;
	for (int y = 0; y < h; y++)
		for (int x = 0; x < w; x++)
			if (rgba[(size_t(y) * w + x) * 4 + 3]) { x0 = std::min(x0, x); x1 = std::max(x1, x); y0 = std::min(y0, y); y1 = std::max(y1, y); }
	e->cx = x1 >= 0 ? x0 : 0; e->cy = y1 >= 0 ? y0 : 0;
	e->cw = x1 >= 0 ? x1 - x0 + 1 : 0; e->ch = y1 >= 0 ? y1 - y0 + 1 : 0;
	e->in.resize(size_t(e->cw) * e->ch * 4);
	for (int y = 0; y < e->ch; y++)
	{
		const uint8_t *s = &rgba[(size_t(e->cy + y) * w + e->cx) * 4];
		uint8_t *d = e->in.data() + size_t(y) * e->cw * 4;
		for (int x = 0; x < e->cw; x++, s += 4, d += 4) { if (s[3]) memcpy(d, s, 4); else memset(d, 0, 4); }
	}
	if (e->onCanvas) e->full.swap(rgba);
}

// Decodes a source whose PNG bytes ReadSource fetched (worker and helpers, before the batch converts).
void DecodeSource(Entry *e)
{
	if (e->raw.empty()) return;
	std::vector<uint8_t> rgba;
	if (DD_TintPngBytes(e->raw.data(), e->raw.size(), e->w, e->h, rgba)) CropDecoded(e, rgba);
	else { e->cw = e->ch = 0; DD_DebugPrintf("tint: could not decode %s\n", e->src->GetName().GetChars()); }
	std::vector<uint8_t>().swap(e->raw);
}

// A PNG lump DD_TintPngBytes decodes (colour type 3, or 8-bit type 2 or 6, not interlaced) at the texture's size.
bool DecodablePng(const FileSys::FileData &d, int w, int h)
{
	const uint8_t *b = d.bytes();
	auto be32 = [](const uint8_t *p) { return uint32_t(p[0]) << 24 | uint32_t(p[1]) << 16 | uint32_t(p[2]) << 8 | p[3]; };
	if (d.size() < 33 || memcmp(b, "\x89PNG\r\n\x1a\n", 8) || memcmp(b + 12, "IHDR", 4)) return false;
	const int depth = b[24], type = b[25], interlace = b[28];
	return int(be32(b + 16)) == w && int(be32(b + 20)) == h && !interlace && (type == 3 || (depth == 8 && (type == 2 || type == 6)));
}

// Fetches one entry's source frame (game thread): a PNG's bytes only, decoded by the worker (gunflash 04: decoding a
// big set on the game thread took tens of ms); anything else is read and cropped here (ReadBitmap).
void ReadBitmap(Entry *e);
void ReadSource(Entry *e)
{
	if (e->cached) return;	// a firing frame drawn from its stored Prep alone
	e->ox = e->src->GetTexelLeftOffset(0); e->oy = e->src->GetTexelTopOffset(0);
	if (const int lump = e->src->GetSourceLump(); lump >= 0)
	{
		const auto d = fileSystem.ReadFile(lump);
		if (DecodablePng(d, e->w, e->h)) { e->raw.assign(d.bytes(), d.bytes() + d.size()); return; }
	}
	ReadBitmap(e);
}

// Reads one entry's source frame through UZDoom's texture (game thread) and crops it to its opaque box.
void ReadBitmap(Entry *e)
{
	FBitmap bmp = e->src->GetTexture()->GetBgraBitmap(nullptr, nullptr);
	const int w = bmp.GetWidth(), h = bmp.GetHeight();
	const uint8_t *p = bmp.GetPixels();
	e->w = w; e->h = h;
	e->ox = e->src->GetTexelLeftOffset(0); e->oy = e->src->GetTexelTopOffset(0);
	int x0 = w, y0 = h, x1 = -1, y1 = -1;
	for (int y = 0; y < h; y++)
		for (int x = 0; x < w; x++)
			if (p[size_t(y) * bmp.GetPitch() + x * 4 + 3]) { x0 = std::min(x0, x); x1 = std::max(x1, x); y0 = std::min(y0, y); y1 = std::max(y1, y); }
	e->cx = x1 >= 0 ? x0 : 0; e->cy = y1 >= 0 ? y0 : 0;
	e->cw = x1 >= 0 ? x1 - x0 + 1 : 0; e->ch = y1 >= 0 ? y1 - y0 + 1 : 0;
	e->in.resize(size_t(e->cw) * e->ch * 4);
	for (int y = 0; y < e->ch; y++)
	{
		const uint8_t *s = p + size_t(e->cy + y) * bmp.GetPitch() + e->cx * 4;
		uint8_t *d = e->in.data() + size_t(y) * e->cw * 4;
		for (int x = 0; x < e->cw; x++, s += 4, d += 4) { d[0] = s[2]; d[1] = s[1]; d[2] = s[0]; d[3] = s[3]; }
	}
	if (!e->onCanvas) return;
	std::vector<uint8_t> raw;
	const bool haveRaw = DD_TintRawPng(e->src->GetSourceLump(), w, h, raw);
	e->full.resize(size_t(w) * h * 4);
	for (int y = 0; y < h; y++)
		for (int x = 0; x < w; x++)
		{
			const uint8_t *s = p + size_t(y) * bmp.GetPitch() + x * 4;
			uint8_t *d = &e->full[(size_t(y) * w + x) * 4];
			const uint8_t *r = haveRaw ? &raw[(size_t(y) * w + x) * 4] : nullptr;
			if (!s[3] && r && !r[3]) memcpy(d, r, 4);	// the PNG's colour under a transparent pixel
			else { d[0] = s[2]; d[1] = s[1]; d[2] = s[0]; d[3] = s[3]; }
		}
}

// The texture manager cannot remove a texture, so the slots of deleted frames are reused by new ones (game thread).
std::vector<FTextureID> freeSlots;
FTextureID AddTexture(FGameTexture *tex)
{
	if (freeSlots.empty()) return TexMan.AddGameTexture(tex);
	const FTextureID id = freeSlots.back();
	freeSlots.pop_back();
	TexMan.ReuseSlot(id, tex);	// deletes the old texture
	return id;
}
// Takes the entry's texture off the graphics card and frees its slot; until the slot is reused it draws nothing.
void Untexture(Entry *e)
{
	FGameTexture *tex = TexMan.GetGameTexture(e->id);
	tex->CleanHardwareData();
	static_cast<DDTintTexture *>(tex->GetTexture())->e = nullptr;
	freeSlots.push_back(e->id);
}
// What a frame's records take (Set::records): its entry, its texture and the texture manager's own, its set's map.
constexpr size_t EntryRecord = sizeof(Entry) + sizeof(DDTintTexture) + sizeof(FGameTexture) + 128;

Entry *AddEntry(Set *s, FTextureID srcId, bool pickup)
{
	auto it = s->bySource.find(srcId.GetIndex());
	if (it != s->bySource.end()) return it->second;
	FGameTexture *src = TexMan.GetGameTexture(srcId);
	if (!src || !src->isValid() || !src->GetTexture()) return nullptr;
	Entry *e = new Entry;
	e->set = s;
	e->src = src;
	e->pickup = pickup;
	e->w = src->GetTexelWidth();
	e->h = src->GetTexelHeight();
	auto *tex = MakeGameTexture(new DDTintTexture(e, e->w, e->h), FStringf("DDTINT%d_%d_%d", srcId.GetIndex(), s->mat, s->ammo).GetChars(), ETextureType::Special);
	tex->CopySize(src);
	e->id = AddTexture(tex);
	s->entries.push_back(e);
	s->bySource[srcId.GetIndex()] = e;
	s->records += EntryRecord;
	recordsTotal += EntryRecord;
	return e;
}

// Every frame a class (and its parents) can show, in all rotations.
void AddClassFrames(Set *s, PClassActor *cls, bool pickup)
{
	for (PClass *c = cls; c && c->IsDescendantOf(RUNTIME_CLASS(AActor)); c = c->ParentClass)
	{
		auto *ac = static_cast<PClassActor *>(c);
		if (!ac->ActorInfo()) break;
		for (int i = 0; i < ac->ActorInfo()->NumOwnedStates; i++)
		{
			const FState &st = ac->ActorInfo()->OwnedStates[i];
			if (st.sprite < 0 || st.sprite >= (int)sprites.Size()) continue;
			const spritedef_t &def = sprites[st.sprite];
			if (st.Frame >= def.numframes) continue;
			const spriteframe_t &sf = SpriteFrames[def.spriteframes + st.Frame];
			for (int r = 0; r < 16; r++)
				if (sf.Texture[r].isValid()) AddEntry(s, sf.Texture[r], pickup);
		}
	}
}

// Gives frames whose sources are read to the worker.
void Hand(const std::vector<Entry *> &es, bool front)
{
	if (es.empty()) return;
	{
		std::lock_guard<std::mutex> lock(mtx);
		if (front) queue.insert(queue.begin(), es.begin(), es.end());
		else queue.insert(queue.end(), es.begin(), es.end());
	}
	workCv.notify_one();
}

// Reads every source of the set not read yet (game thread).
std::vector<Entry *> ReadRest(Set *s)
{
	std::vector<Entry *> read;
	for (Entry *e : s->unread) { ReadSource(e); read.push_back(e); }
	s->unread.clear();
	return read;
}

// A normal frame of the set as another set of the same gun and metal (another ammo, or none) has converted it, or null.
const Entry *Converted(const Set *s, const Entry *e)
{
	for (int a = -1; a < ddflash::NAMMO; a++)
	{
		auto it = a == s->ammo ? sets.end() : sets.find({FName(s->name.GetChars()), s->mat, a});
		if (it == sets.end()) continue;
		auto o = it->second->bySource.find(e->src->GetID().GetIndex());
		if (o != it->second->bySource.end() && o->second->done && !o->second->pre && !o->second->flashOut && o->second->w == e->w && o->second->h == e->h) return o->second;
	}
	return nullptr;
}

// What an ammo set must read (game thread, before Queue reads its sources). A firing frame whose Prep is in the gun's
// flash file needs no source; one without needs its own, its pre-shot frame's and its candidates' whole sources, and the
// gun-colour frames. A normal frame another set of the same gun and metal has converted is copied from it (a reload with
// another ammo changes only the firing frames), unless the layers to work out need its source.
void PlanReads(Set *s)
{
	LoadFlashFile(*s->gun);
	bool layers = false;
	for (Entry *e : s->entries) e->onCanvas = false;
	for (Entry *e : s->entries)
	{
		if (!e->flashOut) continue;
		e->keyed = FlashKey(s, e, e->key);
		{
			std::lock_guard<std::mutex> lock(prepMtx);
			e->cached = e->keyed && s->gun->flashFile.Has(e->key);
		}
		if (e->cached) continue;
		layers = true;
		e->onCanvas = e->pre->onCanvas = true;
		for (Entry *n : PreCandidates(s, e)) n->onCanvas = true;
	}
	for (Entry *e : s->entries)
	{
		if (e->flashOut || e->pre || e->done || (layers && e->keepIn)) continue;
		if (const Entry *o = Converted(s, e)) { e->px = o->px; e->bx = o->bx; e->by = o->by; e->bw = o->bw; e->bh = o->bh; e->done = true; }
	}
}

void Evict(int64_t nowMs, const Set *keep);	// below

// Hands every unconverted frame of the set to the worker; front puts them ahead of everything queued. Decoding a big
// set's source frames takes tens of ms (Storm Uzi: about 75), so unless the set is wanted now (front), only its pickup
// frames are read at once and the rest are read a little per frame by Feed.
void Queue(Set *s, bool front)
{
	if (s->queued)
	{
		if (!front || s->left == 0) return;
		Hand(ReadRest(s), true);
		std::lock_guard<std::mutex> lock(mtx);
		std::vector<Entry *> mine;
		for (auto it = queue.begin(); it != queue.end();)
			if ((*it)->set == s) { mine.push_back(*it); it = queue.erase(it); }
			else ++it;
		queue.insert(queue.begin(), mine.begin(), mine.end());
		return;
	}
	const int64_t t0 = NowNs();
	Evict(NowMs(), s);	// every new set, the gun in hand's too, keeps the total under the cap
	BeginRound(s);		// before PlanReads: the plan holds for the flash file the worker will read
	if (s->ammo >= 0) PlanReads(s);
	std::vector<Entry *> now;
	int todo = 0, pick = 0;
	s->unread.clear();
	std::vector<Entry *> order(s->entries);	// firing frames last: their pre-shot and gun-colour sources are read first
	std::stable_partition(order.begin(), order.end(), [](Entry *e) { return !e->pre; });
	for (Entry *e : order)
	{
		if (e->done) continue;
		todo++;
		pick += e->pickup;
		if (e->pickup || front) { ReadSource(e); now.push_back(e); }	// pickup frames lead within the set
		else s->unread.push_back(e);
	}
	const int64_t t1 = NowNs();
	s->queued = true;
	s->workNs = 0;
	s->queuedNs = t1;
	bytesTotal -= s->bytes;
	s->bytes = 0;
	for (Entry *e : s->entries) if (e->done) s->bytes += e->px.size() * 4;	// the worker adds the rest as it draws them
	bytesTotal += s->bytes;
	{
		std::lock_guard<std::mutex> lock(mtx);
		s->left = todo;
		s->pickupLeft = pick;
		if (!todo) { s->doneNs = t1; EndRound(s); }
	}
	Hand(now, front);
	if (!s->unread.empty()) feeding.push_back(s);
	DD_DebugPrintf("tint: converting %s %s, %s ammo (%d frames, %d read now in %.2f ms)\n", s->name.GetChars(), Label(s), AmmoLabel(s), todo, int(now.size()), (t1 - t0) / 1e6);
}

// Reads queued sets' remaining sources, about 1 ms at most every 5 ms, from the draw calls (game thread).
void Feed()
{
	static int64_t last;
	const int64_t t0 = NowNs();
	if (feeding.empty() || t0 - last < 5000000) return;
	last = t0;
	while (!feeding.empty() && NowNs() - t0 < 1000000)
	{
		Set *s = feeding.front();
		if (s->unread.empty()) { feeding.pop_front(); continue; }
		Entry *e = s->unread.front();
		s->unread.erase(s->unread.begin());
		ReadSource(e);
		Hand({ e }, false);
	}
}

// A frame the class scan missed joins its set; if the set is already queued, the frame alone goes to the worker.
Entry *AddLate(Set *s, FTextureID srcId, bool pickup, bool front)
{
	if (Entry *e = s->bySource.count(srcId.GetIndex()) ? s->bySource[srcId.GetIndex()] : nullptr) return e;
	Entry *e = AddEntry(s, srcId, pickup);
	if (!e || !s->queued) return e;
	ReadSource(e);
	{
		std::lock_guard<std::mutex> lock(mtx);
		if (s->left == 0) BeginRound(s);	// the worker may still be ending the one before
		s->left++;
		if (pickup) s->pickupLeft++;
		if (front) queue.push_front(e);
		else queue.push_back(e);
	}
	workCv.notify_one();
	DD_DebugPrintf("tint: late frame %s for %s %s\n", e->src->GetName().GetChars(), s->name.GetChars(), Label(s));
	return e;
}

void WaitSet(Set *s)
{
	if (s->left == 0 && s->queued) return;
	const int64_t t0 = NowNs();
	Queue(s, true);
	{
		std::unique_lock<std::mutex> lock(mtx);
		doneCv.wait(lock, [s] { return s->left == 0; });
	}
	Evict(NowMs(), s);	// what drawing it added (its pictures, its gun's analysis) is made room for at once
	DD_DebugPrintf("tint: waited %.1f ms for %s %s\n", (NowNs() - t0) / 1e6, s->name.GetChars(), Label(s));
}

// Frees a converted set's pixels and takes its textures off the graphics card; it is converted again when next wanted.
// Game thread. Waits until the worker has finished with the set (Set::rounds): Evict picks only sets it has; the tests may not.
void FreeSet(Set *s)
{
	if (s->left > 0) Queue(s, true);	// sources only this thread can read (unread), else the wait would never end
	while (s->rounds > 0) std::this_thread::yield();
	for (Entry *e : s->entries)
	{
		e->done = false;
		std::vector<uint32_t>().swap(e->px);
		TexMan.GetGameTexture(e->id)->CleanHardwareData();
		e->onCard = false;
	}
	s->queued = false;
	bytesTotal -= s->bytes;
	s->bytes = 0;
	cardTotal -= s->card;
	s->card = 0;
	s->gc.reset();	// built again from the sources when the set is
}

// Deletes a set whole: its pictures, entries, textures (their slots are reused) and records. Game thread, as FreeSet.
void DeleteSet(Set *s)
{
	FreeSet(s);
	for (Entry *e : s->entries) { Untexture(e); delete e; }
	recordsTotal -= s->records;
	feeding.erase(std::remove(feeding.begin(), feeding.end(), s), feeding.end());
	sets.erase({FName(s->name.GetChars()), s->mat, s->ammo});
	delete s;
}

// Deletes the sets not drawn lately, least recently drawn first, until everything is under the cap. keep: the set about
// to be queued or drawn.
void Evict(int64_t nowMs, const Set *keep)
{
	if (Held() <= MemoryCap) return;
	std::vector<Set *> idle;
	for (auto &kv : sets)
		if (kv.second != keep && kv.second->rounds == 0 && nowMs - kv.second->lastDrawMs > ShownMs) idle.push_back(kv.second);
	std::sort(idle.begin(), idle.end(), [](Set *a, Set *b) { return a->lastDrawMs < b->lastDrawMs; });
	for (Set *s : idle)
	{
		if (Held() <= MemoryCap) break;
		DD_DebugPrintf("tint: deleted %s %s, %s ammo (%.1f MB)\n", s->name.GetChars(), Label(s), AmmoLabel(s), (s->bytes + s->records + s->card) / 1048576.0);
		DeleteSet(s);
	}
}

// Evict between queued sets too, at most every TrimMs: drawing frames puts them on the graphics card, and the threads'
// scratch and the guns' analysis grow while the worker draws, all without a set being queued.
constexpr int64_t TrimMs = 250;
void Trim(int64_t nowMs, const Set *keep)
{
	static int64_t last;
	if (nowMs - last < TrimMs) return;
	last = nowMs;
	Evict(nowMs, keep);
}

bool EndsWith(const FString &s, const char *tail)
{
	const size_t n = strlen(tail);
	return s.Len() >= n && !stricmp(s.GetChars() + s.Len() - n, tail);
}

// The gun a class belongs to: DRLA's RL<Gun>, RL<Gun>Pickup and RL<Gun>PickupModded share one base name.
FName BaseName(const PClass *cls)
{
	auto it = baseOf.find(cls);
	if (it != baseOf.end()) return it->second;
	FString n = cls->TypeName.GetChars();
	if (EndsWith(n, "PickupModded")) n.Truncate(n.Len() - 12);
	else if (EndsWith(n, "Pickup")) n.Truncate(n.Len() - 6);
	return baseOf[cls] = FName(n.GetChars());
}

// A set with a loaded ammo: its firing frames are redrawn whole on the Python's canvas, so a bigger flash is not cut off at
// the sprite's edge. Which sources are read whole for their layers is decided when the set is queued (PlanReads).
void PlanFlashes(Set *s)
{
	for (Entry *e : s->entries)
	{
		if (!e->pre) continue;
		e->flashOut = e->keepIn = true;	// kept: another firing frame may be drawn from it (ammo_fx.SWAP_FRAME)
		auto *tex = MakeGameTexture(new DDTintTexture(e, ddtint::CanvasW, ddtint::CanvasH),
			FStringf("DDFLASH%d_%d_%d", e->src->GetID().GetIndex(), s->mat, s->ammo).GetChars(), ETextureType::Special);
		tex->SetDisplaySize(float(ddtint::CanvasW) * e->src->GetDisplayWidth() / e->src->GetTexelWidth(),
			float(ddtint::CanvasH) * e->src->GetDisplayHeight() / e->src->GetTexelHeight());
		tex->SetOffsets(ddtint::CanvasX, ddtint::CanvasY);
		Untexture(e);	// its plain texture, made by AddEntry, is replaced by the whole canvas
		e->id = AddTexture(tex);
	}
}

// run.firing_pairs on the gun class's own states, in order: a frame shown in a Bright state is a firing frame; its
// pre-shot frame is the nearest non-firing frame of the same sprite (earlier first, then later), else the nearest earlier
// non-firing frame, else the first non-firing frame. A frame with two pre-shot frames keeps the first. The non-firing
// frames give the gun colour table.
void PlanFiring(Set *s, PClassActor *cls)
{
	if (!cls->ActorInfo()) return;
	struct Step { Entry *e; int sprite; bool bright; };
	std::vector<Step> seq;
	static const int tnt1 = GetSpriteIndex("TNT1");
	for (int i = 0; i < cls->ActorInfo()->NumOwnedStates; i++)
	{
		const FState &st = cls->ActorInfo()->OwnedStates[i];
		if (st.sprite < 0 || st.sprite >= (int)sprites.Size() || st.sprite == tnt1) continue;
		const spritedef_t &def = sprites[st.sprite];
		if (st.Frame >= def.numframes) continue;
		const spriteframe_t &sf = SpriteFrames[def.spriteframes + st.Frame];
		auto it = sf.Texture[0].isValid() ? s->bySource.find(sf.Texture[0].GetIndex()) : s->bySource.end();
		// as drla.frame_sequence, which knows only sprite files: a TEXTURES composite (Longhorn's LONGO0) takes no part
		if (it != s->bySource.end() && fileSystem.CheckNumForName(it->second->src->GetName().GetChars(), FileSys::ns_sprites) < 0) continue;
		// a flash set leaves out sprites.NOT_SHOTS (the Widowmaker's screen): neither firing nor normal, coloured as plain frames
		if (it != s->bySource.end() && s->ammo >= 0 && ddflash::IsNotShot(it->second->src->GetName().GetChars())) continue;
		// a flash set also takes the firing frames DRLA does not mark Bright (sprites.UNMARKED_SHOTS); material sets keep run.py's rule
		if (it != s->bySource.end()) seq.push_back({ it->second, st.sprite, (st.StateFlags & STF_FULLBRIGHT) != 0 ||
			(s->ammo >= 0 && ddflash::IsUnmarkedShot(it->second->src->GetName().GetChars())) });
	}
	std::unordered_map<Entry *, bool> firing;
	for (auto &q : seq) if (q.bright) firing[q.e] = true;
	std::vector<Entry *> normal;
	for (auto &q : seq) if (!firing.count(q.e) && std::find(normal.begin(), normal.end(), q.e) == normal.end()) normal.push_back(q.e);
	if (firing.empty()) return;
	for (int i = 0; i < (int)seq.size(); i++)
	{
		if (!seq[i].bright || seq[i].e->pre) continue;
		Entry *pre = nullptr;
		for (int j = i - 1; j >= 0 && !pre; j--) if (!seq[j].bright && seq[j].sprite == seq[i].sprite) pre = seq[j].e;
		for (int j = i + 1; j < (int)seq.size() && !pre; j++) if (!seq[j].bright && seq[j].sprite == seq[i].sprite) pre = seq[j].e;
		for (int j = i - 1; j >= 0 && !pre; j--) if (!seq[j].bright) pre = seq[j].e;
		if (!pre && !normal.empty()) pre = normal[0];
		if (pre) { seq[i].e->pre = pre; pre->keepIn = true; seq[i].e->onCanvas = pre->onCanvas = true; }	// as in Python, even a frame shown bright elsewhere
	}
	s->gcFrames = normal;
	for (Entry *e : normal) e->keepIn = true;
	if (s->ammo >= 0) PlanFlashes(s);
}

// The set of this gun in this material with this loaded ammo, built (but not queued) on first use.
Set *SetFor(const PClass *cls, int mat, int ammo = -1)
{
	const FName base = BaseName(cls);
	Set *&s = sets[{base, mat, ammo}];
	if (s) return s;
	s = new Set;
	s->name = base.GetChars();
	s->gun = GunFor(base.GetChars());
	s->mat = mat;
	s->ammo = ammo;
	// pickup frames first: a floor item needs only those
	for (const char *suffix : { "Pickup", "PickupModded" })
		if (PClassActor *p = PClass::FindActor(FStringf("%s%s", base.GetChars(), suffix).GetChars())) AddClassFrames(s, p, true);
	PClassActor *self = PClass::FindActor(base);
	if (self && !self->IsDescendantOf(NAME_Weapon)) AddClassFrames(s, self, true);
	if (!cls->IsDescendantOf(NAME_Weapon)) AddClassFrames(s, (PClassActor *)cls, true);	// any other pickup class of the gun
	if (self && self->IsDescendantOf(NAME_Weapon)) AddClassFrames(s, self, false);
	s->opt = ddtint::OptionsFor(base.GetChars());
	if (self) PlanFiring(s, self);
	for (Entry *e : s->entries) if (e->keepIn) s->kept.push_back(e);
	const size_t own = sizeof(Set) + (s->gcFrames.empty() ? 0 : size_t(1) << 15);	// with GunColours::t, once built
	s->records += own;
	recordsTotal += own;
	return s;
}

// The tint index of the material an actor carries, or -1 (none, Iron, Steel, or no Doomerfall mod).
int MaterialOf(AActor *mo)
{
	if (!tokenLooked) { tokenLooked = true; tokenClass = PClass::FindActor(MaterialToken); }
	if (!tokenClass || !mo || !mo->Inventory) return -1;
	AActor *t = mo->FindInventory(tokenClass);
	const int m = t ? t->IntVar(NAME_Amount) - 3 : -1;	// amount is material + 1; Silver (2) is tint 0
	return m >= 0 && m < ddtint::NMAT ? m : -1;
}

bool HasToken(AActor *mo) { return tokenClass && mo->Inventory && mo->FindInventory(tokenClass); }

// A floor gun with a lasting id and no material token (a monster drop): its material is Daggerfall's roll, asked once
// (DFB_KIND_GUN_MATERIAL_ASK). Returns the tint index, -1 for untinted or no answer possible, -2 while waiting.
std::unordered_map<uint64_t, int> askedById;		// floor id -> answer (as above)
std::unordered_map<uint32_t, uint64_t> askById;		// request -> floor id
int AskedMaterial(AActor *thing)
{
	static std::unordered_map<const PClass *, bool> gunClass;
	auto g = gunClass.find(thing->GetClass());
	if (g == gunClass.end()) g = gunClass.emplace(thing->GetClass(), DD_LootIsGunClass(thing->GetClass()->TypeName)).first;
	if (!g->second || !tokenClass) return -1;	// no token class: no Doomerfall mod, nothing to ask
	const uint64_t id = DD_LootItemId(thing);
	if (!id) return -1;
	auto it = askedById.find(id);
	if (it != askedById.end()) return it->second;
	static uint32_t next = 0x20000000;	// apart from dd_items.cpp's own requests
	const uint32_t request = next++;
	const bool sent = DD_ItemsAskGunMaterial(request, id, thing->GetClass()->TypeName.GetChars());
	askedById[id] = sent ? -2 : -1;
	if (sent) askById[request] = id;
	return sent ? -2 : -1;
}

// viewer.takes_ammo_types: a gun fed by shells or bullets gets the ammo flashes. Owner: no rockets, energy or nano
// weapons, and the plasmatic shrapnel shotguns count as energy (their flashes stay as drawn; materials still colour them).
bool TakesNewFlashes(const PClass *cls)
{
	static std::unordered_map<const PClass *, bool> known;
	auto it = known.find(cls);
	if (it != known.end()) return it->second;
	const char *name = cls->TypeName.GetChars();
	bool fed = false;
	if (strncmp(name, "RLNano", 6) && strncmp(name, "RLPlasmatic", 11) && cls->IsDescendantOf(NAME_Weapon))
		if (AActor *def = GetDefaultByType(static_cast<const PClassActor *>(cls)))
			for (FName field : { NAME_AmmoType1, NAME_AmmoType2 })
				if (PClassActor *type = def->PointerVar<PClassActor>(field)) fed |= type->TypeName == FName("Clip") || type->TypeName == FName("Shell");
	return known[cls] = fed;
}

// A gun Daggerfall holds: a weapon with a world pickup class or a world sprite (DoomerfallGuns.PickupFor). The fists
// are not, so they stay untinted while the player's material token waits for the next gun.
bool IsGun(const PClass *cls)
{
	static std::unordered_map<const PClass *, bool> known;
	auto it = known.find(cls);
	if (it != known.end()) return it->second;
	static const int noSprite = GetSpriteIndex("TNT1");
	auto *def = GetDefaultByType(static_cast<const PClassActor *>(cls));
	const bool gun = PClass::FindActor(FStringf("%sPickup", cls->TypeName.GetChars()).GetChars()) || (def && def->SpawnState && def->SpawnState->sprite != noSprite);
	return known[cls] = gun;
}
}

FBitmap DDTintTexture::GetBgraBitmap(const PalEntry *, int *)
{
	FBitmap whole;	// the box on the whole texture, only while it is uploaded
	whole.Create(Width, Height);
	if (!e) return whole;	// a freed frame's slot (Untexture): nothing draws it
	if (!e->done) WaitSet(e->set);
	PlaceBox(e, (uint32_t *)whole.GetPixels());
	if (!e->onCard.exchange(true))	// counted until FreeSet takes it off the card
	{
		const size_t b = size_t(Width) * Height * 4;
		e->set->card += b;
		cardTotal += b;
	}
	return whole;
}

namespace
{
FTextureID WorldFrame(AActor *thing, int mat, FTextureID patch);

// One log line per floor gun Daggerfall named, the first time it is drawn, with what it was drawn as.
void LogFirstShown(AActor *thing, int mat, bool tinted)
{
	static std::unordered_map<uint64_t, bool> shown;
	const uint64_t id = DD_LootItemId(thing);
	if (!id || !askedById.count(id) || !shown.emplace(id, true).second) return;
	DD_DebugPrintf("tint: floor gun %016llx %s first shown %s\n", (unsigned long long)id, thing->GetClass()->TypeName.GetChars(), tinted ? ddtint::Names[mat] : "untinted");
}
}

FTextureID DD_TintWorldSprite(AActor *thing, FTextureID patch)
{
	if (!thing->IsKindOf(NAME_Inventory)) return patch;
	int mat = MaterialOf(thing);
	const bool asked = mat < 0 && !HasToken(thing);
	if (asked && (mat = AskedMaterial(thing)) == -2)
		return FNullTextureID();	// a floor gun whose material Daggerfall has not told yet stays hidden
	const FTextureID shown = WorldFrame(thing, mat, patch);
	if (asked && shown.isValid()) LogFirstShown(thing, mat, shown != patch);
	return shown;
}

namespace
{
FTextureID WorldFrame(AActor *thing, int mat, FTextureID patch)
{
	if (mat < 0) return patch;
	Start();
	if (!initOk) return patch;
	Feed();
	Set *s = SetFor(thing->GetClass(), mat);
	const int64_t now = NowMs();
	s->lastDrawMs = now;
	if (!s->queued) Queue(s, false);
	Trim(now, s);
	if (s->pickupLeft > 0) return FNullTextureID();	// hidden until its floor frames are tinted
	auto it = s->bySource.find(patch.GetIndex());
	if (it != s->bySource.end() && it->second->done) return it->second->id;
	if (it == s->bySource.end()) AddLate(s, patch, true, false);	// hidden until the worker has it
	return FNullTextureID();
}
}

FTextureID DD_TintWeaponSprite(DPSprite *psp, player_t *player, FTextureID patch)
{
	if (!player || !player->mo || !player->ReadyWeapon || psp->GetCaller() != player->ReadyWeapon) return patch;
	const PClass *cls = player->ReadyWeapon->GetClass();
	const int mat = MaterialOf(player->mo);
	const int ammo = TakesNewFlashes(cls) ? loadedAmmo : -1;
	if ((mat < 0 && ammo < 0) || !IsGun(cls)) return patch;
	Start();
	if (!initOk) return patch;
	Set *s = SetFor(cls, mat, ammo);
	if (!s->inHand && (s->inHand = true)) DD_DebugPrintf("tint: %s %s, %s ammo first drawn in hand, set %s\n", s->name.GetChars(), Label(s), AmmoLabel(s), s->queued && s->left == 0 ? "ready" : "not ready (waits)");
	s->lastDrawMs = NowMs();
	Trim(s->lastDrawMs, s);
	AddLate(s, patch, false, true);
	WaitSet(s);
	auto it = s->bySource.find(patch.GetIndex());
	return it != s->bySource.end() ? it->second->id : patch;
}

void DD_TintLoadedAmmo(int tier)
{
	loadedAmmo = tier >= 0 && tier < ddflash::NAMMO ? tier : -1;
}

void DD_TintMaterialReply(uint32_t request, int material)
{
	auto it = askById.find(request);
	if (it == askById.end()) return;
	const int mat = material - 2;
	askedById[it->second] = mat >= 0 && mat < ddtint::NMAT ? mat : -1;
	DD_DebugPrintf("tint: floor gun %016llx is material %d\n", (unsigned long long)it->second, material);
	askById.erase(it);
}

bool DD_TintPickupArt(AActor *pickupDefaults, int material, FTextureID frame, std::vector<uint32_t> &bgra, int &w, int &h)
{
	const int mat = material - 2;
	if (!pickupDefaults || mat < 0 || mat >= ddtint::NMAT) return false;
	Start();
	if (!initOk) return false;
	Set *s = SetFor(pickupDefaults->GetClass(), mat);
	Entry *e = AddLate(s, frame, true, true);
	if (!e) return false;
	if (!e->done)
	{
		Queue(s, true);	// pickup frames lead the set, so this waits for those only
		std::unique_lock<std::mutex> lock(mtx);
		doneCv.wait(lock, [e] { return e->done.load(); });
	}
	w = e->w;
	h = e->h;
	bgra.assign(size_t(w) * h, 0);
	PlaceBox(e, bgra.data());
	return true;
}

double DD_TintTestConvert(const char *cls, int material, int &frames, int ammo)
{
	frames = 0;
	PClassActor *c = PClass::FindActor(cls);
	const int mat = material - 2;
	if (!c || mat < (ammo >= 0 ? -1 : 0) || mat >= ddtint::NMAT || ammo >= ddflash::NAMMO) return -1;
	Start();
	if (!initOk) return -1;
	Set *s = SetFor(c, mat, ammo);
	WaitSet(s);
	frames = int(s->entries.size());
	return s->workNs / 1e6;
}

const uint32_t *DD_TintTestPixels(const char *cls, int material, FTextureID src, int &w, int &h, int ammo)
{
	PClassActor *c = PClass::FindActor(cls);
	if (!c) return nullptr;
	Set *s = SetFor(c, material - 2, ammo);
	auto it = s->bySource.find(src.GetIndex());
	if (it == s->bySource.end() || !it->second->done) return nullptr;
	w = TexW(it->second);
	h = TexH(it->second);
	static std::vector<uint32_t> whole;	// as the texture shows it
	whole.assign(size_t(w) * h, 0);
	PlaceBox(it->second, whole.data());
	return whole.data();
}

FTextureID DD_TintTestPre(const char *cls, int material, FTextureID src)
{
	PClassActor *c = PClass::FindActor(cls);
	if (!c) return FNullTextureID();
	Set *s = SetFor(c, material - 2);
	auto it = s->bySource.find(src.GetIndex());
	if (it == s->bySource.end() || !it->second->pre) return FNullTextureID();
	for (auto &kv : s->bySource) if (kv.second == it->second->pre) { FTextureID id; id.SetIndex(kv.first); return id; }
	return FNullTextureID();
}

// The parts of Held, for -ddflashtime: pictures, records, graphics card, analysis and layers, cache files, scratch.
void DD_TintTestMemory(size_t (&parts)[6]) { parts[0] = bytesTotal; parts[1] = recordsTotal; parts[2] = cardTotal; parts[3] = prepBytes; parts[4] = fileBytes; parts[5] = scratchBytes; }

// The textures of a converted set, for -ddflashtime to put on the graphics card as drawing does.
void DD_TintTestTextures(const char *cls, int material, int ammo, std::vector<FTextureID> &ids)
{
	if (PClassActor *c = PClass::FindActor(cls)) for (Entry *e : SetFor(c, material - 2, ammo)->entries) if (e->done) ids.push_back(e->id);
}

void DD_TintTestFree(const char *cls, int material, int ammo)
{
	if (PClassActor *c = PClass::FindActor(cls)) DeleteSet(SetFor(c, material - 2, ammo));
}

bool DD_TintTestTakesFlashes(const char *cls)
{
	PClassActor *c = PClass::FindActor(cls);
	return c && TakesNewFlashes(c) && IsGun(c);
}

void DD_TintTestForget(const char *cls)
{
	const FName base = BaseName(PClass::FindActor(cls));
	std::vector<Set *> gone;
	for (auto &kv : sets) if (std::get<0>(kv.first) == base) gone.push_back(kv.second);
	for (Set *s : gone) DeleteSet(s);
	GunPrep *g = GunFor(base.GetChars());
	std::lock_guard<std::mutex> lock(prepMtx);
	g->Unload();
}
