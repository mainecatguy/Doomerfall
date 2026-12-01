// Doomerfall: converts an out-of-date character sheet when a save loads, so old saves never break (owner, 2026-11-27:
// "a default converter that converts over unsupported skills ... it doesn't change properly made existing saves").
// Only the class lists can hold skills Doomerfall no longer supports: the removed monster languages, Critical Strike,
// Daggerfall weapon skills in guns mode (DoomerfallClassCards does those, by the owner's two-step remap), and entries
// no Daggerfall data can hold (an empty or out-of-range skill, or the same skill twice), which would break skill
// lookups; those are handled like a removed language. A save that needs nothing is left exactly as it is.
// Everything converted is written to the Unity log.

using System;
using System.Collections.Generic;
using DaggerfallConnect;
using DaggerfallWorkshop.Game.Entity;
using UnityEngine;
using S = DaggerfallConnect.DFCareer.Skills;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    public static class DoomerfallSheetConverter
    {
        public const string LogPrefix = "Doomerfall sheet converter: ";

        /// <summary>
        /// Converts the loaded character's class lists if they are out of date, keeping the level and the progress
        /// through it, and logs each change. firstLanguageSlot and placeholderFiller describe the save's format
        /// (DaggerfallSkills.FirstLanguageSlotOf; a save from before the class cards).
        /// </summary>
        public static void ConvertOnLoad(PlayerEntity entity, S firstLanguageSlot, bool placeholderFiller)
        {
            if (entity == null || entity.Career == null)
                return;

            S[] before = entity.Career.SkillLists();
            S[] repaired = (S[])before.Clone();
            for (int p = 0; p < repaired.Length; p++)
            {
                bool invalid = repaired[p] < S.Medical || repaired[p] >= S.Count || Array.IndexOf(repaired, repaired[p]) < p;
                if (invalid)
                    repaired[p] = S.Centaurian; // a removed slot: takes a Daggerfall skill the class lacks, as a language does
            }
            S[] after = DoomerfallClassCards.Apply(repaired, firstLanguageSlot, placeholderFiller);

            var changes = new List<string>();
            for (int p = 0; p < before.Length; p++)
                if (before[p] != after[p])
                    changes.Add(string.Format("{0} {1} -> {2}", SlotName(p), SkillName(before[p]), SkillName(after[p])));
            if (firstLanguageSlot == S.Shotguns)
                changes.Add("save from before the gun skills: monster language practice cleared, gun skills start untrained");
            if (changes.Count == 0)
                return;

            if (!SameLists(before, after))
            {
                // The class lists feed the level-up sum: rebase it so the level and the progress through it hold.
                int savedSum = entity.CurrentLevelUpSkillSum;
                entity.Career.SetSkillLists(after);
                entity.SetCurrentLevelUpSkillSum();
                entity.StartingLevelUpSkillSum += entity.CurrentLevelUpSkillSum - savedSum;
            }
            Debug.Log(string.Format("{0}converted out-of-date character '{1}' (class {2}): {3}",
                LogPrefix, entity.Name, entity.Career.Name, string.Join("; ", changes.ToArray())));
        }

        static bool SameLists(S[] a, S[] b)
        {
            for (int i = 0; i < a.Length; i++)
                if (a[i] != b[i])
                    return false;
            return true;
        }

        static string SlotName(int p)
        {
            return p < 3 ? "primary " + (p + 1) : p < 6 ? "major " + (p - 2) : "minor " + (p - 5);
        }

        static string SkillName(S s)
        {
            if (s < S.Medical || s >= S.Count)
                return "invalid skill " + (int)s;
            if (DFCareer.IsRemovedSkill(s))
                return "removed language " + (int)s;
            if (s == S.CriticalStrike)
                return "Critical Strike";
            string name = DaggerfallUnity.Instance != null ? DaggerfallUnity.Instance.TextProvider.GetSkillName(s) : null;
            return string.IsNullOrEmpty(name) ? "skill " + (int)s : name;
        }
    }
}
