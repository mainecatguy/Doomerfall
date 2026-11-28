// [Doomerfall] Doom's side of city guards. Daggerfall spawns its guards as usual, keeps them inert, and sends
// DFB_KIND_GUARD_SPAWN for each. This puts a hostile UZDoom bot in a free player slot for each one: Doomguy's pawn
// with one random vanilla weapon (never the BFG), drawn with the Daggerfall guard's sprite (archive 399). The guard id
// lives in the pawn's ddRecordId, so dd_guards.h can tell guard bots apart; the bot code hunts players with them.
// A guard bot never respawns: its slot is freed and Daggerfall keeps its corpse (dd_townsfolk.cpp). All guard bots leave at a level change.
// Passive guard bots: each passive Daggerfall marker (RDB Action 99, flagged by the converter) becomes the same bot,
// drawn with that marker's own Daggerfall mobile archive and armed with a projectile weapon. It keeps the placement's
// monster id, so its death is an ordinary monster death (dd_monsters.cpp). It holds its post, and monsters do not
// target it (CF_NOTARGET), until the player hurts any passive guard bot: then all of them turn hostile together, as Daggerfall's
// GameManager.MakeEnemiesHostile does, hunt the player, and jump about while they fight. Daggerfall is told of the
// provocation and of each kill by the player, and decides the crime (DoomerfallPassiveGuards.cs).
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
#include "doomstat.h"
#include "events.h"
#include "g_levellocals.h"
#include "gamestate.h"
#include "m_random.h"
#include "p_local.h"
#include "p_maputl.h"
#include "printf.h"
#include "r_data/r_translate.h"
#include "texturemanager.h"
#include "playsim/dd_log.h" // [Doomerfall]
#include "playsim/dd_dftextures.h"

bool DD_MobileSprite(AActor *mo, int archive, int base, double facing, AActor *camera);
void DD_CorpseFell(dfb_session *session, AActor *mo, uint64_t id, bool interior, double worldX, double worldZ);
void P_UnPredictClient();

static FRandom pr_ddguard("DDGuard");

