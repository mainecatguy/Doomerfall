// [Doomerfall] Doom's side of city guards. Daggerfall spawns its guards as usual, keeps them inert, and sends
// DFB_KIND_GUARD_SPAWN for each. This puts a hostile UZDoom bot in a free player slot for each one: Doomguy's pawn
// with one random vanilla weapon (never the BFG), drawn with the Daggerfall guard's sprite (archive 399). The guard id
// lives in the pawn's ddRecordId, so dd_guards.h can tell guard bots apart; the bot code hunts players with them.
// A guard bot never respawns: its slot is freed and Daggerfall keeps its corpse (dd_townsfolk.cpp). All guard bots leave at a level change.
// A save keeps the living ones, and a load brings them back as they were (DD_GuardsSerialize).
// Outdoors a spawn comes in Daggerfall world units. Daggerfall keeps its outdoor guards while Doom is on another map, as
// Daggerfall Unity does: each outdoor map asks for them once (DFB_KIND_GUARDS_REQUEST), and on leaving a map Doom
// reports where each outdoor bot stood (DFB_KIND_GUARD_PLACE), so it comes back there.
// Passive guard bots: each passive Daggerfall marker (RDB Action 99, flagged by the converter) becomes the same bot,
// drawn with that marker's own Daggerfall mobile archive and armed with a projectile weapon. It keeps the placement's
// monster id, so its death is an ordinary monster death (dd_monsters.cpp). As Daggerfall Unity with enemy infighting
// on: monsters may attack it, and it fights the monsters it sees while otherwise holding its post. It leaves the player
// alone until the player hurts any passive guard bot, or Daggerfall runs MakeEnemiesHostile (a failed pickpocket, a
// castle trespass, a quest; DoomerfallPassiveGuards.cs): then all of them turn hostile together, hunt the player, and
// jump about while they fight. Hurting or killing one is no crime, as in Daggerfall Unity.
// Nothing here runs until Daggerfall sends a guard or a converted map has a passive marker.

#include <cinttypes>
#include <cstdio>
#include <cstring>
#include <vector>

#include "../../bridge/doomerfall_bridge.h"
#include "actor.h"
#include "b_bot.h"
#include "d_netinf.h"
#include "d_player.h"
#include "dd_guards.h"
#include "dd_lootrng.h"
#include "doomstat.h"
#include "events.h"
#include "g_levellocals.h"
#include "gamestate.h"
#include "m_random.h"
#include "p_local.h"
#include "p_maputl.h"
#include "printf.h"
#include "r_data/r_translate.h"
#include "serializer.h"
#include "texturemanager.h"
#include "playsim/dd_log.h" // [Doomerfall]
#include "playsim/dd_dftextures.h"
#include "playsim/dd_treadmill.h"

bool DD_MobileSprite(AActor *mo, int archive, int base, double facing, AActor *camera);
void DD_CorpseFell(dfb_session *session, AActor *mo, uint64_t id, bool interior, double worldX, double worldZ);
void P_UnPredictClient();

static FRandom pr_ddguard("DDGuard");

