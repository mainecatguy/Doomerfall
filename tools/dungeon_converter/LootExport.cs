// Dungeon loot (maploot 02, owner 2026-12-01): DRLA X's map loot (guns of every tier, weapon mod packs, powerups,
// backpacks, supply crates, skulls, gizmos and DRLA X items) at about 66% of DRLA X's rate per room and per major
// hallway, since dungeons also hold Daggerfall loot. Rates: work/notes/20261128-maploot-report.md section 2 x 0.66.
// Armor, boots, armor shards, armor mod packs, phase devices and map items are left out (owner).
//
// Basis: rooms and major hallways, counted with the same rule as the part 1 survey (tools/loot_survey/rooms.py). Every
// room unit (a patch of about 90 core nodes) and every hallway unit (1024 units of a hallway at least 768 long) rolls
// each kind on its own, from the unit's fixed seed. Fights are not a basis: an encounter's size follows the area level
// (one dungeon held 91 monsters at level 1 and 2,040 at level 30), and kills already drop their own gear.
//
// Supply crates are placed as their contents, a small cache of guns and extras on one spot. DRLA's crates roll their
// contents with Doom's live dice and would come back unbroken on a revisit, so they cannot be seeded or stay taken.
// The guns and packs in caches are part of the targets, not added on top: the loose rates are the targets minus what
// caches give.
//
// Each dungeon leans (Bayesian surprise; owner rules 2026-12-01): within guns toward one family (pistols, shotguns,
// bullet guns, launchers, energy, melee), within each mod pack tier toward one pack, within the added powerups toward one
// powerup, by a fixed strength 0.8 v^3 (most lean a little, a few a lot). The favored kind is drawn with the base odds
// and only the share within a kind moves, so no kind's rate changes and the average stays the base mix. A few dungeons
// are armories: 1 in 20 of their health and ammo spots holds a gun or mod pack instead (disposable to permanent, never
// the other way). Everything comes from the map id's loot seed, so the same dungeon always rolls the same.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;

enum LootKind { GunCommon, GunExotic, GunSuperior, GunAssembled, GunUnique, GunDemonic, GunLegendary, ModBasic, ModExotic, Backpack, Skull, DrlaxItem }

static partial class Program
{
    public const int LootMarkerType = 31656; // DoomerfallLoot (DoomerfallPickups.zs); arg0 = LootItems index.
    const double LootDrlaxShare = 0.66;
    const int HallMinLength = 768, HallUnitLength = 1024; // Doom units, as tools/loot_survey/rooms.py.

    // Targets per room unit and per hallway unit: part 1's DRLA X rates x 0.66, caches included. Superior and assembled
    // split 0.11 : 0.063 (part 1, per map); demonic and legendary 1/11 of the unique rate on top, split by item count.
    // Skulls and DRLA X items have only per-map rates (0.029 and 0.23 an E2 map); they are spread like guns, a hallway
    // worth 2/3 of a room (42 rooms + 9 hallways = 48 room units). Gizmos: 66% of the campaign rate, 0.010 per room, rooms
    // only, of which Daggerfall's treasure piles give about a sixth (DoomerfallGizmos.Share), so spots give the rest.
    static readonly Dictionary<LootKind, (double room, double hall)> LootTargets = new Dictionary<LootKind, (double, double)>
    {
        [LootKind.GunCommon] = (0.099, 0.066),
        [LootKind.GunExotic] = (0.026, 0.017),
        [LootKind.GunSuperior] = (0.0026 * 0.11 / 0.173, 0.0013 * 0.11 / 0.173),
        [LootKind.GunAssembled] = (0.0026 * 0.063 / 0.173, 0.0013 * 0.063 / 0.173),
        [LootKind.GunUnique] = (0.0006, 0.0002),
        [LootKind.GunDemonic] = (0.0006 / 11 * 4 / 11, 0.0002 / 11 * 4 / 11),
        [LootKind.GunLegendary] = (0.0006 / 11 * 7 / 11, 0.0002 / 11 * 7 / 11),
        [LootKind.ModBasic] = (0.0145, 0.011),
        [LootKind.ModExotic] = (0.0022, 0.0017),
        [LootKind.Backpack] = (0.013, 0.018),
        [LootKind.Skull] = (LootDrlaxShare * 0.029 / 48, LootDrlaxShare * 0.029 / 48 * 2 / 3),
        [LootKind.DrlaxItem] = (LootDrlaxShare * 0.23 / 48, LootDrlaxShare * 0.23 / 48 * 2 / 3),
    };
    static readonly (double room, double hall) LootPowerupTarget = (0.064, 0.018);
    const double LootPowerupFromSpots = 0.021;   // What today's 2% spot share gives per room (part 1, section 3).
    static readonly (double room, double hall) LootCacheTarget = (0.028, 0.011);
    const double LootGizmoRoom = LootDrlaxShare * 0.010 * 5 / 6; // Spots' part; treasure piles give the other sixth.

