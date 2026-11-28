// Doomerfall: test only, with -dfhostiletest <seconds> (tools/passive_guards). That long after the player is first in
// a dungeon castle, it runs the quest action "enemies makehostile" as a quest task would. It also logs every change of
// the player's crime, so a run shows what hurting, killing or pickpocketing a guard records.

using System;
using DaggerfallWorkshop.Game.Questing;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallHostileTest : MonoBehaviour
    {
        DoomerfallBridge bridge;
        float delay, since = -1;
        string crime;

        internal static void Attach(DoomerfallBridge owner)
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfhostiletest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            var test = owner.gameObject.AddComponent<DoomerfallHostileTest>();
            test.bridge = owner;
            test.delay = float.Parse(args[at + 1]);
        }

        void Update()
        {
            if (GameManager.HasInstance && GameManager.Instance.PlayerEntity.CrimeCommitted.ToString() != crime)
            {
                crime = GameManager.Instance.PlayerEntity.CrimeCommitted.ToString();
                bridge.LogLine("hostiletest: crime is now " + crime);
            }
            if (!GameManager.HasInstance || !GameManager.Instance.PlayerEnterExit.IsPlayerInsideDungeonCastle)
                return;
            if (since == float.MaxValue)
                return;
            if (since < 0)
                since = Time.unscaledTime;
            if (Time.unscaledTime - since < delay)
                return;
            since = float.MaxValue;
            bridge.LogLine("hostiletest: running the quest action 'enemies makehostile'");
            new Enemies(null).CreateNew("enemies makehostile", null).Update(null);
        }
    }
}