namespace
{
constexpr int GuardArchive = 399;	// Knight_CityWatch's texture
constexpr int MoveRecords = 0, AttackRecords = 5, HurtRecords = 10, IdleRecord = 15;
constexpr double Spread = 40;

struct Pending { uint64_t id; uint32_t context; int32_t target; DVector2 pos; int index; int number = 0; bool passive = false; int mobile = 0, flags = 0; };
// A living guard bot as a save keeps it, spawned again after the load exactly as it was.
struct Saved { uint64_t id, loot; DVector3 pos; double yaw; int health, ammo, kind, archive, mobile, outdoor; DVector2 world; };
struct Arm { const char *weapon, *ammo; int amount; };

// Vanilla Doom's weapons except the BFG and the fist, with enough ammo to keep firing.
const Arm Arms[] = {
	{ "Pistol", "Clip", 200 }, { "Shotgun", "Shell", 50 }, { "SuperShotgun", "Shell", 50 }, { "Chaingun", "Clip", 300 },
	{ "RocketLauncher", "RocketAmmo", 40 }, { "PlasmaRifle", "Cell", 300 }, { "Chainsaw", nullptr, 0 },
};

// Projectile weapons only for passive guards (owner, 2026-11-26: "fire projectile weapons if attacked").
const Arm PassiveArms[] = { { "RocketLauncher", "RocketAmmo", 40 }, { "PlasmaRifle", "Cell", 300 } };

// Daggerfall's mobile archives (EnemyBasics: MaleTexture, FemaleTexture, CorpseTexture). Monsters 0-42 use archive
// 255 + id (39 has none); the classes 128-146 are below, and every class leaves corpse 380-1.
const int ClassMale[19] = { 486, 476, 490, 478, 486, 490, 484, 484, 480, 484, 484, 480, 488, 482, 482, 488, 488, 488, 399 };
const int ClassFemale[19] = { 485, 475, 489, 477, 485, 489, 483, 483, 479, 483, 483, 479, 487, 481, 481, 487, 487, 487, 399 };
const uint16_t MonsterCorpse[43][2] = {
	{401, 1}, {406, 5}, {406, 3}, {401, 0}, {401, 2}, {401, 3}, {401, 4}, {96, 2}, {406, 0}, {96, 5}, {406, 2}, {305, 1}, {96, 2}, {406, 4},
	{96, 5}, {306, 1}, {406, 1}, {306, 4}, {306, 0}, {306, 5}, {401, 5}, {96, 2}, {96, 1}, {306, 0}, {96, 2}, {400, 3}, {400, 2}, {400, 1},
	{96, 3}, {400, 6}, {96, 3}, {400, 4}, {306, 2}, {306, 3}, {96, 0}, {405, 2}, {405, 1}, {405, 0}, {405, 3}, {380, 1}, {96, 0}, {305, 0}, {305, 2} };
constexpr int PassiveFlagFemale = 0x200, PassiveFlagMale = 0x400;	// EnemyRoster.FemaleFlag, MaleFlag

int ArchiveFor(int mobile, int flags, uint64_t id)
{
	if (mobile >= 0 && mobile <= 42 && mobile != 39) return 255 + mobile;
	if (mobile < 128 || mobile > 146) return GuardArchive;
	// Daggerfall picks an unspecified gender at random; the id stands in for the roll, so it is the same every visit.
	const bool female = (flags & PassiveFlagFemale) ? true : (flags & PassiveFlagMale) ? false : ((id >> 13) & 1) != 0;
	return (female ? ClassFemale : ClassMale)[mobile - 128];
}

enum PassiveKind : uint8_t { NotPassive, Holding, Provoked };
PassiveKind passiveKind[MAXPLAYERS];
int slotArchive[MAXPLAYERS], slotMobile[MAXPLAYERS];
bool makeHostile;	// Daggerfall ran MakeEnemiesHostile
constexpr int RetargetTics = 8;
constexpr double FoeRange = 2048;

std::vector<Pending> pending;
std::vector<Saved> restoring;	// read from a save, spawned at the next frame
constexpr double DoomPerDf = 0.75;
bool askOutdoors = true;	// Outdoor guards have not been asked for on this map yet.
DVector2 lastWorld[MAXPLAYERS];	// Each outdoor guard bot's latest Daggerfall world position (x east, y north).
bool outdoorSlot[MAXPLAYERS];
dfb_session *guardSession;	// The session of the latest frame, for reports at a level change.
uint32_t currentContext;
int32_t currentTarget = -1;
bool spaceValid;

void Arm(AActor *mo, const struct Arm &arm)
{
	player_t *p = mo->player;
	std::vector<AActor *> drop;
	for (AActor *item = mo->Inventory; item; item = item->Inventory)
		if (item->IsKindOf(NAME_Weapon)) drop.push_back(item);
	p->ReadyWeapon = nullptr;
	p->PendingWeapon = (AActor *)WP_NOCHANGE;
	for (AActor *item : drop) item->Destroy();
	PClassActor *weaponClass = PClass::FindActor(arm.weapon);
	AActor *weapon = weaponClass ? mo->GiveInventoryType(weaponClass) : nullptr;
	if (arm.ammo)
		if (PClassActor *ammoClass = PClass::FindActor(arm.ammo))
		{
			AActor *ammo = mo->FindInventory(ammoClass);
			if (!ammo) ammo = mo->GiveInventoryType(ammoClass);
			if (ammo) ammo->IntVar(NAME_Amount) = arm.amount;
		}
	if (weapon) p->PendingWeapon = weapon;
}

// Whether a pawn could walk straight from `from` to `to`: no one-sided or blocking line, and every opening on the way
// tall enough and within a step. Without this a spot past the door line (a closed door or the void) can pass.
bool Reachable(FLevelLocals *Level, AActor *mo, const DVector2 &from, const DVector2 &to)
{
	sector_t *start = Level->PointInSector(from);
	const double floor = start->floorplane.ZatPoint(from);
	FPathTraverse it(Level, from.X, from.Y, to.X, to.Y, PT_ADDLINES);
	while (intercept_t *in = it.Next())
	{
		const line_t *ld = in->d.line;
		if (!ld->backsector || (ld->flags & (ML_BLOCKING | ML_BLOCK_PLAYERS | ML_BLOCKEVERYTHING))) return false;
		FLineOpening open;
		P_LineOpening(open, mo, ld, it.InterceptPoint(in));
		if (open.range < mo->Height || open.bottom - floor > mo->MaxStepHeight || open.top - floor < mo->Height) return false;
	}
	return true;
}

// A free spot near the requested one that does not overlap a wall, a guard, or the player, and that a guard could
// walk to from the requested one.
void Settle(AActor *mo, const DVector2 &at, int index)
{
	static const DVector2 rings[] = { {0, 0}, {1, 0}, {-1, 0}, {0, 1}, {0, -1}, {1, 1}, {-1, -1}, {1, -1}, {-1, 1}, {2, 0}, {-2, 0}, {0, 2}, {0, -2} };
	const int n = int(sizeof(rings) / sizeof(rings[0]));
	auto place = [mo](const DVector2 &to) {
		mo->SetOrigin(DVector3(to, mo->Z()), false);
		P_FindFloorCeiling(mo, FFCF_ONLYSPAWNPOS);
		mo->SetZ(mo->floorz);
	};
	bool placed = false;
	for (int i = 0; i < n && !placed; i++)
	{
		const DVector2 to = at + rings[(i + index) % n] * Spread;
		place(to);
		bool crowded = false;
		for (int k = 0; k < MAXPLAYERS && !crowded; k++)
			if (playeringame[k] && players[k].mo && players[k].mo != mo && (players[k].mo->Pos().XY() - to).Length() < mo->radius * 2) crowded = true;
		placed = !crowded && P_TestMobjLocation(mo) && Reachable(mo->Level, mo, at, to);
	}
	if (!placed) place(at);	// Overlapping inside the room beats standing outside it.
	mo->ClearInterpolation();
}

// Outdoors, a Doom position in Daggerfall world units: the treadmill's mapping is a plain 0.75 scale around the player.
bool WorldOf(const AActor *mo, DVector2 &world)
{
	double px, py, pz, yaw;
	const AActor *pmo = mo->Level->Players[consoleplayer]->mo;
	if (!pmo || DDTreadmill_PlayerWorld(px, py, pz, yaw) != DD_AREA_EXTERIOR) return false;
	world = DVector2(px, py) + (mo->Pos().XY() - pmo->Pos().XY()) / DoomPerDf;
	return true;
}

// A guard's weapon follows from its id (place, in-game time and call number, all fixed; never Doom's time-seeded
// stream), so the same guard at the same place and time carries the same weapon, and an outdoor guard keeps it
// after each map change and a load.
const struct Arm &ArmFor(uint64_t id, bool passive)
{
	const unsigned roll = unsigned((id ^ (id >> 29)) * 0x9E3779B97F4A7C15ull >> 40);
	const unsigned passiveRoll = unsigned(((id ^ 0x70617373ull) ^ ((id ^ 0x70617373ull) >> 29)) * 0x9E3779B97F4A7C15ull >> 40);
	return passive ? PassiveArms[passiveRoll % (sizeof(PassiveArms) / sizeof(PassiveArms[0]))] : Arms[roll % (sizeof(Arms) / sizeof(Arms[0]))];
}

void Spawn(FLevelLocals *Level, const Pending &g, const Saved *saved = nullptr)
{
	if (!g.passive && g.context == DFB_WORLD_EXTERIOR)	// Daggerfall sends its outdoor guards again on each request.
		for (int i = 0; i < MAXPLAYERS; i++)
			if (playeringame[i] && players[i].mo && players[i].mo->ddRecordId == g.id) return;
	int slot = -1;
	for (int i = 0; i < MAXPLAYERS; i++)
		if (!playeringame[i]) { slot = i; break; }
	if (slot < 0) { DD_DebugPrintf("DDGUARD no free player slot for %016" PRIx64 "\n", g.id); return; }

	static const char info[] = "\\name\\Guard\\autoaim\\0\\skin\\base";
	TArrayView<uint8_t> stream((uint8_t *)info, uint32_t(sizeof(info)));
	D_ReadUserInfoStrings(slot, stream, false);
	player_t &p = players[slot];
	// Like FCajunMaster::DoAddBot, except that it leaves multiplayer off and spawns here instead of at a start.
	p.Bot = Level->CreateThinker<DBot>();
	p.Bot->player = &p;
	p.Bot->skill = { 85, 70, 85, 60 };	// aiming, perfection, reaction, self-preservation, out of 100
	playeringame[slot] = true;
	p.mo = nullptr;
	p.playerstate = PST_ENTER;
	// A plain Doom pawn, not the human's class: a DRLA class pawn aims and holds fire with a vanilla weapon but never
	// shoots. SpawnPlayer keeps a class that is already set.
	if (PClassActor *doomPlayer = PClass::FindActor("DoomPlayer"); doomPlayer && doomPlayer->IsDescendantOf(NAME_PlayerPawn))
		p.cls = doomPlayer;
	FPlayerStart start;
	start.pos = DVector3(g.pos, 0);
	start.angle = 0;
	start.type = int16_t(slot + 1);
	AActor *mo = Level->SpawnPlayer(&start, slot);
	if (!mo) { Level->BotInfo.ClearPlayer(slot, false); DD_DebugPrintf("DDGUARD could not spawn %016" PRIx64 "\n", g.id); return; }
	mo->ddRecordId = g.id;
	// Its fixed seed (the Luck drop roll, DD_GuardSeed): the building's map and the guard's running number among the
	// guards Daggerfall called in that building in this game (dfb_guard_spawn.number; Daggerfall saves the count, so a
	// reload repeats it), the same in every game. Saved with the pawn.
	uint64_t where = 0xcbf29ce484222325ull;
	for (const char *c = Level->MapName.GetChars(); *c; c++) where = (where ^ uint8_t(tolower(*c))) * 0x100000001b3ull;
	// A passive guard has no such number; its id is its marker's, so it is the same in every game.
	mo->ddLootId = saved ? saved->loot : DD_LootSeedOf(g.passive ? where ^ g.id : where ^ (uint64_t(g.number) << 48), 0x6775617264736565ull);
	mo->flags &= ~MF_FRIENDLY;	// Players are teammates only while both are friendly, so the player can hurt guards and they the player.
	mo->Translation = NO_TRANSLATION;
	if (saved)
	{
		// Where the save had it, facing as it did.
		mo->SetOrigin(saved->pos, false);
		P_FindFloorCeiling(mo, FFCF_ONLYSPAWNPOS);
		mo->Angles.Yaw = DAngle::fromDeg(saved->yaw);
		mo->ClearInterpolation();
	}
	else
	{
		Settle(mo, g.pos, g.index);
		if (AActor *pmo = Level->Players[consoleplayer]->mo) mo->Angles.Yaw = mo->AngleTo(pmo);
	}
	Level->localEventManager->PlayerEntered(slot, false);
	const struct Arm &arm = ArmFor(g.id, g.passive);
	Arm(mo, arm);
	passiveKind[slot] = g.passive ? Holding : NotPassive;
	slotArchive[slot] = g.passive ? ArchiveFor(g.mobile, g.flags, g.id) : GuardArchive;
	slotMobile[slot] = g.mobile;
	outdoorSlot[slot] = !g.passive && g.context == DFB_WORLD_EXTERIOR;
	lastWorld[slot] = DVector2(0, 0);
	if (outdoorSlot[slot]) WorldOf(mo, lastWorld[slot]);
	if (saved)
	{
		p.health = mo->health = saved->health;
		passiveKind[slot] = PassiveKind(saved->kind);
		slotArchive[slot] = saved->archive;
		outdoorSlot[slot] = saved->outdoor != 0;
		lastWorld[slot] = saved->world;
		if (arm.ammo && saved->ammo >= 0)
			if (AActor *ammo = mo->FindInventory(PClass::FindActor(arm.ammo))) ammo->IntVar(NAME_Amount) = saved->ammo;
		// A provoked passive guard still hunts the player (ProvokeAll).
		if (passiveKind[slot] == Provoked) p.Bot->enemy = Level->Players[consoleplayer]->mo;
	}
	DD_MobileSprite(mo, slotArchive[slot], g.passive ? IdleRecord : MoveRecords, mo->Angles.Yaw.Degrees(), Level->Players[consoleplayer]->camera);
	DD_DebugPrintf("DDGUARD %s %s%016" PRIx64 " in slot %d with %s at %.1f,%.1f, mobile %d archive %d health %d%s\n", saved ? "restored" : "spawned", g.passive ? "passive " : "", g.id, slot,
		arm.weapon, mo->X(), mo->Y(), g.mobile, slotArchive[slot], mo->health, passiveKind[slot] == Provoked ? ", provoked" : "");
}

int RecordsFor(AActor *mo)
{
	// The player pawn's attack states are one state each, and its pain is two.
	if (DD_PassiveGuardHolds(mo) && !(mo->player->Bot && mo->player->Bot->enemy)) return IdleRecord;
	FState *s = mo->state, *pain = mo->FindState(NAME_Pain);
	if (s && (s == mo->FindState(NAME_Missile) || s == mo->FindState(NAME_Melee))) return AttackRecords;
	if (s && pain && (s == pain || s == pain->NextState)) return HurtRecords;
	return mo->Vel.XY().LengthSquared() > 0.25 ? MoveRecords : IdleRecord;
}

// A dead guard's pawn is hidden behind the Daggerfall corpse laid at its death, and gives its slot back.
void Bury(FLevelLocals *Level, int slot)
{
	AActor *body = players[slot].mo;
	body->renderflags |= RF_INVISIBLE;	// DD_CorpseFell laid Daggerfall's corpse in its place
	if (passiveKind[slot] != NotPassive)
	{
		// A passive guard's body shows its Daggerfall corpse where it fell. Daggerfall's monster ledger keeps it dead.
		const int mobile = slotMobile[slot];
		const bool creature = mobile >= 0 && mobile <= 42;
		const DDDfImage image = DD_DfBillboard(creature ? MonsterCorpse[mobile][0] : 380, creature ? MonsterCorpse[mobile][1] : 1, 0);
		if (image.tex.isValid()) { body->picnum = image.tex; body->Scale = image.scale; body->renderflags &= ~(RF_INVISIBLE | RF_XFLIP); }
		passiveKind[slot] = NotPassive;
	}
	// Nothing may keep pointing at the slot once it is reset, or its next think reads a player with no pawn.
	auto it = Level->GetThinkerIterator<AActor>();
	while (AActor *mo = it.Next())
		if (mo->player == &players[slot]) mo->player = nullptr;
	players[slot].mo = nullptr;
	players[slot].camera = nullptr;
	DD_DebugPrintf("DDGUARD buried slot %d\n", slot);
	Level->BotInfo.ClearPlayer(slot, false);
}
}