    // One cache (a DRLA supply crate's contents, part 1: 1.60 guns a crate, 57% common): one gun, a second 60% of the
    // time; each gun exotic 43%, unique 0.8% (demonic or legendary 1/11 of that), else common; and these extras.
    const double CacheSecondGun = 0.6, CacheExotic = 0.43, CacheUnique = 0.008;
    static readonly (LootKind kind, double chance)[] CacheExtras =
    {
        (LootKind.ModBasic, 0.105), (LootKind.ModExotic, 0.016), (LootKind.Backpack, 0.021), (LootKind.DrlaxItem, 0.042), (LootKind.Skull, 0.001),
    };

    const double LootLeanMax = 0.8;
    const double ArmoryChance = 0.12, ArmorySwap = 0.05;

    // This dungeon's loot identity.
    static int lootFamily;                          // Index in LootFamilies.
    static double lootFamilyStrength;
    static readonly Dictionary<LootKind, int> lootFavoredItem = new Dictionary<LootKind, int>(); // LootItems index (mod packs)
    static double lootPackStrength, lootPowerupStrength;
    static int lootPowerup;                         // Index in PickupPowerups.
    static bool lootArmory;
    static double[][] lootPickWeights;              // Per kind, weight of each LootItems index after leans.
    static readonly SortedDictionary<string, double> lootExpected = new SortedDictionary<string, double>();
    static readonly SortedDictionary<string, int> lootPlaced = new SortedDictionary<string, int>();
    static int lootRoomUnits, lootHallUnits, lootHallPatches;

    static void SetLootIdentity(long mapId)
    {
        ulong h = (ulong)(uint)LootSeedOf(LootSeedDoomPickupLean, mapId);
        double Unit(long k) => PickupUnit(PickupMix(h, k)); // Keys 10 and up: the health and ammo lean keeps keys 1-3.
        int Draw(double u, IList<double> w)
        {
            double t = u * w.Sum();
            for (int k = 0; k < w.Count; k++) { if (t < w[k]) return k; t -= w[k]; }
            return w.Count - 1;
        }
        // Gun family, with the base odds of common and exotic guns (nearly all guns found).
        var familyOdds = LootFamilies.Select(f => LootItems.Where(x => (x.kind == LootKind.GunCommon || x.kind == LootKind.GunExotic) && x.family == f)
            .Sum(x => x.weight / KindWeight(x.kind) * LootTargets[x.kind].room)).ToArray();
        lootFamily = Draw(Unit(10), familyOdds);
        lootFamilyStrength = LootLeanMax * Math.Pow(Unit(11), 3);
        lootPackStrength = LootLeanMax * Math.Pow(Unit(12), 3);
        lootFavoredItem.Clear();
        foreach (var kind in new[] { LootKind.ModBasic, LootKind.ModExotic })
        {
            var idx = Enumerable.Range(0, LootItems.Length).Where(i => LootItems[i].kind == kind).ToList();
            lootFavoredItem[kind] = idx[Draw(Unit(13 + (int)kind), idx.Select(i => LootItems[i].weight).ToList())];
        }
        lootPowerup = Draw(Unit(30), PickupPowerups.Select(p => p.odds).ToList());
        lootPowerupStrength = LootLeanMax * Math.Pow(Unit(31), 3);
        lootArmory = Unit(32) < ArmoryChance;

        lootPickWeights = new double[Enum.GetValues(typeof(LootKind)).Length][];
        foreach (LootKind kind in Enum.GetValues(typeof(LootKind)))
        {
            var w = new double[LootItems.Length];
            double total = KindWeight(kind);
            bool gun = kind <= LootKind.GunLegendary;
            double favShare = gun ? LootItems.Where(x => x.kind == kind && x.family == LootFamilies[lootFamily]).Sum(x => x.weight) / total
                : lootFavoredItem.ContainsKey(kind) ? LootItems[lootFavoredItem[kind]].weight / total : 0;
            double s = gun ? lootFamilyStrength : lootPackStrength;
            for (int i = 0; i < LootItems.Length; i++)
            {
                if (LootItems[i].kind != kind) continue;
                bool fav = gun ? LootItems[i].family == LootFamilies[lootFamily] : lootFavoredItem.TryGetValue(kind, out int f) && f == i;
                double b = LootItems[i].weight / total;
                w[i] = favShare > 0 ? (1 - s) * b + (fav ? s * b / favShare : 0) : b;
            }
            lootPickWeights[(int)kind] = w;
        }
    }

