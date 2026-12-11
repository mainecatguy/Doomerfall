# 2026-12-06: Inbox triage, batch B (12 items from work/questions-unchecked.md)

Answer pass, then challenge pass (2026-12-06, see the end). Items quoted by inbox line range and item ID.

## B1. Avoid Death: leave 10% or 30% HP? (lines 93-95, 20261205-000329-r1-magic)
**Verdict: Leans** raise to 30%.
- Rests on: `gamedesign/hp.md`: "All sources of HP restoration are 3x" Daggerfall's (owner, 2026-11-26).
- Inference: Avoid Death takes HP from 0 to 10% of max, so read at face value it is a source of HP restoration, and
  "all" gives no exception. Calling it a death rule rather than a heal is a reading the owner never made. Not Follows
  clearly: the rule was stated together with resting, and this changes how forgiving a guild benefit is (balance), so
  confirm: "your 3x rule covers all HP restoration; does it cover Avoid Death (10% to 30%)?"
- Unsure: whether the owner thought of Avoid Death as healing.

## B2. Quest weapon rewards: BFG9000 in the common tier (lines 96-99, 20261204-233432-r1-questrewards)
**Verdict: Leans** keep it, for quest rewards.
- Rests on: owner 2026-12-04 (`decisions/20261204-mark-recall-enemy-spells-quest-rewards-owner.md`): weapon rewards
  become Doom weapons "in a way that works like the merchant rework"; the item says shops already sell RLBFG9000 as
  common. Owner on the BFG, 2026-11-26: "Why are we nerfing the BFG as it currently is".
- Inference: leaving it out of quest rewards only would make rewards work unlike the merchant rework. Removing it
  from the common tier generally changes shops, loot and balance: that one is the owner's, not decidable here.
- Unsure: "always a BFG9000 for an Iron Dai-Katana" is a visible balance outcome the owner may want as one of his
  allowed "small number of exceptions".

