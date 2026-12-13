// Doomerfall: fixed seeds for quest rolls (owner, 2026-12-04: "the world has the same drops, encounters, shops, etc., at
// the same times"; gamedesign/decisions/20261204-deterministic-world-seeds-owner.md).
//
// Inputs, and nothing else (never real time, unseeded generators or the quest UID counter):
//  - Which quest a giver offers: the giver (the clicked NPC's layout hash, name seed and faction, only while a giver is
//    offering), the place (map pixel, map id, building key, inside a dungeon) and the game minute.
//  - Everything rolled while a quest is built (its sites, people, foe genders and names, items, clocks): the quest's
//    own seed, made from the quest name, the giver if any, the place and the game minute. It is kept in the save.
//  - Each foe's gender and name, and each quest person's name seed: the quest's seed and the symbol. The random
//    names quest text uses (%n, %fn, %mn): the quest's seed, where Daggerfall Unity used the quest's UID.
//  - "create foe" first spawn offset: the quest's seed, the foe's symbol and the action's numbers; each spawn chance
//    roll: the quest's seed, the foe's symbol and the game minute of the roll. "pick one of": the quest's seed, the
//    task's symbol and the game minute.
//  - Seeds 04: where a placed quest item, foe or person stands in its site; "train pc"'s tally; a message's variant;
//    quest text's fallback divine; the townsperson "any work?" picks (see the kinds below).
// Rolls run inside LootSeed.Scope, which puts Unity's and DFRandom's shared state back afterwards. The odds are
// Daggerfall's own; only where the random numbers come from changed.

namespace DaggerfallWorkshop.Game.Questing
{
    public static class QuestSeed
    {
        // Kinds, mixed into LootSeed.Of so these streams never meet the loot streams.
        public const long Pick = 0x51550001, Parse = 0x51550002, Restored = 0x51550003, FoeName = 0x51550004,
            FoeStart = 0x51550005, FoeChance = 0x51550006, PickOneOf = 0x51550007, PersonName = 0x51550008,
            // Seeds 04: the marker a quest resource takes in its site (quest seed, place and resource symbols), the
            // "train pc" tally (quest seed, skill), a message's text variant (quest seed, message id, minute), the
            // divine named when no temple is near (quest seed), and which townsperson has work (place and minute).
            SiteMarker = 0x51550009, TrainTally = 0x5155000A, MessageVariant = 0x5155000B, Divine = 0x5155000C,
            Questor = 0x5155000D;

        /// <summary>The seed a quest being parsed takes (Quest's constructor reads it), or 0 outside a parse.</summary>
        internal static int Parsing;

        /// <summary>The game minute now (Daggerfall's classic time).</summary>
        public static long Minute
        {
            get { return DaggerfallUnity.Instance.WorldTime.DaggerfallDateTime.ToClassicDaggerfallTime(); }
        }

        /// <summary>Seed from the giver (while one is offering), the place, the game minute and a name.</summary>
        public static int Here(long kind, string name)
        {
            long npcHash = 0, npcName = 0, npcFaction = -1;
            QuestMachine machine = QuestMachine.Instance;
            if (WorldLevel.InQuestGiver && machine != null && machine.LastNPCClicked)
            {
                StaticNPC.NPCData npc = machine.LastNPCClicked.Data;
                npcHash = npc.hash;
                npcName = npc.nameSeed;
                npcFaction = npc.factionID;
            }
            long mapId = 0, pixelX = 0, pixelY = 0, building = 0, dungeon = 0;
            if (GameManager.HasInstance)
            {
                PlayerGPS gps = GameManager.Instance.PlayerGPS;
                if (gps)
                {
                    pixelX = gps.CurrentMapPixel.X;
                    pixelY = gps.CurrentMapPixel.Y;
                    mapId = gps.HasCurrentLocation ? gps.CurrentLocation.MapTableData.MapId : -1;
                }
                PlayerEnterExit enterExit = GameManager.Instance.PlayerEnterExit;
                if (enterExit)
                {
                    if (enterExit.IsPlayerInsideBuilding)
                        building = enterExit.BuildingDiscoveryData.buildingKey;
                    dungeon = enterExit.IsPlayerInsideDungeon ? 1 : 0;
                }
            }
            return Items.LootSeed.Of(kind, name, npcHash, npcName, npcFaction, mapId, pixelX, pixelY, building, dungeon, Minute);
        }

        /// <summary>A seed for an old save's quest that has none: its name, UID and start time, all from the save.</summary>
        public static int ForRestored(Quest quest)
        {
            long start = quest.QuestStartTime != null ? quest.QuestStartTime.ToClassicDaggerfallTime() : 0;
            return Items.LootSeed.Of(Restored, quest.QuestName, (long)quest.UID, start);
        }
    }
}
