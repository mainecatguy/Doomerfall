// Project:         Doomerfall
// Description:     Pauses Daggerfall while Doom's game stands still: its loading holds and the player's own pauses.

namespace DaggerfallWorkshop.Game.Doomerfall
{
    // Doom publishes uz_phase LOADING while a long operation holds the game (UZDoom dd_loading.cpp): a dungeon
    // conversion, a door handoff, a fast travel conversion, a big dungeon spawn. It publishes PAUSED while the player has
    // paused it: the pause key, a menu, the console, or its window in the background (dd_bridge.cpp, PlayerPaused).
    // Doom's world is frozen then, so Daggerfall pauses too and its clock and effects (poison, disease, regeneration)
    // do not move while the player cannot act.
    // It pauses only when nothing else had, and resumes only a pause it made, once Doom plays again (or is gone) and
    // no save, load or held new character still needs Daggerfall paused (those resume it themselves when they end).
    // A Daggerfall window closing during the hold unpauses the game, so the pause is asserted every frame; a window
    // still open at the end keeps its own pause.
    // The test of it is DoomerfallLoadingPauseTest (-dfloadingpausetest).
    internal class DoomerfallLoadingPause
    {
        readonly DoomerfallBridge bridge;
        bool pausedHere, pauseHeld;

        // Doom is loading: periodic senders stop (DoomerfallBridge.DoomLoading).
        internal bool Held { get; private set; }

        // Daggerfall is held for Doom, loading or paused by the player.
        internal bool Holding { get { return Held || pauseHeld; } }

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

        // Each bridge frame. loading: Doom is live and publishes LOADING. paused: Doom's fresh state says PAUSED (a stale
        // one does not count, so a Doom that stopped publishing releases it). playing: Doom publishes PLAY, or is gone.
        internal void Tick(bool loading, bool paused, bool playing)
        {
            if (!GameManager.HasInstance)
                return;
            if (loading != Held || paused != pauseHeld)
                bridge.LogLine(string.Format("pause: Doom {0}, Daggerfall {1}", loading ? "loading" : paused ? "paused by the player" : "not holding",
                    loading || paused ? "held" : "released"));
            Held = loading;
            pauseHeld = paused && !loading;
            if (loading || paused)
            {
                if (!GameManager.IsGamePaused)
                {
                    GameManager.Instance.PauseGame(true);
                    pausedHere = true;
                }
                return;
            }
            if (!pausedHere)
                return;
            if (!GameManager.IsGamePaused || DaggerfallUI.UIManager.WindowCount > 1)
            {
                // Resumed by someone else, or a window now owns the pause and resumes the game when it closes.
                pausedHere = false;
                bridge.LogLine("pause: Daggerfall's pause handed over, paused " + GameManager.IsGamePaused);
                return;
            }
            if (!playing || bridge.OtherPauseHold)
                return; // Doom is between maps or at its title, or a save or load runs: wait.
            GameManager.Instance.PauseGame(false);
            pausedHere = false;
            bridge.LogLine("pause: Daggerfall resumed");
        }
    }
}
