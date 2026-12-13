// Test only (-dfassemblytest, tools/gun_assembly/assembly.py; goal bugfix b9). Once in game, gives a Dwarven DRLA pistol on
// hotkey 7 and an Iron shotgun on hotkey 6; tools/gun_assembly/harness.zs draws the pistol, runs DRLA's own Silenced
// Pistol assembly on it and swaps guns. Whenever the player's Doom guns change, this logs every one of them with its
// material and which one Doom holds, as "assemblytest: guns ...". With "-dfassemblytest keep" (the load run) it gives
// nothing and only logs.

using System;
using System.Text;
using DaggerfallWorkshop.Game.Items;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallAssemblyTest : MonoBehaviour
    {
        DoomerfallBridge bridge;
        bool give, given;
        float inGameSince = -1;
        string last;

        internal static void Attach(DoomerfallBridge bridge)
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfassemblytest");
            if (at < 0)
                return;
            DoomerfallAssemblyTest test = bridge.gameObject.AddComponent<DoomerfallAssemblyTest>();
            test.bridge = bridge;
            test.give = at + 1 >= args.Length || args[at + 1] != "keep";
        }

        void Update()
        {
            if (!GameManager.HasInstance || GameManager.Instance.PlayerEntity == null || DoomerfallHotkeys.Instance == null || !GameManager.Instance.IsPlayingGame())
                return;
            ItemCollection items = GameManager.Instance.PlayerEntity.Items;
            if (give && !given)
            {
                if (inGameSince < 0)
                    inGameSince = Time.unscaledTime;
                if (Time.unscaledTime - inGameSince < 3f)
                    return;
                given = true;
                DoomerfallDoomItem pistol = DoomerfallDoomItem.Create("RLPistolPickup", Dfb.DOOM_ITEM_GUN, 0, (int)WeaponMaterialTypes.Dwarven);
                DoomerfallDoomItem shotgun = DoomerfallDoomItem.Create("RLShotgunPickup", Dfb.DOOM_ITEM_GUN, 0, (int)WeaponMaterialTypes.Iron);
                items.AddItem(pistol);
                items.AddItem(shotgun);
                DoomerfallHotkeys.Instance.Assign(7, 0, pistol);
                DoomerfallHotkeys.Instance.Assign(6, 0, shotgun);
                bridge.LogLine(string.Format("assemblytest: gave \"{0}\" (uid {1}) on hotkey 7 and \"{2}\" on hotkey 6", pistol.ItemName, pistol.UID, shotgun.ItemName));
            }
            StringBuilder s = new StringBuilder();
            int n = 0;
            for (int i = 0; i < items.Count; i++)
            {
                DoomerfallDoomItem gun = items.GetItem(i) as DoomerfallDoomItem;
                if (gun == null || !gun.IsGun) continue;
                n++;
                s.AppendFormat(" [{0} {1} uid {2}{3}]", gun.DoomClass, gun.Material, gun.UID, gun == DoomerfallHotkeys.Instance.ActiveGun ? " held" : "");
            }
            string line = n + s.ToString();
            if (line == last)
                return;
            last = line;
            bridge.LogLine("assemblytest: guns " + line);
        }
    }
}