namespace
{
constexpr int GuardArchive = 399;	// Knight_CityWatch's texture
constexpr int MoveRecords = 0, AttackRecords = 5, HurtRecords = 10, IdleRecord = 15;
constexpr double Spread = 40;

struct Pending { uint64_t id; uint32_t context; int32_t target; DVector2 pos; int index; bool passive = false; int mobile = 0, flags = 0; };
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

std::vector<Pending> pending;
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

void Spawn(FLevelLocals *Level, const Pending &g)
{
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
	mo->flags &= ~MF_FRIENDLY;	// Players are teammates only while both are friendly, so the player can hurt guards and they the player.
	mo->Translation = NO_TRANSLATION;
	Settle(mo, g.pos, g.index);
	if (AActor *pmo = Level->Players[consoleplayer]->mo) mo->Angles.Yaw = mo->AngleTo(pmo);
	Level->localEventManager->PlayerEntered(slot, false);
	const struct Arm &arm = g.passive ? PassiveArms[pr_ddguard() % (sizeof(PassiveArms) / sizeof(PassiveArms[0]))] : Arms[pr_ddguard() % (sizeof(Arms) / sizeof(Arms[0]))];
	Arm(mo, arm);
	passiveKind[slot] = g.passive ? Holding : NotPassive;
	slotArchive[slot] = g.passive ? ArchiveFor(g.mobile, g.flags, g.id) : GuardArchive;
	slotMobile[slot] = g.mobile;
	if (g.passive) p.cheats |= CF_NOTARGET;	// while it holds its post, monsters leave it alone (cleared when provoked)
	DD_MobileSprite(mo, slotArchive[slot], g.passive ? IdleRecord : MoveRecords, mo->Angles.Yaw.Degrees(), Level->Players[consoleplayer]->camera);
	DD_DebugPrintf("DDGUARD spawned %s%016" PRIx64 " in slot %d with %s at %.1f,%.1f, mobile %d archive %d\n", g.passive ? "passive " : "", g.id, slot, arm.weapon, mo->X(), mo->Y(), g.mobile, slotArchive[slot]);
}

int RecordsFor(AActor *mo)
{
	// The player pawn's attack states are one state each, and its pain is two.
	if (DD_PassiveGuardHolds(mo)) return IdleRecord;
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
		players[slot].cheats &= ~CF_NOTARGET;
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
	if (e.kind != DFB_KIND_GUARD_SPAWN) return false;
	dfb_guard_spawn g;
	memcpy(&g, e.payload, sizeof(g));
	pending.push_back({ g.id, g.context, g.target, DVector2(g.x, g.y), g.index });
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

void SendPassive(dfb_session *session, int slot, uint32_t what)
{
	if (!session) return;
	const dfb_passive_guard body{ players[slot].mo->ddRecordId, what, uint32_t(slotMobile[slot]) };
	dfb_event e{};
	e.kind = DFB_KIND_PASSIVE_GUARD;
	e.tic = gametic;
	memcpy(e.payload, &body, sizeof(body));
	dfb_send(session, &e);
}

// Hurting one passive guard makes all of them hostile (GameManager.MakeEnemiesHostile).
void Provoke(dfb_session *session)
{
	for (int i = 0; i < MAXPLAYERS; i++)
	{
		if (!playeringame[i] || !players[i].mo || passiveKind[i] != Holding || !HurtByPlayer(i)) continue;
		int count = 0;
		for (int k = 0; k < MAXPLAYERS; k++)
			if (passiveKind[k] == Holding)
			{
				passiveKind[k] = Provoked;
				players[k].cheats &= ~CF_NOTARGET;
				count++;
				// As EnemyMotor.MakeEnemyHostileToAttacker: they know who to hunt, even in a dark court out of sight.
				if (players[k].Bot) players[k].Bot->enemy = players[i].attacker;
			}
		SendPassive(session, i, DFB_PASSIVE_PROVOKED);
		DD_DebugPrintf("DDGUARD passive %016" PRIx64 " hurt by the player: %d passive guards turn hostile\n", players[i].mo->ddRecordId, count);
		return;
	}
}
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
	if (DD_IsPassiveGuardBot(mo) && !DD_PassiveGuardHolds(mo) && mo->player->Bot && mo->player->Bot->enemy && pr_ddguard() < 10) buttons |= BT_JUMP;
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
	if (!pending.empty() || dead) P_UnPredictClient();
	for (const Pending &g : pending)
	{
		if (!g.passive && (g.context != DFB_WORLD_INTERIOR || !spaceValid || g.context != currentContext || g.target != currentTarget))
		{
			DD_DebugPrintf("DDGUARD dropped %016" PRIx64 ": it is for context %u target %d, Doom is in %u target %d\n", g.id, g.context, g.target, currentContext, currentTarget);
			continue;
		}
		Spawn(Level, g);
	}
	pending.clear();

	Provoke(session);
	AActor *camera = Level->Players[consoleplayer]->camera;
	for (int i = 0; i < MAXPLAYERS; i++)
	{
		if (!playeringame[i] || !players[i].Bot || !DD_IsGuardBot(players[i].mo)) continue;
		AActor *mo = players[i].mo;
		if (mo->health <= 0)
		{
			if (passiveKind[i] != NotPassive && HurtByPlayer(i)) SendPassive(session, i, DFB_PASSIVE_KILLED);
			Bury(Level, i);
			continue;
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
	DD_CorpseFell(session, mo, mo->ddRecordId, true, 0, 0);	// guards are only relayed inside buildings
	const dfb_guard_death death{ mo->ddRecordId };
	dfb_event e{};
	e.kind = DFB_KIND_GUARD_DEATH;
	e.tic = gametic;
	memcpy(e.payload, &death, sizeof(death));
	dfb_send(session, &e);
	DD_DebugPrintf("DDGUARD died %016" PRIx64 "\n", death.id);
}

// FCajunMaster::End, before a level change: guard bots belong to the place they were spawned in.
void DD_GuardsLeaveLevel(FCajunMaster &bots)
{
	pending.clear();
	for (int i = 0; i < MAXPLAYERS; i++)
		if (playeringame[i] && players[i].Bot && DD_IsGuardBot(players[i].mo))
		{
			DD_DebugPrintf("DDGUARD removed slot %d at a level change\n", i);
			players[i].cheats &= ~CF_NOTARGET;
			passiveKind[i] = NotPassive;
			bots.ClearPlayer(i, false);
		}
}
