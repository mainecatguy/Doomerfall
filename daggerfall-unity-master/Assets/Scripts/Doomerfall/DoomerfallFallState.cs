// Doomerfall: Daggerfall's two falling damage exemptions and its Water Walking (for outdoor swimming, DoomerfallSwim.zs), published every frame in dfb_df_state.player_flags so Doom
// applies them to its falls (mods/doomerfall/src/zscript/DoomerfallJump.zs). Daggerfall owns the rule
// (AcrobatMotor): a Slowfall effect restarts the fall each frame, so damage counts only from where it ended, and a
// landing outdoors on a water tile (StreamingWorld.PlayerTileMapIndex 0) does no damage. The player's position here is
// the one Doom sends (DoomerfallPositionSync), so the tile is the one under Doom's player. The same flags carry
// Daggerfall's outdoor footstep ground (path, shallow water, snow) for Doom's footsteps (dd_footsteps.cpp).

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallFallState
    {
        readonly DoomerfallBridge bridge;
        readonly DoomerfallPositionSync sync;
        uint lastFlags;

        public DoomerfallFallState(DoomerfallBridge owner, DoomerfallPositionSync positionSync)
        {
            bridge = owner;
            sync = positionSync;
        }

        // Runs every frame and allocates nothing except the log line when the flags change.
        public void Fill(ref DfbDfState state)
        {
            uint flags = 0;
            GameManager gm = GameManager.HasInstance ? GameManager.Instance : null;
            if (sync.InGame && gm != null && gm.PlayerEntity != null)
            {
                if (gm.PlayerEntity.IsSlowFalling)
                    flags |= Dfb.PLF_SLOWFALL;
                if (gm.PlayerEnterExit != null && !gm.PlayerEnterExit.IsPlayerInside && gm.StreamingWorld != null &&
                    gm.StreamingWorld.PlayerTileMapIndex == 0)
                    flags |= Dfb.PLF_OUTDOOR_WATER;
                if (gm.PlayerEntity.IsWaterWalking)
                    flags |= Dfb.PLF_WATER_WALKING; // outdoor water is walked on, not swum in (PlayerMotor.GetOnExteriorWaterMethod)
                flags |= GroundFlags(gm);
            }
            state.playerFlags = flags;
            if (flags != lastFlags)
            {
                bridge.LogLine(string.Format("fall state: slowfall {0} outdoor water {1} water walking {2} path {3} shallow water {4} snow {5}", (flags & Dfb.PLF_SLOWFALL) != 0 ? 1 : 0,
                    (flags & Dfb.PLF_OUTDOOR_WATER) != 0 ? 1 : 0, (flags & Dfb.PLF_WATER_WALKING) != 0 ? 1 : 0, (flags & Dfb.PLF_PATH_TILE) != 0 ? 1 : 0,
                    (flags & Dfb.PLF_SHALLOW_WATER) != 0 ? 1 : 0, (flags & Dfb.PLF_SNOW_GROUND) != 0 ? 1 : 0));
                lastFlags = flags;
            }
        }

        // Daggerfall's footstep ground outdoors (PlayerFootsteps, PlayerMotor.OnPathTile and OnShallowWaterTile), for
        // Doom's footsteps (UZDoom/src/playsim/dd_footsteps.cpp). Doom decides whether its player stands on that ground.
        static uint GroundFlags(GameManager gm)
        {
            if (gm.PlayerEnterExit == null || gm.PlayerEnterExit.IsPlayerInside || gm.StreamingWorld == null)
                return 0;
            uint flags = 0;
            int tile = gm.StreamingWorld.PlayerTileMapIndex;
            if (tile == 46 || tile == 47 || tile == 55)
                flags |= Dfb.PLF_PATH_TILE;
            if (tile == 5 || tile == 6 || tile == 8 || tile == 20 || tile == 21 || tile == 23 || tile == 30 || tile == 31 ||
                (tile >= 33 && tile <= 36) || tile == 49)
                flags |= Dfb.PLF_SHALLOW_WATER;
            if (DaggerfallUnity.Instance.WorldTime.Now.SeasonValue == DaggerfallWorkshop.Utility.DaggerfallDateTime.Seasons.Winter &&
                gm.PlayerGPS != null && !WeatherManager.IsSnowFreeClimate(gm.PlayerGPS.CurrentClimateIndex))
                flags |= Dfb.PLF_SNOW_GROUND;
            return flags;
        }
    }
}