    static double KindWeight(LootKind kind) => LootItems.Where(x => x.kind == kind).Sum(x => x.weight);

    static int LootPick(LootKind kind, ulong roll)
    {
        var w = lootPickWeights[(int)kind];
        double t = PickupUnit(roll) * w.Sum();
        int last = -1;
        for (int i = 0; i < w.Length; i++)
        {
            if (w[i] <= 0) continue;
            last = i;
            if (t < w[i]) return i;
            t -= w[i];
        }
        return last;
    }

    // The loose rate of a kind: its target less what caches give.
    static double LooseRate(LootKind kind, bool hall)
    {
        double target = hall ? LootTargets[kind].hall : LootTargets[kind].room;
        double cache = hall ? LootCacheTarget.hall : LootCacheTarget.room;
        double perCache = 0, guns = 1 + CacheSecondGun;
        double uniqueAndUp = guns * CacheUnique;
        switch (kind)
        {
            case LootKind.GunCommon: perCache = guns * (1 - CacheExotic - CacheUnique * 12 / 11); break;
            case LootKind.GunExotic: perCache = guns * CacheExotic; break;
            case LootKind.GunUnique: perCache = uniqueAndUp; break;
            case LootKind.GunDemonic: perCache = uniqueAndUp / 11 * 4 / 11; break;
            case LootKind.GunLegendary: perCache = uniqueAndUp / 11 * 7 / 11; break;
            default: perCache = CacheExtras.Where(e => e.kind == kind).Sum(e => e.chance); break;
        }
        return Math.Max(0, target - cache * perCache);
    }

    // One placed group: things on one spot (a single item, or a cache's contents). Each thing is (type, arg0).
    static List<(bool cache, List<(int type, int arg)> things)> LootRollUnit(ulong seed, bool hall, bool room)
    {
        var groups = new List<(bool, List<(int, int)>)>();
        int n = 0;
        ulong R() => PickupMix(seed, 3000 + n++);
        void Expect(string name, double p) => lootExpected[name] = lootExpected.GetValueOrDefault(name) + p;
        foreach (LootKind kind in Enum.GetValues(typeof(LootKind)))
        {
            double p = LooseRate(kind, hall);
            Expect(kind.ToString(), p);
            ulong r = R();
            if (PickupUnit(r) < p) groups.Add((false, new List<(int, int)> { (LootMarkerType, LootPick(kind, PickupMix(r, 7))) }));
        }
        // Powerups: the added share, with this dungeon's powerup lean.
        {
            double p = hall ? LootPowerupTarget.hall : LootPowerupTarget.room - LootPowerupFromSpots;
            Expect("Powerup (added)", p);
            ulong r = R();
            if (PickupUnit(r) < p) groups.Add((false, new List<(int, int)> { (LootPowerupType(PickupMix(r, 7)), 0) }));
        }
        // Caches.
        {
            double p = hall ? LootCacheTarget.hall : LootCacheTarget.room;
            Expect("Cache", p);
            double guns = 1 + CacheSecondGun;
            Expect(LootKind.GunCommon.ToString(), p * guns * (1 - CacheExotic - CacheUnique * 12 / 11));
            Expect(LootKind.GunExotic.ToString(), p * guns * CacheExotic);
            Expect(LootKind.GunUnique.ToString(), p * guns * CacheUnique);
            Expect(LootKind.GunDemonic.ToString(), p * guns * CacheUnique / 11 * 4 / 11);
            Expect(LootKind.GunLegendary.ToString(), p * guns * CacheUnique / 11 * 7 / 11);
            foreach (var e in CacheExtras) Expect(e.kind.ToString(), p * e.chance);
            ulong r = R();
            if (PickupUnit(r) < p)
            {
                var g = new List<(int, int)>();
                int count = PickupUnit(PickupMix(r, 1)) < CacheSecondGun ? 2 : 1;
                for (int k = 0; k < count; k++)
                {
                    double u = PickupUnit(PickupMix(r, 10 + k));
                    double legendary = CacheUnique * (1 + 7.0 / 121), demonic = CacheUnique * 12 / 11;
                    LootKind kind = u < CacheUnique ? LootKind.GunUnique : u < legendary ? LootKind.GunLegendary
                        : u < demonic ? LootKind.GunDemonic : u < demonic + CacheExotic ? LootKind.GunExotic : LootKind.GunCommon;
                    g.Add((LootMarkerType, LootPick(kind, PickupMix(r, 20 + k))));
                }
                for (int k = 0; k < CacheExtras.Length; k++)
                    if (PickupUnit(PickupMix(r, 30 + k)) < CacheExtras[k].chance)
                        g.Add((LootMarkerType, LootPick(CacheExtras[k].kind, PickupMix(r, 40 + k))));
                groups.Add((true, g));
            }
        }
        if (room)
        {
            double p = LootGizmoRoom * pickupGizmoChance / GizmoShare; // The dungeon's U-shaped gizmo identity, average 1.
            Expect("Gizmo", p);
            ulong r = R();
            if (PickupUnit(r) < p) groups.Add((false, new List<(int, int)> { (GizmoKind(PickupMix(r, 7)), 0) }));
        }
        return groups;
    }

