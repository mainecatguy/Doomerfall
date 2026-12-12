// Project:         Doomerfall
// Description:     Pauses Daggerfall while Doom holds the game behind its loading message.

namespace DaggerfallWorkshop.Game.Doomerfall
{
    // Doom publishes uz_phase LOADING while a long operation holds the game (UZDoom dd_loading.cpp): a dungeon
    // conversion, a door handoff, a big dungeon spawn. Doom's world is frozen then, so Daggerfall pauses too and its
    // clock and effects (poison, disease, regeneration) do not move while the player cannot act.
    // It pauses only when nothing else had and resumes only a pause it made. A Daggerfall window closing during the
    // hold unpauses the game, so the pause is asserted every frame; a window still open at the end keeps its own pause.
    // The test of it is DoomerfallLoadingPauseTest (-dfloadingpausetest).
    internal class DoomerfallLoadingPause
    {
        readonly DoomerfallBridge bridge;
        bool pausedHere;

        internal bool Held { get; private set; }

        internal DoomerfallLoadingPause(DoomerfallBridge bridge)
        {
            this.bridge = bridge;
        }

        const long FreshNs = 60000000000L;     // a state this recent counts without checking Doom's process
        uint checkedPid;
        bool pidRunning;
        float pidCheckedAt = -1;

        // Doom does not publish while a hold blocks its main thread (a big dungeon spawn, a conversion of 150 s), so its
        // LOADING state can be far older than the heartbeat limit. It is believed while the state is under 60 s old, and
        // after that while Doom's process (the bridge's attached peer) still runs: only a Doom that is gone releases it.
        internal bool DoomLoading(long ageNs, uint phase, uint peerPid)
        {
            if (ageNs < 0 || phase != Dfb.UZ_PHASE_LOADING)
                return false;
            if (ageNs < FreshNs)
                return true;
            if (peerPid == 0)
                return false;
            if (peerPid != checkedPid || UnityEngine.Time.unscaledTime - pidCheckedAt >= 1f)
            {
                bool changedPid = peerPid != checkedPid, was = pidRunning;
                checkedPid = peerPid;
                pidCheckedAt = UnityEngine.Time.unscaledTime;
                try { pidRunning = !System.Diagnostics.Process.GetProcessById((int)peerPid).HasExited; }
                catch (System.Exception) { pidRunning = false; }
                if (changedPid || was != pidRunning)
                    bridge.LogLine(string.Format("loading: Doom's state is {0:F0} s old, its process {1} {2}", ageNs / 1e9, peerPid, pidRunning ? "still runs, the pause holds" : "is gone"));
            }
            return pidRunning;
        }

        // Each bridge frame: loading is true while Doom is live and publishes uz_phase LOADING.
        internal void Tick(bool loading)
        {
            if (!GameManager.HasInstance || loading == Held && !loading)
                return;
            if (loading)
            {
                if (!Held)
                    bridge.LogLine("loading: Daggerfall paused for Doom's loading");
                Held = true;
                if (!GameManager.IsGamePaused)
                {
                    GameManager.Instance.PauseGame(true);
                    pausedHere = true;
                }
                return;
            }
            Held = false;
            bool resume = pausedHere && GameManager.IsGamePaused && DaggerfallUI.UIManager.WindowCount <= 1;
            if (resume)
                GameManager.Instance.PauseGame(false);
            pausedHere = false;
            bridge.LogLine("loading: Daggerfall released, resumed " + resume);
        }
    }
}
