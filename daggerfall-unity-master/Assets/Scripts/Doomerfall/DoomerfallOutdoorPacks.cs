// Doomerfall: the outdoor random packs (the wilderness, and a town at night) as Doom mook packs. Runs only in a bridge
// session.
//
// Owner's rules (gamedesign/decisions/20261204-outdoor-packs-grid-wander-owner.md, 20261204-untouched-packs-location-
// game-time-owner.md, 20261205-outdoor-packs-same-day-and-night-owner.md, 20261205-town-packs-phase-at-dawn-owner.md):
// the world is a grid of cells (one exterior chunk each). A hash of the cell decides whether it is a pack's home and
// which enemy leads it, so a pack's kind (and, through Doom's planner, its members) can always be recomputed and nothing
// is stored for an untouched pack. Where a pack is at a game time is a function of the cell and the time alone:
//
//   spot = home cell's middle + herd wave of its block + its own small wave
//
// Cells are grouped in Block x Block herds sharing one large slow wave (up to about 25 cells from home); each pack adds a
// small wave of its own. Packs never expire. A pack is the same kind day and night (one table per climate made of
// Daggerfall's day and night wilderness lists, the list picked by the hash). A home on a town's ground is a town pack:
// out only at night, from the town table, no herd; at dawn Doom is told it left (it phases out) and the next night the
// same pack is sent again, so its dead are still dead and its hurt still hurt.
//
// Each pack whose spot is in the chunks Doom shows (Reach) is sent once with its spot of the moment; Doom plans it there
// and spawns the members that have no record. One that leaves a slightly larger area (or a town pack at dawn) is
// expired. Doom keeps hurt, moved and dead members as ordinary monster records (64-bit id, DoomerfallPlaceCodec), and
// reports after each showing, and at its last member's death, whether the pack has a living member (OnDoomReport). A
// pack coming within the 3x3 chunks around the player while the clock runs normally raises OnEncounter (ends a rest, as
// in Daggerfall), but only as a last step once Doom has said it has a living member; until Doom has said, it waits, and
// a pack Doom reports all dead never interrupts (owner, 2026-12-05: 20261205-pack-rest-interrupt-living-owner.md).