    static int LootPowerupType(ulong roll)
    {
        double total = PickupPowerups.Sum(k => k.odds);
        double favShare = PickupPowerups[lootPowerup].odds / total;
        double u = PickupUnit(roll);
        for (int k = 0; k < PickupPowerups.Length; k++)
        {
            double b = PickupPowerups[k].odds / total;
            double w = (1 - lootPowerupStrength) * b + (k == lootPowerup ? lootPowerupStrength : 0);
            if (u < w) return PickupPowerups[k].type;
            u -= w;
        }
        return PickupPowerups[PickupPowerups.Length - 1].type;
    }

    // An armory's swap of a health or ammo spot: a gun or mod pack, with the base odds of the loose kinds, or 0.
    static (int type, int arg) ArmorySwapItem(ulong roll, int baseType)
    {
        if (!lootArmory || !PickupKinds.Any(k => k.type == baseType)) return (0, 0);
        if (PickupUnit(PickupMix(roll, 0x41524D)) >= ArmorySwap) return (0, 0);
        var kinds = Enum.GetValues(typeof(LootKind)).Cast<LootKind>().Where(k => k <= LootKind.ModExotic).ToList();
        var w = kinds.Select(k => LootTargets[k].room).ToList();
        double t = PickupUnit(PickupMix(roll, 0x4B4E44)) * w.Sum();
        int pick = 0;
        while (pick < w.Count - 1 && (t -= w[pick]) >= 0) pick++;
        return (LootMarkerType, LootPick(kinds[pick], PickupMix(roll, 0x495445)));
    }

    static string LootThingName(int type, int arg) => type == LootMarkerType ? LootItems[arg].kind.ToString() : PickupName(type);

    static string LootThing(double x, double y, int height, int type, int arg) => FormattableString.Invariant(
        $"thing {{ x = {x:F1}; y = {y:F1}; height = {height}.0; angle = 0; type = {type}; {(arg != 0 ? $"arg0 = {arg}; " : "")}skill1 = true; skill2 = true; skill3 = true; skill4 = true; skill5 = true; single = true; coop = true; dm = true; }}\n");

    static void CountLoot(int type, int arg)
    {
        string name = type == LootMarkerType ? LootItems[arg].kind.ToString() : PickupPowerups.Any(p => p.type == type) ? "Powerup (added)" : PickupGizmos.Any(g => g.type == type) ? "Gizmo" : PickupName(type);
        lootPlaced[name] = lootPlaced.GetValueOrDefault(name) + 1;
    }

    // Major hallways: floor more than PickupCoreDepth steps from every room patch, joined by level steps, whose longest
    // walk is at least HallMinLength. Each is (its nodes, its units).
    static List<(List<Node> nodes, int units)> FindHallways(List<Node> nodes, HashSet<int>[] both, bool[] reach, int[] room)
    {
        var level = new List<int>[nodes.Count];
        for (int k = 0; k < nodes.Count; k++)
            level[k] = both[k].Where(m => Math.Abs(nodes[m].F - nodes[k].F) <= StepHeight).ToList();
        var fromRoom = new int[nodes.Count];
        Array.Fill(fromRoom, int.MaxValue);
        var queue = new Queue<int>();
        for (int k = 0; k < nodes.Count; k++)
            if (room[k] >= 0) { fromRoom[k] = 0; queue.Enqueue(k); }
        while (queue.Count > 0)
        {
            int k = queue.Dequeue();
            foreach (int m in level[k])
                if (fromRoom[m] > fromRoom[k] + 1) { fromRoom[m] = fromRoom[k] + 1; queue.Enqueue(m); }
        }
        var halls = new List<(List<Node>, int)>();
        var done = new bool[nodes.Count];
        double step = 2 * cell;
        foreach (var n in nodes.OrderBy(n => n.J).ThenBy(n => n.I).ThenBy(n => n.F))
        {
            if (done[n.Id] || !reach[n.Id] || n.Door || fromRoom[n.Id] <= PickupCoreDepth) continue;
            var part = new List<int>();
            done[n.Id] = true;
            queue.Enqueue(n.Id);
            while (queue.Count > 0)
            {
                int k = queue.Dequeue();
                part.Add(k);
                foreach (int m in level[k])
                    if (!done[m] && reach[m] && !nodes[m].Door && fromRoom[m] > PickupCoreDepth) { done[m] = true; queue.Enqueue(m); }
            }
            var members = new HashSet<int>(part);
            int start = part[0], far = 0;
            for (int sweep = 0; sweep < 2; sweep++)
            {
                var dist = new Dictionary<int, int> { [start] = 0 };
                queue.Enqueue(start);
                while (queue.Count > 0)
                {
                    int k = queue.Dequeue();
                    foreach (int m in level[k])
                        if (members.Contains(m) && !dist.ContainsKey(m)) { dist[m] = dist[k] + 1; queue.Enqueue(m); }
                }
                var best = dist.OrderByDescending(d => d.Value).First();
                start = best.Key; far = best.Value;
            }
            double length = far * step;
            if (length >= HallMinLength)
                halls.Add((part.Select(k => nodes[k]).ToList(), Math.Max(1, (int)Math.Round(length / HallUnitLength))));
        }
        return halls;
    }

