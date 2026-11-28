// Doomerfall: Daggerfall's side of passive guard bots. Runs only in a bridge session.
//
// A passive fixed enemy (RDB marker Action 99: the castle courts' knights, Orsinium's orc guards, Scourg Barrow's
// residents) is a Doom bot that holds its post (dd_guards.cpp). Doom owns its hostility; its death is an ordinary
// monster death (DoomerfallMonsters), so it stays dead and rolls Daggerfall's drop. This applies the crime of hurting
// or killing one, as for town guards (owner, 2026-11-26, goal card passiveguards 01): provoking the guards is assault,
// as hitting a town guard is (WeaponManager), and killing one is murder with the Dark Brotherhood tally of killing the
// city watch (DaggerfallEntityBehaviour.HandleAttackFromSource). Only inside a castle (a royal court), whose guards
// serve the region's law; elsewhere a passive resident only turns hostile, as in Daggerfall Unity.

using DaggerfallWorkshop.Game.Entity;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallPassiveGuards
    {
        internal static void OnEvent(DoomerfallBridge bridge, ref DfbPassiveGuard e)
        {
            if (!GameManager.HasInstance)
                return;
            bool court = GameManager.Instance.PlayerEnterExit.IsPlayerInsideDungeonCastle;
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            if (court && e.what == Dfb.PASSIVE_PROVOKED)
                player.CrimeCommitted = PlayerEntity.Crimes.Assault;
            else if (court && e.what == Dfb.PASSIVE_KILLED)
            {
                player.TallyCrimeGuildRequirements(false, 1);
                player.CrimeCommitted = PlayerEntity.Crimes.Murder;
            }
            bridge.LogLine(string.Format("passive guards: {0} {1:x16} (mobile {2}){3}; crime {4}",
                e.what == Dfb.PASSIVE_PROVOKED ? "provoked by" : "killed", e.id, e.mobileType,
                court ? " in a castle" : " outside a castle, no crime", player.CrimeCommitted));
        }
    }
}
