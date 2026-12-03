// Doomerfall test only (-dfhotkeyrowtest, tools/hud_hotkeys/): drives the hotkey table on a fixed clock while Doom takes
// a screenshot every two seconds, so the HUD's hotkey row (card hud 02) can be compared with the hotkey menu.
// Steps, each logged as "hotkey row test: <step>; row <what Daggerfall publishes>":
//   assign  key 3: shotgun, combat shotgun; key 4: battle rifle; key 5: two potions; key 6: a cuirass
//   menu    the inventory with key 3's hotkey menu on top (Doom shows Daggerfall's screen), then closed
//   press   3 (shotgun, stack), 3 again (combat shotgun, stack), wait (slot 3 shows the combat shotgun, gold)
//   other   4 (rifle): slot 3 goes back to the shotgun
//   use     5 twice: the potions are used up and slot 5 goes blank
//   remove  key 6's cuirass is removed
//   fist    1 (the fist in hand)
//   keep uid a new potion of key 5's kind: the row shows it, but key 5's square keeps its old UID (PASS/FAIL)
//   done    3, 3 again: the combat shotgun in hand, so a save made after this (hotkeys.py saveload) holds it

using System;
using System.Collections;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallHotkeyRowTest : MonoBehaviour
    {
        DoomerfallBridge bridge;
        DoomerfallPositionSync sync;

        internal static void Attach(DoomerfallBridge owner, DoomerfallPositionSync positionSync)
        {
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-dfhotkeyrowtest") < 0)
                return;
            DoomerfallHotkeyRowTest test = owner.gameObject.AddComponent<DoomerfallHotkeyRowTest>();
            test.bridge = owner;
            test.sync = positionSync;
            test.StartCoroutine(test.Run());
        }

        void Log(string what)
        {
            bridge.LogLine("hotkey row test: " + what + "; table " + DoomerfallHotkeys.Instance.Describe() + "; active key " +
                DoomerfallHotkeys.Instance.ActiveKey + " square " + DoomerfallHotkeys.Instance.ActiveSquare);
        }

        IEnumerator Run()
        {
            while (!sync.InGame || DaggerfallUI.Instance == null || DoomerfallHotkeys.Instance == null)
                yield return null;
            yield return new WaitForSecondsRealtime(8f); // The starting gun is adopted first.
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            DoomerfallHotkeys hotkeys = DoomerfallHotkeys.Instance;
            DoomerfallDoomItem shotgun = new DoomerfallDoomItem("RLShotgun", true);
            DoomerfallDoomItem combat = new DoomerfallDoomItem("RLCombatShotgun", true);
            DoomerfallDoomItem rifle = new DoomerfallDoomItem("RLBattleRifle", true);
            DaggerfallUnityItem potions = ItemBuilder.CreatePotion(ItemBuilder.CreateRandomPotion().PotionRecipeKey, 2);
            DaggerfallUnityItem cuirass = ItemBuilder.CreateArmor(Genders.Male, Races.Breton, Armor.Cuirass, ArmorMaterialTypes.Steel);
            foreach (DaggerfallUnityItem item in new[] { shotgun, combat, rifle, potions, cuirass })
                player.Items.AddItem(item);
            player.Items.AddItem(new DoomerfallAmmoItem(0, 0, 80));
            player.Items.AddItem(new DoomerfallAmmoItem(1, 0, 40));
            hotkeys.Assign(3, 0, shotgun);
            hotkeys.Assign(3, 1, combat);
            hotkeys.Assign(4, 0, rifle);
            hotkeys.Assign(5, 0, potions);
            hotkeys.Assign(6, 0, cuirass);
            Log("assign");

            // The inventory is opened from Doom (hotkeys.py sends "netevent df_inventory"), so Doom shows Daggerfall's screen.
            float giveUp = Time.realtimeSinceStartup + 12f;
            while (!(DaggerfallUI.UIManager.TopWindow is DaggerfallInventoryWindow) && Time.realtimeSinceStartup < giveUp)
                yield return null;
            DaggerfallInventoryWindow inventory = DaggerfallUI.UIManager.TopWindow as DaggerfallInventoryWindow;
            if (inventory != null)
            {
                yield return new WaitForSecondsRealtime(1f);
                DaggerfallUI.UIManager.PushWindow(new DoomerfallHotkeyPopup(DaggerfallUI.UIManager, inventory, shotgun, 3));
                Log("menu");
                yield return new WaitForSecondsRealtime(5f);
                DaggerfallUI.UIManager.PopWindow();
                yield return new WaitForSecondsRealtime(0.5f);
                inventory.CloseWindow();
            }
            Log(inventory != null ? "menu closed" : "no inventory opened");

            yield return new WaitForSecondsRealtime(5f);
            hotkeys.Press(3, Dfb.HOTKEY_PLAIN);
            Log("press 3");
            yield return new WaitForSecondsRealtime(1.2f);
            hotkeys.Press(3, Dfb.HOTKEY_PLAIN);
            Log("press 3 again");
            yield return new WaitForSecondsRealtime(4f);
            Log("press 3 settled");

            yield return new WaitForSecondsRealtime(2f);
            hotkeys.Press(4, Dfb.HOTKEY_PLAIN);
            Log("press 4");

            // Another item assigned over the held rifle's square (key 4, first): the rifle stays in hand, so that square
            // must lose the in-hand mark; putting the rifle back brings it back.
            yield return new WaitForSecondsRealtime(3f);
            DaggerfallUnityItem other = ItemBuilder.CreateArmor(Genders.Male, Races.Breton, Armor.Gauntlets, ArmorMaterialTypes.Iron); // Does not stack
            player.Items.AddItem(other);
            hotkeys.Assign(4, 0, other);
            yield return new WaitForSecondsRealtime(1f);
            string over = DoomerfallHotkeyRow.LastPublished ?? "";
            bool unmarked = over.Contains(" 4.0:" + other.UID + " ") && !over.Contains("4.0*");
            hotkeys.Assign(4, 0, rifle);
            yield return new WaitForSecondsRealtime(1f);
            bool marked = (DoomerfallHotkeyRow.LastPublished ?? "").Contains(" 4.0*:" + rifle.UID + " ");
            Log(string.Format("assign over hand {0}: over \"{1}\", back \"{2}\"", unmarked && marked ? "PASS" : "FAIL", over, DoomerfallHotkeyRow.LastPublished));
            player.Items.RemoveItem(other);

            yield return new WaitForSecondsRealtime(2f);
            hotkeys.Press(5, Dfb.HOTKEY_PLAIN);
            yield return new WaitForSecondsRealtime(0.5f);
            hotkeys.Press(5, Dfb.HOTKEY_PLAIN);
            Log("use 5 twice");

            yield return new WaitForSecondsRealtime(5f);
            hotkeys.Clear(6, 0);
            Log("remove 6");

            yield return new WaitForSecondsRealtime(5f);
            hotkeys.Press(1, Dfb.HOTKEY_PLAIN);
            Log("press 1");
            yield return new WaitForSecondsRealtime(4f);

            // The row only looks: key 5's emptied square keeps its item's UID after the row has published with a
            // replacement potion in the inventory (only a press or the hotkey menu moves the square onto it).
            ulong before = hotkeys.table[5, 0] != null ? hotkeys.table[5, 0].uid : 0;
            DaggerfallUnityItem replacement = ItemBuilder.CreatePotion(potions.PotionRecipeKey, 1);
            player.Items.AddItem(replacement);
            yield return new WaitForSecondsRealtime(1f);
            ulong after = hotkeys.table[5, 0] != null ? hotkeys.table[5, 0].uid : 0;
            Log(string.Format("keep uid {0}: key 5 square uid {1} before, {2} after the row saw replacement {3}",
                before != 0 && after == before && replacement.UID != before ? "PASS" : "FAIL", before, after, replacement.UID));
            hotkeys.Press(3, Dfb.HOTKEY_PLAIN);
            yield return new WaitForSecondsRealtime(1.2f);
            hotkeys.Press(3, Dfb.HOTKEY_PLAIN);
            yield return new WaitForSecondsRealtime(3f);
            Log("done, combat shotgun in hand for a save");
        }
    }
}