bool DD_GuardsEvent(const dfb_event &e)
{
	if (e.kind == DFB_KIND_ENEMIES_HOSTILE) { makeHostile = true; return true; }
	if (e.kind != DFB_KIND_GUARD_SPAWN) return false;
	dfb_guard_spawn g;
	memcpy(&g, e.payload, sizeof(g));
	pending.push_back({ g.id, g.context, g.target, DVector2(g.x, g.y), g.index, g.number });
	return true;
}

namespace
{
// The player (not a bot or a monster) dealt this slot's last damage.
bool HurtByPlayer(int slot)
{
	const AActor *a = players[slot].attacker;
	return a && a->player && !a->player->Bot;
}

// All passive guards turn on the player together (GameManager.MakeEnemiesHostile).
void ProvokeAll(AActor *hunted, const char *why)
{
	int count = 0;
	for (int k = 0; k < MAXPLAYERS; k++)
		if (passiveKind[k] == Holding)
		{
			passiveKind[k] = Provoked;
			count++;
			// As EnemyMotor.MakeEnemyHostileToAttacker: they know who to hunt, even in a dark court out of sight.
			if (players[k].Bot) players[k].Bot->enemy = hunted;
		}
	if (count) DD_DebugPrintf("DDGUARD %d passive guards turn hostile: %s\n", count, why);
}

// The player hurting one passive guard, or Daggerfall's own MakeEnemiesHostile.
void Provoke()
{
	for (int i = 0; i < MAXPLAYERS; i++)
		if (playeringame[i] && players[i].mo && passiveKind[i] == Holding && HurtByPlayer(i))
		{
			ProvokeAll(players[i].attacker, "the player hurt one");
			break;
		}
	if (makeHostile) ProvokeAll(players[consoleplayer].mo, "Daggerfall made enemies hostile");
	makeHostile = false;
}

// Daggerfall's team (EnemyBasics) of the mobiles that passive markers hold: the human classes, rat, orcs, the Vampire
// Ancient and the Ancient Lich. Any other mobile is treated as a team of its own.
int TeamOf(int mobile)
{
	switch (mobile)
	{
	case 7: case 21: case 24: return 1000;	// Orcs
	case 30: case 33: return 1001;	// Undead
	case 133: case 135: case 136: case 138: case 139: case 143: return 1002;	// Criminals
	}
	return mobile >= 128 ? 1003 /* KnightsAndMages */ : mobile;
}

// The nearest living foe the guard sees: a hostile monster, or a passive guard of another team. The Doom monsters here
// carry no Daggerfall team, so each counts as another team, for orc guards too.
AActor *MonsterFoe(AActor *guard)
{
	AActor *best = nullptr;
	double closest = FoeRange;
	auto it = guard->Level->GetThinkerIterator<AActor>();
	while (AActor *mo = it.Next())
	{
		if (!(mo->flags3 & MF3_ISMONSTER) || !(mo->flags & MF_SHOOTABLE) || (mo->flags & (MF_FRIENDLY | MF_CORPSE)) || mo->health <= 0) continue;
		const double d = guard->Distance2D(mo);
		if (d < closest && P_CheckSight(guard, mo, SF_IGNOREVISIBILITY)) { closest = d; best = mo; }
	}
	for (int i = 0; i < MAXPLAYERS; i++)
	{
		AActor *mo = playeringame[i] ? players[i].mo : nullptr;
		if (!mo || mo == guard || mo->health <= 0 || !DD_IsPassiveGuardBot(mo) || DD_SamePassiveTeam(guard, mo)) continue;
		const double d = guard->Distance2D(mo);
		if (d < closest && P_CheckSight(guard, mo, SF_IGNOREVISIBILITY)) { closest = d; best = mo; }
	}
	return best;
}

// Rescans are staggered by slot so a court of guards does not search the army on the same tic.
bool RetargetTic(const AActor *guard) { return (guard->Level->maptime + int(guard->player - players)) % RetargetTics == 0; }
}

