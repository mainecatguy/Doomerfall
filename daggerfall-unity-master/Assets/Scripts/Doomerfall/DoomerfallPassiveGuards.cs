// Doomerfall: Daggerfall's side of passive guard bots. Runs only in a bridge session.
//
// A passive fixed enemy (RDB marker Action 99: the castle courts' knights, Orsinium's orc guards, Scourg Barrow's
// residents) is a Doom bot (dd_guards.cpp). The rules are Daggerfall Unity's. Doom turns them hostile itself when the
// player hurts one. The other triggers are Daggerfall's: a failed pickpocket, a castle door's trespass warning and a
// quest's "enemies makehostile" all call GameManager.MakeEnemiesHostile, which is relayed to Doom here. Hurting or
// killing a passive guard is no crime.

using System.Collections.Generic;
using DaggerfallWorkshop.Game.Entity;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallPassiveGuards
    {
        static DoomerfallBridge bridge;
        // Stand-ins for the guards the player has tried to pickpocket: Daggerfall allows one attempt per enemy.
        static readonly Dictionary<ulong, EnemyEntity> standIns = new Dictionary<ulong, EnemyEntity>();

        internal static void Install(DoomerfallBridge owner)
        {
            bridge = owner;
        }

        // From GameManager.MakeEnemiesHostile.
        internal static void OnEnemiesHostile()
        {
            if (bridge == null)
                return;
            DfbEvent e = default(DfbEvent);
            e.kind = Dfb.KIND_ENEMIES_HOSTILE;
            e.tic = (uint)Time.frameCount;
            bridge.Send(ref e);
            bridge.LogLine("passive guards: enemies made hostile");
        }

        internal static bool IsGuardId(ulong id)
        {
            return (id >> (int)Dfb.MONSTER_TAG_SHIFT) == Dfb.MONSTER_TAG;
        }

        // Steal on a passive guard of a class type (Doom asks only for those), as PlayerActivate.ActivateMobileEnemy.
        internal static void Steal(ulong id, float distance)
        {
            EnemyEntity guard;
            if (!standIns.TryGetValue(id, out guard))
                standIns[id] = guard = new EnemyEntity(null) { Level = WorldLevel.Danger }; // a class enemy's level
            bridge.LogLine(string.Format("passive guards: pickpocket {0:x16} from {1:F2} m, tried before: {2}", id, distance, guard.PickpocketByPlayerAttempted));
            GameManager.Instance.PlayerActivate.DoomerfallPickpocketEnemy(guard, distance);
        }

        internal static void ForgetWorld()
        {
            standIns.Clear();
        }

        // A DoorText record ran on a door in Doom: Daggerfall's own action shows the warning or counts the trespass.
        internal static void OnDoorWarning(ref DfbDoorWarning w)
        {
            if (!GameManager.HasInstance)
                return;
            bridge.LogLine(string.Format("passive guards: door {0} warning index {1} axis {2} activation {3}", w.id, w.index, w.axis, w.count));
            GameObject go = new GameObject("DoomerfallDoorText");
            try
            {
                DaggerfallAction action = go.AddComponent<DaggerfallAction>();
                action.Index = (int)w.index;
                action.ActionAxisRawValue = (int)w.axis;
                action.activationCount = (int)w.count;
                DaggerfallAction.DoorText(go, action);
            }
            finally
            {
                Object.DestroyImmediate(go); // before its Start
            }
        }
    }
}
