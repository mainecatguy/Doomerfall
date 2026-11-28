// Doomerfall: tells Doom that Daggerfall is about to block its main thread with known slow work, such as building the
// City of Daggerfall (0.7-2 s) or restoring a save, so Doom waits for it instead of calling it frozen after 1 s of
// silence (dfb_df_state.df_busy_until_ns). The state is published at once, before the work starts, because nothing
// can be published while it runs. A real hang is still found once the announced time runs out.
// Does nothing outside a bridge session.

using System;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    public static class DoomerfallBusy
    {
        const int Reasons = 6; // Dfb.BUSY_NONE .. Dfb.BUSY_WORLD
        static readonly long[] until = new long[Reasons];
        static readonly bool[] oneFrame = new bool[Reasons];
        static DoomerfallBridge bridge;

        // Test only (DoomerfallBusyTest, -dfbusytest): runs right after an announcement, as the slow work would.
        internal static Action<uint> AfterAnnounce;

        internal static void Attach(DoomerfallBridge owner)
        {
            bridge = owner;
            PlayerEnterExit.OnPreTransition += args => Frame(Dfb.BUSY_TRANSITION, 6f);
        }

        internal static void Detach()
        {
            bridge = null;
            Array.Clear(until, 0, Reasons);
        }

        // Slow work that runs now, inside this frame. The announcement ends with the frame.
        public static void Frame(uint reason, float seconds)
        {
            Announce(reason, seconds, true);
        }

        // Slow work that spans frames, such as a load. Ends with End or when the time runs out.
        public static void Begin(uint reason, float seconds)
        {
            Announce(reason, seconds, false);
        }

        public static void End(uint reason)
        {
            if (reason < Reasons)
                until[reason] = 0;
        }

        static void Announce(uint reason, float seconds, bool frameOnly)
        {
            if (bridge == null || reason == Dfb.BUSY_NONE || reason >= Reasons)
                return;
            seconds = Math.Min(seconds, Dfb.BUSY_MAX_MS / 1000f);
            until[reason] = Math.Max(until[reason], DfbNative.dfb_now_ns() + (long)(seconds * 1e9));
            oneFrame[reason] = frameOnly;
            bridge.PublishNow();
            if (AfterAnnounce != null)
                AfterAnnounce(reason);
        }

        // Fills the busy fields with the announcement that lasts longest. At the end of a frame, the one-frame work is done.
        internal static void Fill(ref DfbDfState state, bool frameEnd)
        {
            long now = DfbNative.dfb_now_ns();
            state.dfBusyReason = Dfb.BUSY_NONE;
            state.dfBusyUntilNs = 0;
            for (uint i = 1; i < Reasons; i++)
            {
                if (frameEnd && oneFrame[i])
                    until[i] = 0;
                if (until[i] <= now)
                    until[i] = 0;
                else if (until[i] > state.dfBusyUntilNs)
                {
                    state.dfBusyReason = i;
                    state.dfBusyUntilNs = until[i];
                }
            }
        }
    }
}
