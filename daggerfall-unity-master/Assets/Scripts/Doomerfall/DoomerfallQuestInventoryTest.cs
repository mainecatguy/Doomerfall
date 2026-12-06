// Doomerfall test only. -dfquestinv use:_item_[,drop:_item_...]: the player opens Daggerfall's inventory window (as
// Doom's inventory key does, DoomerfallUi.OnOpen posts the same message) and clicks a running quest's item in their own
// list with the window's Use or Remove action (Remove with no container open drops it on the ground, Daggerfall's
// drop), then leaves the window with Exit. Each step runs once, after the HUD has been up for 3 s with the item carried;
// a drop also waits until the quest allows it (the player is at the quest's place, DroppedItemAtPlace.CheckTrigger).
// Logs each step and the item's quest flags (questsfull 4: 'use item do' and 'dropped item at place').

using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.Questing;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallQuestInventoryTest : MonoBehaviour
    {
        const float After = 3f, CloseAfter = 2f;
        DoomerfallBridge bridge;
        readonly List<string[]> left = new List<string[]>();   // {use|drop, _item_}
        float hudSince = -1, openedAt = -1;
        bool clicked;
        Item target;
        DaggerfallUnityItem carried;   // the player's own copy of the quest item
        float nextWhy;

        internal static void Apply(DoomerfallBridge owner)
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfquestinv");
            if (at < 0 || at + 1 >= args.Length)
                return;
            DoomerfallQuestInventoryTest test = owner.gameObject.AddComponent<DoomerfallQuestInventoryTest>();
            test.bridge = owner;
            foreach (string step in args[at + 1].Split(','))
                test.left.Add(step.Split(':'));
        }

        void Update()
        {
            if (left.Count == 0 || !GameManager.HasInstance || !QuestMachine.HasInstance || !DaggerfallUI.Instance)
                return;
            DaggerfallInventoryWindow window = DaggerfallUI.UIManager.TopWindow as DaggerfallInventoryWindow;
            if (openedAt >= 0)
            {
                Click(window);
                return;
            }
            target = FindItem(left[0][1]);
            carried = target == null ? null : Carried(target);
            bool ready = DaggerfallUI.UIManager.TopWindow is DaggerfallHUD && carried != null && (left[0][0] != "drop" || target.AllowDrop);
            if (!ready)
            {
                if (Time.unscaledTime > nextWhy)
                {
                    nextWhy = Time.unscaledTime + 5f;
                    bridge.LogLine(string.Format("questinv: waiting to {0} {1}: quest item {2}, carried {3}, allow drop {4}, top {5}", left[0][0], left[0][1],
                        target != null, carried != null, target != null && target.AllowDrop, DaggerfallUI.UIManager.TopWindow == null ? "none" : DaggerfallUI.UIManager.TopWindow.GetType().Name));
                }
                hudSince = -1;
                return;
            }
            if (hudSince < 0)
                hudSince = Time.unscaledTime;
            if (Time.unscaledTime - hudSince < After)
                return;
            bridge.LogLine(string.Format("questinv: opening the inventory to {0} {1} ({2}; watching {3}, allow drop {4})", left[0][0], left[0][1],
                carried.LongName, target.ActionWatching, target.AllowDrop));
            DaggerfallUI.PostMessage(DaggerfallUIMessages.dfuiOpenInventoryWindow);
            openedAt = Time.unscaledTime;
            clicked = false;
        }

        void Click(DaggerfallInventoryWindow window)
        {
            if (Time.unscaledTime - openedAt > 20f)
            {
                bridge.LogLine("questinv: the inventory window never opened (top " + DaggerfallUI.UIManager.TopWindow + ")");
                left.Clear();
                return;
            }
            if (!clicked)
            {
                if (window == null || Time.unscaledTime - openedAt < CloseAfter)
                    return;
                clicked = true;
                Type modes = typeof(DaggerfallInventoryWindow).GetNestedType("ActionModes", BindingFlags.NonPublic);
                object mode = Enum.Parse(modes, left[0][0] == "drop" ? "Remove" : "Use");
                typeof(DaggerfallInventoryWindow).GetMethod("LocalItemListScroller_OnItemClick", BindingFlags.NonPublic | BindingFlags.Instance)
                    .Invoke(window, new object[] { carried, mode });
                bridge.LogLine(string.Format("questinv: clicked {0} with {1}: use clicked {2}, player dropped {3}, still carried {4}, top {5}", left[0][1], mode,
                    target.UseClicked, target.PlayerDropped, GameManager.Instance.PlayerEntity.Items.Contains(carried), DaggerfallUI.UIManager.TopWindow.GetType().Name));
                openedAt = Time.unscaledTime;
                return;
            }
            if (Time.unscaledTime - openedAt < CloseAfter)
                return;
            if (window != null)
            {
                bridge.LogLine("questinv: Exit");
                window.CloseWindow();
            }
            left.RemoveAt(0);
            openedAt = -1;
            hudSince = -1;
        }

        static DaggerfallUnityItem Carried(Item item)
        {
            ItemCollection items = GameManager.Instance.PlayerEntity.Items;
            for (int i = 0; i < items.Count; i++)
            {
                DaggerfallUnityItem held = items.GetItem(i);
                if (held.IsQuestItem && held.QuestUID == item.ParentQuest.UID && held.QuestItemSymbol.Equals(item.Symbol))
                    return held;
            }
            return null;
        }

        // Several running quests can name an item the same (the Bugged save's A0C00Y15 has a _potion_ too): the newest
        // quest's copy the player carries, else the newest quest's.
        static Item FindItem(string symbol)
        {
            Item found = null;
            foreach (ulong uid in QuestMachine.Instance.GetAllActiveQuests().OrderByDescending(u => u))
            {
                Item item = QuestMachine.Instance.GetQuest(uid).GetItem(new Symbol(symbol));
                if (item != null && Carried(item) != null)
                    return item;
                if (found == null)
                    found = item;
            }
            return found;
        }
    }
}
