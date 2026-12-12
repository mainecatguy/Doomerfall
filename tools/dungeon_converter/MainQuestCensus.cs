// --main-quest-census: for each main quest dungeon, the monsters Daggerfall's own block data places there.
// Fixed enemies (editor flat 199:16) by mobile type, as RDBLayout.AddFixedRDBEnemy reads them, and the count of
// random enemy markers (199:15), which Daggerfall fills from the dungeon type's encounter table.
// Read-only research tool for work/notes (main quest dungeon theme proposal); it changes nothing.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;

static partial class Program
{
    static readonly string[] MobileNames =
    {
        "Rat", "Imp", "Spriggan", "GiantBat", "GrizzlyBear", "SabertoothTiger", "Spider", "Orc", "Centaur", "Werewolf",
        "Nymph", "Slaughterfish", "OrcSergeant", "Harpy", "Wereboar", "SkeletalWarrior", "Giant", "Zombie", "Ghost", "Mummy",
        "GiantScorpion", "OrcShaman", "Gargoyle", "Wraith", "OrcWarlord", "FrostDaedra", "FireDaedra", "Daedroth", "Vampire",
        "DaedraSeducer", "VampireAncient", "DaedraLord", "Lich", "AncientLich", "Dragonling", "FireAtronach", "IronAtronach",
        "FleshAtronach", "IceAtronach", "Horse_Invalid", "Dragonling_Alternate", "Dreugh", "Lamia",
    };
    static readonly string[] HumanNames =
    {
        "Mage", "Spellsword", "Battlemage", "Sorcerer", "Healer", "Nightblade", "Bard", "Burglar", "Rogue", "Acrobat",
        "Thief", "Assassin", "Monk", "Archer", "Ranger", "Barbarian", "Warrior", "Knight", "CityWatch",
    };

    static string MobileName(int id) =>
        id >= 0 && id < MobileNames.Length ? MobileNames[id] : id >= 128 && id - 128 < HumanNames.Length ? HumanNames[id - 128] : $"#{id}";

    static int MainQuestCensus(string arena2, string[] wanted)
    {
        var blocks = new BlocksFile(Path.Combine(arena2, "BLOCKS.BSA"), FileUsage.UseMemory, true);
        var maps = new MapsFile(Path.Combine(arena2, "MAPS.BSA"), FileUsage.UseMemory, true);
        for (int r = 0; r < maps.RegionCount; r++)
        {
            if (!maps.LoadRegion(r)) continue;
            var region = maps.GetRegion(r);
            if (region.MapNames == null) continue;
            for (int l = 0; l < region.LocationCount; l++)
            {
                string name = region.MapNames[l];
                if (!wanted.Any(w => string.Equals(w, name, StringComparison.OrdinalIgnoreCase))) continue;
                var location = maps.GetLocation(r, l);
                if (!location.HasDungeon) { Console.WriteLine($"MQ {name} ({region.Name}) #{location.MapTableData.MapId}: no dungeon"); continue; }
                var fixedCount = new SortedDictionary<string, int>();
                var passive = new SortedDictionary<string, int>();
                int random = 0, skipped = 0;
                var names = location.Dungeon.Blocks.Select(d => d.BlockName).ToList();
                foreach (var bn in names)
                {
                    int bi = blocks.GetBlockIndex(bn);
                    if (bi < 0) continue;
                    var block = blocks.GetBlock(bi);
                    if (block.RdbBlock.ObjectRootList == null) continue;
                    foreach (var o in block.RdbBlock.ObjectRootList.Where(g => g.RdbObjects != null).SelectMany(g => g.RdbObjects))
                    {
                        if (o.Type != DFBlock.RdbResourceTypes.Flat) continue;
                        var f = o.Resources.FlatResource;
                        if (f.TextureArchive != EditorArchive) continue;
                        if (f.TextureRecord == RandomEnemyRecord) { random++; continue; }
                        if (f.TextureRecord != FixedEnemyRecord) continue;
                        if (IsSkippedFixedEnemy(f)) { skipped++; continue; }
                        int id = f.IsCustomData ? f.FactionOrMobileId : f.FactionOrMobileId & 0xff;
                        Bump(f.Action == PassiveReaction ? passive : fixedCount, MobileName(id));
                    }
                }
                Console.WriteLine($"MQ {name} ({region.Name}) #{location.MapTableData.MapId} dungeonType {location.MapTableData.DungeonType} blocks {names.Count}: "
                    + $"random markers {random}; fixed {fixedCount.Values.Sum()} [{Join(fixedCount)}]; passive [{Join(passive)}]; type-99 skipped {skipped}");
                Console.WriteLine($"   blocks {string.Join(" ", names)}");
            }
        }
        return 0;
    }
}
