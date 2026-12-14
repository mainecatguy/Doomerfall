// [Doomerfall] QA bot channel prototype (tools/qa, work/notes/20261124-120622-qa-bot.md). Claude-run QA only.
// Inactive unless UZDoom is started with -ddqa <folder>: every function returns at once otherwise.
//
// qa.py appends one command per line to <folder>/inbox.txt: "<id> <command> [args]". Answers and events are JSON
// lines appended to <folder>/outbox.jsonl. Commands run inside the game tic (DD_QaTick), so world reads are
// consistent and nothing is changed from between tics. move_to is honest: it steers through the player's own
// input (DD_QaInput, called from G_BuildTiccmd), so Doom's real physics move the player. fly_to is the QA bot's own
// flight, standing in for Levitate (which Doomerfall does not have yet): Doom flight on for that one job only.

#include <algorithm>
#include <cinttypes>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <map>
#include <string>
#include <vector>

#include "actor.h"
#include "actorinlines.h"
#include "c_dispatch.h"
#include "d_player.h"
#include "doomstat.h"
#include "g_levellocals.h"
#include "gamestate.h"
#include "a_weapons.h"
#include "info.h"
#include "i_interface.h"
#include "i_time.h"
#include "d_protocol.h"
#include "d_event.h"
#include "m_argv.h"
#include "menustate.h"
#include "p_local.h"
#include "printf.h"
#include "playsim/dd_log.h"
#include "dd_guards.h"
#include "playsim/dd_treadmill.h"

extern int forwardmove[2], sidemove[2];
EXTERN_CVAR(Int, dd_sync_df_phase)

