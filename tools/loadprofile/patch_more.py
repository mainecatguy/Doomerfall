"""Adds the Prof.Mark stage marks to MeshExport.cs, RuntimeDungeon.cs and CityExport.cs in a converter folder."""
import sys, os
root = sys.argv[1]
def patch(name, reps, indent):
    p = os.path.join(root, name)
    s = open(p, encoding='utf-8', newline='').read()
    crlf = '\r\n' in s
    s = s.replace('\r\n', '\n')
    for a, stage, before in reps:
        assert s.count(a) == 1, (name, a)
        ind = a[:len(a) - len(a.lstrip())]
        m = ind + f'Prof.Mark("{stage}");\n'
        s = s.replace(a, m + a if before else a + m)
    open(p, 'w', encoding='utf-8', newline='').write(s.replace('\n', '\r\n') if crlf else s)

patch('MeshExport.cs', [
 ("        var arch = new Arch3dFile(Path.Combine(arena2, \"ARCH3D.BSA\"), FileUsage.UseMemory, true);\n", 'mesh-open-bsa', False),
 ("        var keys = batches.Keys.OrderBy(k => k.archive).ThenBy(k => k.record).ToList();\n", 'mesh-geometry', True),
 ("        PrepareActionFlats(actions, Archive);\n", 'mesh-pk3-pngs', True),
 ("        Console.WriteLine($\"doors: {doorPlacements.Count} placed, {doorModels.Count} models\");\n", 'doors-pk3', True),
], '')
patch('RuntimeDungeon.cs', [
 ("        if (matches.Count != 1) { Console.Error.WriteLine($\"location id {locationId}: {matches.Count} dungeons match\"); return 1; }\n", 'rt-find-location', True),
 ("        int mapCode = Step();\n", 'rt-step-map', False),
 ("        int meshCode = Step(\"--export-mesh\", \"--runtime-dungeon\", \"--catalog-names\");\n", 'rt-step-mesh', False),
 ("        City.Scene.WriteDdt(ddt, entries);\n", 'rt-write-ddt', False),
], '')
patch('CityExport.cs', [
 ("            var maps = new MapsFile(Path.Combine(arena2, \"MAPS.BSA\"), FileUsage.UseMemory, true);\n            List<WorldTerrain.Place> runtimeGroup = null;\n", 'city-open-maps', False),
 ("            WorldTerrain.Load(arena2, maps, blocksFile);\n", 'city-world-terrain', False),
 ("            target = sites[0].Target;\n", 'city-sites', True),
 ("            scene.Use(location);\n            scene.AddTerrain(", 'city-scene-blocks', True),
 ("            scene.AddNature(bx0, bx1, by0, by1);\n", 'city-terrain', True),
 ("            Console.WriteLine($\"scene: {scene.Models} models", 'city-nature', True),
 ("            var collision = rasters[0];\n", 'city-rasterize', True),
 ("            string heights = Collision.HeightCheck(rasters, out bool heightsPass);\n", 'city-build-map', True),
 ("            WriteWad(wad, map.Text, \"\", mapName);\n", 'city-height-check', True),
 ("            File.WriteAllText(Path.Combine(outDir, slug + \".routes.txt\"), collision.Routes());\n", 'city-write-wad', True),
 ("            int worldTileX = cityX * TilesPerPixel, worldTileY", 'city-routes-roofs', True),
 ("            string report = ( // the project sets InvariantGlobalization\n", 'city-write-package', True),
], '')
