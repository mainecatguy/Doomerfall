// Doomerfall: the class cards. The owner's hand-made skill lists for the 18 preset classes in both modes, and the
// conversion rule for custom classes. Source: work/notes/20261126-class-skill-remap-proposal.md (hand-made section).

using System;
using S = DaggerfallConnect.DFCareer.Skills;

namespace DaggerfallConnect
{
    public static class DoomerfallClassCards
    {
        /// <summary>Guns mode: weapon skills are Doom skills. Always on today; a no-guns option does not exist yet.</summary>
        public static bool GunsMode = true;

        // No-guns cards: each preset class (CLASS00-17 order) with its removed languages and Critical Strike replaced
        // by Daggerfall skills. Same slots and tiers as classic: 3 primary, 3 major, 6 minor.
        static readonly S[][] NoGunsCards =
        {
            new[] { S.Mysticism, S.Alteration, S.Thaumaturgy, S.Illusion, S.Destruction, S.Restoration, S.Medical, S.ShortBlade, S.BluntWeapon, S.Etiquette, S.Mercantile, S.Dodging }, // 00 Mage
            new[] { S.Axe, S.LongBlade, S.BluntWeapon, S.Destruction, S.Illusion, S.Alteration, S.Restoration, S.Thaumaturgy, S.Mysticism, S.ShortBlade, S.HandToHand, S.Archery }, // 01 Spellsword
            new[] { S.Destruction, S.LongBlade, S.Axe, S.Thaumaturgy, S.Alteration, S.HandToHand, S.Illusion, S.Mysticism, S.Restoration, S.Archery, S.ShortBlade, S.BluntWeapon }, // 02 Battlemage
            new[] { S.Mysticism, S.Alteration, S.Thaumaturgy, S.Destruction, S.Restoration, S.Illusion, S.Medical, S.ShortBlade, S.BluntWeapon, S.Etiquette, S.Mercantile, S.Dodging }, // 03 Sorcerer
            new[] { S.Restoration, S.Medical, S.Dodging, S.Thaumaturgy, S.Mysticism, S.Alteration, S.Illusion, S.Streetwise, S.Etiquette, S.ShortBlade, S.HandToHand, S.BluntWeapon }, // 04 Healer
            new[] { S.Illusion, S.Stealth, S.Dodging, S.Thaumaturgy, S.ShortBlade, S.Lockpicking, S.Alteration, S.Archery, S.Mercantile, S.Destruction, S.Restoration, S.Backstabbing }, // 05 Nightblade
            new[] { S.Streetwise, S.Etiquette, S.Pickpocket, S.Stealth, S.ShortBlade, S.HandToHand, S.Lockpicking, S.Alteration, S.Illusion, S.Destruction, S.Archery, S.Restoration }, // 06 Bard
            new[] { S.Lockpicking, S.Stealth, S.Climbing, S.Mercantile, S.Dodging, S.ShortBlade, S.Hauling, S.Running, S.HandToHand, S.Pickpocket, S.Streetwise, S.Backstabbing }, // 07 Burglar
            new[] { S.LongBlade, S.Stealth, S.Dodging, S.Pickpocket, S.Backstabbing, S.Streetwise, S.ShortBlade, S.BluntWeapon, S.Lockpicking, S.HandToHand, S.Running, S.Swimming }, // 08 Rogue
            new[] { S.Jumping, S.Dodging, S.Running, S.Climbing, S.HandToHand, S.Stealth, S.Pickpocket, S.LongBlade, S.Backstabbing, S.ShortBlade, S.Archery, S.Swimming }, // 09 Acrobat
            new[] { S.Pickpocket, S.Stealth, S.ShortBlade, S.Backstabbing, S.Climbing, S.Lockpicking, S.BluntWeapon, S.Hauling, S.Running, S.Dodging, S.Streetwise, S.Mercantile }, // 10 Thief
            new[] { S.Running, S.Backstabbing, S.Stealth, S.ShortBlade, S.LongBlade, S.BluntWeapon, S.Axe, S.Archery, S.Lockpicking, S.Pickpocket, S.Climbing, S.Dodging }, // 11 Assassin
            new[] { S.HandToHand, S.Running, S.Dodging, S.Swimming, S.Medical, S.BluntWeapon, S.Axe, S.LongBlade, S.Archery, S.ShortBlade, S.Jumping, S.Climbing }, // 12 Monk
            new[] { S.Archery, S.HandToHand, S.Dodging, S.Axe, S.BluntWeapon, S.Backstabbing, S.LongBlade, S.ShortBlade, S.Climbing, S.Jumping, S.Running, S.Swimming }, // 13 Archer
            new[] { S.LongBlade, S.Axe, S.Climbing, S.Swimming, S.Archery, S.Stealth, S.BluntWeapon, S.HandToHand, S.ShortBlade, S.Running, S.Dodging, S.Medical }, // 14 Ranger
            new[] { S.BluntWeapon, S.LongBlade, S.Axe, S.Jumping, S.Running, S.Hauling, S.Medical, S.Climbing, S.Dodging, S.HandToHand, S.Archery, S.Streetwise }, // 15 Barbarian
            new[] { S.Axe, S.LongBlade, S.BluntWeapon, S.HandToHand, S.Archery, S.ShortBlade, S.Climbing, S.Jumping, S.Dodging, S.Running, S.Hauling, S.Medical }, // 16 Warrior
            new[] { S.LongBlade, S.Etiquette, S.BluntWeapon, S.Axe, S.Archery, S.ShortBlade, S.Medical, S.Dodging, S.HandToHand, S.Jumping, S.Hauling, S.Climbing }, // 17 Knight
        };

