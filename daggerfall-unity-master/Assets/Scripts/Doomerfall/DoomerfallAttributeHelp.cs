// Doomerfall: the character sheet's attribute popup (left-click an attribute) explains what the attribute does in
// Doomerfall under Daggerfall's own text (owner, 2026-11-26; replaced by the owner's descriptions, 2026-12-06).
// Only in a bridge session, where the rules apply; elsewhere the popup is Daggerfall's alone.
//
// The text is the owner's description of each attribute (owner, 2026-12-06), shared with character creation's bonus
// points screen; it lives in DoomerfallAttributeText.cs, where tools/attribute_help/check_drift.py checks its numbers.

using System;
using System.Collections.Generic;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using DaggerfallWorkshop.Utility;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallAttributeHelp
    {
        /// <summary>Test only: show the Doomerfall lines without a bridge session (DoomerfallAttributeHelpTest).</summary>
        internal static bool ShowWithoutSession;

        /// <summary>
        /// Fills the attribute popup with Daggerfall's text for textId followed by the Doomerfall lines. Returns false,
        /// changing nothing, outside a bridge session or for an id that is no attribute's, so the caller shows
        /// Daggerfall's text as before.
        /// </summary>
        internal static bool SetText(DaggerfallMessageBox box, int textId, PlayerEntity player)
        {
            if ((!DoomerfallBridge.SessionActive && !ShowWithoutSession) || box == null || player == null)
                return false;
            TextFile.Token[] tokens = Build(textId, player);
            if (tokens == null)
                return false;
            box.SetTextTokens(tokens, null, false); // already expanded: the Doomerfall lines hold '%' signs
            return true;
        }

        /// <summary>Daggerfall's expanded text for the attribute's popup with the Doomerfall lines added, or null.</summary>
        internal static TextFile.Token[] Build(int textId, PlayerEntity player)
        {
            DFCareer.Stats stat;
            if (!StatFor(textId, out stat))
                return null;
            TextFile.Token[] tokens = DaggerfallUnity.Instance.TextProvider.GetRSCTokens(textId);
            if (tokens == null)
                return null;
            MacroHelper.ExpandMacros(ref tokens, player.Stats);

            var list = new List<TextFile.Token>(tokens);
            int last = list.Count - 1;
            while (last >= 0 && list[last].formatting == TextFile.Formatting.EndOfRecord)
                list.RemoveAt(last--);
            // Classic text ends each line with a justify token; the new lines reuse it so they line up with the rest.
            TextFile.Formatting lineEnd = TextFile.Formatting.JustifyCenter;
            if (last >= 0 && (list[last].formatting == TextFile.Formatting.JustifyCenter || list[last].formatting == TextFile.Formatting.JustifyLeft))
                lineEnd = list[last].formatting;
            else if (last >= 0)
                list.Add(new TextFile.Token(lineEnd));

            list.Add(new TextFile.Token(lineEnd)); // a blank line between Daggerfall's text and Doomerfall's
            foreach (string line in Lines(stat, player))
            {
                list.Add(new TextFile.Token(TextFile.Formatting.Text, line));
                list.Add(new TextFile.Token(lineEnd));
            }
            list.Add(new TextFile.Token(TextFile.Formatting.EndOfRecord));
            return list.ToArray();
        }

        static bool StatFor(int textId, out DFCareer.Stats stat)
        {
            for (int i = 0; i < DaggerfallStats.Count; i++)
            {
                stat = (DFCareer.Stats)i;
                if (DaggerfallUnity.Instance.TextProvider.GetStatDescriptionTextID(stat) == textId)
                    return true;
            }
            stat = DFCareer.Stats.None;
            return false;
        }

        /// <summary>The Doomerfall lines for one attribute (the shared description, DoomerfallAttributeText), each short
        /// enough for the popup's width.</summary>
        internal static string[] Lines(DFCareer.Stats stat, PlayerEntity player)
        {
            return DoomerfallAttributeText.Wrap(DoomerfallAttributeText.For(stat), 46);
        }
    }
}
