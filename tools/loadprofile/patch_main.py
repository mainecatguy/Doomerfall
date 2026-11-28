"""Adds the Prof.Mark stage marks to a converter Program.cs (build_converters.py uses it for other branches' copies)."""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8', newline='').read().replace('\r\n', '\n')
I = "        "
reps = [
 (I+"CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;\n", 'startup', False),
 (I+"if (!FindDungeon(arena2, name, out DFLocation location)) { Console.Error.WriteLine(\"dungeon not found: \" + name); return 1; }\n", 'find-dungeon', False),
 (I+"V3 entrance = entranceMarker = LoadGeometry(arena2, location);\n", 'load-geometry', False),
 (I+"BuildGrid();\n", 'build-grid', False),
 (I+"DumpLine(\"walls\");\n", 'walls-posts', False),
 (I+"int lidCells = OpenLidRims();\n", 'stairs-gaps-ceilings-lids', False),
 (I+"ApplyDoors(); // these spans become sight blockers only\n", 'doors', False),
 (I+"if (!gridCollision) AssignPlanes();\n", 'assign-planes', False),
 (I+"if (!gridCollision && smoothDungeon) AbsorbSlivers();\n", 'water-slivers', False),
 (I+"var nodes = BuildNodes(out var edges);\n", 'route-nodes', False),
 (I+"var points = WritePoints(nodes, edges, start);\n", 'find-start-points', False),
 (I+"File.WriteAllText(Path.Combine(outDir, slug + \".points.txt\"), points);\n", 'write-map', True),
 (I+"Console.WriteLine(File.ReadAllText(Path.Combine(outDir, slug + \".stats.txt\")));\n", 'probes-stats', False),
]
for a, stage, before in reps:
    assert s.count(a) == 1, a
    m = I + f'Prof.Mark("{stage}");\n'
    s = s.replace(a, m + a if before else a + m)
open(p, 'w', encoding='utf-8', newline='').write(s.replace('\n', '\r\n'))