        // Guns cards: the no-guns card with every Daggerfall weapon slot given a Doom skill by hand.
        // Destruction, Hand-to-Hand and Dodging stay.
        static readonly S[][] GunsCards =
        {
            new[] { S.Mysticism, S.Alteration, S.Thaumaturgy, S.Illusion, S.Destruction, S.Restoration, S.Medical, S.Pistols, S.EnergyWeapons, S.Etiquette, S.Mercantile, S.Dodging }, // 00 Mage
            new[] { S.Shotguns, S.Melee, S.Automatics, S.Destruction, S.Illusion, S.Alteration, S.Restoration, S.Thaumaturgy, S.Mysticism, S.EnergyWeapons, S.HandToHand, S.Rifles }, // 01 Spellsword
            new[] { S.Destruction, S.Explosives, S.EnergyWeapons, S.Thaumaturgy, S.Alteration, S.HandToHand, S.Illusion, S.Mysticism, S.Restoration, S.Rifles, S.Melee, S.Shotguns }, // 02 Battlemage
            new[] { S.Mysticism, S.Alteration, S.Thaumaturgy, S.Destruction, S.Restoration, S.Illusion, S.Medical, S.Explosives, S.EnergyWeapons, S.Etiquette, S.Mercantile, S.Dodging }, // 03 Sorcerer
            new[] { S.Restoration, S.Medical, S.Dodging, S.Thaumaturgy, S.Mysticism, S.Alteration, S.Illusion, S.Streetwise, S.Etiquette, S.Pistols, S.HandToHand, S.EnergyWeapons }, // 04 Healer
            new[] { S.Illusion, S.Stealth, S.Dodging, S.Thaumaturgy, S.Pistols, S.Lockpicking, S.Alteration, S.Rifles, S.Mercantile, S.Destruction, S.Restoration, S.Backstabbing }, // 05 Nightblade
            new[] { S.Streetwise, S.Etiquette, S.Pickpocket, S.Stealth, S.Pistols, S.HandToHand, S.Lockpicking, S.Alteration, S.Illusion, S.Destruction, S.Automatics, S.Restoration }, // 06 Bard
            new[] { S.Lockpicking, S.Stealth, S.Climbing, S.Mercantile, S.Dodging, S.Pistols, S.Hauling, S.Running, S.HandToHand, S.Pickpocket, S.Streetwise, S.Backstabbing }, // 07 Burglar
            new[] { S.Shotguns, S.Stealth, S.Dodging, S.Pickpocket, S.Backstabbing, S.Streetwise, S.Pistols, S.EnergyWeapons, S.Lockpicking, S.HandToHand, S.Running, S.Swimming }, // 08 Rogue
            new[] { S.Jumping, S.Dodging, S.Running, S.Climbing, S.HandToHand, S.Stealth, S.Pickpocket, S.Automatics, S.Backstabbing, S.Pistols, S.Melee, S.Swimming }, // 09 Acrobat
            new[] { S.Pickpocket, S.Stealth, S.Pistols, S.Backstabbing, S.Climbing, S.Lockpicking, S.Explosives, S.Hauling, S.Running, S.Dodging, S.Streetwise, S.Mercantile }, // 10 Thief
            new[] { S.Running, S.Backstabbing, S.Stealth, S.Pistols, S.Rifles, S.Melee, S.Explosives, S.EnergyWeapons, S.Lockpicking, S.Pickpocket, S.Climbing, S.Dodging }, // 11 Assassin
            new[] { S.HandToHand, S.Running, S.Dodging, S.Swimming, S.Medical, S.Melee, S.Shotguns, S.EnergyWeapons, S.Rifles, S.Pistols, S.Jumping, S.Climbing }, // 12 Monk
            new[] { S.Rifles, S.HandToHand, S.Dodging, S.Explosives, S.Melee, S.Backstabbing, S.Automatics, S.EnergyWeapons, S.Climbing, S.Jumping, S.Running, S.Swimming }, // 13 Archer
            new[] { S.Rifles, S.Shotguns, S.Climbing, S.Swimming, S.Melee, S.Stealth, S.Explosives, S.HandToHand, S.Automatics, S.Running, S.Dodging, S.Medical }, // 14 Ranger
            new[] { S.Melee, S.Automatics, S.Shotguns, S.Jumping, S.Running, S.Hauling, S.Medical, S.Climbing, S.Dodging, S.HandToHand, S.Explosives, S.Streetwise }, // 15 Barbarian
            new[] { S.Shotguns, S.Automatics, S.Melee, S.HandToHand, S.Rifles, S.Explosives, S.Climbing, S.Jumping, S.Dodging, S.Running, S.Hauling, S.Medical }, // 16 Warrior
            new[] { S.Melee, S.Etiquette, S.EnergyWeapons, S.Shotguns, S.Rifles, S.Automatics, S.Medical, S.Dodging, S.HandToHand, S.Jumping, S.Hauling, S.Climbing }, // 17 Knight
        };

