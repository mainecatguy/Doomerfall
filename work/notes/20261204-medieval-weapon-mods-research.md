# Medieval weapon mod research (2026-12-04)

Method: pk3 contents read with python zipfile (actor class names only). Web: search results and page reads only; nothing downloaded. Several sites (Doomworld, ModDB, DoomWiki) returned HTTP 403 to the fetch tool, so claims from those come from search snippets and are marked "snippet". "Not stated" means the page I could read did not say.

## 1. Gap list

Weapon actors found (class names, not checked for animation quality):

- **Walpurgis** (`+Walpurgis-JT-1.0-A.pk3`), grouped by player class:
  - Crusader: CrusaderMace, Lightbringer, SturmSpear, Heavensever (blade), StarHammer, Cruxcalicus.
  - Myrmidon: Queensbury, VorpalAxe, Gladius, HammerOfR (hammer), Bardiche (polearm), QuietusX.
  - Magister: spell weapons only (VisExpello, Algor, Aestus, Fulgur, LapisFlos, Agnus).
  - Druid: Baselard (short blade), DagonsCane (staff), Hebiko, Ichival, plus transform modes.
  - So Walpurgis already has swords (Gladius, Heavensever), a mace, hammers, an axe and a dagger-class blade. It has no bow.
- **Schism** (`Schism_097D.pk3` plus patch), the fantasy-ish ones:
  - MageDagger (dagger), MageMeleeStaff (staff), BattleAxe and DualBattleAxe, Schism_Sickle, VorpalBlade, Arrancadora (hammer), DV_Crossbow and Schism_Crossbow, TheQuietus, BrutalAxe.
  - Heretic ports (gauntlets, wands, FireMace, Hellstaff, DragonClaw, PhoenixRod).
  - The rest is guns and sci-fi.

| Daggerfall class | Covered by | Status |
|---|---|---|
| dagger, tanto | MageDagger, Baselard | covered (needs a check that tanto is distinct) |
| staff | Walpurgis (per owner), MageMeleeStaff | covered |
| shortsword, wakazashi, broadsword, saber, longsword | Gladius, Heavensever, Queensbury | partly covered; the Daggerfall classes may be told apart by stats only |
| katana, dai-katana, claymore | none seen | missing (long or Japanese-style blades) |
| mace | CrusaderMace, FireMace | covered |
| flail | none seen | missing |
| warhammer | StarHammer, HammerOfR, Arrancadora | covered |
| battle axe, war axe | BattleAxe, VorpalAxe, BrutalAxe | covered |
| short bow, long bow | none | missing (Schism has crossbows only) |

Biggest real gap: **bows**. Then katana-style blades, claymore and flail.

## 2. Candidates