    // Places a unit's groups on free spots from `order`. Spots already used (pickups) are in `spots`. A crowded room or
    // narrow hallway first loses the usual spacing, then any spacing, so a rolled item is never dropped for lack of room.
    static int lootUnplaced;
    static void PlaceLoot(StringBuilder map, IEnumerable<Node> order, List<(double x, double y, double z)> spots, List<(bool cache, List<(int type, int arg)> things)> groups)
    {
        int g = 0;
        foreach (double spacing in new[] { PickupSpacing, 2.0 * cell, 0 })
        foreach (var n in order)
        {
            if (g >= groups.Count) break;
            double x = minX + (n.I + 0.5) * cell, y = minY + (n.J + 0.5) * cell;
            if (spacing > 0 && spots.Any(s => (s.x - x) * (s.x - x) + (s.y - y) * (s.y - y) < spacing * spacing && Math.Abs(s.z - n.F) < ActorHeight)) continue;
            var spans = grid[Index(n.I, n.J)];
            var span = spans.FirstOrDefault(s => s.F == n.F && s.C - s.F >= ActorHeight);
            if (span == null || span.Door >= 0 || (span.Water != NoWater && (span.Water == WaterToCeiling || span.Water > span.F))) continue;
            var (cache, group) = groups[g++];
            if (cache) lootPlaced["Cache"] = lootPlaced.GetValueOrDefault("Cache") + 1;
            for (int k = 0; k < group.Count; k++)
            {
                // A cache's things sit side by side, a quarter cell apart around the spot.
                double ox = k == 0 ? 0 : (k % 2 == 1 ? 1 : -1) * cell * 0.5, oy = k < 3 ? 0 : (k % 2 == 1 ? 1 : -1) * cell * 0.5;
                if (k >= 3) ox = 0;
                map.Append(LootThing(x + ox, y + oy, ThingFloor(x + ox, y + oy, span.F, spans[0].F), group[k].type, group[k].arg));
                CountLoot(group[k].type, group[k].arg);
            }
            spots.Add((x, y, n.F));
        }
        lootUnplaced += groups.Count - g;
    }

    static void ReportLoot()
    {
        Console.WriteLine($"loot: {lootRoomUnits} room units, {lootHallUnits} hallway units in {lootHallPatches} hallways; lean {LootFamilies[lootFamily]} "
            + $"{lootFamilyStrength.ToString("F2", CultureInfo.InvariantCulture)}, packs {LootItems[lootFavoredItem[LootKind.ModBasic]].drla}/{LootItems[lootFavoredItem[LootKind.ModExotic]].drla} "
            + $"{lootPackStrength.ToString("F2", CultureInfo.InvariantCulture)}, powerup {PickupPowerups[lootPowerup].name} {lootPowerupStrength.ToString("F2", CultureInfo.InvariantCulture)}, armory {(lootArmory ? "yes" : "no")}, unplaced groups {lootUnplaced}");
        Console.WriteLine("loot placed: " + string.Join(" ", lootPlaced.Select(p => $"{p.Key.Replace(" ", "_")}={p.Value}")));
        Console.WriteLine("loot expected: " + string.Join(" ", lootExpected.Select(p => $"{p.Key.Replace(" ", "_")}={p.Value.ToString("F4", CultureInfo.InvariantCulture)}")));
    }
}