        // Hauling (owner, 2026-12-02): five preset classes swap one skill for it, in both modes. Class index, slot, and
        // the skill the slot held before, which older data (classic CLASS*.CFG, older saves) still has there.
        static readonly int[,] HaulingSwaps =
        {
            { 15, 5, (int)S.Swimming }, { 16, 10, (int)S.Swimming }, { 17, 10, (int)S.Swimming },
            { 7, 6, (int)S.Jumping }, { 10, 7, (int)S.Jumping },
        };

        static S BeforeHauling(int c, int p)
        {
            for (int i = 0; i < HaulingSwaps.GetLength(0); i++)
                if (HaulingSwaps[i, 0] == c && HaulingSwaps[i, 1] == p)
                    return (S)HaulingSwaps[i, 2];
            return S.None;
        }

        // Custom classes (proposal's suggestion). A removed language becomes the first free of these...
        static readonly S[] LanguageFallback = { S.Etiquette, S.Streetwise, S.Mercantile, S.Medical };
        // ...and Critical Strike the first free of these.
        static readonly S[] CriticalStrikeFallback = { S.ShortBlade, S.LongBlade, S.Axe, S.BluntWeapon, S.Archery, S.Running };
        // Guns mode: Short Blade, Long Blade, Axe, Blunt Weapon, Archery become these; a repeat takes the first free gun skill.
        static readonly S[] DaggerfallWeapons = { S.ShortBlade, S.LongBlade, S.Axe, S.BluntWeapon, S.Archery };
        static readonly S[] DefaultGunMap = { S.Pistols, S.Automatics, S.Shotguns, S.Melee, S.Rifles };
        static readonly S[] GunFallback = { S.Pistols, S.Shotguns, S.Automatics, S.Rifles, S.Explosives, S.EnergyWeapons, S.Melee };

        public static int PresetCount { get { return GunsCards.Length; } }

