// Doomerfall test only (-dflootseedtest <log>), run by tools/loot_seeds/loot_seeds.py. Once Daggerfall is in a game,
// sets the clock to 10:00 of the start day and rolls, through the live code paths, everything that used to reach
// LootTables' per-object fallback seed: a pack of three city watch (CreateFoeGameObjects, as guards, quest foes and
// encounters), a single orc (CreateEnemy), and a house container. Logs a signature of the loot. Then saves, rolls again
// an hour later (must differ), loads, sets the clock back to 10:00 and rolls again (must match). The runner compares the
// first signature across two fresh runs. Also checks that none of these paths reached the fallback, and that a
// deliberate unscoped roll does reach it, is counted, and gives the same result at the same place and minute.

using System;
using System.Collections;
using System.IO;
using System.Text;
using DaggerfallConnect;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.Serialization;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallLootSeedTest : MonoBehaviour
    {
        const string SaveName = "LootSeedTest";
        string path;

        internal static void Attach(DoomerfallBridge owner)
        {
            string[] args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, "-dflootseedtest");
            if (i >= 0 && i + 1 < args.Length)
                owner.gameObject.AddComponent<DoomerfallLootSeedTest>().path = args[i + 1];
        }

        void Log(string s) { File.AppendAllText(path, s + "\n"); }

        static bool Ready
        {
            get
            {
                return GameManager.HasInstance && GameManager.Instance.PlayerEntity != null && GameManager.Instance.PlayerGPS != null
                    && GameManager.Instance.PlayerObject != null && !string.IsNullOrEmpty(GameManager.Instance.PlayerEntity.Name)
                    && !GameManager.Instance.SaveLoadManager.LoadInProgress && !GameManager.Instance.PlayerEnterExit.IsRespawning;
            }
        }

        IEnumerator Start()
        {
            Log("LSATTACHED");
            float giveUp = Time.realtimeSinceStartup + 150f;
            while ((!Ready || Time.frameCount < 600) && Time.realtimeSinceStartup < giveUp)
                yield return null;
            if (!Ready)
            {
                Log("LSFAIL never ready: state " + (GameManager.HasInstance ? GameManager.Instance.StateManager.CurrentState.ToString() : "no game manager"));
                Log("LSDONE");
                yield break;
            }
            yield return new WaitForSecondsRealtime(3f);
            try { Phase1(); }
            catch (Exception e) { Log("LSFAIL exception " + e); Log("LSDONE"); yield break; }
            yield return new WaitForSecondsRealtime(3f);
            SaveLoadManager saves = GameManager.Instance.SaveLoadManager;
            saves.Load(GameManager.Instance.PlayerEntity.Name, SaveName);
            yield return null;
            while (saves.LoadInProgress || !Ready)
                yield return null;
            yield return new WaitForSecondsRealtime(3f);
            try { Phase2(); }
            catch (Exception e) { Log("LSFAIL exception " + e); }
            Log("LSDONE");
        }

        ulong t0;
        string first, later;

        void Phase1()
        {
            WorldTime time = DaggerfallUnity.Instance.WorldTime;
            ulong now = time.Now.ToSeconds();
            t0 = now - now % (24 * 3600) + 10 * 3600;
            time.Now.FromSeconds(t0);
            Log(string.Format("LSPLACE map {0} pixel {1},{2} start {3} t0 {4} player {5}", GameManager.Instance.PlayerGPS.CurrentMapID,
                GameManager.Instance.PlayerGPS.CurrentMapPixel.X, GameManager.Instance.PlayerGPS.CurrentMapPixel.Y, now, t0, GameManager.Instance.PlayerEntity.Name));
            int before = LootSeed.UnscopedRolls;
            first = Signature();
            Log(string.Format("LSSIG first {0:x8} {1}", Hash(first), first));
            Log(string.Format("{0} live paths reached the fallback {1} times", LootSeed.UnscopedRolls == before ? "PASS" : "FAIL", LootSeed.UnscopedRolls - before));

            GameManager.Instance.SaveLoadManager.Save(GameManager.Instance.PlayerEntity.Name, SaveName);
            Log("LSSAVED");

            time.Now.FromSeconds(t0 + 3600);
            later = Signature();
            Log(string.Format("LSSIG later {0:x8} {1}", Hash(later), later));
            Log(string.Format("{0} an hour later the rolls differ", later != first ? "PASS" : "FAIL"));

            // A deliberate roll with no scope: counted, logged, and fixed by place and minute. Repeated after the load.
            unscoped = Unscoped();
            Log("LSSIG unscoped " + unscoped);
        }

        string unscoped;

        string Unscoped()
        {
            int c = LootSeed.UnscopedRolls;
            DaggerfallUnity.Instance.WorldTime.Now.FromSeconds(t0 + 7200);
            string a = Items(LootTables.GenerateRandomLoot(LootTables.GetMatrix("O"), GameManager.Instance.PlayerEntity));
            Log(string.Format("{0} a deliberate unscoped roll is counted ({1})", LootSeed.UnscopedRolls - c == 1 ? "PASS" : "FAIL", LootSeed.UnscopedRolls - c));
            return a;
        }

        void Phase2()
        {
            DaggerfallUnity.Instance.WorldTime.Now.FromSeconds(t0);
            string again = Signature();
            Log(string.Format("LSSIG loaded {0:x8} {1}", Hash(again), again));
            Log(string.Format("{0} after a save and load, the same place at the same time gives the same loot", again == first ? "PASS" : "FAIL"));
            string u = Unscoped();
            Log(string.Format("{0} after a save and load, an unscoped roll at the same place and minute repeats ({1} / {2})", u == unscoped ? "PASS" : "FAIL", unscoped, u));
        }

        static string Signature()
        {
            StringBuilder sig = new StringBuilder();
            Vector3 at = GameManager.Instance.PlayerObject.transform.position + Vector3.up * 1000f;
            foreach (GameObject go in GameObjectHelper.CreateFoeGameObjects(at, MobileTypes.Knight_CityWatch, 3))
                sig.Append("watch[").Append(Enemy(go)).Append("] ");
            // Guard ids (DoomerfallGuards): fixed by place, minute and call order, so a pack of three differs inside itself.
            ulong g0 = LootSeed.IdForHere(LootSeed.GuardId, 0), g1 = LootSeed.IdForHere(LootSeed.GuardId, 0), g2 = LootSeed.IdForHere(LootSeed.GuardId, 0);
            sig.Append("guardIds[").Append(g0.ToString("x16")).Append(' ').Append(g1.ToString("x16")).Append(' ').Append(g2.ToString("x16")).Append("] ");
            if (g0 == g1 || g1 == g2 || g0 == g2)
                Debug.Log("LSFAIL guard ids repeat inside one pack");
            sig.Append("orc[").Append(Enemy(GameObjectHelper.CreateEnemy("Loot seed test orc", MobileTypes.Orc, at))).Append("] ");

            GameObject holder = new GameObject("Loot seed test container");
            holder.SetActive(false);
            DaggerfallLoot box = holder.AddComponent<DaggerfallLoot>();
            box.ContainerType = LootContainerTypes.HouseContainers;
            box.LoadID = 0x5EED;
            box.TextureRecord = 5;
            PlayerGPS.DiscoveredBuilding house = new PlayerGPS.DiscoveredBuilding { buildingType = DFLocation.BuildingTypes.House2, quality = 10 };
            // As PlayerActivate stocks it.
            using (new LootSeed.Scope(LootSeed.ForFurniture(LootSeed.HouseContainer, box.LoadID, DaggerfallLoot.CreateStockedDate(DaggerfallUnity.Instance.WorldTime.Now))))
                box.StockHouseContainer(house);
            sig.Append("house[").Append(Items(box.Items)).Append(']');
            Destroy(holder);
            return sig.ToString();
        }

        static string Enemy(GameObject go)
        {
            DaggerfallEntityBehaviour behaviour = go.GetComponent<DaggerfallEntityBehaviour>();
            EnemyEntity enemy = behaviour != null ? behaviour.Entity as EnemyEntity : null;
            string text = enemy != null ? Items(enemy.Items) : "no entity";
            if (enemy != null)
                enemy.DetachFromGameEvents();
            Destroy(go);
            return text;
        }

        static string Items(ItemCollection items)
        {
            DaggerfallUnityItem[] all = new DaggerfallUnityItem[items.Count];
            for (int i = 0; i < items.Count; i++)
                all[i] = items.GetItem(i);
            return Items(all);
        }

        static string Items(DaggerfallUnityItem[] items)
        {
            StringBuilder s = new StringBuilder();
            foreach (DaggerfallUnityItem item in items)
                s.Append(item.ItemGroup).Append('.').Append(item.TemplateIndex).Append('.').Append(item.nativeMaterialValue).Append('x')
                    .Append(item.stackCount).Append('e').Append(item.LegacyEnchantments != null ? item.LegacyEnchantments.Length : 0).Append(',');
            return s.ToString();
        }

        static uint Hash(string s)
        {
            uint h = 2166136261;
            foreach (char c in s)
                h = (h ^ c) * 16777619;
            return h;
        }
    }
}
