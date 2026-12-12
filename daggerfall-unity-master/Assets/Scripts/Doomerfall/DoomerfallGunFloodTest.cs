// Doomerfall test only (-dfgunflood N): the paused-Doom burst that used to overflow Doom's network stream
// ("Attempted to write past end of stream", netevents card, 2026-12-12). The first time a loot window opens from Doom
// (Doom is paused while it is open), it adds N modded DRLA shotguns to the inventory and drops them all to Doom through
// the inventory window's own drop path (DoomerfallDoomItems.DropToDoom: about 5 events per gun), then empties every
// pile in the dungeon into the inventory. -dfloottest then closes the window as usual and Doom resumes with all of it
// queued. Run by tools/netevents/gunflood.py.

using System;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallGunFloodTest : MonoBehaviour
    {
        DoomerfallBridge bridge;
        int count;
        bool done;

        internal static void Attach(DoomerfallBridge owner)
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfgunflood");
            if (at < 0 || at + 1 >= args.Length)
                return;
            DoomerfallGunFloodTest test = owner.gameObject.AddComponent<DoomerfallGunFloodTest>();
            test.bridge = owner;
            test.count = int.Parse(args[at + 1]);
        }

        void Update()
        {
            if (done || !DaggerfallUI.Instance || !DoomerfallInput.Active)
                return;
            DaggerfallInventoryWindow inventory = DaggerfallUI.UIManager.TopWindow as DaggerfallInventoryWindow;
            if (inventory == null || inventory.LootTarget == null)
                return;
            done = true;
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            ItemCollection window = new ItemCollection();
            for (int i = 0; i < count; i++)
            {
                DoomerfallDoomItem gun = DoomerfallDoomItem.Create("RLShotgunPickup", Dfb.DOOM_ITEM_GUN);
                gun.GunState = "RLShotgunClip=3;RLShotgunModLimit=1;RLShotgunPowerMod=1";
                player.Items.AddItem(gun);
                window.Transfer(gun, player.Items); // as the window does: the dropped items leave the inventory first
            }
            DoomerfallDoomItems.DropToDoom(window);
            bridge.LogLine(string.Format("gunflood: dropped {0} modded guns to Doom in one paused inventory visit", count));

            int piles = 0, items = 0;
            Transform dungeon = GameManager.Instance.PlayerEnterExit.IsPlayerInsideDungeon && GameManager.Instance.PlayerEnterExit.Dungeon
                ? GameManager.Instance.PlayerEnterExit.Dungeon.transform : null;
            if (dungeon)
                foreach (DaggerfallLoot loot in dungeon.GetComponentsInChildren<DaggerfallLoot>(true))
                {
                    if (loot == inventory.LootTarget || loot.Items.Count == 0 || loot.ContainerType != LootContainerTypes.RandomTreasure)
                        continue;
                    piles++;
                    items += loot.Items.Count;
                    player.Items.TransferAll(loot.Items);
                }
            bridge.LogLine(string.Format("gunflood: looted {0} piles ({1} items) while Doom is paused", piles, items));
        }
    }
}