bool DD_SamePassiveTeam(const AActor *a, const AActor *b)
{
	return DD_IsPassiveGuardBot(a) && DD_IsPassiveGuardBot(b) && TeamOf(slotMobile[a->player - players]) == TeamOf(slotMobile[b->player - players]);
}

// From DBot::Think: whether this bot acts this tic. A holding passive guard acts only while it has a monster to fight.
// A provoked one turns on a monster it sees when it cannot see its present enemy.
bool DD_PassiveGuardThinks(DBot *bot)
{
	AActor *mo = bot->player->mo;
	if (!DD_IsPassiveGuardBot(mo)) return true;
	if (DD_PassiveGuardHolds(mo))
	{
		if (bot->enemy && (bot->enemy->health <= 0 || (bot->enemy->player && !DD_IsPassiveGuardBot(bot->enemy)))) bot->enemy = nullptr;
		if (RetargetTic(mo)) bot->enemy = MonsterFoe(mo);
		return bot->enemy != nullptr;
	}
	if (RetargetTic(mo) && bot->enemy && !P_CheckSight(mo, bot->enemy, SF_IGNOREVISIBILITY))
		if (AActor *foe = MonsterFoe(mo)) bot->enemy = foe;
	return true;
}

// From DBot::Find_enemy, with the player it found: a holding guard targets only monsters, a provoked one the nearer.
AActor *DD_PassiveGuardEnemy(AActor *guard, AActor *playerFound)
{
	if (!DD_IsPassiveGuardBot(guard)) return playerFound;
	if (DD_PassiveGuardHolds(guard)) return guard->player->Bot->enemy;
	AActor *monster = MonsterFoe(guard);
	if (!monster || (playerFound && guard->Distance2D(playerFound) <= guard->Distance2D(monster))) return playerFound;
	return monster;
}

