using System;
using System.IO;
using System.Linq;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;

// --block-doors NAME [NAME ...]: every 3D model in an exterior (RMB) block, where it sits (building record or block
// misc list) and each submesh's texture archive/record, marking the ones MeshReader treats as doors. Used to find why
// a block's dungeon entrance gets no door (work/notes/20261205-120643.md).
static partial class Program
{
    static int BlockDoors(string arena2, string[] names)
    {
        var blocks = new BlocksFile(Path.Combine(arena2, "BLOCKS.BSA"), FileUsage.UseMemory, true);
        var arch = new Arch3dFile(Path.Combine(arena2, "ARCH3D.BSA"), FileUsage.UseMemory, true);
        // Numbers are map ids: print each location's blocks and how many dungeon entrance faces they hold.
        var ids = names.Where(n => n.All(char.IsDigit)).Select(int.Parse).ToHashSet();
        if (ids.Count > 0)
        {
            var maps = new MapsFile(Path.Combine(arena2, "MAPS.BSA"), FileUsage.UseMemory, true);
            for (int r = 0; r < maps.RegionCount; r++)
                foreach (var loc in Enumerable.Range(0, (int)maps.GetRegion(r).LocationCount).Select(i => maps.GetLocation(r, i)).Where(l => ids.Contains(l.MapTableData.MapId)))
                {
                    var parts = new System.Collections.Generic.List<string>();
                    for (int y = 0; y < loc.Exterior.ExteriorData.Height; y++)
                        for (int x = 0; x < loc.Exterior.ExteriorData.Width; x++)
                        {
                            string b = maps.GetRmbBlockName(loc, x, y);
                            var rmb = blocks.GetBlock(b).RmbBlock;
                            var records = rmb.Misc3dObjectRecords.Concat(rmb.SubRecords.SelectMany(s => s.Exterior.Block3dObjectRecords));
                            int entrances = records.Select(o => arch.GetRecordIndex(o.ModelIdNum)).Where(i => i >= 0)
                                .Sum(i => City.DoorPlanes(arch.GetMesh(i)).Count(d => d.Type == City.DoorEntrance));
                            parts.Add($"{b} (entrance faces {entrances})");
                        }
                    Console.WriteLine($"map {loc.MapTableData.MapId} {loc.RegionName}/{loc.Name} dungeon {loc.HasDungeon}: {string.Join(", ", parts)}");
                }
        }
        foreach (var name in names.Where(n => !n.All(char.IsDigit)))
        {
            var block = blocks.GetBlock(name);
            if (block.Type != DFBlock.BlockTypes.Rmb) { Console.WriteLine($"{name}: not an RMB block"); continue; }
            var rmb = block.RmbBlock;
            Console.WriteLine($"{name}: {rmb.SubRecords.Length} building records, {rmb.Misc3dObjectRecords.Length} misc models, {rmb.MiscFlatObjectRecords.Length} misc flats");
            void Dump(string where, DFBlock.RmbBlock3dObjectRecord[] records)
            {
                foreach (var o in records ?? new DFBlock.RmbBlock3dObjectRecord[0])
                {
                    int record = arch.GetRecordIndex(o.ModelIdNum);
                    if (record < 0) { Console.WriteLine($"  {where} model {o.ModelIdNum}: not in ARCH3D"); continue; }
                    var mesh = arch.GetMesh(record);
                    var textures = mesh.SubMeshes.Select(s =>
                    {
                        int a = s.TextureArchive, door = a > 100 && a != 331 && a != 156 ? a % 100 : a;
                        string mark = door == 74 ? "*building" : door == 56 ? "*entrance" : door == 331 && s.TextureRecord > 0 ? "*entrance" : door == 95 ? "*exit" : "";
                        return $"{a}/{s.TextureRecord}{mark}";
                    }).Distinct();
                    Console.WriteLine($"  {where} model {o.ModelIdNum} type {o.ObjectType} at {o.XPos},{o.YPos},{o.ZPos}: {string.Join(" ", textures)}");
                }
            }
            for (int i = 0; i < rmb.SubRecords.Length; i++)
            {
                Dump($"building {i} ({rmb.FldHeader.BuildingDataList[i].BuildingType}) exterior", rmb.SubRecords[i].Exterior.Block3dObjectRecords);
            }
            Dump("misc", rmb.Misc3dObjectRecords);
            foreach (var f in rmb.MiscFlatObjectRecords)
                Console.WriteLine($"  misc flat {f.TextureArchive}.{f.TextureRecord} at {f.XPos},{f.YPos},{f.ZPos}");
        }
        return 0;
    }
}
