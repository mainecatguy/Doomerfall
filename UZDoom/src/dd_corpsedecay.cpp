// [Doomerfall] Corpse decay (gamedesign/decisions/20261204-outdoor-packs-places-corpse-decay-owner.md).
//
// A corpse row in the world table (dd_treadmill.cpp) carries its time of death in Daggerfall game minutes, which
// Daggerfall publishes (dfb_df_state.game_minutes). When the row is read back into a running map (a chunk entering
// Doom's window, a dungeon or building entered, Daggerfall's record after a load) a corpse older than its type's
// lifetime is not restored: its row becomes a tombstone. Only the body goes; the death stays, so the monster is never
// placed again and its pack stays cleared. Items it dropped are their own rows and stay.
//
// Lifetimes come from doomerfall_corpses.txt in the Doomerfall mod: a default, and types that never decay. Without a
// Daggerfall session there is no game clock, and nothing decays.

#include <unordered_map>
#include <vector>

#include "actor.h"
#include "cmdlib.h"
#include "filesystem.h"
#include "info.h"
#include "printf.h"
#include "zstring.h"

void DD_DebugPrintf(const char *fmt, ...);
uint32_t DD_BridgeGameMinutes();

namespace
{
	constexpr int NEVER = -1;
	constexpr int MINUTES_PER_DAY = 24 * 60;
	struct Rule { FString pattern; int minutes; };

	bool loaded = false;
	int defaultMinutes = 3 * MINUTES_PER_DAY;
	std::vector<Rule> rules;
	std::unordered_map<int, int> lifeOf;	// by FName index

	// "default <days>", "never <pattern>", "days <pattern> <days>"; '#' starts a comment. First match wins.
	void Load()
	{
		loaded = true;
		const int lump = fileSystem.CheckNumForFullName("doomerfall_corpses.txt");
		if (lump < 0) return;
		auto data = fileSystem.ReadFile(lump);
		FString text((const char *)data.data(), data.size());
		for (auto &raw : text.Split("\n"))
		{
			FString line = raw;
			const long hash = line.IndexOf('#');
			if (hash >= 0) line.Truncate(hash);
			line.ReplaceChars('\t', ' ');
			auto words = line.Split(" ", FString::TOK_SKIPEMPTY);
			for (auto &w : words) w.StripLeftRight();
			if (words.Size() == 2 && words[0].CompareNoCase("default") == 0) defaultMinutes = int(atof(words[1].GetChars()) * MINUTES_PER_DAY);
			else if (words.Size() == 2 && words[0].CompareNoCase("never") == 0) rules.push_back({ words[1], NEVER });
			else if (words.Size() == 3 && words[0].CompareNoCase("days") == 0) rules.push_back({ words[1], int(atof(words[2].GetChars()) * MINUTES_PER_DAY) });
		}
		DD_DebugPrintf("DDCORPSE lifetimes: default %d minutes, %d rules\n", defaultMinutes, int(rules.size()));
	}

	// A corpse's lifetime in game minutes, or NEVER. A rule matches the class's name or any of its ancestors'.
	int LifeMinutes(FName cls)
	{
		if (!loaded) Load();
		auto found = lifeOf.find(cls.GetIndex());
		if (found != lifeOf.end()) return found->second;
		int life = defaultMinutes;
		const PClass *type = PClass::FindClass(cls);
		for (const Rule &rule : rules)
		{
			bool match = CheckWildcards(rule.pattern.GetChars(), cls.GetChars());
			for (const PClass *p = type; p && !match; p = p->ParentClass) match = CheckWildcards(rule.pattern.GetChars(), p->TypeName.GetChars());
			if (match) { life = rule.minutes; break; }
		}
		lifeOf[cls.GetIndex()] = life;
		return life;
	}
}

// Daggerfall's clock now, in game minutes; 0 without a Daggerfall session (nothing is stamped or decays then).
uint32_t DD_CorpseClock() { return DD_BridgeGameMinutes(); }

// A corpse of this class that died at `died` has decayed by game minute `now`. Never without a clock or a time of death.
bool DD_CorpseDecayed(FName cls, uint32_t died, uint32_t now)
{
	if (!now || !died || now <= died) return false;
	const int life = LifeMinutes(cls);
	return life != NEVER && now - died > uint32_t(life);
}