// The id crouching Use on this actor steals from: a holding passive guard of a class type (Daggerfall Unity pickpockets
// no creatures). 0 for anything else.
uint64_t DD_PassiveGuardStealId(const AActor *mo)
{
	return DD_PassiveGuardHolds(mo) && slotMobile[mo->player - players] >= 128 ? mo->ddRecordId : 0;
}

void DD_QueuePassiveGuard(uint64_t id, double x, double y, int mobile, int markerFlags)
{
	Pending g{ id, 0, -1, DVector2(x, y), 0 };
	g.passive = true;
	g.mobile = mobile;
	g.flags = markerFlags;
	pending.push_back(g);
}

bool DD_IsPassiveGuardBot(const AActor *mo)
{
	if (!mo || !mo->player || mo->player->mo != mo) return false;
	const ptrdiff_t slot = mo->player - players;
	return slot >= 0 && slot < MAXPLAYERS && passiveKind[slot] != NotPassive;
}

bool DD_PassiveGuardHolds(const AActor *mo)
{
	return DD_IsPassiveGuardBot(mo) && passiveKind[mo->player - players] == Holding;
}

void DD_PassiveGuardJump(AActor *mo, uint32_t &buttons)
{
	if (DD_IsPassiveGuardBot(mo) && mo->player->Bot && mo->player->Bot->enemy && pr_ddguard() < 10) buttons |= BT_JUMP;
}