namespace
{
FString qaDir;
long inboxPos;
uint64_t nextPoll;
std::deque<std::string> pending;	// Read between tics, run in the next tic.
bool lastPaused, lastInLevel;

struct MoveJob
{
	std::string id;
	bool active = false;
	DVector2 goal;
	double tolerance = 24;
	int startTic = 0, limitTics = 0, lastProgressTic = 0;
	double bestDist = 1e30;
	DVector3 start;
	bool fly = false;	// fly_to: the QA bot's own flight, in place of Levitate (which Doomerfall does not have yet).
	bool landing = false;	// Over the goal with flight off, falling onto it.
	bool face = false;	// face x y: only turn toward the spot, through the player's own turning.
	bool lev = false;	// fly_to ... lev: the player is already flying by the Levitate spell; the job only steers and never sets flight.
	double goalZ = 0;
} move;

bool autokill;	// Setup: kills any hostile the player is about to bump into, through the normal damage path.

int qaPress;	// Buttons pressed for one built command (use).

// Fight: every hit the player's attacks deal, counted under the gun that was up, and the attack job (lock on, fire).
struct GunTally { int hits = 0, damage = 0, kills = 0, minHit = 0, maxHit = 0; FString mods; };
std::map<std::string, GunTally> tally;
bool setupKill;	// The kill command's damage is running.

struct AttackJob
{
	std::string id, target, gun;	// target: an actors ref; gun: the ready weapon when the job started
	bool active = false, aimOnly = false;
	int startTic = 0, limitTics = 0, lastSeenTic = 0, readyHeld = 0, fireTics = 0, ammoStart = 0, hpStart = 0;
	int targetDamage = 0, hits = 0, otherDamage = 0, kills = 0, maxHit = 0;
	double wantYaw = 0, wantPitch = 0;	// Degrees, from inside the tic; DD_QaInput turns toward them.
	bool aim = false, fire = false;
} attack;

void Out(const FString &line)
{
	FString path = qaDir + "/outbox.jsonl";
	if (FILE *f = fopen(path.GetChars(), "ab"))
	{
		fputs(line.GetChars(), f);
		fputc('\n', f);
		fclose(f);
	}
}

FString Quote(const char *s)
{
	FString r = "\"";
	for (; *s; s++)
	{
		if (*s == '"' || *s == '\\') r += '\\';
		if ((unsigned char)*s >= 32) r += *s;
	}
	return r + "\"";
}

void Reply(const std::string &id, const char *fields)
{
	Out(FStringf("{\"id\":%s,\"tic\":%d,%s}", Quote(id.c_str()).GetChars(), gametic, fields));
}

void Event(const char *name, const char *fields)
{
	Out(FStringf("{\"event\":\"%s\",\"tic\":%d%s%s}", name, gametic, *fields ? "," : "", fields));
}

FString Where(AActor *mo)
{
	FString s = FStringf("\"x\":%.1f,\"y\":%.1f,\"z\":%.1f,\"angle\":%.1f,\"floorz\":%.1f,\"ceilingz\":%.1f", mo->X(), mo->Y(), mo->Z(),
		mo->Angles.Yaw.Normalized360().Degrees(), mo->floorz, mo->ceilingz);
	if (mo->Sector) s.AppendFormat(",\"sector\":%d", mo->Sector->Index());
	return s;
}

const char *GunName(player_t *player)
{
	return player && player->ReadyWeapon ? player->ReadyWeapon->GetClass()->TypeName.GetChars() : "none";
}

// The ready weapon's rounds: its magazine plus its reserve (a reload moves rounds between them and keeps the sum).
int AmmoTotal(player_t *player)
{
	AActor *w = player ? player->ReadyWeapon : nullptr;
	if (!w) return 0;
	AActor *a1 = w->PointerVar<AActor>(NAME_Ammo1), *a2 = w->PointerVar<AActor>(NAME_Ammo2);
	return (a1 ? a1->IntVar(NAME_Amount) : 0) + (a2 && a2 != a1 ? a2->IntVar(NAME_Amount) : 0);
}

const char *Kind(AActor *mo)
{
	if (DD_IsGuardBot(mo)) return "guard";
	const char *name = mo->GetClass()->TypeName.GetChars();
	if (!strnicmp(name, "DFTownsperson", 13) || !strnicmp(name, "DFNpc", 5) || !strnicmp(name, "DFDungeonNpc", 12)) return "npc";
	if (mo->flags3 & MF3_ISMONSTER) return mo->ddRecordId ? "mook" : "monster";
	if (mo->flags & MF_SPECIAL) return "item";
	if (!strnicmp(name, "DoomerfallWorld", 15)) return "pile"; // Daggerfall's loot piles and containers (Use to take)
	return nullptr;
}

void CmdPos(FLevelLocals *Level, const std::string &id, AActor *pmo)
{
	FString f = FStringf("\"ok\":true,\"map\":%s,%s,\"health\":%d,\"god\":%d,\"df_phase\":%d,\"gun\":%s,\"ammo\":%d,\"flying\":%d,\"autokill\":%d", Quote(Level->MapName.GetChars()).GetChars(), Where(pmo).GetChars(),
		pmo->health, (pmo->player->cheats & CF_GODMODE) != 0, *dd_sync_df_phase, Quote(GunName(pmo->player)).GetChars(), AmmoTotal(pmo->player),
		(pmo->flags2 & MF2_FLY) != 0, autokill);
	double x, y, z, yaw;
	int target;
	if (DDTreadmill_PlayerSpace(x, y, z, yaw, target)) f.AppendFormat(",\"df_space\":[%.1f,%.1f,%.1f],\"df_target\":%d", x, y, z, target);
	Reply(id, f.GetChars());
}

// Lists actors by distance: kind, class, Daggerfall record id, position, health, distance and line of sight.
void CmdActors(FLevelLocals *Level, const std::string &id, AActor *pmo, double radius, int limit, const char *only)
{
	struct Seen { AActor *mo; double d; const char *kind; };
	std::vector<Seen> seen;
	auto it = Level->GetThinkerIterator<AActor>();
	while (AActor *mo = it.Next())
	{
		if (mo == pmo || (mo->renderflags & RF_INVISIBLE)) continue;
		const char *kind = Kind(mo);
		// The links of converted dungeons' door leaves, only when asked for: qa.py stands clear of a door's swing.
		if (!kind && !stricmp(only, "doorlink") && mo->GetClass()->TypeName == FName("DFDoorBlocker")) kind = "doorlink";
		if (!kind) continue;
		if (mo->health <= 0 && strcmp(kind, "item")) continue;
		if (*only && stricmp(only, kind)) continue;
		const double d = (mo->Pos() - pmo->Pos()).Length();
		if (d <= radius) seen.push_back({ mo, d, kind });
	}
	std::sort(seen.begin(), seen.end(), [](const Seen &a, const Seen &b) { return a.d < b.d; });
	FString list = "[";
	int shown = 0;
	for (const Seen &s : seen)
	{
		if (shown == limit) break;
		AActor *mo = s.mo;
		list.AppendFormat("%s{\"ref\":\"%" PRIxPTR "\",\"kind\":\"%s\",\"class\":%s,\"df\":\"%016" PRIx64 "\",\"x\":%.0f,\"y\":%.0f,\"z\":%.0f,\"health\":%d,\"dist\":%.0f,\"los\":%d}",
			shown ? "," : "", (uintptr_t)mo, s.kind, Quote(mo->GetClass()->TypeName.GetChars()).GetChars(), mo->ddRecordId, mo->X(), mo->Y(), mo->Z(),
			mo->health, s.d, P_CheckSight(pmo, mo, SF_IGNOREVISIBILITY) ? 1 : 0);
		shown++;
	}
	list += "]";
	Reply(id, FStringf("\"ok\":true,\"total\":%d,\"shown\":%d,\"actors\":%s", (int)seen.size(), shown, list.GetChars()).GetChars());
}

AActor *FindRef(FLevelLocals *Level, const char *ref)
{
	// A ref from actors (the actor's address, compared only with live actors) or a 16-digit Daggerfall record id.
	const uint64_t want = strtoull(ref, nullptr, 16);
	const bool record = strlen(ref) == 16;
	auto it = Level->GetThinkerIterator<AActor>();
	while (AActor *mo = it.Next())
		if (record ? mo->ddRecordId == want : (uintptr_t)mo == (uintptr_t)want) return mo;
	return nullptr;
}

void EndJob(AActor *pmo, const char *result);

// A weapon a player can hold and fire: not the Weapon base, a powered-up sister, or a WeaponGiver (no Ready state).
bool IsGun(PClassActor *cls)
{
	if (!cls->IsDescendantOf(NAME_Weapon) || cls->TypeName == NAME_Weapon) return false;
	AActor *def = GetDefaultByType(cls);
	return !(def->IntVar(NAME_WeaponFlags) & WIF_POWERED_UP) && def->FindState(NAME_Ready) != nullptr;
}

// guns [filter] [limit] [offset]: loaded weapon classes whose name holds filter ("held": the ones the player holds).
void CmdGuns(const std::string &id, AActor *pmo, const char *filter, int limit, int offset)
{
	const bool held = !stricmp(filter, "held");
	TArray<FName> names;
	TMap<PClass *, bool> parents;	// A base class (DRLA's RLWeapon, RLPistolWeapon) is a parent of guns and in no weapon slot.
	for (PClassActor *cls : PClassActor::AllActorClasses)
		if (IsGun(cls) && cls->ParentClass) parents[cls->ParentClass] = true;
	for (PClassActor *cls : PClassActor::AllActorClasses)
	{
		if (!IsGun(cls)) continue;
		if (!held && parents.CheckKey(cls) && !pmo->player->weapons.LocateWeapon(cls, nullptr, nullptr)) continue;
		if (held ? !pmo->FindInventory(cls) : (*filter && *filter != '*' && !strstr(FString(cls->TypeName.GetChars()).MakeLower().GetChars(), FString(filter).MakeLower().GetChars()))) continue;
		names.Push(cls->TypeName);
	}
	std::sort(names.begin(), names.end(), [](FName a, FName b) { return stricmp(a.GetChars(), b.GetChars()) < 0; });
	FString list = "[";
	int shown = 0;
	for (unsigned i = unsigned(std::max(0, offset)); i < names.Size() && shown < limit; i++, shown++) list.AppendFormat("%s%s", shown ? "," : "", Quote(names[i].GetChars()).GetChars());
	Reply(id, FStringf("\"ok\":true,\"total\":%u,\"shown\":%d,\"guns\":%s]", names.Size(), shown, list.GetChars()).GetChars());
}

// equip <class>: setup. Gives the gun with full magazine and reserve, and selects it as the player's own switch would.
void CmdEquip(const std::string &id, AActor *pmo, const char *name)
{
	PClassActor *cls = PClass::FindActor(name);
	if (!cls || !IsGun(cls)) { Reply(id, "\"ok\":false,\"error\":\"no such gun (see guns)\""); return; }
	AActor *w = pmo->FindInventory(cls);
	if (!w) w = pmo->GiveInventoryType(cls);
	if (!w) { Reply(id, "\"ok\":false,\"error\":\"the gun could not be given\""); return; }
	for (FName field : { NAME_AmmoType1, NAME_AmmoType2 })
		if (PClassActor *type = w->PointerVar<PClassActor>(field))
		{
			AActor *inv = pmo->FindInventory(type);
			if (!inv) inv = pmo->GiveInventoryType(type);
			if (inv) inv->IntVar(NAME_Amount) = std::max(inv->IntVar(NAME_Amount), std::max(1, inv->IntVar(NAME_MaxAmount)));
		}
	if (pmo->player->ReadyWeapon != w) pmo->UseInventory(w);
	Reply(id, FStringf("\"ok\":true,\"setup\":true,\"gun\":%s,\"was\":%s", Quote(name).GetChars(), Quote(GunName(pmo->player)).GetChars()).GetChars());
}

// spawn <class> [distance]: setup. A test monster (the class as named, no replacement) in front of the player.
void CmdSpawn(FLevelLocals *Level, const std::string &id, AActor *pmo, const char *name, double dist)
{
	PClassActor *cls = PClass::FindActor(name);
	if (!cls || !(GetDefaultByType(cls)->flags3 & MF3_ISMONSTER)) { Reply(id, "\"ok\":false,\"error\":\"no such monster class\""); return; }
	const DVector2 at = pmo->Pos().XY() + pmo->Angles.Yaw.ToVector(dist);
	AActor *mo = Spawn(Level, cls, DVector3(at, pmo->Z()), NO_REPLACE);
	if (!mo) { Reply(id, "\"ok\":false,\"error\":\"spawn failed\""); return; }
	mo->SetZ(mo->floorz);
	if (!P_TestMobjLocation(mo)) { mo->Destroy(); Reply(id, "\"ok\":false,\"error\":\"blocked\""); return; }
	mo->Angles.Yaw = pmo->Angles.Yaw + DAngle::fromDeg(180.);
	mo->ClearCounters();	// Not one of the level's kills.
	Reply(id, FStringf("\"ok\":true,\"setup\":true,\"ref\":\"%" PRIxPTR "\",\"class\":%s,\"health\":%d", (uintptr_t)mo, Quote(name).GetChars(), mo->health).GetChars());
}

// damage [reset]: the damage the player's attacks dealt since the session started (or the last reset), by gun.
void CmdDamage(const std::string &id, const char *rest)
{
	FString list = "{";
	bool first = true;
	for (auto &[gun, t] : tally)
	{
		list.AppendFormat("%s%s:{\"hits\":%d,\"dmg\":%d,\"kills\":%d,\"min\":%d,\"max\":%d,\"types\":%s}", first ? "" : ",", Quote(gun.c_str()).GetChars(),
			t.hits, t.damage, t.kills, t.minHit, t.maxHit, Quote(t.mods.GetChars()).GetChars());
		first = false;
	}
	if (strstr(rest, "reset")) tally.clear();
	Reply(id, FStringf("\"ok\":true,\"guns\":%s}", list.GetChars()).GetChars());
}

void EndAttack(const char *result, AActor *pmo)
{
	if (!attack.active) return;
	attack.active = attack.fire = attack.aim = false;
	AActor *t = pmo ? FindRef(pmo->Level, attack.target.c_str()) : nullptr;
	const int now = pmo ? pmo->Level->maptime : 0;
	Reply(attack.id, FStringf("\"done\":true,\"result\":\"%s\",\"gun\":%s,\"now\":%s,\"dmg\":%d,\"hits\":%d,\"max_hit\":%d,\"target_hp\":[%d,%d],\"other_dmg\":%d,\"kills\":%d,\"fire_tics\":%d,\"ammo_used\":%d,\"tics\":%d",
		result, Quote(attack.gun.c_str()).GetChars(), Quote(GunName(pmo ? pmo->player : nullptr)).GetChars(), attack.targetDamage, attack.hits, attack.maxHit,
		attack.hpStart, t ? t->health : 0, attack.otherDamage, attack.kills, attack.fireTics, attack.ammoStart - AmmoTotal(pmo ? pmo->player : nullptr),
		now - attack.startTic).GetChars());
}

// attack <ref> [seconds] [aim]: lock on to the actor and fire the ready gun at it until it dies, stays out of sight for
// 3 s, or the time ends. Honest: turning, looking and the fire button go through the player's own input (DD_QaInput).
void StartAttack(FLevelLocals *Level, const std::string &id, AActor *pmo, const char *rest)
{
	char ref[32] = "", mode[16] = "";
	double seconds = 10;
	sscanf(rest, "%31s %lf %15s", ref, &seconds, mode);
	AActor *t = FindRef(Level, ref);
	if (!t || t->health <= 0) { Reply(id, "\"ok\":false,\"error\":\"no living actor with that ref\""); return; }
	EndJob(pmo, "replaced");
	EndAttack("replaced", pmo);
	attack = AttackJob();
	attack.id = id;
	attack.target = FStringf("%" PRIxPTR, (uintptr_t)t).GetChars();
	attack.gun = GunName(pmo->player);
	attack.active = true;
	attack.aimOnly = !stricmp(mode, "aim");
	attack.startTic = attack.lastSeenTic = Level->maptime;
	attack.limitTics = int(seconds * TICRATE);
	attack.ammoStart = AmmoTotal(pmo->player);
	attack.hpStart = t->health;
	Reply(id, FStringf("\"ok\":true,\"job\":\"%s\",\"gun\":%s,\"class\":%s,\"health\":%d", id.c_str(), Quote(attack.gun.c_str()).GetChars(),
		Quote(t->GetClass()->TypeName.GetChars()).GetChars(), t->health).GetChars());
}

void TickAttack(FLevelLocals *Level, AActor *pmo)
{
	if (!attack.active) return;
	const int now = Level->maptime;
	AActor *t = FindRef(Level, attack.target.c_str());
	if (pmo->health <= 0) { EndAttack("died", pmo); return; }
	if (!t || t->health <= 0) { EndAttack(attack.targetDamage > 0 ? "killed" : "gone", pmo); return; }
	if (now - attack.startTic > attack.limitTics) { EndAttack("timeout", pmo); return; }
	if (GunName(pmo->player) != attack.gun && !pmo->player->PendingWeapon && now - attack.startTic > TICRATE * 2)
	{
		EndAttack("gun_changed", pmo);	// Out of ammo (the game switched guns), or something took the gun away.
		return;
	}
	const bool sight = P_CheckSight(pmo, t, SF_IGNOREVISIBILITY);
	if (sight) attack.lastSeenTic = now;
	else if (now - attack.lastSeenTic > TICRATE * 3) { EndAttack("lost", pmo); return; }
	// Aim at the middle of the target from the eyes.
	const DVector3 eye(pmo->X(), pmo->Y(), pmo->player->viewz);
	const DVector3 to = t->Pos() + DVector3(0, 0, t->Height / 2) - eye;
	const double flat = std::max(to.XY().Length(), 1.0);
	attack.wantYaw = atan2(to.Y, to.X) * 57.29577951308232;
	attack.wantPitch = -atan2(to.Z, flat) * 57.29577951308232;
	const double yawErr = fabs(remainder(attack.wantYaw - pmo->Angles.Yaw.Degrees(), 360.));
	const double cone = std::max(1.5, atan2(t->radius * 0.7, flat) * 57.29577951308232);
	attack.aim = true;
	attack.fire = !attack.aimOnly && sight && yawErr <= cone;
	// A semi-automatic gun fires once per press: when the gun sits ready with the button held, let go for one tic.
	const bool ready = (pmo->player->WeaponState & WF_WEAPONREADY) != 0;
	attack.readyHeld = attack.fire && ready ? attack.readyHeld + 1 : 0;
	if (attack.fire) attack.fireTics++;
}
}

