// Doomerfall: what each attribute does, in the owner's final wording (2026-12-06). One place for both screens that show
// it: character creation's "Add bonus points" boxes (DoomerfallCreationBonusPanel) and the character sheet's attribute
// popup (DoomerfallAttributeHelp). To change the wording, change it here. python tools/attribute_help/check_drift.py
// reads this file and fails when its numbers differ from the rules'; run it when a rule or this text changes.

using System.Collections.Generic;
using DaggerfallConnect;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallAttributeText
    {
        /// <summary>The description of one attribute, or an empty string for a stat that is no attribute.</summary>
        internal static string For(DFCareer.Stats stat)
        {
            switch (stat)
            {
                case DFCareer.Stats.Strength: return "Strength raises melee damage (+0% to +100%) and the damage of Shotguns, Explosives and Automatics (-20% to +20%), and lets you carry 2 kg per point.";
                case DFCareer.Stats.Intelligence: return "Intelligence gives you spell points, and makes gun enchantments deal from 25% less (at 0) to normal (at 50) to 50% more damage (at 100).";
                case DFCareer.Stats.Willpower: return "Willpower makes you take 20% more (at 0) to 20% less damage (at 100), as a multiplier, and also makes you able to carry from 20% less to 20% more.";
                case DFCareer.Stats.Agility: return "Agility makes every gun deal from 10% less to 10% more damage, doubled for rifles and pistols, and makes weapons switch and reload faster, up to 40% at 100.";
                case DFCareer.Stats.Endurance: return "Every point of Endurance raises your HP by 1, and on average 1 more for every 15 levels. You get the same max HP no matter when you raised Endurance, unlike Daggerfall.";
                case DFCareer.Stats.Personality: return "Personality determines how much people like you, like in Daggerfall, but also gives from 25% less to 50% more damage with weapon enchantments.";
                case DFCareer.Stats.Speed: return "Speed makes you run and climb from 25% slower to 25% faster.";
                case DFCareer.Stats.Luck: return "Luck gives up to 50% chance of bonus ammo on kill, points over 50 give a 0.1% chance of 5x super crits, and it might do more...";
                default: return string.Empty;
            }
        }

        /// <summary>The text broken at spaces into lines of at most maxChars characters.</summary>
        internal static string[] Wrap(string text, int maxChars)
        {
            var lines = new List<string>();
            string line = string.Empty;
            foreach (string word in text.Split(' '))
            {
                if (line.Length > 0 && line.Length + 1 + word.Length > maxChars)
                {
                    lines.Add(line);
                    line = word;
                }
                else
                    line = line.Length > 0 ? line + " " + word : word;
            }
            if (line.Length > 0)
                lines.Add(line);
            return lines.ToArray();
        }
    }
}