void DD_GuardsFrame(dfb_session *session, uint32_t context, bool inSpace, int32_t target)
{
	currentContext = context;
	spaceValid = inSpace;
	currentTarget = inSpace ? target : -1;
	if (gamestate != GS_LEVEL || !primaryLevel) return;
	FLevelLocals *Level = primaryLevel;
	// This runs between tics, while UZDoom's client prediction is active: anything spawned now would be destroyed when
	// the prediction rolls back, and the rollback restores the player from its snapshot. End the prediction first, as
	// the save code does. The next tic predicts again.
	bool dead = false;
	for (int i = 0; i < MAXPLAYERS && !dead; i++)
		dead = playeringame[i] && players[i].Bot && DD_IsGuardBot(players[i].mo) && players[i].mo->health <= 0;
	guardSession = session;
	if (context != DFB_WORLD_EXTERIOR) askOutdoors = true;
	double probeX, probeY;
	if (askOutdoors && session && context == DFB_WORLD_EXTERIOR && DDTreadmill_WorldToLocal(0, 0, probeX, probeY))
	{
		askOutdoors = false;
		dfb_event e{};
		e.kind = DFB_KIND_GUARDS_REQUEST;
		e.tic = gametic;
		dfb_send(session, &e);
		DD_DebugPrintf("DDGUARD asked for outdoor guards\n");
	}
	if (!pending.empty() || !restoring.empty() || dead) P_UnPredictClient();
	// The guards a loaded save held belong to this map, whatever Daggerfall's context says yet.
	for (const Saved &s : restoring)
	{
		Pending g{ s.id, s.outdoor ? uint32_t(DFB_WORLD_EXTERIOR) : uint32_t(DFB_WORLD_INTERIOR), -1, s.pos.XY(), 0 };
		g.passive = s.kind != NotPassive;
		g.mobile = s.mobile;
		Spawn(Level, g, &s);
	}
	restoring.clear();
	std::vector<Pending> later;
	for (Pending g : pending)
	{
		if (!g.passive && g.context == DFB_WORLD_EXTERIOR && currentContext == DFB_WORLD_EXTERIOR)
		{
			// Between maps the world has no Doom position yet: the guard waits for the next map.
			if (!DDTreadmill_WorldToLocal(g.pos.X, g.pos.Y, g.pos.X, g.pos.Y)) { later.push_back(g); continue; }
		}
		else if (!g.passive && (g.context != DFB_WORLD_INTERIOR || !spaceValid || g.context != currentContext || g.target != currentTarget))
		{
			DD_DebugPrintf("DDGUARD dropped %016" PRIx64 ": it is for context %u target %d, Doom is in %u target %d\n", g.id, g.context, g.target, currentContext, currentTarget);
			continue;
		}
		Spawn(Level, g);
	}
	pending.swap(later);

	Provoke();
	AActor *camera = Level->Players[consoleplayer]->camera;
	for (int i = 0; i < MAXPLAYERS; i++)
	{
		if (!playeringame[i] || !players[i].Bot || !DD_IsGuardBot(players[i].mo)) continue;
		AActor *mo = players[i].mo;
		if (mo->health <= 0) { outdoorSlot[i] = false; Bury(Level, i); continue; }
		if (outdoorSlot[i])
		{
			WorldOf(mo, lastWorld[i]);
			// PlayerEntity.SpawnCityGuard makes each guard hostile to the player (MakeEnemyHostileToAttacker), so it knows
			// where to go. A Cajun bot that cannot see its enemy roams after a random item; this one heads for the player.
			DBot *bot = players[i].Bot;
			AActor *pmo = Level->Players[consoleplayer]->mo;
			if (pmo && pmo->health > 0 && RetargetTic(mo) && !P_CheckSight(mo, pmo, SF_IGNOREVISIBILITY))
			{
				bot->enemy = pmo;
				bot->dest = pmo;
			}
		}
		if (passiveKind[i] == Provoked && Level->maptime % 35 == 0)
		{
			// A Cajun bot fires only with line of sight (P_CheckSight) and does not path around walls.
			AActor *e = mo->player->Bot->enemy;
			DD_DebugPrintf("DDGUARD provoked slot %d enemy %s sight %d dist %.0f\n", i, e ? e->GetClass()->TypeName.GetChars() : "none",
				e ? P_CheckSight(mo, e, SF_IGNOREVISIBILITY) : 0, e ? mo->Distance2D(e) : 0.);
		}
		const int archive = passiveKind[i] != NotPassive ? slotArchive[i] : GuardArchive;
		if (!DD_MobileSprite(mo, archive, RecordsFor(mo), mo->Angles.Yaw.Degrees(), camera))
			DD_MobileSprite(mo, archive, MoveRecords, mo->Angles.Yaw.Degrees(), camera);
	}
}

