// Doomerfall test only (-dfshopammotest): once Doom's ammo counts have reached Daggerfall, restocks a weapon smith with a
// big specialty and logs its ammo lots (storeammo 02; the whole seeded survey is -dfshopammosurvey), restocks one
// general store shelf through Daggerfall's own StockShopShelf,
// opens Daggerfall's trade window on it in Buy mode, buys every ammo stack through the window's own handlers and Yes,
// and logs what the inventory gained. Doom's harness (tools/ammo, shop run) then fires the bought bullets and cells.

using System;
using System.Reflection;
using DaggerfallConnect;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallShopAmmoTest : MonoBehaviour
    {
        const BindingFlags Any = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
        const int TestGold = 200000; // Regular ammo at 3x the base reference: a store's stock costs about 20,000.
        static readonly string[] Names = { "bullets", "shotgun shells", "rockets", "energy cells" };

        DoomerfallBridge bridge;
        DoomerfallAmmo ammo;
        int step, frames, settled, goldBefore, baseValue;
        float started;
        int[] before = new int[4];
        GameObject holder;
        DaggerfallTradeWindow trade;

        internal static void Attach(DoomerfallBridge owner, DoomerfallAmmo tracker)
        {
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-dfshopammotest") < 0)
                return;
            DoomerfallShopAmmoTest test = owner.gameObject.AddComponent<DoomerfallShopAmmoTest>();
            test.bridge = owner;
            test.ammo = tracker;
        }

        void Log(string text) { bridge.LogLine("shopammo: " + text); }

        void Update()
        {
            if (step < 0 || !ammo.Ready || !GameManager.HasInstance || GameManager.Instance.PlayerEntity == null)
                return;
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            frames++;
            settled = ammo.Settled ? settled + 1 : 0;
            if (started == 0) started = Time.realtimeSinceStartup;
            // Real seconds, not frames: a minimized test game runs at hundreds of frames a second.
            if (Time.realtimeSinceStartup - started > 60) { Log("gave up at step " + step); step = -1; return; }
            try
            {
                switch (step)
                {
                    case 0:
                        if (settled < 30) return;
                        Stats();
                        OpenShop(player);
                        Next();
                        break;
                    case 1: // Quote every type and tier, then put every ammo stack in the basket and ask to pay.
                        if (frames < 10) return;
                        QuoteTiers();
                        for (int i = trade.MerchantItems.Count - 1; i >= 0; i--)
                        {
                            DoomerfallAmmoItem item = trade.MerchantItems.GetItem(i) as DoomerfallAmmoItem;
                            if (item == null)
                                continue;
                            Call(trade, typeof(DaggerfallTradeWindow), "RemoteItemListScroller_OnItemClick", item, Mode("Remove"));
                            if (DaggerfallUI.UIManager.TopWindow != trade)
                                Log("a click on " + item.ItemName + " opened " + DaggerfallUI.UIManager.TopWindow);
                        }
                        ItemCollection basket = (ItemCollection)typeof(DaggerfallTradeWindow).GetField("basketItems", Any).GetValue(trade);
                        Log(string.Format("basket holds {0} stacks, carried weight {1:0.0} of {2:0.0} kg", basket.Count, player.CarriedWeight, player.MaxEncumbrance));
                        Call(trade, typeof(DaggerfallTradeWindow), "DoModeAction");
                        Next();
                        break;
                    case 2: // Daggerfall's trade question: Yes.
                    {
                        if (frames < 10) return;
                        DaggerfallMessageBox box = DaggerfallUI.UIManager.TopWindow as DaggerfallMessageBox;
                        if (box == null) { Log("no trade question; top window " + DaggerfallUI.UIManager.TopWindow); step = -1; return; }
                        Call(box, typeof(DaggerfallMessageBox), "ActivateButton", new Button { Tag = DaggerfallMessageBox.MessageBoxButtons.Yes });
                        Next();
                        break;
                    }
                    case 3: // Close the window once the purchase is done, and report.
                    {
                        if (frames < 10) return;
                        while (DaggerfallUI.UIManager.TopWindow != trade && DaggerfallUI.UIManager.WindowCount > 1)
                            DaggerfallUI.UIManager.PopWindow();
                        trade.CloseWindow();
                        string gained = "";
                        for (int t = 0; t < before.Length; t++)
                            gained += string.Format("{0}{1} +{2}", t > 0 ? ", " : "", Names[t], DoomerfallAmmo.Total(player.Items, t) - before[t]);
                        Log(string.Format("bought for {0} gold of base value {5}, region price {6}/1000 (gold {1} -> {2}); inventory gained {3}; holds{4}",
                            goldBefore - player.GetGoldAmount(), goldBefore, player.GetGoldAmount(), gained, ammo.Totals(), baseValue, RegionPrice()));
                        Destroy(holder);
                        step = -1;
                        break;
                    }
                }
            }
            catch (Exception e)
            {
                Log("error: " + e);
                step = -1;
            }
        }

        void Next() { step++; frames = 0; }

        // storeammo 02: a weapon smith with a specialty, stocked through Daggerfall's own StockShopShelf, logged lot by lot.
        void Stats()
        {
            PlayerGPS.DiscoveredBuilding smith = Find(DFLocation.BuildingTypes.WeaponSmith, 14, plan => plan.Exists(s => s.special && s.rounds >= 600));
            GameObject temp = new GameObject("Doomerfall shop ammo test smith");
            DoomerfallShopLots.AmmoObserver = lot => Log(string.Format("weapon smith lot {0}: {1}", lot.detail, Stacks(lot.items)));
            try { temp.AddComponent<DaggerfallLoot>().StockShopShelf(smith); }
            finally { DoomerfallShopLots.AmmoObserver = null; Destroy(temp); }
        }

        // The first building key of this type and quality in the current town whose ammo plan passes the test.
        static PlayerGPS.DiscoveredBuilding Find(DFLocation.BuildingTypes type, int quality, Predicate<System.Collections.Generic.List<DoomerfallShopAmmo.Stock>> test)
        {
            PlayerGPS gps = GameManager.Instance.PlayerGPS;
            PlayerGPS.DiscoveredBuilding b = new PlayerGPS.DiscoveredBuilding { buildingType = type, quality = quality, displayName = "Test " + type };
            for (b.buildingKey = 77; b.buildingKey < 1000; b.buildingKey++)
                if (test(DoomerfallShopLots.AmmoPlan(b, gps.CurrentMapID, gps.CurrentRegionName)))
                    break;
            return b;
        }

        static string Stacks(System.Collections.Generic.IEnumerable<DaggerfallUnityItem> items)
        {
            string text = "";
            foreach (DaggerfallUnityItem item in items)
                if (item is DoomerfallAmmoItem)
                    text += string.Format(" [{0} x{1} {2} gold]", item.ItemName, item.stackCount, item.value);
            return text;
        }

        void OpenShop(PlayerEntity player)
        {
            holder = new GameObject("Doomerfall shop ammo test");
            DaggerfallLoot shelf = holder.AddComponent<DaggerfallLoot>();
            // A general store with Regular bullets and cells, which Doom's harness fires after the purchase.
            PlayerGPS.DiscoveredBuilding building = Find(DFLocation.BuildingTypes.GeneralStore, 10,
                plan => plan.Exists(s => s.type == 0 && s.tier == DoomerfallAmmoTiers.Regular) && plan.Exists(s => s.type == 3 && s.tier == DoomerfallAmmoTiers.Regular));
            DoomerfallShopLots.AmmoObserver = lot => Log(string.Format("general store lot {0}: {1}", lot.detail, Stacks(lot.items)));
            try { shelf.StockShopShelf(building); }
            finally { DoomerfallShopLots.AmmoObserver = null; }
            string text = "";
            for (int i = 0; i < shelf.Items.Count; i++)
            {
                DoomerfallAmmoItem item = shelf.Items.GetItem(i) as DoomerfallAmmoItem;
                if (item == null)
                    continue;
                text += string.Format(" [{0} x{1} {2} gold]", item.ItemName, item.stackCount, item.value);
                baseValue += item.value * item.stackCount;
            }
            Log(string.Format("general store shelf:{0} ({1} items in all)", text, shelf.Items.Count));
            for (int t = 0; t < before.Length; t++)
                before[t] = DoomerfallAmmo.Total(player.Items, t);
            // Test money, so the whole stock can be bought: a letter of credit, since that much coin would be too heavy to carry.
            DaggerfallUnityItem credit = ItemBuilder.CreateItem(ItemGroups.MiscItems, (int)MiscItems.Letter_of_credit);
            credit.value = TestGold;
            player.Items.AddItem(credit);
            goldBefore = player.GetGoldAmount();
            // The test character's regions never had Daggerfall's price roll (750-1250 in a real game); 0 would make
            // everything cost the minimum. 900 is a typical region.
            PlayerGPS gps = GameManager.Instance.PlayerGPS;
            if (gps.HasCurrentLocation && player.RegionData[gps.CurrentRegionIndex].PriceAdjustment == 0)
                player.RegionData[gps.CurrentRegionIndex].PriceAdjustment = 900;
            trade = (DaggerfallTradeWindow)UIWindowFactory.GetInstanceWithArgs(UIWindowType.Trade,
                new object[] { DaggerfallUI.UIManager, null, DaggerfallTradeWindow.WindowModes.Buy, null });
            trade.MerchantItems = shelf.Items;
            DaggerfallUI.UIManager.PushWindow(trade);
            // The test runs outside any shop, so the window found no building ("old save, no trade"): give it this
            // general store, so it prices by the store's quality as it does in a real shop, and close the notice.
            typeof(DaggerfallTradeWindow).GetField("buildingDiscoveryData", Any).SetValue(trade, building);
            if (DaggerfallUI.UIManager.TopWindow is DaggerfallMessageBox)
                DaggerfallUI.UIManager.PopWindow();
        }

        // One round of every ammo type and tier, each alone in the open window's basket: the item's value, the window's
        // cost (Daggerfall's price at this shop's quality) and its trade price (after mercantile and personality).
        // Then a stack saved at an old price is repriced as a load would.
        void QuoteTiers()
        {
            ItemCollection basket = (ItemCollection)typeof(DaggerfallTradeWindow).GetField("basketItems", Any).GetValue(trade);
            FieldInfo cost = typeof(DaggerfallTradeWindow).GetField("cost", Any);
            for (int t = 0; t < DoomerfallAmmo.Types.Length; t++)
            {
                string text = "";
                for (int k = 0; k < DoomerfallAmmoTiers.Tiers.Length; k++)
                {
                    DoomerfallAmmoItem round = new DoomerfallAmmoItem(t, k, 1);
                    basket.Clear();
                    basket.AddItem(round);
                    Call(trade, typeof(DaggerfallTradeWindow), "UpdateCostAndGold");
                    int price = (int)typeof(DaggerfallTradeWindow).GetMethod("GetTradePrice", Any).Invoke(trade, null);
                    text += string.Format(" [{0}: value {1} cost {2} trade {3}]", DoomerfallAmmoTiers.Tiers[k].name, round.value, cost.GetValue(trade), price);
                }
                Log(string.Format("quote {0}:{1}", DoomerfallAmmo.Types[t].name, text));
            }
            basket.Clear();
            Call(trade, typeof(DaggerfallTradeWindow), "UpdateCostAndGold");
            ItemCollection old = new ItemCollection();
            DoomerfallAmmoItem cells = new DoomerfallAmmoItem(3, DoomerfallAmmoTiers.Regular, 5);
            cells.value = 30; // the price before all ammo prices tripled
            old.AddItem(cells);
            int changed = DoomerfallAmmoTiers.Reprice(old);
            Log(string.Format("reprice: a saved Regular cell stack at 30 gold became {0} gold ({1} stack changed)", cells.value, changed));
        }

        static int RegionPrice()
        {
            PlayerGPS gps = GameManager.Instance.PlayerGPS;
            return gps.HasCurrentLocation ? GameManager.Instance.PlayerEntity.RegionData[gps.CurrentRegionIndex].PriceAdjustment : 1000;
        }

        static object Mode(string name)
        {
            return Enum.Parse(typeof(DaggerfallInventoryWindow).GetNestedType("ActionModes", BindingFlags.NonPublic), name);
        }

        static void Call(object target, Type type, string name, params object[] args)
        {
            MethodInfo method = type.GetMethod(name, Any);
            if (method == null)
                throw new MissingMethodException(type.Name, name);
            method.Invoke(target, args);
        }
    }
}
