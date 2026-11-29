// Doomerfall: the quest items Daggerfall places at markers in buildings and dungeons (GameObjectHelper.AddQuestItem).
// They are billboards with a QuestResourceBehaviour, not loot containers, so they join the pile list here. Doom draws
// and aims at them as piles; Use runs Daggerfall's own quest item click. Daggerfall's saved hidden flag on the Item is
// what keeps a taken or hidden one gone after re-entry, save and load, so the ledger records nothing about them.

using System.Collections.Generic;
using System.Text;
using DaggerfallWorkshop.Game.Questing;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed partial class DoomerfallItems
    {
        struct QuestPlaced
        {
            public QuestResourceBehaviour behaviour;
            public Vector3 local;
        }

        // Remembered for the visit, as piles are, because distance culling can take an object out of the space's hierarchy.
        readonly Dictionary<int, QuestPlaced> questRoster = new Dictionary<int, QuestPlaced>();
        readonly List<QuestResourceBehaviour> questFound = new List<QuestResourceBehaviour>();

        void CollectQuestItems(Transform space, float units, ref ulong hash)
        {
            space.GetComponentsInChildren(true, questFound);
            foreach (QuestResourceBehaviour candidate in questFound)
                if (candidate.TargetResource is Item && !questRoster.ContainsKey(candidate.GetInstanceID()))
                    questRoster[candidate.GetInstanceID()] = new QuestPlaced { behaviour = candidate, local = space.InverseTransformPoint(candidate.transform.position) };
            gone.Clear();
            foreach (KeyValuePair<int, QuestPlaced> entry in questRoster)
            {
                QuestResourceBehaviour behaviour = entry.Value.behaviour;
                if (!behaviour)
                {
                    gone.Add(entry.Key);
                    continue;
                }
                Item item = behaviour.TargetResource as Item;
                Billboard billboard = behaviour.GetComponent<Billboard>();
                // A new object is active until the next quest tick even when its item is hidden.
                if (item == null || item.IsHidden || !behaviour.gameObject.activeSelf || !billboard)
                    continue;
                ulong id = QuestItemId(behaviour);
                if (live.ContainsKey(id))
                    continue;
                Vector3 local = entry.Value.local;
                live[id] = new Pile { quest = behaviour, local = local };
                int archive = billboard.Summary.Archive, record = billboard.Summary.Record;
                Vector2 size = billboard.Summary.Size;
                rows.Add(new DfbWorldItem
                {
                    id = id,
                    archive = archive,
                    record = record,
                    itemCount = 1,
                    x = local.x * units,
                    y = local.z * units,
                    z = local.y * units,
                    width = size.x * units,
                    height = size.y * units,
                });
                hash = (hash ^ id) * 1099511628211UL;
                hash = (hash ^ (ulong)(uint)(archive << 16 | record)) * 1099511628211UL;
            }
            foreach (int instance in gone)
                questRoster.Remove(instance);
        }

        static ulong QuestItemId(QuestResourceBehaviour behaviour)
        {
            ulong h = 14695981039346656037UL;
            foreach (char ch in "quest:" + behaviour.QuestUID + ":" + behaviour.TargetSymbol.Name)
                h = (h ^ ch) * 1099511628211UL;
            return h == 0 ? 1 : h;
        }

        static string QuestItemName(QuestResourceBehaviour behaviour)
        {
            Item item = behaviour.TargetResource as Item;
            return item == null || item.DaggerfallUnityItem == null ? "" : item.DaggerfallUnityItem.LongName;
        }

        // Use on a quest item: Daggerfall's own click, which tells the quest, gives the item and hides it.
        void TakeQuestItem(uint request, ulong id, QuestResourceBehaviour behaviour, float distance)
        {
            string name = QuestItemName(behaviour);
            bool taken = GameManager.Instance.PlayerActivate.DoomerfallClickQuestResource(behaviour);
            byte[] text = Encoding.UTF8.GetBytes(name);
            int length = Mathf.Min(text.Length, 23); // dfb_item_result.name, terminated
            while (length > 0 && length < text.Length && (text[length] & 0xC0) == 0x80)
                length--;
            System.Array.Resize(ref text, length);
            SendResult(request, id, taken ? Dfb.ITEM_TAKEN : Dfb.ITEM_REFUSED, 0, taken ? 1 : 0, text);
            bridge.LogLine(string.Format("items: use {0} on {1:x16} (quest item '{2}' of quest {3}): taken {4}, distance {5:F2}",
                request, id, name, behaviour.QuestUID, taken, distance));
            resend = true;
        }
    }
}