// From P_DamageMobj, after the damage is dealt: counts the player's hits by the gun that was up.
void DD_QaDamaged(AActor *target, AActor *inflictor, AActor *source, int damage, FName mod)
{
	if (qaDir.IsEmpty() || setupKill || damage <= 0 || !source || !source->player || source->player->mo != source || target == source) return;
	GunTally &t = tally[GunName(source->player)];
	const bool killed = target->health <= 0;
	t.minHit = t.hits ? std::min(t.minHit, damage) : damage;
	t.maxHit = std::max(t.maxHit, damage);
	t.hits++;
	t.damage += damage;
	t.kills += killed;
	if (t.mods.IndexOf(mod.GetChars()) < 0 && t.mods.Len() < 60) t.mods.AppendFormat("%s%s", t.mods.IsEmpty() ? "" : " ", mod.GetChars());
	if (!attack.active) return;
	if (strtoull(attack.target.c_str(), nullptr, 16) == (uintptr_t)target)
	{
		attack.targetDamage += damage;
		attack.hits++;
		attack.maxHit = std::max(attack.maxHit, damage);
	}
	else attack.otherDamage += damage;
	attack.kills += killed;
}

namespace
{
// The QA bot's flight is the player's own Doom flight (the fly cheat's flags), steered by the fly input like the
// fly-up and fly-down keys. It is on only during a fly_to job and always ends with it.
void SetFlight(AActor *pmo, bool on)
{
	if (on) { pmo->flags2 |= MF2_FLY; pmo->flags |= MF_NOGRAVITY; }
	else { pmo->flags2 &= ~MF2_FLY; pmo->flags &= ~MF_NOGRAVITY; }
}

// Every flight ends here or in TickMove, and both report it as a flew event, which the run summary lists.
void FlewEvent(AActor *pmo, const char *result)
{
	Event(move.lev ? "levitated" : "flew", FStringf("\"result\":\"%s\",\"from\":[%.1f,%.1f,%.1f],\"to\":[%.1f,%.1f,%.1f]", result, move.start.X, move.start.Y, move.start.Z,
		pmo->X(), pmo->Y(), pmo->Z()).GetChars());
}

void EndJob(AActor *pmo, const char *result)
{
	if (move.active && move.fly && pmo) { if (!move.lev) SetFlight(pmo, false); FlewEvent(pmo, result ? result : "ended"); }
	if (move.active && result) Reply(move.id, FStringf("\"done\":true,\"result\":\"%s\"", result).GetChars());
	move.active = false;
}

void Run(FLevelLocals *Level, const std::string &line)
{
	AActor *pmo = Level->Players[consoleplayer]->mo;
	char id[64] = "", cmd[32] = "";
	int used = 0;
	if (sscanf(line.c_str(), "%63s %31s %n", id, cmd, &used) < 2) { Event("bad_line", FStringf("\"line\":%s", Quote(line.c_str()).GetChars()).GetChars()); return; }
	const char *rest = line.c_str() + used;
	if (!pmo) { Reply(id, "\"ok\":false,\"error\":\"no player\""); return; }
	DD_DebugPrintf("DDQA %s\n", line.c_str());

	if (!stricmp(cmd, "pos")) CmdPos(Level, id, pmo);
	else if (!stricmp(cmd, "actors"))
	{
		double radius = 4096;
		int limit = 40;
		char only[32] = "";
		sscanf(rest, "%lf %d %31s", &radius, &limit, only);
		CmdActors(Level, id, pmo, radius, limit, only);
	}
	else if (!stricmp(cmd, "move_to") || !stricmp(cmd, "fly_to"))
	{
		// fly_to x y z: rise to z, cross to (x, y), turn flight off and land there. Only for spots that would need
		// Levitate; qa.py goto uses it on the walk graph's levitation links only, and lists every flight.
		// fly_to x y z tolerance seconds lev: the same steering while the Levitate spell keeps the player flying.
		const bool fly = !stricmp(cmd, "fly_to");
		double x, y, z = 0, tolerance = fly ? 12 : 24, seconds = 30;
		char mode[8] = "";
		const int got = fly ? sscanf(rest, "%lf %lf %lf %lf %lf %7s", &x, &y, &z, &tolerance, &seconds, mode) : sscanf(rest, "%lf %lf %lf %lf", &x, &y, &tolerance, &seconds);
		if (got < (fly ? 3 : 2)) { Reply(id, fly ? "\"ok\":false,\"error\":\"fly_to x y z [tolerance] [seconds] [lev]\"" : "\"ok\":false,\"error\":\"move_to x y [tolerance] [seconds]\""); return; }
		const bool lev = fly && !stricmp(mode, "lev");
		if (lev && !(pmo->flags2 & MF2_FLY)) { Reply(id, "\"ok\":false,\"error\":\"not levitating\""); return; }
		EndJob(pmo, "replaced");
		EndAttack("replaced", pmo);
		move = MoveJob();
		move.id = id;
		move.active = true;
		move.goal = { x, y };
		move.tolerance = tolerance;
		move.start = pmo->Pos();
		move.startTic = move.lastProgressTic = Level->maptime;
		move.limitTics = int(seconds * TICRATE);
		move.fly = fly;
		move.goalZ = z;
		move.lev = lev;
		if (fly && !lev) SetFlight(pmo, true);
		Reply(id, FStringf("\"ok\":true,\"job\":\"%s\",\"fly\":%d,\"lev\":%d,\"from\":[%.1f,%.1f,%.1f]", id, fly, lev, pmo->X(), pmo->Y(), pmo->Z()).GetChars());
	}
	else if (!stricmp(cmd, "face"))	// face x y: turn toward a spot (a door before Use) and report when facing it.
	{
		double x, y;
		if (sscanf(rest, "%lf %lf", &x, &y) < 2) { Reply(id, "\"ok\":false,\"error\":\"face x y\""); return; }
		EndJob(pmo, "replaced");
		EndAttack("replaced", pmo);
		move = MoveJob();
		move.id = id;
		move.active = move.face = true;
		move.goal = { x, y };
		move.start = pmo->Pos();
		move.startTic = move.lastProgressTic = Level->maptime;
		move.limitTics = 2 * TICRATE;
		Reply(id, FStringf("\"ok\":true,\"job\":\"%s\"", id).GetChars());
	}
	else if (!stricmp(cmd, "exits"))	// The exits of the building or dungeon the player is in (Use one, facing it, to leave).
	{
		double e[5 * 16];
		const int n = DDTreadmill_SpaceExits(e, 16);
		FString list = "[";
		for (int i = 0; i < n; i++)
			list.AppendFormat("%s{\"x\":%.1f,\"y\":%.1f,\"z\":%.1f,\"nx\":%.3f,\"ny\":%.3f,\"dist\":%.0f}", i ? "," : "", e[5 * i], e[5 * i + 1], e[5 * i + 2], e[5 * i + 3], e[5 * i + 4],
				(DVector2(e[5 * i], e[5 * i + 1]) - pmo->Pos().XY()).Length());
		Reply(id, FStringf("\"ok\":true,\"exits\":%s]", list.GetChars()).GetChars());
	}
	else if (!stricmp(cmd, "doors"))	// The town map's building doors and dungeon entrances, nearest first.
	{
		static double d[7 * 512];
		const int n = DDTreadmill_TownDoors(d, 512);
		std::vector<int> order(n);
		for (int i = 0; i < n; i++) order[i] = i;
		auto dist = [&](int i) { return (DVector2(d[7 * i], d[7 * i + 1]) - pmo->Pos().XY()).Length(); };
		std::sort(order.begin(), order.end(), [&](int a, int b) { return dist(a) < dist(b); });
		FString list = "[";
		for (int k = 0; k < n && k < 40; k++)
		{
			const double *e = d + 7 * order[k];
			list.AppendFormat("%s{\"kind\":%d,\"target\":%d,\"x\":%.1f,\"y\":%.1f,\"z\":%.1f,\"nx\":%.3f,\"ny\":%.3f,\"dist\":%.0f}", k ? "," : "", int(e[5]), int(e[6]), e[0], e[1], e[2], e[3], e[4], dist(order[k]));
		}
		Reply(id, FStringf("\"ok\":true,\"total\":%d,\"doors\":%s]", n, list.GetChars()).GetChars());
	}
	else if (!stricmp(cmd, "autokill"))	// Setup: kill hostiles the player is about to bump into (TickAutokill).
	{
		autokill = strstr(rest, "off") == nullptr;
		Reply(id, FStringf("\"ok\":true,\"setup\":true,\"autokill\":%d", autokill).GetChars());
	}
	else if (!stricmp(cmd, "guns"))
	{
		char filter[64] = "";
		int limit = 30, offset = 0;
		sscanf(rest, "%63s %d %d", filter, &limit, &offset);
		CmdGuns(id, pmo, filter, limit, offset);
	}
	else if (!stricmp(cmd, "equip"))
	{
		char name[64] = "";
		sscanf(rest, "%63s", name);
		CmdEquip(id, pmo, name);
	}
	else if (!stricmp(cmd, "spawn"))
	{
		char name[64] = "";
		double dist = 192;
		sscanf(rest, "%63s %lf", name, &dist);
		CmdSpawn(Level, id, pmo, name, dist);
	}
	else if (!stricmp(cmd, "damage")) CmdDamage(id, rest);
	else if (!stricmp(cmd, "attack")) StartAttack(Level, id, pmo, rest);
	else if (!stricmp(cmd, "stop"))
	{
		EndAttack("stopped", pmo);
		EndJob(pmo, "stopped");
		Reply(id, "\"ok\":true");
	}
	else if (!stricmp(cmd, "use"))	// One press of the player's own Use button.
	{
		qaPress |= BT_USE;
		Reply(id, "\"ok\":true");
	}
	else if (!stricmp(cmd, "god"))	// Setup: the player's god mode flag.
	{
		const bool on = strstr(rest, "off") == nullptr;
		if (on) pmo->player->cheats |= CF_GODMODE;
		else pmo->player->cheats &= ~CF_GODMODE;
		Reply(id, FStringf("\"ok\":true,\"setup\":true,\"god\":%d", on).GetChars());
	}
	else if (!stricmp(cmd, "teleport"))	// Setup movement: not honest, and recorded as such.
	{
		double x, y, z = NAN, angle = NAN;
		if (sscanf(rest, "%lf %lf %lf %lf", &x, &y, &z, &angle) < 2) { Reply(id, "\"ok\":false,\"error\":\"teleport x y [z|nan] [angle]\""); return; }
		const DVector3 old = pmo->Pos();
		pmo->SetOrigin(DVector3(x, y, std::isnan(z) ? pmo->Z() : z), false);
		if (std::isnan(z)) pmo->SetZ(pmo->floorz);
		pmo->Vel.Zero();
		if (!std::isnan(angle)) pmo->Angles.Yaw = DAngle::fromDeg(angle);
		const bool fits = P_TestMobjLocation(pmo);
		if (!fits) pmo->SetOrigin(old, false);
		Reply(id, FStringf("\"ok\":%s,\"setup\":true,%s", fits ? "true" : "false,\"error\":\"blocked\"", Where(pmo).GetChars()).GetChars());
	}
	else if (!stricmp(cmd, "kill"))	// Setup: the normal damage path with the player as inflictor and source.
	{
		char ref[32] = "";
		sscanf(rest, "%31s", ref);
		AActor *mo = FindRef(Level, ref);
		if (!mo || mo->health <= 0) { Reply(id, "\"ok\":false,\"error\":\"no living actor with that ref or Daggerfall id\""); return; }
		const int before = mo->health;
		setupKill = true;	// Not a gun's hit: the tally leaves it out.
		const int taken = P_DamageMobj(mo, pmo, pmo, 100000, NAME_None);
		setupKill = false;
		Reply(id, FStringf("\"ok\":true,\"setup\":true,\"class\":%s,\"taken\":%d,\"health\":[%d,%d],\"dead\":%d", Quote(mo->GetClass()->TypeName.GetChars()).GetChars(),
			taken, before, mo->health, mo->health <= 0).GetChars());
	}
	else Reply(id, FStringf("\"ok\":false,\"error\":\"unknown command %s\"", cmd).GetChars());
}

void TickMove(FLevelLocals *Level, AActor *pmo)
{
	if (!move.active) return;
	const double d = (move.goal - pmo->Pos().XY()).Length();
	const int now = Level->maptime;
	const char *result = nullptr;
	if (move.face)
	{
		const DVector2 to = move.goal - pmo->Pos().XY();
		if (fabs(remainder(atan2(to.Y, to.X) * 57.29577951308232 - pmo->Angles.Yaw.Degrees(), 360.)) < 3) result = "faced";
		else if (now - move.startTic > move.limitTics) result = "timeout";
	}
	else if (move.fly && d <= move.tolerance && !move.landing && pmo->Z() >= move.goalZ - 2)
	{
		if (!move.lev) SetFlight(pmo, false);	// Over the goal: flight off, and gravity lands the player (Levitate: fly down).
		move.landing = true;
		move.lastProgressTic = now;
	}
	if (move.landing)
	{
		if (pmo->Z() <= pmo->floorz + 1 && (move.lev || pmo->Vel.Z == 0)) result = pmo->floorz >= move.goalZ - 8 ? "arrived" : "missed";
		else if (now - move.lastProgressTic > TICRATE * 3) result = "stuck";
	}
	else if (d <= move.tolerance && !move.fly) result = "arrived";
	else if (now - move.startTic > move.limitTics) result = "timeout";
	else
	{
		// A flight counts climbing toward the goal height as progress too.
		const double left = move.fly ? d + fabs(move.goalZ + 8 - pmo->Z()) : d;
		if (left < move.bestDist - 2) { move.bestDist = left; move.lastProgressTic = now; }
		if (now - move.lastProgressTic > TICRATE * 2) result = "stuck";
	}
	if (pmo->health <= 0) result = "died";
	if (!result) return;
	if (move.fly && !move.lev) SetFlight(pmo, false);
	move.active = false;
	FString flew = move.fly ? FStringf(",\"flew\":true,\"fly_from\":[%.1f,%.1f,%.1f],\"goal_z\":%.1f", move.start.X, move.start.Y, move.start.Z, move.goalZ) : FString();
	Reply(move.id, FStringf("\"done\":true,\"result\":\"%s\",\"honest\":true%s,\"dist\":%.1f,\"tics\":%d,\"travelled\":%.1f,%s", result, flew.GetChars(), d,
		now - move.startTic, (pmo->Pos() - move.start).Length(), Where(pmo).GetChars()).GetChars());
	if (move.fly) FlewEvent(pmo, result);
}

// autokill: a living hostile monster touching the player, or in the spot the player will be in four tics, dies through
// P_DamageMobj with the player as source, as the kill command does, so Daggerfall's quests and kill counts see it.
// Townspeople and guards count only while they are after the player.
void TickAutokill(FLevelLocals *Level, AActor *pmo)
{
	if (!autokill || pmo->health <= 0) return;
	const DVector2 ahead = pmo->Pos().XY() + pmo->Vel.XY() * 4;
	auto it = Level->GetThinkerIterator<AActor>();
	while (AActor *mo = it.Next())
	{
		if (mo == pmo || mo->health <= 0 || !(mo->flags3 & MF3_ISMONSTER) || !(mo->flags & MF_SHOOTABLE) || (mo->flags & MF_FRIENDLY)) continue;
		const char *kind = Kind(mo);
		if (kind && (!strcmp(kind, "npc") || !strcmp(kind, "guard")) && mo->target != pmo) continue;
		if (mo->Z() > pmo->Top() + 8 || mo->Top() < pmo->Z() - 8) continue;
		const double reach = pmo->radius + mo->radius + 8;
		if ((mo->Pos().XY() - pmo->Pos().XY()).Length() > reach && (mo->Pos().XY() - ahead).Length() > reach) continue;
		const DVector3 at = mo->Pos();
		const uint64_t df = mo->ddRecordId;
		FString cls = mo->GetClass()->TypeName.GetChars();
		setupKill = true;	// Not a gun's hit: the tally leaves it out.
		P_DamageMobj(mo, pmo, pmo, 100000, NAME_None);
		setupKill = false;
		Event("autokill", FStringf("\"class\":%s,\"df\":\"%016" PRIx64 "\",\"at\":[%.0f,%.0f,%.0f],\"dead\":%d", Quote(cls.GetChars()).GetChars(), df,
			at.X, at.Y, at.Z, mo->health <= 0).GetChars());
	}
}
}