        // Doomguy (owner, 2026-12-02): a preset class beside the 18, offered only in guns mode. Skills by the owner and
        // product owner. 19 hit points per level (an Endurance bonus of +11), the class maker's lowest spell point
        // multiplier, the disadvantages Forbidden material: Elven and Mithril, and an advancement multiplier set by hand,
        // as the classic classes' are, not computed by the class maker's formula (owner, 2026-12-04). It has no
        // CLASS*.CFG of its own: it takes the Warrior's attributes and the Warrior's index for the new-game steps that
        // read classic per-class data (biography questions, starting items, starting spells).
        public const string DoomguyName = "Doomguy";
        public const int DoomguyHitPointsPerLevel = 19;
        public const float DoomguyAdvancementMultiplier = 0.77f;
        public const int DoomguyBaseIndex = 16; // Warrior
        static readonly S[] DoomguyCard =
        {
            S.EnergyWeapons, S.Automatics, S.Explosives,                          // primary
            S.Shotguns, S.Pistols, S.Hauling,                                     // major
            S.Rifles, S.Running, S.Jumping, S.Climbing, S.Swimming, S.HandToHand, // minor
        };
        public static readonly string[] DoomguyDescription =
        {
            "Doomguys are soldiers who carry a whole arsenal.", // one line (owner card): fits the popup's width
            "",
            "Endurance bonus: +11",
            "Advancement rate: 0.77",
            "Magicka: 0.5 x Intelligence",
            "Forbidden material: Elven",
            "Forbidden material: Mithril",
        };

        /// <summary>True when the class list offers Doomguy: guns mode only.</summary>
        public static bool DoomguyOffered { get { return GunsMode; } }

        /// <summary>Doomguy's card. A copy.</summary>
        public static S[] DoomguyCardOf() { return (S[])DoomguyCard.Clone(); }

        /// <summary>The Doomguy class: the Warrior's attributes (CLASS16.CFG), Doomguy's name, card, hit points per level,
        /// low magicka, advancement multiplier and two forbidden materials; no other advantages or disadvantages.</summary>
        public static DFCareer MakeDoomguy(DFCareer warrior)
        {
            var c = new DFCareer();
            c.Name = DoomguyName;
            c.HitPointsPerLevel = DoomguyHitPointsPerLevel;
            c.AdvancementMultiplier = DoomguyAdvancementMultiplier;
            c.ForbiddenMaterials = DFCareer.MaterialFlags.Elven | DFCareer.MaterialFlags.Mithril;
            c.Strength = warrior.Strength; c.Intelligence = warrior.Intelligence; c.Willpower = warrior.Willpower;
            c.Agility = warrior.Agility; c.Endurance = warrior.Endurance; c.Personality = warrior.Personality;
            c.Speed = warrior.Speed; c.Luck = warrior.Luck;
            c.SpellPointMultiplier = DFCareer.SpellPointMultipliers.Times_0_50; // the class maker's lowest (and default)
            c.SpellPointMultiplierValue = 0.5f;
            c.SetSkillLists(DoomguyCardOf());
            return c;
        }

        static bool IsDoomguyCard(S[] list)
        {
            for (int p = 0; p < 12; p++)
                if (list[p] != DoomguyCard[p])
                    return false;
            return true;
        }

        /// <summary>The card a preset class (0-17) uses in the current mode. A copy.</summary>
        public static S[] CardOf(int presetIndex)
        {
            return (S[])(GunsMode ? GunsCards : NoGunsCards)[presetIndex].Clone();
        }

        /// <summary>False for skills the custom class maker should not offer: Critical Strike (removed from class
        /// lists) and, in guns mode, the five Daggerfall weapon skills (the Doom skills are offered instead).</summary>
        public static bool OfferedInClassMaker(S skill)
        {
            if (skill == S.CriticalStrike || DFCareer.IsRemovedSkill(skill))
                return false;
            return !GunsMode || Array.IndexOf(DaggerfallWeapons, skill) < 0;
        }

        /// <summary>
        /// Which preset class a 12-skill list is, or -1 for a custom class. Found by the class's fixed skills (not its
        /// name, which may be localized): every slot must hold the card's skill in either mode, except that a slot the
        /// no-guns table replaced may hold what older data had there (Critical Strike where the classic class had it; a
        /// language or the placeholder's gun filler, 4-12, where it had a language). Works for classic CLASS*.CFG data,
        /// saves from before the cards (placeholder filler) and saves with the cards; any other list is a custom class.
        /// </summary>
        // Slots the no-guns table replaced: class index, slot, and the classic skill there (Critical Strike, or a
        // monster language, written as Impish for "any language").
        static readonly int[,] Replaced =
        {
            { 0, 9, -1 }, { 0, 10, -1 }, { 3, 9, -1 }, { 3, 10, -1 }, { 5, 7, 0 }, { 7, 8, 0 }, { 8, 6, 0 }, { 9, 7, 0 },
            { 10, 6, 0 }, { 11, 0, 0 }, { 12, 1, 0 }, { 13, 5, 0 }, { 14, 5, 0 }, { 14, 11, -1 }, { 15, 9, 0 }, { 15, 11, -1 },
        };

