// Just enough of Daggerfall Unity to compile DoomerfallAttributeHelp.cs alone and print its lines (check_drift.py,
// which fills in the placeholders). Not part of any game build.
using System;
using System.Collections.Generic;

namespace DaggerfallConnect
{
    public class DFCareer
    {
        public enum Stats { None = -1, Strength, Intelligence, Willpower, Agility, Endurance, Personality, Speed, Luck }
    }
}

namespace DaggerfallConnect.Arena2
{
    public class TextFile
    {
        public enum Formatting { Text, JustifyLeft, JustifyCenter, EndOfRecord }
        public struct Token
        {
            public Formatting formatting;
            public string text;
            public Token(Formatting f) { formatting = f; text = null; }
            public Token(Formatting f, string t) { formatting = f; text = t; }
        }
    }
}

namespace DaggerfallWorkshop
{
    using DaggerfallConnect;
    using DaggerfallConnect.Arena2;

    public class DaggerfallUnity
    {
        public static DaggerfallUnity Instance = new DaggerfallUnity();
        public Provider TextProvider = new Provider();
        public class Provider
        {
            public int GetStatDescriptionTextID(DFCareer.Stats stat) { return (int)stat; }
            public TextFile.Token[] GetRSCTokens(int id) { return null; }
        }
    }
}

namespace DaggerfallWorkshop.Game.Entity
{
    using DaggerfallConnect;

    public class DaggerfallStats
    {
        public const int Count = 8;
        public int Live;
        public int GetLiveStatValue(DFCareer.Stats stat) { return Live; }
    }

    public class PlayerEntity
    {
        public int Level;
        public DaggerfallStats Stats = new DaggerfallStats();
    }
}

namespace DaggerfallWorkshop.Game.UserInterfaceWindows
{
    using DaggerfallConnect.Arena2;

    public class DaggerfallMessageBox
    {
        public void SetTextTokens(TextFile.Token[] tokens, object source, bool expand) { }
    }
}

namespace DaggerfallWorkshop.Utility
{
    using DaggerfallConnect.Arena2;
    using DaggerfallWorkshop.Game.Entity;

    public class MacroHelper
    {
        public static void ExpandMacros(ref TextFile.Token[] tokens, DaggerfallStats stats) { }
    }
}

namespace DaggerfallWorkshop.Game.Doomerfall
{
    using DaggerfallConnect;
    using DaggerfallWorkshop.Game.Entity;

    public static class DoomerfallBridge { public static bool SessionActive; }

    public static class DoomerfallEndurance
    {
        /*MaxHealth*/
    }

    public static class HelpDump
    {
        public static void Main()
        {
            for (int stat = 0; stat < DaggerfallStats.Count; stat++)
                foreach (int level in new[] { /*LEVELS*/ })
                    for (int live = 0; live <= /*VALUES*/; live++)
                    {
                        var player = new PlayerEntity { Level = level };
                        player.Stats.Live = live;
                        var s = (DFCareer.Stats)stat;
                        Console.WriteLine(s + "\t" + live + "\t" + level + "\t" +
                            string.Join(" ", DoomerfallAttributeHelp.Lines(s, player)));
                    }
        }
    }
}