// Between tics, from DD_BridgeFrame: reads new inbox lines and reports pauses (a menu or a Daggerfall window).
void DD_QaFrame()
{
	static bool inited;
	if (!inited)
	{
		inited = true;
		const char *dir = nullptr;
		for (int i = 1; i + 1 < Args->NumArgs(); i++)
			if (!stricmp(Args->GetArg(i), "-ddqa")) dir = Args->GetArg(i + 1);
		if (dir)
		{
			qaDir = dir;
			DD_DebugPrintf("DDQA channel %s\n", dir);
			Event("hello", FStringf("\"inbox\":%s", Quote((qaDir + "/inbox.txt").GetChars()).GetChars()).GetChars());
		}
	}
	if (qaDir.IsEmpty()) return;

	const bool pausedNow = paused || menuactive != 0;
	if (pausedNow != lastPaused) { lastPaused = pausedNow; Event(pausedNow ? "paused" : "resumed", FStringf("\"menu\":%d", (int)menuactive).GetChars()); }
	const bool inLevel = gamestate == GS_LEVEL;
	if (inLevel != lastInLevel) { lastInLevel = inLevel; Event(inLevel ? "level" : "left_level", ""); }

	const uint64_t now = I_msTime();
	if (now < nextPoll) return;
	nextPoll = now + 25;
	FILE *f = fopen((qaDir + "/inbox.txt").GetChars(), "rb");
	if (!f) return;
	fseek(f, 0, SEEK_END);
	const long size = ftell(f);
	if (size < inboxPos) inboxPos = 0;
	std::string chunk(size_t(size - inboxPos), '\0');
	fseek(f, inboxPos, SEEK_SET);
	const size_t got = chunk.empty() ? 0 : fread(&chunk[0], 1, chunk.size(), f);
	fclose(f);
	chunk.resize(got);
	size_t start = 0, end;
	while ((end = chunk.find('\n', start)) != std::string::npos)
	{
		std::string line = chunk.substr(start, end - start);
		start = end + 1;
		while (!line.empty() && (line.back() == '\r' || line.back() == ' ')) line.pop_back();
		if (line.empty()) continue;
		const size_t space = line.find(' ');
		if (space != std::string::npos && line.compare(space + 1, 4, "con ") == 0)	// Console command, e.g. screenshot.
		{
			AddCommandString(line.c_str() + space + 5);
			Out(FStringf("{\"id\":%s,\"ok\":true,\"console\":true}", Quote(line.substr(0, space).c_str()).GetChars()));
		}
		else pending.push_back(line);
	}
	inboxPos += long(start);
}

