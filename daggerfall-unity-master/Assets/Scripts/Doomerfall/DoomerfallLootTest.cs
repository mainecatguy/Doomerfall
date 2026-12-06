// Doomerfall test only (-dfloottest): acts inside whichever container window Doom's Use opened, through the
// window's own code, so a minimized test can prove the whole route. It takes the first item from a loot window,
// answers Yes to the private property question, and closes a trade window after reporting it.
// With -dflootcycles N it first moves one item out of the loot window and back N times, a step every CycleSeconds,
// so Daggerfall publishes a pile change for each while Doom stays paused (the pile list overflow repro, 2026-12-05).

using System;
using System.Reflection;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallLootTest : MonoBehaviour
    {
        const float ActSeconds = 1.0f;
        const float CycleSeconds = 0.6f;

        // -dfitemsfulllist: DoomerfallItems publishes the whole list on every change, as before 2026-12-05, to show what
        // a burst of whole lists does to Doom.
        internal static readonly bool FullLists = Array.IndexOf(Environment.GetCommandLineArgs(), "-dfitemsfulllist") >= 0;

        DoomerfallBridge bridge;
        IUserInterfaceWindow seen;
        float actAt;
        bool acted;
        int cyclesLeft;
        DaggerfallUnityItem held;

        internal void Init(DoomerfallBridge owner)
        {
            bridge = owner;
        }

        void Update()
        {
            if (!DaggerfallUI.Instance || !DoomerfallInput.Active)
            {
                seen = null;
                return;
            }
            IUserInterfaceWindow top = DaggerfallUI.UIManager.TopWindow;
            if (top != seen)
            {
                seen = top;
                acted = false;
                actAt = Time.unscaledTime + ActSeconds;
                bridge.LogLine("loottest: window " + (top == null ? "none" : top.GetType().Name));
            }
            if (acted || top == null || Time.unscaledTime < actAt)
                return;
            DaggerfallInventoryWindow inventory = top as DaggerfallInventoryWindow;
            if (inventory != null && inventory.LootTarget != null && Cycle(inventory))
                return;
            acted = true;

            DaggerfallTradeWindow trade = top as DaggerfallTradeWindow;
            DaggerfallMessageBox box = top as DaggerfallMessageBox;
            if (inventory != null && inventory.LootTarget != null)
            {
                ItemCollection remote = inventory.LootTarget.Items;
                int before = remote.Count;
                if (before > 0)
                {
                    DaggerfallUnityItem item = remote.GetItem(0);
                    string name = item.LongName;
                    MethodInfo transfer = typeof(DaggerfallInventoryWindow).GetMethod("TransferItem", BindingFlags.Instance | BindingFlags.NonPublic);
                    transfer.Invoke(inventory, new object[] { item, remote, GameManager.Instance.PlayerEntity.Items, null, false, false, true });
                    bridge.LogLine(string.Format("loottest: took \"{0}\" from {1}, {2} to {3} items, gold {4}", name, inventory.LootTarget.ContainerType, before, remote.Count, GameManager.Instance.PlayerEntity.GoldPieces));
                }
                inventory.CloseWindow();
            }
            else if (trade != null)
            {
                bridge.LogLine(string.Format("loottest: trade window with {0} merchant items", trade.MerchantItems != null ? trade.MerchantItems.Count : -1));
                trade.CloseWindow();
            }
            else if (box != null)
            {
                bridge.LogLine("loottest: answering Yes to the message box");
                GameManager.Instance.PlayerActivate.PrivateProperty_OnButtonClick(box, DaggerfallMessageBox.MessageBoxButtons.Yes);
            }
            else if (!(top is DaggerfallHUD) && top is UserInterfaceWindow)
            {
                ((UserInterfaceWindow)top).CloseWindow();
            }
        }

        // The taken item in the player's inventory: itself, or the item it merged into (a stack), last match first.
        static DaggerfallUnityItem Mine(ItemCollection own, DaggerfallUnityItem taken)
        {
            if (own.Contains(taken))
                return taken;
            for (int i = own.Count - 1; i >= 0; i--)
                if (own.GetItem(i).ItemGroup == taken.ItemGroup && own.GetItem(i).TemplateIndex == taken.TemplateIndex)
                    return own.GetItem(i);
            return null;
        }

        // One take or put-back step of -dflootcycles. True while steps remain.
        bool Cycle(DaggerfallInventoryWindow inventory)
        {
            if (cyclesLeft == 0 && held == null)
            {
                int at = Array.IndexOf(Environment.GetCommandLineArgs(), "-dflootcycles");
                string[] args = Environment.GetCommandLineArgs();
                cyclesLeft = at >= 0 && at + 1 < args.Length ? 2 * Math.Max(0, int.Parse(args[at + 1])) : 0;
                if (cyclesLeft == 0)
                    return false;
            }
            if (cyclesLeft <= 0)
                return false;
            ItemCollection remote = inventory.LootTarget.Items, own = GameManager.Instance.PlayerEntity.Items;
            MethodInfo transfer = typeof(DaggerfallInventoryWindow).GetMethod("TransferItem", BindingFlags.Instance | BindingFlags.NonPublic);
            if (held == null)
            {
                if (remote.Count == 0)
                {
                    cyclesLeft = -1;
                    return false;
                }
                held = remote.GetItem(0);
                for (int i = 0; i < remote.Count; i++)   // Gold becomes gold pieces and could not go back, so another item if any.
                    if (remote.GetItem(i).ItemGroup != ItemGroups.Currency)
                    {
                        held = remote.GetItem(i);
                        break;
                    }
                transfer.Invoke(inventory, new object[] { held, remote, own, null, false, false, true });
            }
            else if (held.ItemGroup != ItemGroups.Currency && (held = Mine(own, held)) != null)   // Gold becomes gold pieces and cannot go back.
            {
                transfer.Invoke(inventory, new object[] { held, own, remote, null, false, false, true });
                held = null;
            }
            else
                held = null;
            cyclesLeft = --cyclesLeft == 0 ? -1 : cyclesLeft;
            bridge.LogLine(string.Format("loottest: cycle step, {0} items in the pile, {1} steps left", remote.Count, Math.Max(0, cyclesLeft)));
            actAt = Time.unscaledTime + CycleSeconds;
            return true;
        }
    }
}