void DD_GuardDied(dfb_session *session, AActor *mo)
{
	if ((mo->ddRecordId >> 61) != DFB_GUARD_TAG) return;
	DVector2 world(0, 0);
	const bool outdoors = WorldOf(mo, world);
	DD_CorpseFell(session, mo, mo->ddRecordId, !outdoors, world.X, world.Y);
	const bool byPlayer = mo->player && HurtByPlayer(int(mo->player - players));
	const dfb_guard_death death{ mo->ddRecordId, byPlayer };
	dfb_event e{};
	e.kind = DFB_KIND_GUARD_DEATH;
	e.tic = gametic;
	memcpy(e.payload, &death, sizeof(death));
	dfb_send(session, &e);
	DD_DebugPrintf("DDGUARD died %016" PRIx64 " by the player %d\n", death.id, byPlayer);
}

// FCajunMaster::End, before a level change: guard bots belong to the place they were spawned in.
// A save keeps every living guard bot: its pawn goes with the players, and a load keeps only the real player. Each
// one comes back at the next frame where it stood, with its health, its ammo and its stance (holding or provoked).
// A dead one is not kept: its corpse is a plain actor in the save, and Daggerfall has its death.
void DD_GuardsSerialize(FLevelLocals *Level, FSerializer &arc)
{
	if (Level != primaryLevel) return;
	if (arc.isWriting())
	{
		FString out;
		int count = 0;
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			AActor *mo = playeringame[i] && players[i].Bot ? players[i].mo : nullptr;
			if (!DD_IsGuardBot(mo) || mo->health <= 0) continue;
			const bool passive = passiveKind[i] != NotPassive;
			const struct Arm &arm = ArmFor(mo->ddRecordId, passive);
			AActor *ammo = arm.ammo ? mo->FindInventory(PClass::FindActor(arm.ammo)) : nullptr;
			out.AppendFormat("G %" PRIx64 " %" PRIx64 " %.17g %.17g %.17g %.17g %d %d %d %d %d %d %.17g %.17g\n", mo->ddRecordId, mo->ddLootId, mo->X(), mo->Y(), mo->Z(),
				mo->Angles.Yaw.Degrees(), mo->health, ammo ? ammo->IntVar(NAME_Amount) : -1, int(passiveKind[i]), passive ? slotArchive[i] : GuardArchive, slotMobile[i],
				int(outdoorSlot[i]), lastWorld[i].X, lastWorld[i].Y);
			count++;
		}
		if (count)
		{
			arc("ddguards", out);
			DD_DebugPrintf("DDGUARD saved %d living guard bots\n", count);
		}
		return;
	}
	// The game being left: nothing it queued or set carries into the loaded one (its bots are gone, RemoveAllBots).
	pending.clear();
	restoring.clear();
	makeHostile = false;
	askOutdoors = true;
	for (int i = 0; i < MAXPLAYERS; i++) { passiveKind[i] = NotPassive; outdoorSlot[i] = false; }
	if (!arc.HasKey("ddguards")) return;
	FString text;
	arc("ddguards", text);
	for (auto &line : text.Split("\n"))
	{
		Saved s{};
		double x, y, z, wx, wy;
		if (sscanf(line.GetChars(), "G %" SCNx64 " %" SCNx64 " %lf %lf %lf %lf %d %d %d %d %d %d %lf %lf", &s.id, &s.loot, &x, &y, &z, &s.yaw, &s.health, &s.ammo, &s.kind,
			&s.archive, &s.mobile, &s.outdoor, &wx, &wy) != 14 || s.health <= 0 || s.kind < NotPassive || s.kind > Provoked) continue;
		s.pos = DVector3(x, y, z);
		s.world = DVector2(wx, wy);
		restoring.push_back(s);
	}
	DD_DebugPrintf("DDGUARD the save holds %d living guard bots; they come back at the next frame\n", int(restoring.size()));
}

