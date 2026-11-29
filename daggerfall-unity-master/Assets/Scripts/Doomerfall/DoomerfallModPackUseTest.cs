// Test only (-dfmodpacktest, tools/weapon_mods/hotkey_use.py). Once in game, gives the character Power Modpacks and puts
// them on hotkey 9 and a helm on hotkey 8. A press of 8 (the helm goes on or off) makes this open Daggerfall's inventory
// window, where it Uses a pack as a click would. It logs how many packs Daggerfall holds whenever that changes. With "-dfmodpacktest
// keep" (the load run) it gives nothing. With "-dfmodpacktest demo" (the review demo) it gives the packs and a shotgun on
// hotkey 3 instead of the helm, and opens no window by itself.

using System;
using System.Reflection;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallModPackUseTest : MonoBehaviour
    {
        const int Packs = 8;
        DoomerfallBridge bridge;
        bool give, given, demo;
        int held = -1;
        float inGameSince = -1, openSince = -1;
        DaggerfallUnityItem helm;
        bool helmWorn, use;

        internal static void Attach(DoomerfallBridge bridge)
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfmodpacktest");
            if (at < 0)
                return;
            DoomerfallModPackUseTest test = bridge.gameObject.AddComponent<DoomerfallModPackUseTest>();
            test.bridge = bridge;
            test.give = at + 1 >= args.Length || args[at + 1] != "keep";
            test.demo = at + 1 < args.Length && args[at + 1] == "demo";
        }

        static DoomerfallDoomItem FirstPack(ItemCollection items, out int count)
        {
            DoomerfallDoomItem first = null;
            count = 0;
            for (int i = 0; i < items.Count; i++)
                if (DoomerfallWeaponMods.IsPack(items.GetItem(i)))
                {
                    first = first ?? (DoomerfallDoomItem)items.GetItem(i);
                    count++;
                }
            return first;
        }

        void Update()
        {
            if (!GameManager.HasInstance || GameManager.Instance.PlayerEntity == null || DoomerfallHotkeys.Instance == null)
                return;
            ItemCollection items = GameManager.Instance.PlayerEntity.Items;
            int count;
            DoomerfallDoomItem pack = FirstPack(items, out count);
            if (give && !given)
            {
                if (!GameManager.Instance.IsPlayingGame())
                    return;
                if (inGameSince < 0)
                    inGameSince = Time.unscaledTime;
                if (Time.unscaledTime - inGameSince < 3f)
                    return;
                given = true;
                for (int i = 0; i < Packs; i++)
                    items.AddItem(DoomerfallDoomItem.Create("RLPowerModItem", 0));
                pack = FirstPack(items, out count);
                DoomerfallHotkeys.Instance.Assign(9, 0, pack);
                DaggerfallUnityItem other = demo ? DoomerfallDoomItem.Create("RLShotgunPickup", Dfb.DOOM_ITEM_GUN)
                    : ItemBuilder.CreateArmor(Genders.Male, Races.Breton, Armor.Helm, ArmorMaterialTypes.Leather);
                items.AddItem(other);
                DoomerfallHotkeys.Instance.Assign(demo ? 3 : 8, 0, other);
                helm = demo ? null : other;
                bridge.LogLine(string.Format("modpacktest: gave {0} Power Modpacks, hotkey 9", Packs));
            }
            if (helm != null && helm.IsEquipped != helmWorn)
            {
                helmWorn = helm.IsEquipped;
                use = true;
                DaggerfallUI.PostMessage(DaggerfallUIMessages.dfuiOpenInventoryWindow);
                bridge.LogLine("modpacktest: opening the inventory window");
            }
            DaggerfallInventoryWindow window = DaggerfallUI.UIManager.TopWindow as DaggerfallInventoryWindow;
            if (window == null)
                openSince = -1;
            else if (use && pack != null)
            {
                if (openSince < 0)
                    openSince = Time.unscaledTime;
                if (Time.unscaledTime - openSince > 1.5f)
                {
                    use = false;
                    bridge.LogLine("modpacktest: inventory window open, using a pack there");
                    typeof(DaggerfallInventoryWindow).GetMethod("UseItem", BindingFlags.Instance | BindingFlags.NonPublic)
                        .Invoke(window, new object[] { pack, items });
                    bridge.LogLine(string.Format("modpacktest: after the window's Use the top window is {0}", DaggerfallUI.UIManager.TopWindow.GetType().Name));
                }
            }
            if (count != held)
            {
                held = count;
                bridge.LogLine(string.Format("modpacktest: Daggerfall holds {0} mod packs", count));
            }
        }
    }
}
