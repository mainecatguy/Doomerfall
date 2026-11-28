// Diagnostic: the interior door records (RmbBlockDoorRecord) of every building in a location group, which
// DaggerfallInterior.AddActionDoors turns into swinging doors, and a total over every RMB block in BLOCKS.BSA.
// Usage: --group <id> --interior-door-census [--arena2 <dir>]
using System;
using System.IO;
using System.Linq;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;

static partial class Program
{
    static partial class City
    {
        public static int InteriorDoorCensus(int groupId, string arena2)
        {
            var maps = new MapsFile(Path.Combine(arena2, "MAPS.BSA"), FileUsage.UseMemory, true);
            var blocksFile = new BlocksFile(Path.Combine(arena2, "BLOCKS.BSA"), FileUsage.UseMemory, true);
            WorldTerrain.Load(arena2, maps, blocksFile);
            int ordinal = 0;
            foreach (var place in WorldTerrain.Groups()[groupId])
            {
                var loc = maps.GetLocation(place.RegionIndex, place.LocationIndex);
                for (int y = 0; y < place.BlocksHigh; y++)
                    for (int x = 0; x < place.BlocksWide; x++)
                    {
                        string name = maps.GetRmbBlockName(loc, x, y);
                        var data = blocksFile.GetBlock(name).RmbBlock;
                        for (int r = 0; r < data.SubRecords.Length; r++, ordinal++)
                        {
                            var doors = data.SubRecords[r].Interior.BlockDoorRecords ?? new DFBlock.RmbBlockDoorRecord[0];
                            string detail = string.Join(" ", doors.Select(d => $"m{d.DoorModelIndex}/y{d.YRotation}/o{d.OpenRotation}"));
                            Console.WriteLine($"DOORS {SpaceBase + groupId * SpacePerGroup + ordinal} {data.FldHeader.BuildingDataList[r].BuildingType} {loc.Name} {name}:{r} records {doors.Length} {detail}");
                        }
                    }
            }
            long total = 0, buildings = 0, withDoors = 0;
            for (int b = 0; b < blocksFile.BsaFile.Count; b++)
            {
                if (blocksFile.GetBlockType(b) != DFBlock.BlockTypes.Rmb) continue;
                foreach (var sub in blocksFile.GetBlock(b).RmbBlock.SubRecords)
                {
                    int n = sub.Interior.BlockDoorRecords?.Length ?? 0;
                    buildings++; total += n; if (n > 0) withDoors++;
                }
            }
            Console.WriteLine($"ALLBLOCKS building records {buildings} with door records {withDoors} door records {total}");
            return 0;
        }
    }
}