        static S ClassicReplaced(int c, int p)
        {
            for (int i = 0; i < Replaced.GetLength(0); i++)
                if (Replaced[i, 0] == c && Replaced[i, 1] == p)
                    return Replaced[i, 2] == 0 ? S.CriticalStrike : S.Impish;
            return S.None;
        }

        public static int PresetIndexOf(S[] list, S firstLanguageSlot, bool placeholderFiller)
        {
            for (int c = 0; c < NoGunsCards.Length; c++)
            {
                bool match = true;
                for (int p = 0; p < 12 && match; p++)
                {
                    if (list[p] == NoGunsCards[c][p] || list[p] == GunsCards[c][p] || list[p] == BeforeHauling(c, p))
                        continue; // the card's skill in either mode, or the skill Hauling replaced
                    // Otherwise only a slot the no-guns table replaced may hold what older data had there:
                    // Critical Strike, or a monster language (also read as the placeholder's gun filler, 4-12).
                    S classic = ClassicReplaced(c, p);
                    if (classic == S.CriticalStrike)
                        match = list[p] == S.CriticalStrike;
                    else if (classic != S.None) // a language only where this data still reads one; filler only in placeholder saves
                        match = DFCareer.IsRemovedSkill(list[p]) || (list[p] >= firstLanguageSlot && list[p] <= S.Impish)
                            || (placeholderFiller && list[p] >= S.Shotguns && list[p] <= S.Explosives);
                    else
                        match = false;
                }
                if (match)
                    return c;
            }
            return -1;
        }

        /// <summary>
        /// The class's skill lists for the current mode. A preset class takes its card. A custom class keeps its
        /// choices: each removed language (slots from firstLanguageSlot up, and 12) and Critical Strike take a
        /// Daggerfall skill, then in guns mode each Daggerfall weapon skill takes a Doom skill. Safe to repeat.
        /// </summary>
        public static S[] Apply(S[] list, S firstLanguageSlot, bool placeholderFiller = false)
        {
            int preset = PresetIndexOf(list, firstLanguageSlot, placeholderFiller);
            if (preset >= 0)
                return CardOf(preset);
            if (IsDoomguyCard(list)) // Doomguy keeps its card, whatever slots the data still reads as languages
                return DoomguyCardOf();

            S[] result = (S[])list.Clone();
            for (int p = 0; p < result.Length; p++)
            {
                bool language = DFCareer.IsRemovedSkill(result[p]) || (result[p] >= firstLanguageSlot && result[p] <= S.Impish);
                if (language) // step 1 takes Daggerfall skills only, never a Doom skill (owner, two-step remap)
                    result[p] = FirstFree(result, LanguageFallback, true);
                else if (result[p] == S.CriticalStrike)
                    result[p] = FirstFree(result, CriticalStrikeFallback, true);
            }
            if (GunsMode)
            {
                for (int p = 0; p < result.Length; p++)
                {
                    int weapon = Array.IndexOf(DaggerfallWeapons, result[p]);
                    if (weapon < 0)
                        continue;
                    S gun = DefaultGunMap[weapon];
                    result[p] = Array.IndexOf(result, gun) < 0 ? gun : FirstFree(result, GunFallback);
                }
            }
            return result;
        }

        // First candidate the list lacks; if all are taken, the first skill the list lacks that a class may hold
        // (with daggerfallOnly, not one of the Doom skills in slots 4-10).
        static S FirstFree(S[] list, S[] candidates, bool daggerfallOnly = false)
        {
            foreach (S s in candidates)
                if (Array.IndexOf(list, s) < 0)
                    return s;
            for (S s = S.Medical; s < S.Count; s++)
                if (Array.IndexOf(list, s) < 0 && s != S.CriticalStrike && !DFCareer.IsRemovedSkill(s)
                    && !(GunsMode && Array.IndexOf(DaggerfallWeapons, s) >= 0) && !(daggerfallOnly && DFCareer.IsLegacyLanguageSlot((int)s)))
                    return s;
            return S.Medical; // unreachable: 33 usable skills, 12 slots
        }
    }
}
