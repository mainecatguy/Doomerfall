// Doomerfall test only (-dfextractioninvtest, with -dfsynctest and -dfextraction; tools/extraction/extraction_paired.py
// "inv"): once in game, gives the player possessions they own but do not carry (bank gold, a house, a ship, a wagon
// load) and carried things (a horse and wagon, a sword, gold), and logs them. After the extraction wake has taken the
// carried items (the sword is gone), it logs the same things again, so the test can check that only what was carried
// was lost (owner, 2026-12-15: "The player loses their inventory, not their possessions").

using System;
using System.Collections;
using System.Text;
using DaggerfallWorkshop.Game.Banking;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Serialization;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallExtractionInvTest : MonoBehaviour
    {
        const int BankGold = 12345, HouseKey = 424242, CarriedGold = 777;

        DoomerfallBridge bridge;
        DoomerfallPositionSync sync;

        internal static void Attach(DoomerfallBridge owner, DoomerfallPositionSync positionSync)
        {
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-dfextractioninvtest") < 0)
                return;
            var test = owner.gameObject.AddComponent<DoomerfallExtractionInvTest>();
            test.bridge = owner;
            test.sync = positionSync;
            test.StartCoroutine(test.Run());
        }

        IEnumerator Run()
        {
            while (!sync.InGame)
                yield return null;
            yield return new WaitForSeconds(2f);
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            int region = GameManager.Instance.PlayerGPS.CurrentRegionIndex;

            DaggerfallBankManager.BankAccounts[region].accountGold += BankGold;
            HouseData_v1 house = DaggerfallBankManager.Houses[region];
            house.location = "extractioninv test";
            house.mapID = GameManager.Instance.PlayerGPS.CurrentMapID;
            house.buildingKey = HouseKey;
            DaggerfallBankManager.AssignShipToPlayer(ShipType.Small);
            player.Items.AddItem(ItemBuilder.CreateItem(ItemGroups.Transportation, (int)Transportation.Horse));
            player.Items.AddItem(ItemBuilder.CreateItem(ItemGroups.Transportation, (int)Transportation.Small_cart));
            DaggerfallUnityItem sword = ItemBuilder.CreateWeapon(Weapons.Longsword, WeaponMaterialTypes.Iron);
            player.Items.AddItem(sword);
            player.WagonItems.AddItem(ItemBuilder.CreateWeapon(Weapons.Dagger, WeaponMaterialTypes.Steel));
            player.WagonItems.AddItem(ItemBuilder.CreateWeapon(Weapons.Broadsword, WeaponMaterialTypes.Iron));
            player.GoldPieces += CarriedGold;
            bridge.LogLine("extractioninv test: staged, " + State(region));

            while (player.Items.Contains(sword))
                yield return new WaitForSeconds(0.25f);
            yield return new WaitForSeconds(1f);
            bridge.LogLine("extractioninv test: after wake, " + State(region));
        }

        static string State(int region)
        {
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            long bank = 0;
            foreach (BankRecordData_v1 account in DaggerfallBankManager.BankAccounts)
                bank += account.accountGold;
            var items = new StringBuilder();
            for (int i = 0; i < player.Items.Count; i++)
            {
                DaggerfallUnityItem item = player.Items.GetItem(i);
                items.Append(i == 0 ? "" : ";").Append(item.ItemGroup).Append(':').Append(item.TemplateIndex)
                    .Append(item.IsQuestItem ? ":quest" : "");
            }
            return string.Format("bank {0}, house {1}, ship {2}, wagon {3}, gold {4}, items {5} [{6}]",
                bank, DaggerfallBankManager.Houses[region].buildingKey, DaggerfallBankManager.OwnedShip,
                player.WagonItems.Count, player.GoldPieces, player.Items.Count, items);
        }
    }
}