using System;
using System.Collections.Generic;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallConnect.Utility;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallOutdoorPacks : MonoBehaviour
    {
        const uint MaxCatchUpMinutes = 60;      // a longer jump (fast travel, jail) raises no encounter
        const int WildernessGenome = -2000000;  // the wilderness genome is per region: WildernessGenome - region index
        internal const int Cell = (int)Dfb.CHUNK_UNITS;   // one grid cell is one exterior chunk
        internal const long CellsX = 4000, CellsZ = 2000; // the map: 1000 x 500 pixels of 32768 units
        internal const int Block = 8;           // a herd is the packs of Block x Block cells
        internal const double PackChance = 0.1; // half the oldest placeholder system's 0.2 packs per chunk (owner: about half)
        // Wave speeds in Daggerfall units per game minute. A monster walks about 533 Daggerfall units a game minute; the
        // waves add to at most 0.65 of that per axis, about 0.4 on average (owner: about half a monster's walking speed).
        internal const double WalkSpeed = 80 / 0.75 / 12 * 60;
        internal const double HerdSpeed1 = 0.29 * WalkSpeed, HerdSpeed2 = 0.195 * WalkSpeed, PackSpeed = 0.16 * WalkSpeed;
        internal const double Herd1Min = 7, Herd1Max = 11, Herd2Min = 4, Herd2Max = 7;  // cells per axis: at most 18 (25 diagonally)
        internal const double PackMin = 0.5, PackMax = 1.5;                             // cells per axis
        const double HerdReach = (Herd1Max + Herd2Max) * Cell, PackReach = PackMax * Cell;
        const int Reach = 2;                    // chunks each way from the player's: Doom's exterior window (±2 chunks)
        const int KeepReach = Reach + 1;        // a sent pack is expired once it leaves these chunks
        const float PollSeconds = 1f;
        const ulong SaltHome = 0x484F4D45, SaltEnemy = 0x454E454D, SaltHerd = 0x48455244, SaltWave = 0x57415645;

        /// <summary>Test only (DoomerfallOutdoorPacksTest, -dfgridpacktest): when set, Query takes its packs from it.</summary>
        internal static Action<List<Pack>, bool> TestSource;

        internal struct Pack
        {
            internal long cx, cz;
            internal double wx, wz;
            internal bool town;
        }

        DoomerfallBridge bridge;
        DoomerfallPositionSync sync;
        DoomerfallMonsters monsters;
        uint lastMinute;
        bool haveMinute;
        float nextPoll;
        int epoch = -1;
        sealed class Listed { internal bool near; internal double wx, wz; }
        readonly Dictionary<ulong, Listed> listed = new Dictionary<ulong, Listed>();   // sent to Doom: whether near (3x3), the spot last sent
        const double ResendUnits = 256;   // a listed pack's spot is sent again once it wandered this far (Doom shows it there when it is next shown)
        readonly HashSet<ulong> seen = new HashSet<ulong>();
        readonly List<ulong> expire = new List<ulong>();
        readonly List<Pack> found = new List<Pack>();
        readonly Dictionary<ulong, bool> living = new Dictionary<ulong, bool>();   // Doom's last report: has a living member (this session)
        readonly HashSet<ulong> waiting = new HashSet<ulong>();   // came near before Doom reported: interrupts if Doom says living

        internal void Init(DoomerfallBridge owner, DoomerfallPositionSync positionSync, DoomerfallMonsters monsterLedger)
        {
            bridge = owner;
            sync = positionSync;
            monsters = monsterLedger;
        }

        void Update()
        {
            if (monsters.LoadCount != epoch)
            {
                // A load or new game: Doom forgot its list, and the session's reports of cleared packs no longer hold.
                epoch = monsters.LoadCount;
                listed.Clear();
                living.Clear();
                waiting.Clear();
            }
            if (sync.LoadRunning || !GameManager.HasInstance || !sync.InGame || GameManager.Instance.PlayerEntity == null)
            {
                haveMinute = false;
                return;
            }
            GameManager game = GameManager.Instance;
            DfbUzState peer;
            bridge.ReadPeerState(out peer);
            if (peer.worldContext != Dfb.WORLD_EXTERIOR || game.PlayerEnterExit.IsPlayerInside)
            {
                listed.Clear();     // Doom drops its outdoor list away from the exterior
                living.Clear();
                waiting.Clear();
                haveMinute = false;
                return;
            }
            // Daggerfall's gates: no encounters while swimming or on a ship.
            if (Time.unscaledTime < nextPoll || game.PlayerEnterExit.IsPlayerSwimming || game.TransportManager.IsOnShip())
                return;
            nextPoll = Time.unscaledTime + PollSeconds;
            uint now = DaggerfallUnity.Instance.WorldTime.DaggerfallDateTime.ToClassicDaggerfallTime();
            bool watching = haveMinute && now >= lastMinute && now - lastMinute <= MaxCatchUpMinutes;
            lastMinute = now;
            haveMinute = true;
            double minutes = DaggerfallUnity.Instance.WorldTime.DaggerfallDateTime.ToSeconds() / 60.0;
            uint timeOfDay = now % 1440;
            bool night = timeOfDay < 360 || timeOfDay > 1080;   // IntermittentEnemySpawn's night
            long pcx = (long)Math.Floor(game.PlayerGPS.WorldX / (double)Cell), pcz = (long)Math.Floor(game.PlayerGPS.WorldZ / (double)Cell);
            Query((pcx - KeepReach) * (double)Cell, (pcz - KeepReach) * (double)Cell,
                (pcx + KeepReach + 1) * (double)Cell, (pcz + KeepReach + 1) * (double)Cell, minutes, night, found);

            seen.Clear();
            bool encounter = false;
            foreach (Pack p in found)
            {
                ulong id;
                if (!DoomerfallMonsters.GridPackId(p.cx, p.cz, p.town, out id))
                    continue;
                long scx = (long)Math.Floor(p.wx / Cell), scz = (long)Math.Floor(p.wz / Cell);
                bool near = Math.Abs(scx - pcx) <= 1 && Math.Abs(scz - pcz) <= 1;
                Listed entry;
                bool wasNear;
                if (!listed.TryGetValue(id, out entry))
                {
                    if (Math.Abs(scx - pcx) > Reach || Math.Abs(scz - pcz) > Reach)
                        continue;
                    MobileTypes enemy = EnemyOf(p.cx, p.cz, p.town);
                    if (enemy == MobileTypes.None)
                        continue;
                    monsters.SendGridPack(id, enemy, PlaceAt((p.cx + 0.5) * Cell, (p.cz + 0.5) * Cell), p.wx, p.wz);
                    wasNear = false;    // listed straight into the 3x3: it comes near (after the living check below)
                    entry = new Listed { wx = p.wx, wz = p.wz };
                    listed[id] = entry;
                }
                else
                {
                    wasNear = entry.near;
                    if ((p.wx - entry.wx) * (p.wx - entry.wx) + (p.wz - entry.wz) * (p.wz - entry.wz) > ResendUnits * ResendUnits)
                    {
                        monsters.SendGridPack(id, EnemyOf(p.cx, p.cz, p.town), PlaceAt((p.cx + 0.5) * Cell, (p.cz + 0.5) * Cell), p.wx, p.wz);
                        entry.wx = p.wx;
                        entry.wz = p.wz;
                    }
                }
                seen.Add(id);
                entry.near = near;
                if (near && !wasNear && watching)
                {
                    bool alive;
                    if (!living.TryGetValue(id, out alive))
                    {
                        waiting.Add(id);
                        bridge.LogLine(string.Format("encounters: outdoor {0:x16} came near: waiting for Doom's living check", id));
                    }
                    else if (alive)
                    {
                        encounter = true;
                        bridge.LogLine(string.Format("encounters: outdoor {0:x16} came near, living: encounter (ends a rest)", id));
                    }
                    else
                        bridge.LogLine(string.Format("encounters: outdoor {0:x16} came near, all dead: no encounter", id));
                }
                else if (!near)
                    waiting.Remove(id);
            }
            expire.Clear();
            foreach (ulong id in listed.Keys)
                if (!seen.Contains(id))
                    expire.Add(id);
            foreach (ulong id in expire)
            {
                listed.Remove(id);
                living.Remove(id);  // when listed again, Doom shows it and says again
                waiting.Remove(id);
                monsters.ExpireGridPack(id);
            }
            if (encounter)
                game.RaiseOnEncounterEvent();
        }

        /// <summary>Doom reports whether a grid pack has a living member (after showing it, and at its last death). A pack
        /// that came near while waiting for this interrupts now if it is living, and never if it is all dead.</summary>
        internal void OnDoomReport(ulong leader, bool alive)
        {
            bool before;
            if (!living.TryGetValue(leader, out before) || before != alive)
                bridge.LogLine(string.Format("encounters: outdoor {0:x16} {1} (Doom)", leader, alive ? "has a living member" : "all dead"));
            living[leader] = alive;
            if (!waiting.Remove(leader) || !listed.ContainsKey(leader))
                return;
            bridge.LogLine(string.Format("encounters: outdoor {0:x16} living check: {1}", leader, alive ? "encounter (ends a rest)" : "all dead, no encounter"));
            if (alive && GameManager.HasInstance)
                GameManager.Instance.RaiseOnEncounterEvent();
        }

        static ulong Hash(long a, long b, ulong salt)
        {
            ulong h = Finish(0xCBF29CE484222325UL ^ salt);
            h = Finish(h ^ (ulong)a);
            return Finish(h ^ (ulong)b);
        }

        // splitmix64's finalizer: every input bit reaches every output bit.
        static ulong Finish(ulong z)
        {
            z += 0x9E3779B97F4A7C15UL;
            z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9UL;
            z = (z ^ (z >> 27)) * 0x94D049BB133111EBUL;
            return z ^ (z >> 31);
        }

        static double Unit(ulong h, int part)
        {
            return ((h >> (16 * part)) & 0xFFFF) / 65536.0;
        }

        // One wave: amplitude a (units) moving at speed v (units per game minute), phase from 0 to 1.
        static double Wave(double a, double v, double phase, double minutes)
        {
            return a * Math.Sin(minutes * v / a + phase * 2 * Math.PI);
        }

        /// <summary>The herd offset of a block at a game time, in Daggerfall units.</summary>
        internal static void Herd(long bx, long bz, double minutes, out double hx, out double hz)
        {
            ulong a = Hash(bx, bz, SaltHerd), p = Hash(bx, bz, SaltHerd + 1);
            hx = Wave((Herd1Min + Unit(a, 0) * (Herd1Max - Herd1Min)) * Cell, HerdSpeed1, Unit(p, 0), minutes)
                + Wave((Herd2Min + Unit(a, 1) * (Herd2Max - Herd2Min)) * Cell, HerdSpeed2, Unit(p, 1), minutes);
            hz = Wave((Herd1Min + Unit(a, 2) * (Herd1Max - Herd1Min)) * Cell, HerdSpeed1, Unit(p, 2), minutes)
                + Wave((Herd2Min + Unit(a, 3) * (Herd2Max - Herd2Min)) * Cell, HerdSpeed2, Unit(p, 3), minutes);
        }

        /// <summary>A pack's own small wave around its herd's place, in Daggerfall units.</summary>
        internal static void Own(long cx, long cz, double minutes, out double ox, out double oz)
        {
            ulong h = Hash(cx, cz, SaltWave);
            ox = Wave((PackMin + Unit(h, 0) * (PackMax - PackMin)) * Cell, PackSpeed, Unit(h, 1), minutes);
            oz = Wave((PackMin + Unit(h, 2) * (PackMax - PackMin)) * Cell, PackSpeed, Unit(h, 3), minutes);
        }

        const int NoHome = 0, WildHome = 1, TownHome = 2;

        /// <summary>Whether a cell is a pack's home (a hash below PackChance, on land), and a town's (its middle on a
        /// town's ground) or the wilderness's.</summary>
        internal static int Home(long cx, long cz)
        {
            if (cx < 0 || cz < 0 || cx >= CellsX || cz >= CellsZ)
                return NoHome;
            if ((Hash(cx, cz, SaltHome) >> 11) * (1.0 / (1UL << 53)) >= PackChance)
                return NoHome;
            int x = (int)((cx + 0.5) * Cell), z = (int)((cz + 0.5) * Cell);
            DFPosition pixel = MapsFile.WorldCoordToMapPixel(x, z);
            if (DaggerfallUnity.Instance.ContentReader.MapFileReader.GetClimateIndex(pixel.X, pixel.Y) == (int)MapsFile.Climates.Ocean)
                return NoHome;
            return DoomerfallAreaLevels.TownAt(x, z) > 0 ? TownHome : WildHome;
        }

        /// <summary>
        /// Every pack whose spot at this game time is in the box [x0, x1) x [z0, z1) (Daggerfall world units). For each
        /// herd block that could reach the box, the box is moved back by the herd's offset and only the block's cells
        /// that could fall in it are looked at. Town packs (night only) wander only their own small wave.
        /// </summary>
        internal static void Query(double x0, double z0, double x1, double z1, double minutes, bool night, List<Pack> into)
        {
            into.Clear();
            if (TestSource != null) { TestSource(into, night); return; }
            if (night)
                for (long cz = Math.Max(0, (long)Math.Floor((z0 - PackReach) / Cell)); cz <= (long)Math.Floor((z1 + PackReach) / Cell); cz++)
                    for (long cx = Math.Max(0, (long)Math.Floor((x0 - PackReach) / Cell)); cx <= (long)Math.Floor((x1 + PackReach) / Cell); cx++)
                    {
                        if (Home(cx, cz) != TownHome)
                            continue;
                        double ox, oz;
                        Own(cx, cz, minutes, out ox, out oz);
                        double tx = (cx + 0.5) * Cell + ox, tz = (cz + 0.5) * Cell + oz;
                        if (tx >= x0 && tx < x1 && tz >= z0 && tz < z1)
                            into.Add(new Pack { cx = cx, cz = cz, wx = tx, wz = tz, town = true });
                    }
            double blockUnits = (double)Block * Cell, margin = HerdReach + PackReach;
            long bx0 = (long)Math.Floor((x0 - margin) / blockUnits), bx1 = (long)Math.Floor((x1 + margin) / blockUnits);
            long bz0 = (long)Math.Floor((z0 - margin) / blockUnits), bz1 = (long)Math.Floor((z1 + margin) / blockUnits);
            for (long bz = Math.Max(0, bz0); bz <= bz1; bz++)
                for (long bx = Math.Max(0, bx0); bx <= bx1; bx++)
                {
                    double hx, hz;
                    Herd(bx, bz, minutes, out hx, out hz);
                    long cx0 = Math.Max(bx * Block, (long)Math.Floor((x0 - hx - PackReach) / Cell - 0.5));
                    long cx1 = Math.Min(bx * Block + Block - 1, (long)Math.Floor((x1 - hx + PackReach) / Cell - 0.5) + 1);
                    long cz0 = Math.Max(bz * Block, (long)Math.Floor((z0 - hz - PackReach) / Cell - 0.5));
                    long cz1 = Math.Min(bz * Block + Block - 1, (long)Math.Floor((z1 - hz + PackReach) / Cell - 0.5) + 1);
                    for (long cz = cz0; cz <= cz1; cz++)
                        for (long cx = cx0; cx <= cx1; cx++)
                        {
                            if (Home(cx, cz) != WildHome)
                                continue;
                            double ox, oz;
                            Own(cx, cz, minutes, out ox, out oz);
                            double wx = (cx + 0.5) * Cell + hx + ox, wz = (cz + 0.5) * Cell + hz + oz;
                            // By day no pack is on a town's ground ("We can't have packs during the day in towns").
                            if (wx >= x0 && wx < x1 && wz >= z0 && wz < z1 && wx >= 0 && wz >= 0 && wx < CellsX * Cell && wz < CellsZ * Cell
                                && (night || DoomerfallAreaLevels.TownAt((int)wx, (int)wz) <= 0))
                                into.Add(new Pack { cx = cx, cz = cz, wx = wx, wz = wz });
                        }
                }
        }

        /// <summary>
        /// The enemy leading a cell's pack, at the home's area level, with Unity's generator seeded from the hash and then
        /// restored. A town pack: the town's (night) table. A wilderness pack: the climate's day and night lists, half each,
        /// the list picked by a hash bit. A function of the cell alone, so the same by day and by night.
        /// </summary>
        internal static MobileTypes EnemyOf(long cx, long cz, bool town)
        {
            double wx = (cx + 0.5) * Cell, wz = (cz + 0.5) * Cell;
            DFPosition pixel = MapsFile.WorldCoordToMapPixel((int)wx, (int)wz);
            int climate = DaggerfallUnity.Instance.ContentReader.MapFileReader.GetClimateIndex(pixel.X, pixel.Y);
            ulong h = Hash(cx, cz, SaltEnemy);
            int table = RandomEncounters.OutdoorEncounterTableIndex(climate, town, !town && (h & 1) != 0);
            if (table < 0)
                return MobileTypes.None;
            UnityEngine.Random.State saved = UnityEngine.Random.state;
            UnityEngine.Random.InitState((int)(h >> 32));
            MobileTypes enemy = RandomEncounters.ChooseEnemyFromTable(table, PlaceAt(wx, wz).areaLevel);
            UnityEngine.Random.state = saved;
            return enemy;
        }

        /// <summary>
        /// The facts a grid pack is planned with, from its home cell's middle, so the pack is the same whenever and
        /// wherever it is sent. On a town's ground the town's facts and level; anywhere else the region's wilderness and
        /// the terrain level.
        /// </summary>
        internal static DoomerfallMonsters.QuestAmbush PlaceAt(double wx, double wz)
        {
            DaggerfallUnity dfu = DaggerfallUnity.Instance;
            DFPosition pixel = MapsFile.WorldCoordToMapPixel((int)wx, (int)wz);
            int politic = dfu.ContentReader.MapFileReader.GetPoliticIndex(pixel.X, pixel.Y);
            int region = politic == 64 ? 31 : politic - 128;
            DoomerfallMonsters.QuestAmbush a = new DoomerfallMonsters.QuestAmbush
            {
                outdoor = true,
                pixelX = pixel.X,
                pixelY = pixel.Y,
                region = region,
                regionName = politic >= 128 ? dfu.ContentReader.MapFileReader.GetRegionName(region) ?? string.Empty : string.Empty,
            };
            int town = DoomerfallAreaLevels.TownAt((int)wx, (int)wz);
            ContentReader.MapSummary summary;
            DFLocation location;
            if (town > 0 && dfu.ContentReader.HasLocation(pixel.X, pixel.Y, out summary)
                && dfu.ContentReader.GetLocation(summary.RegionIndex, summary.MapIndex, out location))
            {
                a.mapId = location.MapTableData.MapId;
                a.genome = -1 - location.MapTableData.MapId;
                a.locationId = (int)location.Exterior.RecordElement.Header.LocationId;
                a.placeName = location.Name ?? string.Empty;
                a.place = "Town";
                a.areaLevel = town;
            }
            else
            {
                a.mapId = -1;
                a.genome = WildernessGenome - a.region;
                a.placeName = "Wilderness";
                a.place = "Wilderness";
                a.areaLevel = Mathf.Max(1, DoomerfallAreaLevels.ForMapPixel(pixel.X, pixel.Y));
            }
            if (DoomerfallDrops.TestAreaLevel() >= 0)
                a.areaLevel = DoomerfallDrops.TestAreaLevel();   // the -dfarealevel N test override, as DoomerfallDrops.AreaLevel
            return a;
        }

        /// <summary>
        /// The facts an outdoor quest ambush is planned with, where the player stands now. A town (inside its location
        /// rectangle) uses the facts its buildings use; the wilderness its region. The area level is the danger here.
        /// </summary>
        internal static DoomerfallMonsters.QuestAmbush Place()
        {
            PlayerGPS gps = GameManager.Instance.PlayerGPS;
            DFPosition pixel = gps.CurrentMapPixel;
            DoomerfallMonsters.QuestAmbush a = new DoomerfallMonsters.QuestAmbush
            {
                outdoor = true,
                pixelX = pixel.X,
                pixelY = pixel.Y,
                region = gps.CurrentRegionIndex,
                regionName = gps.CurrentRegionName ?? string.Empty,
                areaLevel = Mathf.Max(1, DoomerfallAreaLevels.ForCurrentDanger()),
            };
            if (gps.IsPlayerInLocationRect && gps.HasCurrentLocation)
            {
                DFLocation location = gps.CurrentLocation;
                a.mapId = location.MapTableData.MapId;
                a.genome = -1 - location.MapTableData.MapId;
                a.locationId = (int)location.Exterior.RecordElement.Header.LocationId;
                a.placeName = location.Name ?? string.Empty;
                a.place = "Town";
            }
            else
            {
                a.mapId = -1;
                a.genome = WildernessGenome - a.region;
                a.locationId = 0;
                a.placeName = "Wilderness";
                a.place = "Wilderness";
            }
            return a;
        }
    }
}
