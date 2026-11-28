// Test only: -dfbusytest mode:ms makes Daggerfall's known slow work slower than Doom's 1 s heartbeat limit
// (tools/busy_wait/run_busy.py). Does nothing without the flag.
//   slow:ms         every announced city build, save write, and load stalls ms more inside its announcement
//   unannounced:ms  the save write withdraws its announcement, then stalls ms (how it was before announcements)
//   hang:ms         the save write stalls ms, past its announced time: a real hang Doom must still report
//   slowsave:ms     only the save write stalls ms, inside its announcement
//   oldload:ms     city builds and the load stall ms with their announcements withdrawn (the load path before
//                   announcements, which waited 10 s anyway): a comparison for problems after long load freezes

using System;
using System.Threading;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    static class DoomerfallBusyTest
    {
        static DoomerfallBridge bridge;
        static string mode;
        static int stallMs;

        internal static void Attach(DoomerfallBridge owner)
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfbusytest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            string[] parts = args[at + 1].Split(':');
            if (parts.Length != 2 || !int.TryParse(parts[1], out stallMs))
                return;
            mode = parts[0];
            bridge = owner;
            DoomerfallBusy.AfterAnnounce = Stall;
            bridge.LogLine("busy test: " + mode + " " + stallMs + " ms");
        }

        static void Stall(uint reason)
        {
            bool all = mode == "slow" && (reason == Dfb.BUSY_LOCATION || reason == Dfb.BUSY_SAVE || reason == Dfb.BUSY_LOAD);
            bool old = mode == "oldload" && (reason == Dfb.BUSY_LOCATION || reason == Dfb.BUSY_LOAD);
            if (!all && !old && (reason != Dfb.BUSY_SAVE || mode == "oldload"))
                return;
            if (mode == "unannounced" || old)
            {
                DoomerfallBusy.End(reason);
                bridge.PublishNow();
            }
            else if (mode != "slow" && mode != "hang" && mode != "oldload" && mode != "slowsave")
                return;
            bridge.LogLine("busy test: stalling " + stallMs + " ms in reason " + reason + " (" + mode + ")");
            Thread.Sleep(stallMs);
            bridge.LogLine("busy test: stall over, reason " + reason);
        }
    }
}