## B3. Gold price of crowd-control spells (lines 160-162)
**Verdict: Leans** base the gold price on the new magicka cost (Daggerfall's magicka x 4 relation).
- Rests on: `gamedesign.md` Magic row: "Daggerfall's spellbooks, spellmaker, magicka costs ... prevail"; owner
  2026-12-05 (`decisions/20261205-crowd-control-spells-owner.md`) replaced the magicka cost with his formula and wants
  the spells cheap and spammable. The owner said nothing about gold.
- Inference: Daggerfall computes gold and magicka from the same effect costs, so keeping its gold-to-magicka relation
  carries the owner's cost intent into shops; Daggerfall's old gold formula fed with converted numbers (counts, seconds)
  gives prices nobody designed. Still an economy number, so the owner confirms.
- Unsure: whether he wants spell prices in shops cheap like the magicka cost.

## B4. Four Pacify effects: match monster types? (lines 163-165)
**Verdict: Follows clearly**: all four work on any monster (as built).
- Rests on: owner 2026-11-25 (`work/backlog/magic-effects-on-enemies.md`): "Daggerfall's Pacify
  Animal/Undead/Humanoid/Daedra split goes away for playability; one Pacify and one Charm work on any monster."
- Unsure: nothing about the type question; whether the four should later be folded into one spellmaker entry is a
  separate UI detail.

## B5. Quest packs: only the leader immune to enemy spells (lines 166-168)
**Verdict: Leans** as built.
- Rests on: the full design the owner adopted on 2026-12-05
  (`work/notes/20261205-enemy-spell-effects-fun-proposal.md`, "Big monsters"): "bosses, minibosses and pack leaders are
  affected for half the seconds. Titans and quest foes are immune." `gamedesign.md`: quest foes are added on top of the
  seeded army with their own IDs.
- Inference: the line lists single monsters (leaders, titans, quest foes), so "quest foe" reads as the quest's own
  monster, and its escort are ordinary mooks. Not Follows clearly: the note's line was the AI's proposal, and a quest
  pack could also be read as the whole foe.
- Unsure: whether the owner meant the whole quest pack.

## B6. Heavy Rifle source (lines 185-187, 20261206-024703-r1-rifles)
**Verdict: Follows clearly** (in part): it must not replace Marksman Rifle pickups; it is added to the pools as a rare
Rifles option.
- Rests on: `gamedesign.md` "Adding things to random pools": new things "are added to the existing random systems,
  never written over them: they must not crowd out or replace what can already appear", with "reasonable latitude" for
  agents on how. Owner 2026-12-04 (`decisions/20261204-common-rifles-and-credits-owner.md`): the Schism Heavy Rifle is
  "a rare Rifles option, extremely powerful", existing only when Schism is loaded.
- Inference: turning 1 in 3 Marksman Rifles into Heavy Rifles crowds the Marksman Rifle out, which the rule forbids.
  Adding it (Schism loaded) as a rare-tier entry in loot, and in shops once they can tell Schism is loaded, fits;
  the exact rate is within agent latitude under "rare". Incendiary rounds fit "exploding bullets"; not asked.
- Unsure: the owner may want a stated rate target.

## B7. New rifles in stock-Doom shops and dungeon loot (lines 188-190)
**Verdict: Follows clearly**: yes, they should appear there; needs a follow-up card.
- Rests on: owner 2026-12-04: Bolt-Action, Infantry and Lever-Action are "the common rifle options", in our required
  modpack, and Rifles-first players start with the Bolt-Action. `gamedesign.md` "Adding things to random pools" (new
  things are added to loot and shop stock) and "Leans, not bans" (do not make impossible what could starve the
  player, such as ammo for their gun).
- Inference: our modpack is always loaded, so a stock-Doom Rifles player would otherwise never find another rifle.
  The card itself still goes through the normal backlog/todo approval.
- Unsure: nothing on the design side.

## B8. Nuclear BFG kills the player even in god mode (lines 43-45, 20261204-020211-r1/r4-qabot)
**Verdict: Leans** intended: DRLA's behaviour stands; not a bug card.
- Rests on: `gamedesign.md` Combat row (Doom/DRLX owns weapons) and Player Vitals row (Daggerfall is the final arbiter
  of damage, so it applies the hit). Owner 2026-12-02 (`decisions/20261202-fontpack-tests-prices-owner.md`): perk tests
  run with god mode or high HP; god mode is a test aid, not a player rule.
- Inference: the hit is DRLA's own telefrag-size self-damage, which Doom itself lets through god mode; Daggerfall
  applying it is consistent. The gun sweep can skip the gun or ignore that death.
- Unsure: whether the self-kill fires on every shot or only on DRLA's overload; if on every shot, that is a bug.

## B9. Night torch: wilderness look vs town look (lines 36-39, 20261204-011731-r1-lightparity)
**Verdict: Leans** match each look where Daggerfall Unity shows it if cheap (wilderness value outside towns, town
value in towns); otherwise match the wilderness look.
- Rests on: owner 2026-12-03: "Yes, we want Daggerfall night lighting" (index line 258); `gamedesign.md` Aesthetics row
  and "Converted maps must look very close to Daggerfall".
- Inference: the compromise matches neither look. Both looks are what Daggerfall Unity shows players. Visible, so not
  minor; owner confirms.
- Unsure: whether the owner treats the town look as a Unity quirk not worth copying.

## B10. Doom only in side bars behind full-screen menus (lines 114-116, 20261205-121335-r1/r3-bugfix)
**Verdict: Leans** keep as built (was Follows clearly; downgraded in the challenge pass).
- Rests on: `gamedesign.md` "Daggerfall menus look like Daggerfall": "as if Daggerfall Unity were running"; Daggerfall
  Unity shows its world only in the side bars behind these menus. A see-through or shrunk inventory would also look
  less like Daggerfall's menus.
- Challenge: the owner's "as if DF Unity was running" was said about replacement textures and fonts, not about how
  much of the game shows behind a menu, so it does not strike the "smaller or see-through" option. The two options
  differ in what the player sees. One-line confirm: "your menu rule says Daggerfall menus look as in Daggerfall Unity;
  does that cover keeping Doom visible only in the side bars?"
- Unsure: whether the owner wants more of the paused game visible.

## B11. Daedra summoning cutscene stays black (lines 117-119, 20261205-121335-r3-bugfix)
**Verdict: Leans** show the Doom game around it, like the other menus.
- Rests on: the same menu rule ("as if Daggerfall Unity were running"). In Daggerfall Unity the summoning is
  `DaggerfallDaedraSummonedWindow`, an ordinary base window with a 320x200 FLC panel inside its native panel, not the
  full-screen video player, so the world shows around it (read from
  `daggerfall-unity-master/Assets/Scripts/Game/UserInterfaceWindows/DaggerfallDaedraSummonedWindow.cs`; not run).
- Unsure: not verified in a running Daggerfall Unity.

## B12. Level-up sheet re-asked every 10 s when Doom cannot show windows (lines 46-48, 20261204-033752-r2-bugfix)
**Verdict: Leans** keep as built.
- Rests on: `gamedesign.md` pillar "What the player does stays done"; owner: Doom shows "You have reached level N"
  (index line 65). Both options keep the points; this only happens in broken states (failed load, dead player).
- Inference: keeping the sheet pending is the simpler path and loses nothing. Close to minor, but the two differ in
  what the player sees, so the owner may overrule.
- Unsure: whether a re-prompt every 10 s is annoying in the dead-player case.

## Challenge pass (2026-12-06)
- **B4 kept, Follows clearly.** The owner's 2026-11-25 words ("one Pacify and one Charm work on any monster") settle
  the type question; the 2026-12-05 crowd-control decision changes cost and targeting only, not type matching. Flag:
  the rule lives only in `work/backlog/magic-effects-on-enemies.md`, not in a `gamedesign/` topic file.
- **B6 kept, Follows clearly** for the part decided: turning 1 in 3 Marksman Rifle pickups into Heavy Rifles makes the
  Marksman Rifle rarer, which "must not crowd out or replace what can already appear" forbids. Where and how often the
  Heavy Rifle is added stays in agent latitude under the owner's "rare".
- **B7 kept, Follows clearly.** Added support: the rifle it replaced as the Rifles start gun, the Light Carbine, was
  "always in the game, with or without DRLA" (`decisions/20261126-light-carbine-starting-gun.md`), and the owner calls
  the new ones "the common rifle options" in a modpack that is always loaded. A common rifle missing from all dungeon
  loot contradicts that. Rates stay under "Adding things to random pools".
- **B10 downgraded to Leans** (see B10): the quoted menu rule was about textures and fonts, not about this case.
- **Leans items kept as Leans:** B1, B2, B3, B5, B8, B9, B11, B12. B11 rests on the same menu rule as B10, so its
  lean is no stronger than B10's.
