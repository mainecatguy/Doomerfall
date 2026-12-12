// Doomerfall test only: measures DoomerfallLootIndex for the notes' before and after numbers.
//   -dflootindextime  adds the time spent searching to the index's 10 s bridge-log line.
//   -dflootindexoff   also searches on every poll, as the polls did before the index (implies -dflootindextime).
// Without either flag every member here does nothing.

using System;
using System.Diagnostics;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallLootIndexTest
    {
        static readonly string[] args = Environment.GetCommandLineArgs();
        /// <summary>Search on every poll (the old behaviour).</summary>
        internal static readonly bool Force = Array.IndexOf(args, "-dflootindexoff") >= 0;
        static readonly bool timing = Force || Array.IndexOf(args, "-dflootindextime") >= 0;
        static readonly Stopwatch searchTime = new Stopwatch();

        internal static void Begin()
        {
            if (timing)
                searchTime.Start();
        }

        internal static void End()
        {
            if (timing)
                searchTime.Stop();
        }

        /// <summary>The text to add to the report line, then starts a new period; empty without a flag.</summary>
        internal static string TakeReport()
        {
            if (!timing)
                return "";
            string text = string.Format(", {0:0.000} ms searching{1}", searchTime.Elapsed.TotalMilliseconds, Force ? " (-dflootindexoff)" : "");
            searchTime.Reset();
            return text;
        }
    }
}
