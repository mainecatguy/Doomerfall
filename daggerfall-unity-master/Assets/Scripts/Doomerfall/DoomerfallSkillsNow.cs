// Doomerfall: a skill rises the moment its uses reach Daggerfall's requirement, instead of at the next rest or fast travel
// (owner, 2026-12-01: "Skills raise immediately, level up immediately, level up on rest goes in the backlog", then
// level-up on rest built here since it loses nothing).
//
// Input:  PlayerEntity.TallySkill, after every use is counted.
// Output: Daggerfall's own skill point, as PlayerEntity.RaiseSkills gave it: its requirement formula
//         (CalculateSkillUsesForAdvancement with the reflexes scaling), the 95/100 mastery rule, the "Your %s skill has
//         improved." popup and the master message. The uses a point needs are subtracted, not zeroed, so extra uses carry
//         to the next point, and enough uses for two points give two.
// The character level is not checked here. RaiseSkills still runs at every rest and fast travel and checks it then; the
// level comes from the skill sums, so a level earned now is still there at that rest, however long it waits.

using System.Collections.Generic;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Formulas;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    public static class DoomerfallSkillsNow
    {
        const int YouAreNowAMasterOfTextID = 4020;

        /// <summary>Raw uses (before the reflexes scaling) this skill's next point needs: the smallest tally RaiseSkills
        /// accepted, ((uses * reflexesMod) >> 16) >= Daggerfall's requirement.</summary>
        public static int UsesForNextPoint(PlayerEntity player, int skill)
        {
            int needed = FormulaHelper.CalculateSkillUsesForAdvancement(player.Skills.GetPermanentSkillValue(skill),
                DaggerfallSkills.GetAdvancementMultiplier((DFCareer.Skills)skill), player.Career.AdvancementMultiplier, player.Level);
            long mod = 0x10000 - (((int)player.Reflexes - 2) << 13);
            return (int)((needed * 65536L + mod - 1) / mod);
        }

        /// <summary>Gives every point this skill's uses have earned. Returns how many.</summary>
        public static int RaiseEarned(PlayerEntity player, int skill)
        {
            if (player.SkillUses == null || skill < 0 || skill >= player.SkillUses.Length || DaggerfallSkills.IsRemovedSkill((DFCareer.Skills)skill))
                return 0;
            if (!GameManager.HasInstance || GameManager.Instance.PlayerDeath.DeathInProgress)
                return 0; // As RaiseSkills; the uses stay and count at the next tally.
            int raised = 0;
            while (raised < 100)
            {
                int value = player.Skills.GetPermanentSkillValue(skill);
                // Daggerfall's cap: 100, or 95 once a primary skill is mastered. A capped skill keeps its uses.
                if (value >= 100 || (value >= 95 && player.AlreadyMasteredASkill()))
                    break;
                int cost = UsesForNextPoint(player, skill);
                if (player.SkillUses[skill] < cost)
                    break;
                player.SkillUses[skill] = (short)(player.SkillUses[skill] - cost);
                Raise(player, skill, (short)(value + 1));
                raised++;
            }
            return raised;
        }

        // RaiseSkills' own point, message and master message.
        static void Raise(PlayerEntity player, int skill, short value)
        {
            player.Skills.SetPermanentSkillValue(skill, value);
            player.SetSkillRecentlyIncreased(skill);
            player.SetCurrentLevelUpSkillSum();
            DaggerfallUI.Instance.PopupMessage(TextManager.Instance.GetLocalizedText("skillImprove").Replace("%s",
                DaggerfallUnity.Instance.TextProvider.GetSkillName((DFCareer.Skills)skill)));
            if (value != 100)
                return;
            List<DFCareer.Skills> primarySkills = player.GetPrimarySkills();
            if (!primarySkills.Contains((DFCareer.Skills)skill))
                return;
            TextFile.Token[] tokens = DaggerfallUnity.Instance.TextProvider.GetRSCTokens(YouAreNowAMasterOfTextID);
            if (tokens != null && tokens.Length > 0)
            {
                DaggerfallMessageBox messageBox = new DaggerfallMessageBox(DaggerfallUI.UIManager);
                messageBox.SetTextTokens(tokens);
                messageBox.ClickAnywhereToClose = true;
                messageBox.ParentPanel.BackgroundColor = Color.clear;
                messageBox.Show();
            }
            DaggerfallUI.Instance.PlayOneShot(SoundClips.ArenaFanfareLevelUp);
        }
    }
}