// Inside the tic, from DDTreadmill_Tick.
void DD_QaTick(FLevelLocals *Level)
{
	if (qaDir.IsEmpty() || Level != primaryLevel) return;
	AActor *pmo = Level->Players[consoleplayer]->mo;
	while (!pending.empty())
	{
		const std::string line = pending.front();
		pending.pop_front();
		Run(Level, line);
	}
	if (pmo) TickMove(Level, pmo);
	if (pmo) TickAttack(Level, pmo);
	if (pmo) TickAutokill(Level, pmo);
}

// From G_BuildTiccmd: adds the QA job's steering to the player's own input, as keys and a mouse would.
void DD_QaInput(int &forward, int &side, int &fly, uint32_t &buttons, uint32_t &viewAngle, short &pitch)
{
	if (qaDir.IsEmpty()) return;
	buttons |= qaPress;
	qaPress = 0;
	if (attack.active && attack.aim && gamestate == GS_LEVEL && players[consoleplayer].mo)	// Lock on: turn and look toward the target.
	{
		AActor *pmo = players[consoleplayer].mo;
		const double yaw = clamp(remainder(attack.wantYaw - pmo->Angles.Yaw.Degrees(), 360.) * 0.6, -45., 45.);
		const double look = clamp((attack.wantPitch - pmo->Angles.Pitch.Degrees()) * 0.6, -20., 20.);
		viewAngle += uint32_t(int(yaw / 360. * 4294967296.));
		pitch = short(clamp(pitch - look * 65536. / 360., -32767., 32767.));	// The game lowers the view by pitch input.
		if (attack.fire && attack.readyHeld % 6 != 5) buttons |= BT_ATTACK;
		return;
	}
	if (!move.active || gamestate != GS_LEVEL || !players[consoleplayer].mo) return;
	AActor *pmo = players[consoleplayer].mo;
	if (move.landing)
	{
		if (!move.lev) return;
		fly -= 768;	// Levitating over the goal: fly down onto it with the fly-down key, holding the spot.
		const DVector2 off = move.goal - pmo->Pos().XY();
		const double len = off.Length(), yaw = pmo->Angles.Yaw.Radians();
		if (len > 3)
		{
			forward += int(forwardmove[0] * (off.X * cos(yaw) + off.Y * sin(yaw)) / len);
			side += int(sidemove[0] * (off.X * sin(yaw) - off.Y * cos(yaw)) / len);
		}
		return;
	}
	const DVector2 to = move.goal - pmo->Pos().XY();
	if (move.fly)	// Fly up or down to just over the goal's floor, as the fly keys would, and cross only once above it.
	{
		const double dz = move.goalZ + 8 - pmo->Z();
		fly += int(clamp(dz * 64, -768., 768.));
		if (dz > 6)	// Rising: hold the take-off spot with the move and strafe keys, so drift cannot carry it under the ledge.
		{
			const DVector2 off = move.start.XY() - pmo->Pos().XY();
			const double len = off.Length(), yaw = pmo->Angles.Yaw.Radians();
			if (len > 3)
			{
				forward += int(forwardmove[0] * (off.X * cos(yaw) + off.Y * sin(yaw)) / len);
				side += int(sidemove[0] * (off.X * sin(yaw) - off.Y * cos(yaw)) / len);
			}
			return;
		}
	}
	const double want = atan2(to.Y, to.X) * 57.29577951308232;
	double delta = remainder(want - pmo->Angles.Yaw.Degrees(), 360.);
	delta = clamp(delta * 0.6, -60., 60.);	// Commands are built ahead of the tic that applies them, so turn part way.
	viewAngle += uint32_t(int(delta / 360. * 4294967296.));
	if (fabs(delta) >= 45 || move.face) return;
	if (move.tolerance <= 8 && !move.fly)	// A precise stop: release, or tap back, when the slide (about 10x speed) would overshoot.
	{
		const double slide = (pmo->Vel.X * to.X + pmo->Vel.Y * to.Y) / std::max(to.Length(), 1e-6) * 10;
		if (slide > to.Length() + 16) forward -= forwardmove[0];
		else if (slide < to.Length()) forward += forwardmove[0];
		return;
	}
	if (move.fly) forward += forwardmove[0] / (to.Length() > 64 ? 1 : 2);	// Cross slowly: the landing has no friction to stop a slide.
	else forward += forwardmove[to.Length() > 96 ? 1 : 0];	// Run once roughly facing the goal; walk the last stretch.
}

// Test only, through the QA channel's "con": closes the open Daggerfall window (a shop's greeting box holds Doom paused
// until a player dismisses it). Does nothing without -ddqa.
void DD_BridgeTestCloseUi();
CCMD(dd_qa_closeui)
{
	if (!qaDir.IsEmpty()) DD_BridgeTestCloseUi();
}