| Candidate | Author | Link | Covers | Quality signals | Engine | Standalone or bundle | Art fit | License as stated |
|---|---|---|---|---|---|---|---|---|
| Realm667 "Bow" (Heretic/Hexen style) | Gothic | [page](https://www.realm667.com/repository/armory/heretic-hexen-style/1361-bow) | short/long bow (4 arrow types, plain variant) | Updated 2024-12-07. Credits show sprites from Daggerfall and Hexen plus Morrowind/Oblivion sounds. No rating shown. | Not stated; Hexen palette | Single 279 KB resource, easy to extract | Best fit: Hexen palette, Daggerfall-derived art | Not stated on page. Sprites and sounds are Bethesda or Raven assets, so a ripped-asset question exists. |
| Realm667 Heretic/Hexen armory (26 items) | Various: [list](https://www.realm667.com/repository/armory/heretic-hexen-style.md) | same | Crossbows (Arbalest of the Ancients, Impaler, Iron, Super), Frost Fang, Lightbringer, staves, wands. No sword or axe found. | Long-running community repository; no ratings shown | Mixed; older ones are DECORATE | Individual small resources | Native Heretic/Hexen look | No license text on the page |
| REKKR (also "Sunken Land") | Matthew Little (Revae) | [DoomWiki](https://doomwiki.org/wiki/Rekkr), [ZDoom thread](https://forum.zdoom.org/viewtopic.php?p=1032755) | Axe, Soul bow, warhammer, crossbows (snippet) | Cacoward 2018 (per DoomWiki, snippet) | Total conversion for Doom 1/2 content; runs in GZDoom | Total conversion with its own sprites and maps; weapons would have to be pulled out | Norse, in Doom-like sprites; fits the "medieval" feel but is not Hexen style | Snippet only: a [forum post](https://forum.zdoom.org/viewtopic.php?p=1248640) says REKCREDS in the wad allows most resources for non-commercial use. Verify in the file. |
| GMOTA | Combine_Kegan | [itch](https://combine-kegan.itch.io/gmota) | Swords, hammer, lance, Mourning Star melee, daggers | 4.9/5 from 62 ratings; v1.8.4 on 2025-03-18; [2018 Doomworld gameplay page](https://www.doomworld.com/cacowards/2018/gameplay/) came up for it in search (snippet says it is a melee mod) | GZDoom or Zandronum, Doom 2 | Big gameplay mod, 41 MB pk3, hard to extract | Colourful arcade, not Hexen style | Not stated |
| BroadSword Jim | Lumenoth | [itch](https://lumenoth.itch.io/broadsword-jim) | 7 melee-oriented weapons with alt-fires; weapon names not on page | 4.8/5 from 5 ratings; v3.91 hotfix about 65 days ago; GZDoom 4.10 tested | GZDoom, Zandronum, LZDoom | Standalone wad (9.2 MB) but a whole-game mod with its own HUD | Anachronistic, over the top; poor fit | Personal and non-commercial modification only; ask before releasing modified material; credit Lumenoth |
| Doom Darkfall | duskredy | [ModDB](https://www.moddb.com/mods/doom-darkfall) | Flail, shield-saw, melee (snippet via [Vice](https://www.vice.com/en/article/you-can-play-doom-the-dark-ages-as-a-classic-doom-mod-because-of-course-you-can)) | Widely covered in press; pre-alpha, placeholder art | GZDoom 4.8.2+ | Whole mod, distributed via Discord | Doom: The Dark Ages look; poor fit | Not found |
| Tempered Arms | likely Neccronixis (inferred) | [ZDoom thread](https://forum.zdoom.org/viewtopic.php?p=1184981) | Unknown (fetch failed); Hexen weapon replacement | v1.6.2; fully ZScript since 1.3.0 | GZDoom, ZScript | Hexen weapon mod | Hexen style, probably | Unknown |
| HexArcana / Hexen Class Rework | DEAD_FiSH and others | [ModDB](https://www.moddb.com/mods/hexarcana) | Hexen class weapons only | Active versions up to 3.0 | GZDoom | Class overhaul; not extractable | Hexen | Not checked |

Dead ends: [Hexen Weapons Improvement Project](https://www.moddb.com/addons/hexen-weapons-improvement-project) (stalled, broke on newer GZDoom); [Combined_Arms](https://combine-kegan.itch.io/combined-arms) (sci-fi); [Doom Mega Weapons Pack](https://www.moddb.com/mods/doom-mega-weapons-pack) (sci-fi). I found no Cacoward-winning mod that is a Heretic/Hexen-style sword or bow pack.

## 3. Recommendation

1. **Realm667 Bow by Gothic** for short and long bow. It is small, Hexen-palette, and uses Daggerfall-derived sprites. It is the only bow I found that fits the Walpurgis/Schism look.
2. **Other Realm667 Heretic/Hexen entries** (for example Arbalest, Frost Fang) as filler if a bow variant or a ranged extra is wanted. I found no sword in that armory.
3. **REKKR weapons** (axe, Soul bow, warhammer) as a second bow source and for a Norse blade style. Check REKCREDS for terms first. Art style differs (Doom-like), and it is a total conversion, so extraction costs more.
4. **GMOTA** only as an animation reference for sword fighting. Do not extract it: it is a large bundle with a different art style and no stated license.

Still unfilled: katana, dai-katana and wakazashi (Japanese blades), claymore (two-handed greatsword; Walpurgis Heavensever/Queensbury may stand in), and flail (only Darkfall has one, and its fit is poor). Most sword classes can be covered by reskinning Walpurgis blades, which is a design call for the owner.

Caveats: weapon lists for Tempered Arms and HexArcana were not obtained; ModDB, Doomworld and DoomWiki blocked direct reads, so Cacoward and REKKR claims are search snippets.

## Realm667 terms (follow-up, 2026-12-04)

What Realm667 is: a community repository of free Doom/Heretic/Hexen/Strife resources (weapons, monsters, props), submitted by users and vetted by staff. Homepage: "free, high-quality modding content" ([realm667.com](https://www.realm667.com/)); the repository page calls it "a give-and-take community" ([repository](https://www.realm667.com/repository)).

Stated rules (read from the site; Armory and Item Store submission rule threads):
- **Credits are required of submitters**, in the post and in the wad: "Include credits" in a CREDITS lump ([Armory rules](https://www.realm667.com/forum/armory/5-read-this-armory-submission-rules), [Item Store rules](https://www.realm667.com/forum/item-store/8-read-this-item-store-submission-rules)). Template asks who wrote code, GLDefs, sounds, and where the sprites came from and who edited them. A search snippet says a later ZScript-era change dropped the CREDITS-lump rule; I could not open that thread (404), so which is current is unconfirmed.
- **Scripts must be open source**: ACS and ZScript allowed only with source in its own lump (same rules pages).
- **Provenance** is asked for per entry (sprite and sound origin), which is why Bow lists Bethesda, Raven and others.

Not found (all unconfirmed): no site-wide license, terms of use, FAQ, redistribution grant, or requirement for users of resources to credit anyone. The repository page, homepage and both rules pages carry none. The rules pages say nothing on permission from original authors or on assets taken from other games. The Armory and Item Store lists show no per-entry license text, though entries have a Credits block, and some archives mention a "credits+info" directory ([repository](https://www.realm667.com/repository)). A search snippet of an older rules thread asks submitters whether they have the original author's permission, but I could not open it.

The Bow entry ([page](https://www.realm667.com/repository/armory/heretic-hexen-style/1361-bow)): credits Gothic (code, GLDefs, sprite edits); sprites from Bethesda (Daggerfall), Raven (Hexen), DonaldDuck, Neoworm, Zrrion the insect; sounds from Bethesda (Morrowind, Oblivion). No license, permission or readme text shown. The archive itself (279 KB) was not downloaded, so a readme inside is unchecked.

Bottom line: Realm667 states no redistribution license. Free download is implied by "free content", but explicit permission to bundle is not stated. The Bow contains Bethesda and Raven assets that Realm667 neither licenses nor disclaims. The only reliable route is asking the individual author (Gothic, via the Realm667 board) and checking the archive's credits files. This is reporting only; the licensing call is the owner's.

## Round 2: broader medieval arsenal (2026-12-04)

Scope change: we do not need to match Daggerfall classes; we want a good-looking medieval or fantasy arsenal that supplements Walpurgis and Schism. Method as before (pages and search only, nothing downloaded). Doomworld, ModDB and most forum.zdoom.org pages returned 403 or "socket hang up", so many entries below rest on search snippets and are marked "snippet". "Not stated" means the readable page said nothing. What I could not verify is listed at the end.

Realm667 note: Realm667 states no site-wide license (see "Realm667 terms" above). Every Realm667 row below inherits that: usage terms not stated, ask the individual author. Credits listed on entries include Bethesda/Raven/id assets.

### Realm667 Armory, everything medieval/fantasy found

I read the Heretic/Hexen section (26 entries, listed in round 1), the "Other Sources / Styles" section (38 entries), and Doom Style pages 1-3 plus one more ([index](https://www.realm667.com/repository/armory.md), [Doom Style](https://www.realm667.com/repository/armory/doom-style.md), [Other Sources](https://www.realm667.com/repository/armory/other-sources-styles)). Doom Style has about 120+ entries; I read 5 of its pages, not all.

| Entry | Author | Category | Link | Notes |
|---|---|---|---|---|
| Bow | Gothic | bow | [page](https://www.realm667.com/repository/armory/heretic-hexen-style/1361-bow) | Hexen palette, Daggerfall/Raven sprites, 4 arrow types plus plain variant; updated 2024-12-07 |
| Arbalest of the Ancients | Xaser | crossbow | [get](https://www.realm667.com/get/armory/817-arbalest-of-the-ancients) | Heretic palette, spread fire (snippet) |
| Impaler Crossbow | ETTiNGRiNDER | crossbow | [get](https://www.realm667.com/get/armory/862-impaler-crossbow) | Heretic style |
| Iron Crossbow | Evil Space Tomato | crossbow | [get](https://www.realm667.com/get/armory/674-iron-crossbow) | Heretic style |
| Super Crossbow | Supersonix07 | crossbow | [get](https://www.realm667.com/get/armory/582-super-crossbow) | Heretic style |
| Automatic Crossbow | Kan3 | crossbow | [get/list](https://www.realm667.com/repository/armory/other-sources-styles) | Vampire-hunter theme; sprites credit ddzeeeeee model, Kan3 and "Medieval Doom" hands ([submission](https://www.realm667.com/forum/closed-submissions/1841-submission-automatic-crossbow)) |
| Auto Crossbow | not read | crossbow | [file](https://www.realm667.com/repository/armory/1289-auto-crossbow/file) | updated 2023-11-02 |
| Arcane Axe | Wills, Gothic, DeVloek (code) | melee | [get](https://www.realm667.com/get/armory/1453-arcane-axe) | updated 2024-11-23; only axe I found |
| Axe | TheMightyHeracross | melee | [get](https://www.realm667.com/get/armory/884-axe) | Doom style |
| Sledgehammer | LossForWords | melee | [get](https://www.realm667.com/get/armory/1477-sledgehammer) | Doom style (modern look) |
| Frost Fang | Ghastly_dragon | magic/melee-range | [get](https://www.realm667.com/get/armory/234-frostfang) | Heretic style |
| Lightbringer | Ghastly_dragon | magic | [get](https://www.realm667.com/get/armory/511-lightbringer) | Heretic style |
| Staves: Cult of the Serpent (zrrion the insect), D'sparil (Gothic), Raven (Ghastly_dragon), Skull (CodenniumRed), Spirit (TheDoomedArchvile), Vile (Fanboy), Scepter of Souls (Ghastly_dragon), Blood Scepter (Ghastly) | various | staves | [list](https://www.realm667.com/repository/armory/heretic-hexen-style.md) | Heretic style; most are projectile staffs |
| Wands: Jade Wand (CodenniumRed), Wand of Embers (ThatOneZDoomer, Ghastly_dragon), Lightening Rod, Fire Crystal (Evil Space Tomato) | various | magic | same list | Heretic style |
| Spells/other: Fire Blast (RockstarRaccoon), Holy Snow (TheDoomedArchvile), Spell Binder (TypeSaucy), Apotheosis (Captain Toenail), Necronomicon (Lucario), Medusa's Head (Ganbare-Lucifer), Impaler Gauntlet (TheDoomedArchvile) | various | magic/other | same list | Heretic/Hexen style |
| Scepter of The Unrest | Kan3 | magic/staff | [get](https://www.realm667.com/get/armory/1472-unrest-scepter) | magic missiles plus a resurrection blast (snippet); Doom style |
| Ice Crystal Gun | Captain Toenail | magic | [get](https://www.realm667.com/get/armory/1371-ice-crystal-gun) | Doom style |
| Poly Morph Device | Xim, zrrion the insect | magic | [list](https://www.realm667.com/repository/armory/other-sources-styles) | Porkalator-inspired |
| Dark Claw | Gothic | magic | [get](https://www.realm667.com/get/armory/1386-dark-claw) | demonic artifact |
| Machete | Xim | melee | same list | Other-sources style; modern |

Realm667 gaps: no sword, mace, flail, scythe or spellbook weapon found in what I read. The Item Store (artifacts) listing returned an empty page to my fetch, so I could not assess magical items there; check [the Item Store rules](https://www.realm667.com/forum/item-store/8-read-this-item-store-submission-rules) and its listing by hand.

### Gameplay mods and total conversions

Melee and swords

| Name | Author | Link | Adds | Quality signals | Engine | Standalone? | Art fit | License stated |
|---|---|---|---|---|---|---|---|---|
| GMOTA | Combine_Kegan | [itch](https://combine-kegan.itch.io/gmota) | Sword, hammer, lance, Mourning Star, daggers, thunderbuss | 4.9/5, 62 ratings; v1.8.4 2025-03-18 | GZDoom/Zandronum, Doom 2 | Big bundle (41 MB pk3) | Colourful arcade; weak fit | Not stated |
| BroadSword Jim | Lumenoth | [itch](https://lumenoth.itch.io/broadsword-jim) | 7 melee-oriented weapons with alt-fires | 4.8/5, 5 ratings; v3.91 | GZDoom 4.10 tested | Whole-game mod | Over the top; weak fit | Personal/non-commercial modification only; ask before releasing modified material; credit Lumenoth |
| Doom Darkfall | duskredy | [ModDB](https://www.moddb.com/mods/doom-darkfall) | Flail, shield-saw, melee (snippet) | Heavy press; pre-alpha | GZDoom 4.8.2+ | Whole mod, Discord distribution | Dark Ages look | Not found |
| Tempered Arms | Lippeth (per search result) | [ZDoom](https://forum.zdoom.org/viewtopic.php?p=1184981), [Doomworld](https://www.doomworld.com/forum/topic/114939-tempered-arms-an-immersive-weapon-mod-for-hexen-in-gzdoom/) | "Vanilla+" Hexen weapons: alt-fire, hold/release, new graphics | v1.6.2; ZScript since 1.3.0 | GZDoom 4.11.0+ | Hexen-only replacement | Hexen style | Unknown; full weapon list not obtained |
| Hexen Weapon Refinement | not read | [ModDB](https://www.moddb.com/mods/hexen-weapon-refinement) | Doubles sprite count of Hexen weapon animations | Tested GZDoom 4.14.2 (snippet) | ZScript | Hexen add-on | Hexen palette | Not read |
| HereTweak | Lumenoth | [itch](https://lumenoth.itch.io/heretweak) | Heretic weapon rework (mace, staff, Tomed variants), tome addons | 5.0/5, 2 ratings | GZDoom 4.6.0, Heretic IWAD | Heretic-only | Heretic | Not stated |

Magic, staves and magical items

| Name | Author | Link | Adds | Quality signals | Engine | Standalone? | Art fit | License stated |
|---|---|---|---|---|---|---|---|---|
| Mage Apprentice | not read | [Doomworld](https://www.doomworld.com/forum/topic/146558-mage-apprentice-fantasy-weapons-for-doom-12/) (403; snippet only) | About 16 spells and artifacts for Doom 1/2; class-like "major" choice | Not known | GZDoom 4.11+; not for Heretic/Hexen (snippet) | Weapon/item replacement mod | Graphics and sounds borrowed largely from Heretic, Hexen, Realm667 (snippet): good fit | Not read. Because it reuses Raven and Realm667 assets, terms are likely mixed. |
| Adventures in Moth Sorcery | not read | [Doomworld](https://www.doomworld.com/forum/topic/128935-v20-adventures-in-moth-sorcery-a-magic-castin-mbf21-and-uzdoom-gameplay-mod/) (403; snippet only) | Spellbook weapons, mana instead of ammo; v2.0; UZDoom-compatible by title | Unknown | UZDoom | Full replacement mod | Unknown | Not read |
| Heretical Doom | not read | [ZDoom](https://forum.zdoom.org/viewtopic.php?p=1002777) (failed; snippets only) | Heretic-style weapons in Doom, melee staff, spells, RPG elements; monsters addon | Often recommended (snippet) | GZDoom | Mod with companion addon | Heretic: good fit | Not read |
| Vox Arcana | Dr_Cosmobyte | [itch](https://dr-cosmobyte.itch.io/vox-arcana) | Snake Staff, Snake Coil, Arcane Artifact, Arcane Book plus 1920s guns | 4.3/5, 6 ratings | GZDoom/LZDoom; also Hexen/Heretic | 4.8 MB pk3 | 1920s setting; weak fit overall, staves fine | Not stated; credits file exists |
| Herexen | TDRR | [itch](https://tdrr.itch.io/herexen) | Heretic and Hexen weapons, fire spell, Jade Wand brought into Doom | 2.0/5 from 1 rating; Aug 2025 | Doom-compatible | Mod | Raven art, near-perfect fit | Not stated |
| HXRTC Fantasy: The Vengeance | Chilldish Arriba | [itch](https://chilldisharriba.itch.io/hxrtc-fantasy-the-vengeance) | Heretic randomizer expansion: classes, artifacts, new weapons | 3.5/5 from 2; "On hold"; v1.1 | GZDoom/LZDoom/UZDoom | Needs Heretic | Heretic | Not stated |
| HexArcana (v3.x) | HexArcana author, built on DEAD_FiSH's Hexen Class Rework | [ModDB](https://www.moddb.com/mods/hexarcana) (403), [ZDoom](https://forum.zdoom.org/viewtopic.php?p=1128997) (failed) | Class overhaul: Barbarian, Paladin, Mage etc. (snippets) | v3.0; actively versioned | GZDoom | Class overhaul, not extractable | Hexen style | Not read |
| Heretic RPG mod (HRPG) | not read | [ZDoom](https://forum.zdoom.org/viewtopic.php?p=1189781) (failed; snippet) | 3 classes, melee weapons, spells | v3.0 | GZDoom | Heretic mod | Heretic | Not read |
| Combined_Arms (Zelda-themed sets) | Combine_Kegan | [itch](https://combine-kegan.itch.io/combined-arms) | Mostly sci-fi; Zelda-themed weapons | 4.8/5, 44 | GZDoom 3.2.4 tested | Bundle | Poor fit | Not stated |

Bows

| Name | Author | Link | Notes |
|---|---|---|---|
| Realm667 Bow | Gothic | [page](https://www.realm667.com/repository/armory/heretic-hexen-style/1361-bow) | Best fit and only dedicated resource found; see above |
| REKKR | Matthew Little (Revae) | [DoomWiki](https://doomwiki.org/wiki/Rekkr) (403; snippet), [ZDoom](https://forum.zdoom.org/viewtopic.php?p=1032755) | Soul bow, axe, warhammer, crossbows; 2018 Cacoward per snippet; credits file reportedly allows non-commercial reuse (a [forum post](https://forum.zdoom.org/viewtopic.php?p=1248640) says so; check REKCREDS). Doom-style Norse art. |
| Doomworld "Full Medieval Bow and Arrows in Doom!" | not read | [thread](https://www.doomworld.com/forum/topic/141600-full-medieval-bow-and-arrows-in-doom/) | Community release by a creator who spent 8+ months (snippet); thread unreadable (403). Worth a manual look. |
| Doomworld "Bow and Arrows in Doom!" | not read | [thread](https://www.doomworld.com/forum/topic/134329-bow-and-arrows-in-doom/) | Unreadable (403). |

Crossbows: Realm667 (four Heretic-style plus Automatic Crossbow, above) and Schism's two crossbows. Other: Hands of Necromancy is a standalone GZDoom game, not a resource ([Wikipedia](https://en.wikipedia.org/wiki/Hands_of_Necromancy)).

### Recommended set (with Walpurgis and Schism)

- **Melee, swords, axes, hammers, daggers, mace:** already well covered by Walpurgis (Gladius, Heavensever, Queensbury, VorpalAxe, StarHammer, HammerOfR, CrusaderMace, Baselard) and Schism (MageDagger, BattleAxe, Sickle, VorpalBlade, Arrancadora). Add nothing unless a specific type is wanted. Realm667 Arcane Axe is the only extra melee piece I can recommend.
- **Bows:** Realm667 Bow (Gothic); second choice REKKR's Soul bow if its terms allow. The two Doomworld bow threads are worth reading by hand.
- **Crossbows:** Schism already has two. Realm667 Arbalest of the Ancients or Impaler Crossbow add variety in matching Heretic style.
- **Staves and wands:** Realm667 Heretic/Hexen staves (Raven, Skull, Spirit, Cult of the Serpent) and wands (Jade, Embers) match Walpurgis and Schism visually. Scepter of The Unrest (Kan3) adds a summoning-style staff.
- **Spells:** Walpurgis Magister set (Vis Expello, Algor, Aestus, Fulgur, Lapis Flos, Agnus) plus Schism's mage weapons (Piromancy, Stormcast, Frostmancy, Runecraft). Realm667 Fire Blast, Holy Snow, Spell Binder fill extras. Mage Apprentice (about 16 spells and artifacts, Raven/Realm667 art) looks like the best single spell pack, but I could not read its page.
- **Magical items:** Walpurgis and Schism do not appear to cover these; I did not find a strong standalone source. Realm667's Item Store and Mage Apprentice's artifacts are the leads.

Still unfilled or unverified: flail, katana-style blades (none found anywhere except possibly Darkfall's flail), scythe, magical items. Not read (blocked): Mage Apprentice, Adventures in Moth Sorcery, Heretical Doom, HexArcana, HRPG, Tempered Arms weapon list, Hexen Weapon Refinement, the two Doomworld bow threads, REKKR weapon list and license file. A person with a normal browser should open those. Cacowards: apart from REKKR (snippet) I found no fantasy-weapon winner.
