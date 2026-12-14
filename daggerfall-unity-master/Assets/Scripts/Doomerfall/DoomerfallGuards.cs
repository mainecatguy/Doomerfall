// Doomerfall: Daggerfall's side of city guards. Runs only in a bridge session.
//
// Daggerfall still spawns its guards as usual. PlayerEntity.SpawnCityGuard reports each one through Spawned. This
// makes that copy inert (no motor, senses, or attack, on top of the bridge's DisableAI) and tells Doom, which runs a
// hostile bot in its place. Guards spawned in one frame are one group. When Doom reports a guard's bot dead, its
// Daggerfall copy is removed. A guard id is tag (3 bits, value 4) | spawn serial (61).
// Outdoors, guards go to Doom in Daggerfall world units. Guards that did not come through Spawned (a FoeSpawner's, when
// no townsperson was near to turn into one, or ones restored from a save older than the guard list) are found by a scan
// of the active city watch while outdoors. A save lists each living guard's copy (WriteLedger); after a load the
// restored copy is joined to the same id again (OnLoaded), and Doom brings back the bot from its own half of the save. Daggerfall keeps its outdoor copies while Doom is on another map, as Daggerfall Unity keeps them while
// the player is inside: Doom asks for them again on each outdoor map (OnRequest) and reports where each one stood when
// it left (OnPlace), so it comes back there. Copies Daggerfall destroys (the location unloads) are forgotten.

