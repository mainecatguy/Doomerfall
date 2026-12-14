// [Doomerfall] Alarm for game changes made while UZDoom predicts the player.
//
// UZDoom 5 predicts the player between tics, also in single player: TryRunTics ends with P_PredictClient, which
// snapshots the player, and the next TryRunTics starts with P_UnPredictClient, which restores the player from that
// snapshot and destroys every object created in between. A Doomerfall system that changes the game in between (in a
// frame hook, a menu, a console command) loses the change a moment later: an item given is taken away, a player flag set
// is cleared, and an actor destroyed keeps its network id. DD_BridgeFrame avoids this by taking the prediction back
// first (dd_bridge.cpp). This file reports any other place that makes the mistake.
//
// What it reports, outside UZDoom's own prediction (DDPredictScope in P_PredictClient):
//   spawn    an object created while predicting that prediction's end will destroy (actors only)
//   destroy  a networked actor destroyed while predicting (its network id slot is never freed)
//   player   the player changed while predicting (cheats, health, state, flags, position or inventory), which the
//            rollback undoes
// Each line starts with "DDPREDICT ALARM" and goes to the bridge log and the log file (at dd_debugmessages' level), never
// to the player. Active in a Daggerfall session, or with -ddpredictalarm. tools/predict_alarm/run_alarm.py tests it.

#include <unordered_set>

#include "dd_predict_alarm.h"
#include "actor.h"
#include "d_player.h"
#include "doomstat.h"
#include "m_argv.h"
#include "playsim/dd_log.h"

FARG_ADVANCED(ddpredictalarm, "Doomerfall", "", "Logs DDPREDICT ALARM when the game is changed while UZDoom predicts the player (on in a Daggerfall session).");

bool DD_BridgeHasSession();
void DD_BridgeLog(const char *text);

namespace
{
struct Print
{
	AActor *mo = nullptr;
	uint32_t cheats = 0, flags = 0, flags2 = 0, flags3 = 0;
	int health = 0, moHealth = 0, state = 0, items = 0;
	DVector3 pos;
	bool operator==(const Print &o) const
	{
		return mo == o.mo && cheats == o.cheats && flags == o.flags && flags2 == o.flags2 && flags3 == o.flags3 && health == o.health
			&& moHealth == o.moHealth && state == o.state && items == o.items && pos == o.pos;
	}
};

int depth, alarms;
bool armed;
Print last;
std::unordered_set<DObject *> spawned;

bool Active()
{
	static int flag = -1;
	if (flag < 0 && Args) flag = Args->CheckParm(FArg_ddpredictalarm) > 0;
	return flag > 0 || DD_BridgeHasSession();
}

Print Take()
{
	Print p;
	player_t &pl = players[consoleplayer];
	p.mo = pl.mo;
	p.cheats = pl.cheats & ~CF_PREDICTING;	// P_PredictClient's own marker
	p.health = pl.health;
	p.state = pl.playerstate;
	if (AActor *mo = pl.mo)
	{
		p.moHealth = mo->health;
		p.flags = mo->flags;
		p.flags2 = mo->flags2;
		p.flags3 = mo->flags3;
		p.pos = mo->Pos();
		for (AActor *i = mo->Inventory; i; i = i->Inventory) p.items++;
	}
	return p;
}

// Every alarm while there are few, then one in a hundred: a mistake in a frame hook repeats every frame.
void Alarm(const FString &what)
{
	alarms++;
	if (alarms > 20 && alarms % 100) return;
	const FString line = FStringf("DDPREDICT ALARM %s (alarm %d): changed while UZDoom predicts the player, so prediction's end undoes it", what.GetChars(), alarms);
	DD_BridgeLog(line.GetChars());	// the bridge log, and stdout and the log file at the debug level (never the player)
}

void CheckPlayer()
{
	if (!armed || gamestate != GS_LEVEL) return;
	armed = false;
	const Print now = Take();
	if (now == last) return;
	Alarm(FStringf("player: cheats %08x->%08x health %d->%d pawn health %d->%d state %d->%d flags %08x/%08x/%08x->%08x/%08x/%08x items %d->%d moved %.1f",
		last.cheats, now.cheats, last.health, now.health, last.moHealth, now.moHealth, last.state, now.state, last.flags, last.flags2, last.flags3,
		now.flags, now.flags2, now.flags3, last.items, now.items, (now.pos - last.pos).Length()));
}
}

DDPredictScope::DDPredictScope()
{
	if (depth++ == 0 && NetworkEntityManager::IsPredicting() && Active()) CheckPlayer();
}

DDPredictScope::~DDPredictScope()
{
	if (--depth != 0 || !NetworkEntityManager::IsPredicting() || gamestate != GS_LEVEL || !Active()) return;
	last = Take();
	armed = true;
}

void DD_PredictAlarmSpawn(DObject *obj)
{
	if (depth == 0 && Active()) spawned.insert(obj);
}

void DD_PredictAlarmForget(DObject *obj)
{
	if (!spawned.empty()) spawned.erase(obj);
}

// Every object UZDoom checks at prediction's end; the ones it keeps (client-side, or already destroyed) are no alarm.
void DD_PredictAlarmVerify(DObject *obj)
{
	if (spawned.empty() || !spawned.erase(obj) || (obj->ObjectFlags & (OF_EuthanizeMe | OF_Sentinel | OF_ClientSide))) return;
	if (obj->IsKindOf(NAME_Actor)) Alarm(FStringf("spawn: %s", obj->GetClass()->TypeName.GetChars()));
}

void DD_PredictAlarmDestroy(DObject *obj)
{
	if (depth == 0 && Active() && obj->IsKindOf(NAME_Actor)) Alarm(FStringf("destroy: %s", obj->GetClass()->TypeName.GetChars()));
}

void DD_PredictAlarmUnpredict()
{
	if (Active()) CheckPlayer();
	armed = false;
}
