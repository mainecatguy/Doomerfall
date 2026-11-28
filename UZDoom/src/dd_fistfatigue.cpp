// [Doomerfall] Punch and kick fatigue relay. The mod (mods/doomerfall/drla-src/zscript.txt) sends
// "dff_stamina:<points>" network events for the DRLA stamina its fist moves spent; this passes each one to Daggerfall as
// DFB_KIND_FIST_STAMINA. Daggerfall owns fatigue and the price. Nothing here runs without a bridge session.

#include <cstdlib>
#include <cstring>

#include "../../bridge/doomerfall_bridge.h"
#include "doomstat.h"
#include "zstring.h"

void DD_BridgeLog(const char *text);

// From DD_BridgeItemNetEvent. True for the fist fatigue event.
bool DD_FistFatigueNetEvent(dfb_session *session, const char *name)
{
	if (strncmp(name, "dff_stamina:", 12)) return false;
	const unsigned long stamina = strtoul(name + 12, nullptr, 10);
	if (stamina == 0 || stamina > 1000) return true;
	dfb_event e{};
	e.kind = DFB_KIND_FIST_STAMINA;
	e.tic = gametic;
	dfb_fist_stamina body{};
	body.stamina = uint32_t(stamina);
	memcpy(e.payload, &body, sizeof(body));
	const int rc = dfb_send(session, &e);
	DD_BridgeLog(FStringf("fistfatigue: sent %lu stamina (%d)", stamina, rc).GetChars());
	return true;
}