using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using System.Collections.Generic;
using System.IO;
using System.Text;
using DaggerfallWorkshop.Game.Serialization;
using DaggerfallWorkshop.Game.Utility;
using DaggerfallWorkshop.Utility;
using FullSerializer;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallGuards : MonoBehaviour
    {
        const float DoomPerDaggerfall = 0.75f;

        /// <summary>Set only in a bridge session. PlayerEntity calls it for each guard it spawns.</summary>
        public static System.Action<GameObject> Spawned;

        DoomerfallBridge bridge;
        DoomerfallPositionSync sync;
        readonly List<GameObject> pending = new List<GameObject>();
        readonly Dictionary<ulong, GameObject> copies = new Dictionary<ulong, GameObject>();
        readonly Dictionary<ulong, int> corpses = new Dictionary<ulong, int>(); // EnemyDeath's corpse texture, taken at spawn
        // Outdoor copies: their world position (x east, z north; where Doom last had them) and their number in the location.
        readonly Dictionary<ulong, Vector2> outdoorWorld = new Dictionary<ulong, Vector2>();
        readonly Dictionary<ulong, ushort> outdoorNumber = new Dictionary<ulong, ushort>();
        readonly HashSet<GameObject> known = new HashSet<GameObject>();
        readonly List<ulong> scratch = new List<ulong>();
        const float ScanSeconds = 0.5f;
        float nextScan;
        bool resend;
        // Guard ids end up in saves (a kept corpse is keyed by its guard's id). An id comes from fixed inputs, never the
        // clock: the place, the game minute, and how many guards were called there that minute (LootSeed.IdForHere).
        // Doom's weapon roll for the guard follows from it, so the same guard at the same place and time is armed the same.
        // The minute's count restarts on load, so an id a live guard or a kept corpse already has (a guard killed before
        // a save, in the same place and minute) is skipped: the next count is taken until the id is free. Still fixed
        // inputs only: the place, the minute, and the corpses the save holds.
        internal DoomerfallTownspeople Townspeople;

        ulong NewGuardId()
        {
            while (true)
            {
                ulong id = ((ulong)Dfb.GUARD_TAG << 61) | LootSeed.IdForHere(LootSeed.GuardId, 0);
                GameObject live;
                if (!(copies.TryGetValue(id, out live) && live) && (Townspeople == null || !Townspeople.KeepsCorpse(id)))
                    return id;
                bridge.LogLine(string.Format("guards: id {0:x16} is taken by a live guard or a kept corpse; taking the next", id));
            }
        }
        // How many guards each building has called in this game. Doom seeds a guard's Luck drop roll from its building
        // and this running number, so a second call in the same building rolls new guards instead of repeating the first.
        // It is part of the game: saved in the bundle (WriteLedger), restored on load (ReadLedger), and emptied for a
        // new character or a plain Daggerfall save (ForgetWorld), so a reload reproduces the same rolls.
        const string LedgerFile = "DoomerfallGuards.json";

        [fsObject("v1")]
        public sealed class LedgerData
        {
            public Dictionary<string, int> calledIn = new Dictionary<string, int>();
            // The guards alive at the save, each with its Daggerfall copy's LoadID. Daggerfall restores the copies (as
            // enemies) and Doom its bots; OnLoaded joins them again under the same ids. Older saves have none.
            public List<KeptGuard> guards = new List<KeptGuard>();
        }

        // The ids as hex text: a guard id has its top bit set, which the serializer's Int64 cannot hold.
        public sealed class KeptGuard
        {
            public string id;
            public string loadID;
            public int corpse;
            public bool outdoor;
            public float worldX, worldZ;
            public ushort number;
        }

        LedgerData ledger = new LedgerData();
        List<KeptGuard> relink; // from the save being loaded, until its enemies are restored

        internal void Init(DoomerfallBridge owner, DoomerfallPositionSync positionSync)
        {
            bridge = owner;
            sync = positionSync;
            Spawned = OnSpawned;
            StartGameBehaviour.OnStartGame += OnStartGame;
            SaveLoadManager.OnLoad += OnLoaded;
        }

        void OnDestroy()
        {
            Spawned = null;
            StartGameBehaviour.OnStartGame -= OnStartGame;
            SaveLoadManager.OnLoad -= OnLoaded;
        }

        // A new character's buildings have called no guards. A loaded game replaces the ledger in ReadLedger.
        void OnStartGame(object sender, System.EventArgs e)
        {
            if (SaveLoadManager.Instance != null && SaveLoadManager.Instance.LoadInProgress)
                return;
            ForgetWorld();
        }

        internal void ForgetWorld()
        {
            ledger = new LedgerData();
            relink = null;
        }

        internal void WriteLedger(string folder)
        {
            ledger.guards = new List<KeptGuard>();
            foreach (KeyValuePair<ulong, GameObject> c in copies)
            {
                DaggerfallEnemy enemy = c.Value ? c.Value.GetComponent<DaggerfallEnemy>() : null;
                if (!enemy)
                    continue;
                KeptGuard kept = new KeptGuard { id = c.Key.ToString("x16"), loadID = enemy.LoadID.ToString("x16") };
                corpses.TryGetValue(c.Key, out kept.corpse);
                Vector2 world;
                kept.outdoor = outdoorWorld.TryGetValue(c.Key, out world);
                kept.worldX = world.x;
                kept.worldZ = world.y;
                outdoorNumber.TryGetValue(c.Key, out kept.number);
                ledger.guards.Add(kept);
            }
            File.WriteAllText(Path.Combine(folder, LedgerFile), SaveLoadManager.Serialize(typeof(LedgerData), ledger, false), new UTF8Encoding(false));
            bridge.LogLine("guards: saved " + ledger.guards.Count + " living guards' copies");
        }

        // Daggerfall has restored the save's enemies: each kept guard's copy is found by its LoadID and joined to its id
        // again, inert, so it is neither sent to Doom as a new guard nor left to act on its own. Doom restores the bots.
        void OnLoaded(SaveData_v1 data)
        {
            List<KeptGuard> kept = relink;
            relink = null;
            if (kept == null)
                return;
            copies.Clear();
            corpses.Clear();
            outdoorWorld.Clear();
            outdoorNumber.Clear();
            pending.Clear();
            known.Clear();
            int joined = 0;
            // A restored enemy registers its LoadID with the state manager only in its Start, a frame after OnLoad, so
            // the copies are found among the enemies themselves (RestoreEnemyData sets each LoadID as it creates it).
            Dictionary<ulong, DaggerfallEnemy> byLoadID = new Dictionary<ulong, DaggerfallEnemy>();
            foreach (DaggerfallEnemy e in FindObjectsOfType<DaggerfallEnemy>())
                byLoadID[e.LoadID] = e;
            foreach (KeptGuard k in kept)
            {
                ulong id, loadID;
                DaggerfallEnemy restored = null;
                if (ulong.TryParse(k.id, System.Globalization.NumberStyles.HexNumber, null, out id) &&
                    ulong.TryParse(k.loadID, System.Globalization.NumberStyles.HexNumber, null, out loadID))
                    byLoadID.TryGetValue(loadID, out restored);
                if (!restored)
                {
                    bridge.LogLine(string.Format("guards: kept {0} has no restored copy (LoadID {1})", k.id, k.loadID));
                    continue;
                }
                GameObject guard = restored.gameObject;
                copies[id] = guard;
                corpses[id] = k.corpse;
                known.Add(guard);
                MakeInert(guard);
                if (k.outdoor)
                {
                    outdoorWorld[id] = new Vector2(k.worldX, k.worldZ);
                    outdoorNumber[id] = k.number;
                }
                joined++;
            }
            bridge.LogLine("guards: joined " + joined + " of " + kept.Count + " kept guards to their restored copies");
        }

        // A save without the file comes from before guards were counted: no building has called any.
        internal void ReadLedger(string folder)
        {
            string path = Path.Combine(folder, LedgerFile);
            ledger = File.Exists(path) ? (LedgerData)SaveLoadManager.Deserialize(typeof(LedgerData), File.ReadAllText(path)) ?? new LedgerData() : new LedgerData();
            if (ledger.calledIn == null)
                ledger.calledIn = new Dictionary<string, int>();
            relink = ledger.guards ?? new List<KeptGuard>();
            bridge.LogLine("guards: ledger restored with " + ledger.calledIn.Count + " buildings");
        }

        void OnSpawned(GameObject guard)
        {
            if (!guard || !known.Add(guard))
                return;
            MakeInert(guard);
            pending.Add(guard);
        }

        // Doom is outdoors on a new map: every outdoor guard Daggerfall still has goes to it again.
        internal void OnRequest()
        {
            resend = true;
            nextScan = 0;
        }

        // Where Doom last had an outdoor guard, when it left that map.
        internal void OnPlace(ulong id, double worldX, double worldZ)
        {
            if (outdoorWorld.ContainsKey(id))
                outdoorWorld[id] = new Vector2((float)worldX, (float)worldZ);
        }

        // Active city watch that did not come through Spawned: a FoeSpawner's (PlayerEntity.SpawnCityGuards when no
        // townsperson is near), or ones a load restored.
        void ScanOutdoors()
        {
            foreach (DaggerfallEntityBehaviour behaviour in ActiveGameObjectDatabase.GetActiveEnemyBehaviours())
            {
                EnemyEntity enemy = behaviour.Entity as EnemyEntity;
                if (enemy != null && enemy.MobileEnemy.ID == (int)MobileTypes.Knight_CityWatch && behaviour.gameObject.activeInHierarchy)
                    OnSpawned(behaviour.gameObject);
            }
        }

        static Vector2 WorldOf(GameObject guard)
        {
            GameManager game = GameManager.Instance;
            Vector3 d = (guard.transform.position - game.PlayerObject.transform.position) / MeshReader.GlobalScale;
            return new Vector2(game.PlayerGPS.WorldX + d.x, game.PlayerGPS.WorldZ + d.z);
        }

        void SendOutdoor(ulong id, Vector2 world, int index, int count, ushort number)
        {
            DfbEvent e = default(DfbEvent);
            e.kind = Dfb.KIND_GUARD_SPAWN;
            e.tic = (uint)Time.frameCount;
            e.guardSpawn.id = id;
            e.guardSpawn.context = Dfb.WORLD_EXTERIOR;
            e.guardSpawn.target = -1;
            e.guardSpawn.x = world.x;
            e.guardSpawn.y = world.y;
            e.guardSpawn.mobileType = (ushort)MobileTypes.Knight_CityWatch;
            e.guardSpawn.index = (ushort)index;
            e.guardSpawn.count = (ushort)count;
            e.guardSpawn.number = number;
            bridge.Send(ref e);
            bridge.LogLine(string.Format("guards: sent outdoor {0:x16} ({1} of {2}, number {3}) at world {4:F0},{5:F0}", id, index + 1, count, number, world.x, world.y));
        }

        // Outdoors: forget destroyed copies, pick up unreported city watch, and after Doom's request send every copy again.
        void UpdateOutdoors()
        {
            if (Time.unscaledTime < nextScan)
                return;
            nextScan = Time.unscaledTime + ScanSeconds;
            scratch.Clear();
            foreach (KeyValuePair<ulong, GameObject> c in copies)
                if (!c.Value)
                    scratch.Add(c.Key);
            foreach (ulong id in scratch)
                Forget(id);
            known.RemoveWhere(g => !g);
            ScanOutdoors();
            if (!resend)
                return;
            resend = false;
            int index = 0;
            foreach (KeyValuePair<ulong, Vector2> c in outdoorWorld)
                SendOutdoor(c.Key, c.Value, index++, outdoorWorld.Count, outdoorNumber[c.Key]);
            if (index > 0)
                bridge.LogLine("guards: sent " + index + " outdoor guards again on Doom's request");
        }

        void Forget(ulong id)
        {
            copies.Remove(id);
            corpses.Remove(id);
            outdoorWorld.Remove(id);
            outdoorNumber.Remove(id);
        }

        internal static void MakeInert(GameObject guard)
        {
            EnemyMotor motor = guard.GetComponent<EnemyMotor>();
            if (motor) motor.enabled = false;
            EnemySenses senses = guard.GetComponent<EnemySenses>();
            if (senses) senses.enabled = false;
            EnemyAttack attack = guard.GetComponent<EnemyAttack>();
            if (attack) attack.enabled = false;
        }

        void LateUpdate()
        {
            if (!GameManager.HasInstance)
                return;
            GameManager game = GameManager.Instance;
            bool outdoors = game.IsReady && game.PlayerEnterExit && !game.PlayerEnterExit.IsPlayerInside && game.PlayerGPS && game.PlayerObject;
            if (outdoors && sync.InGame)
                UpdateOutdoors();
            if (pending.Count == 0)
                return;
            DfbUzState peer;
            bridge.ReadPeerState(out peer);
            if (outdoors)
            {
                if (peer.worldContext == Dfb.WORLD_EXTERIOR)
                    SendNewOutdoors(); // otherwise they wait until Doom is outdoors too
                return;
            }
            Transform space = peer.worldContext == Dfb.WORLD_INTERIOR && !outdoors ? sync.ItemSpace(ref peer) : null;
            if (!space)
            {
                bridge.LogLine(string.Format("guards: {0} spawned in context {1}, Daggerfall outdoors {2}; not relayed, Daggerfall's copies stay inert", pending.Count, peer.worldContext, outdoors));
                pending.Clear();
                return;
            }
            float units = DoomPerDaggerfall / MeshReader.GlobalScale;
            string building = "B" + game.PlayerGPS.CurrentMapID + ":" + game.PlayerEnterExit.BuildingDiscoveryData.buildingKey;
            int called;
            ledger.calledIn.TryGetValue(building, out called);
            for (int i = 0; i < pending.Count; i++)
            {
                GameObject guard = pending[i];
                if (!guard)
                    continue;
                ulong id = NewGuardId();
                copies[id] = guard;
                corpses[id] = CorpseTexture(guard);
                Vector3 local = space.InverseTransformPoint(guard.transform.position);
                DfbEvent e = default(DfbEvent);
                e.kind = Dfb.KIND_GUARD_SPAWN;
                e.tic = (uint)Time.frameCount;
                e.guardSpawn.id = id;
                e.guardSpawn.context = peer.worldContext;
                e.guardSpawn.target = peer.spaceTarget;
                e.guardSpawn.x = local.x * units;
                e.guardSpawn.y = local.z * units;
                e.guardSpawn.mobileType = (ushort)MobileTypes.Knight_CityWatch;
                e.guardSpawn.index = (ushort)i;
                e.guardSpawn.count = (ushort)pending.Count;
                e.guardSpawn.number = (ushort)called++;
                bridge.Send(ref e);
                bridge.LogLine(string.Format("guards: sent {0:x16} ({1} of {2}, number {7} in {8}) at doom {3:F1},{4:F1} target {5}, corpse texture {6}", id, i + 1, pending.Count, e.guardSpawn.x, e.guardSpawn.y, peer.spaceTarget, corpses[id], e.guardSpawn.number, building));
            }
            ledger.calledIn[building] = called;
            pending.Clear();
        }

        // Guards Daggerfall made outdoors this frame (or found by the scan), as one group. The running number counts the
        // guards called in this location, as a building's does indoors.
        void SendNewOutdoors()
        {
            string location = "L" + GameManager.Instance.PlayerGPS.CurrentMapID;
            int called;
            ledger.calledIn.TryGetValue(location, out called);
            int count = 0;
            foreach (GameObject guard in pending)
                if (guard)
                    count++;
            int index = 0;
            foreach (GameObject guard in pending)
            {
                if (!guard)
                    continue;
                ulong id = NewGuardId();
                copies[id] = guard;
                corpses[id] = CorpseTexture(guard);
                outdoorWorld[id] = WorldOf(guard);
                outdoorNumber[id] = (ushort)called++;
                SendOutdoor(id, outdoorWorld[id], index++, count, outdoorNumber[id]);
            }
            ledger.calledIn[location] = called;
            pending.Clear();
        }

        // The corpse texture of a guard's Daggerfall copy, as EnemyDeath picks it (from DaggerfallEnemy.MobileUnit). If the
        // copy has no unit, the city watch's own entry in EnemyBasics.
        static int CorpseTexture(GameObject guard)
        {
            DaggerfallEnemy enemy = guard.GetComponent<DaggerfallEnemy>();
            MobileUnit unit = enemy ? enemy.MobileUnit : null;
            MobileEnemy mobile = unit ? unit.Enemy : CityWatch();
            return mobile.Gender == MobileGender.Female && mobile.FemaleCorpseTexture != 0 ? mobile.FemaleCorpseTexture : mobile.CorpseTexture;
        }

        static MobileEnemy CityWatch()
        {
            foreach (MobileEnemy e in EnemyBasics.Enemies)
                if (e.ID == (int)MobileTypes.Knight_CityWatch)
                    return e;
            return default(MobileEnemy);
        }

        // The corpse image of that guard, taken from its Daggerfall copy when it was sent (kept through a save, OnLoaded).
        // A guard with no record lies as the city watch.
        internal void CorpseOf(ulong id, out int archive, out int record)
        {
            int texture;
            if (!corpses.TryGetValue(id, out texture))
            {
                MobileEnemy watch = CityWatch();
                texture = watch.CorpseTexture;
            }
            EnemyBasics.ReverseCorpseTexture(texture, out archive, out record);
        }

        internal void OnDeath(ulong id, bool byPlayer)
        {
            // Killing the city watch, as DaggerfallEntityBehaviour.HandleAttackFromSource ("Handle killing guards").
            if (byPlayer && GameManager.HasInstance)
            {
                PlayerEntity player = GameManager.Instance.PlayerEntity;
                player.TallyCrimeGuildRequirements(false, 1);
                player.CrimeCommitted = PlayerEntity.Crimes.Murder;
                bridge.LogLine(string.Format("guards: the player killed {0:x16}; crime {1}", id, player.CrimeCommitted));
            }
            GameObject guard;
            if (!copies.TryGetValue(id, out guard))
            {
                bridge.LogLine(string.Format("guards: death {0:x16} has no Daggerfall copy here", id));
                return;
            }
            Forget(id);
            if (guard)
                Destroy(guard);
            bridge.LogLine(string.Format("guards: death {0:x16}, removed Daggerfall's copy", id));
        }
    }
}
