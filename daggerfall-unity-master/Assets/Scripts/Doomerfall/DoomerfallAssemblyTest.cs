// Test only (-dfassemblytest, tools/gun_assembly/assembly.py; goal bugfix b9, lane assembledguns 01). Once in game, gives a
// Dwarven DRLA pistol on hotkey 7 and an Iron shotgun on hotkey 6; tools/gun_assembly/harness.zs draws the pistol, runs
// DRLA's own Silenced Pistol assembly on it and swaps guns. The pistol is made from an enchanted Dwarven dagger by the
// world-loot rule (DoomerfallWeaponLoot.KeepIdentity), so it carries the enchantments' share of the dagger's price.
// Whenever the player's Doom guns change, this logs every one of them with its material and which one Doom holds, as
// "assemblytest: guns ...", and their value, weight and kept lines as "assemblytest: worth ...". It also logs what a
// Dwarven Silenced Pistol found in the world from the same dagger is worth ("assemblytest: world ..."). With
// "-dfassemblytest keep" (the load run) it gives nothing and only logs.

using System;
using System.Text;
using DaggerfallWorkshop.Game.Items;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallAssemblyTest : MonoBehaviour
    {
        const int EnchantedExtra = 777; // gold the dagger's enchantments add to its plain price

        DoomerfallBridge bridge;
        bool give, given, world;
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

        // An enchanted Dwarven dagger "<item> of Testing", as Daggerfall loot would hold one.
        static DaggerfallUnityItem Dagger()
        {
            DaggerfallUnityItem dagger = ItemBuilder.CreateWeapon(Weapons.Dagger, WeaponMaterialTypes.Dwarven);
            dagger.value += EnchantedExtra;
            dagger.shortName = "%it of Testing";
            dagger.legacyMagic = new[] { new DaggerfallConnect.FallExe.DaggerfallEnchantment { type = DaggerfallConnect.FallExe.EnchantmentTypes.CastWhenStrikes, param = 1 } };
            dagger.IdentifyItem();
            return dagger;
        }

        // The dagger turned into a Doom gun of this class by the world-loot rule, as a dungeon drop would make it.
        static DoomerfallDoomItem FromDagger(string pickup)
        {
            DoomerfallDoomItem gun = DoomerfallDoomItem.Create(pickup, Dfb.DOOM_ITEM_GUN, 0, (int)WeaponMaterialTypes.Dwarven);
            DoomerfallWeaponLoot.KeepIdentity(gun, Dagger());
            return gun;
        }

        static string Worth(DoomerfallDoomItem gun)
        {
            return string.Format("value {0} kg {1:0.###} magic {2} name \"{3}\" condition {4}/{5} tier {6}", gun.value, gun.weightInKg,
                gun.LegacyEnchantments != null ? gun.LegacyEnchantments.Length : 0, gun.ItemName, gun.currentCondition, gun.maxCondition, gun.typeDependentData);
        }

        void Update()
        {
            if (!GameManager.HasInstance || GameManager.Instance.PlayerEntity == null || DoomerfallHotkeys.Instance == null || !GameManager.Instance.IsPlayingGame())
                return;
            ItemCollection items = GameManager.Instance.PlayerEntity.Items;
            if (!world)
            {
                world = true;
                bridge.LogLine("assemblytest: world RLSilencedPistolPickup " + Worth(FromDagger("RLSilencedPistolPickup")) + "; world RLPistolPickup " + Worth(FromDagger("RLPistolPickup")));
            }
            if (give && !given)
            {
                if (inGameSince < 0)
                    inGameSince = Time.unscaledTime;
                if (Time.unscaledTime - inGameSince < 3f)
                    return;
                given = true;
                DoomerfallDoomItem pistol = FromDagger("RLPistolPickup");
                DoomerfallDoomItem shotgun = DoomerfallDoomItem.Create("RLShotgunPickup", Dfb.DOOM_ITEM_GUN, 0, (int)WeaponMaterialTypes.Iron);
                items.AddItem(pistol);
                items.AddItem(shotgun);
                DoomerfallHotkeys.Instance.Assign(7, 0, pistol);
                DoomerfallHotkeys.Instance.Assign(6, 0, shotgun);
                bridge.LogLine(string.Format("assemblytest: gave \"{0}\" (uid {1}) on hotkey 7 and \"{2}\" on hotkey 6", pistol.ItemName, pistol.UID, shotgun.ItemName));
            }
            StringBuilder s = new StringBuilder(), worth = new StringBuilder();
            int n = 0;
            for (int i = 0; i < items.Count; i++)
            {
                DoomerfallDoomItem gun = items.GetItem(i) as DoomerfallDoomItem;
                if (gun == null || !gun.IsGun) continue;
                n++;
                s.AppendFormat(" [{0} {1} uid {2}{3}]", gun.DoomClass, gun.Material, gun.UID, gun == DoomerfallHotkeys.Instance.ActiveGun ? " held" : "");
                worth.AppendFormat(" {{uid {0} {1} {2}}}", gun.UID, gun.DoomClass, Worth(gun));
            }
            string line = n + s.ToString();
            if (line + worth == last)
                return;
            last = line + worth;
            bridge.LogLine("assemblytest: guns " + line);
            bridge.LogLine("assemblytest: worth" + worth);
        }
    }
}
