// Doomerfall: Daggerfall's lock on a town building's street door (bridge DFB_DOOR_BUILDING). Doom asks before it enters
// a building; Daggerfall's own rule (PlayerActivate.BuildingIsUnlocked: open hours, Sun's Rest, guild access, owned
// houses, quest buildings) decides, then Daggerfall's Open effect (as PlayerActivate.HandleOpenEffectOnExteriorDoor).
// A door still locked is picked like a locked dungeon door (DoomerfallDoors: the minigame and lockpicks), with
// Daggerfall's exterior lockpicking chance for the building's lock (PlayerActivate.GetBuildingLockValue).

using DaggerfallConnect;
using DaggerfallWorkshop.Game.Formulas;
using DaggerfallWorkshop.Game.MagicAndEffects.MagicEffects;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallBuildingLocks
    {
        internal enum Verdict { Open, Locked, Unknown }

        internal static ulong Id(int mapId, int buildingKey)
        {
            return ((ulong)(uint)mapId << 32) | (uint)buildingKey;
        }

        // Whether the player may walk in now. lockValue is the building's lock when it is Locked.
        internal static Verdict Check(ulong id, out int lockValue, out string why)
        {
            lockValue = 0;
            int mapId = (int)(uint)(id >> 32), key = (int)(uint)id, bx, by, record;
            // Doom's place key is the plain layout key; Daggerfall names block 0,0 record 0 BuildingDirectory.buildingKey0.
            BuildingDirectory.ReverseBuildingKey(key, out bx, out by, out record);
            key = BuildingDirectory.MakeBuildingKey((byte)bx, (byte)by, (byte)record);
            BuildingDirectory directory = GameManager.Instance.StreamingWorld.GetCurrentBuildingDirectory();
            BuildingSummary summary;
            if (!directory || directory.MapID != mapId || !directory.GetBuildingSummary(key, out summary))
            {
                why = string.Format("no building data for map {0} key {1} (directory map {2})", mapId, key, directory ? directory.MapID : -1);
                return Verdict.Unknown;
            }
            PlayerActivate activate = GameManager.Instance.PlayerActivate;
            if (activate.BuildingIsUnlocked(summary))
            {
                why = string.Format("type {0} unlocked", summary.BuildingType);
                return Verdict.Open;
            }
            lockValue = activate.GetBuildingLockValue(summary);
            Open open = GameManager.Instance.PlayerEffectManager.FindIncumbentEffect<Open>() as Open;
            if (open != null && open.TriggerExteriorOpenEffect(lockValue))
            {
                why = string.Format("type {0} locked {1}, opened by the Open effect", summary.BuildingType, lockValue);
                return Verdict.Open;
            }
            why = string.Format("type {0} locked {1}", summary.BuildingType, lockValue);
            return Verdict.Locked;
        }

        // Daggerfall's chance (5 to 95) of picking a building lock (PlayerActivate.ActivateStaticDoor).
        internal static int Chance(int lockValue)
        {
            return FormulaHelper.CalculateExteriorLockpickingChance(lockValue,
                GameManager.Instance.PlayerEntity.Skills.GetLiveSkillValue(DFCareer.Skills.Lockpicking));
        }
    }
}
