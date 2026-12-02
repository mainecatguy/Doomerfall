// Doomerfall: an outdoor quest ambush leader's drop pile in Doom (card "Basic quests E").
//
// Outdoors, the dropped piles under the streaming target that hold a quest item (an outdoor quest ambush leader's drop,
// DoomerfallQuestStandIns) are listed to Doom like indoor piles, within one exterior
// chunk of the player. Each row carries its world spot as a map pixel plus offset (dfb_world_item.map_pixel), since the
// scene moves with Daggerfall's floating origin and Doom's window moves with its treadmill; Doom converts it and puts
// the pile on its own floor. Use takes from it through Daggerfall's own loot window, as indoors. DoomerfallPiles keeps
// these piles in the location record, so they survive leaving, saving and loading.

using System;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Game.Items;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed partial class DoomerfallItems
    {
        const int OutdoorSpace = int.MinValue;             // lastSpace while the list is the outdoor one
        const double OutdoorRange = Dfb.CHUNK_UNITS;     // well inside Doom's outdoor window (16384 units from its centre)

        static bool Outdoors(ref DfbUzState peer)
        {
            return peer.worldContext == Dfb.WORLD_EXTERIOR && GameManager.HasInstance && !GameManager.Instance.IsPlayerInside && GameManager.Instance.StreamingTarget;
        }

        void UpdateOutdoor(ref DfbUzState peer)
        {
            if (!Outdoors(ref peer))
                return;
            if (lastSpace != OutdoorSpace)
            {
                lastSpace = OutdoorSpace;
                ForgetSpace();
            }
            ulong hash = CollectOutdoor(ref peer);
            if (hash == lastHash && !resend)
                return;
            lastHash = hash;
            resend = false;
            Publish(ref peer);
        }

        ulong CollectOutdoor(ref DfbUzState peer)
        {
            GameManager game = GameManager.Instance;
            live.Clear();
            rows.Clear();
            boxes.Clear();
            ulong hash = 23;
            float units = DoomPerDaggerfall / MeshReader.GlobalScale;
            foreach (Transform child in game.StreamingTarget.transform)
            {
                DaggerfallLoot loot = child.GetComponent<DaggerfallLoot>();
                if (!loot || !loot.customDrop || loot.ContainerType != LootContainerTypes.DroppedLoot || !loot.gameObject.activeSelf || !HoldsQuestItem(loot))
                    continue;
                double wx, wz;
                float height;
                DoomerfallPiles.WorldOf(game, loot.transform.position, out wx, out wz, out height);
                if (Math.Abs(wx - peer.worldX) > OutdoorRange || Math.Abs(wz - peer.worldZ) > OutdoorRange)
                    continue;
                ulong id = loot.LoadID != 0 ? loot.LoadID : 1;
                if (live.ContainsKey(id))
                    continue;
                live[id] = new Pile { loot = loot, key = "O|" + id.ToString("x16"), local = Vector3.zero };
                int px = (int)Math.Floor(wx / MapsFile.WorldMapTerrainDim), pz = (int)Math.Floor(wz / MapsFile.WorldMapTerrainDim);
                Vector2 size = new Vector2(1, 1);
                DaggerfallBillboard billboard = loot.GetComponent<DaggerfallBillboard>();
                if (billboard)
                    size = billboard.Summary.Size;
                int archive, record;
                if (DoomerfallAmmoPileArt.TryGet(loot, out archive, out record))
                    size = Vector2.zero;
                else
                {
                    archive = loot.TextureArchive;
                    record = loot.TextureRecord;
                }
                DfbWorldItem row = new DfbWorldItem
                {
                    id = id,
                    archive = archive,
                    record = record,
                    itemCount = loot.Items.Count,
                    x = (float)(wx - (double)px * MapsFile.WorldMapTerrainDim),
                    y = (float)(wz - (double)pz * MapsFile.WorldMapTerrainDim),
                    width = size.x * units,
                    height = size.y * units,
                    mapPixel = (uint)((499 - pz) * 1000 + px),
                };
                rows.Add(row);
                hash = (hash ^ id) * 1099511628211UL;
                hash = (hash ^ (ulong)(uint)loot.Items.Count) * 1099511628211UL;
                hash = (hash ^ (ulong)(uint)(archive << 16 | record)) * 1099511628211UL;
                hash = (hash ^ row.mapPixel ^ ((ulong)(uint)Mathf.RoundToInt(row.x) << 20) ^ ((ulong)(uint)Mathf.RoundToInt(row.y) << 40)) * 1099511628211UL;
            }
            return hash;
        }

        // Only quest drops (an ambush leader's, DoomerfallQuestStandIns) are listed. The player cannot drop a quest item,
        // so this leaves out the player's own outdoor drops: showing those is backlog "Reach outdoor loot piles from Doom".
        static bool HoldsQuestItem(DaggerfallLoot loot)
        {
            for (int i = 0; i < loot.Items.Count; i++)
                if (loot.Items.GetItem(i).IsQuestItem)
                    return true;
            return false;
        }

        // Find for an outdoor pile: in the list, and within reach of the hidden player, who follows Doom's.
        bool FindOutdoor(ulong id, ref DfbUzState peer, out Pile pile, out uint status, out float distance)
        {
            pile = default(Pile);
            distance = 0;
            status = Dfb.ITEM_REFUSED;
            if (!Outdoors(ref peer))
                return false;
            CollectOutdoor(ref peer);
            if (!live.TryGetValue(id, out pile) || !pile.loot)
            {
                status = Dfb.ITEM_GONE;
                return false;
            }
            Vector3 offset = pile.loot.transform.position - GameManager.Instance.PlayerObject.transform.position;
            offset.y = 0;
            distance = offset.magnitude;
            return distance <= MaxReach;
        }
    }
}