void DD_GuardsLeaveLevel(FCajunMaster &bots)
{
	pending.clear();
	restoring.clear();
	makeHostile = false;
	askOutdoors = true;
	for (int i = 0; i < MAXPLAYERS; i++)
		if (playeringame[i] && players[i].Bot && DD_IsGuardBot(players[i].mo))
		{
			if (outdoorSlot[i] && guardSession && players[i].mo->health > 0)
			{
				// Daggerfall keeps this guard where Doom last had it.
				dfb_guard_spawn place{};
				place.id = players[i].mo->ddRecordId;
				place.context = DFB_WORLD_EXTERIOR;
				place.target = -1;
				place.x = lastWorld[i].X;
				place.y = lastWorld[i].Y;
				dfb_event e{};
				e.kind = DFB_KIND_GUARD_PLACE;
				e.tic = gametic;
				memcpy(e.payload, &place, sizeof(place));
				dfb_send(guardSession, &e);
				DD_DebugPrintf("DDGUARD left %016" PRIx64 " at world %.0f,%.0f\n", place.id, place.x, place.y);
			}
			outdoorSlot[i] = false;
			DD_DebugPrintf("DDGUARD removed slot %d at a level change\n", i);
			passiveKind[i] = NotPassive;
			bots.ClearPlayer(i, false);
		}
}
