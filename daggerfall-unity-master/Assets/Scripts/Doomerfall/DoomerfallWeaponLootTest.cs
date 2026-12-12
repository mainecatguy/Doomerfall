// Doomerfall test only (-dfweaponloottest <dir>): no Daggerfall weapon or shield reaches the player (DoomerfallWeaponLoot,
// goal weaponloot 01). Runs at the title screen with no Doom (TestSession stands in for a bridge session), for the DRLA
// and stock Doom gun sets, and writes <dir>/report.txt, which tools/weaponloot/run_weapon_loot.py checks:
//   sources  treasure piles (Daggerfall loot tables), corpses (DoomerfallDrops.RollEnemy, class enemies with equipment),
//            shop shelves (Daggerfall's classic delivery, and Doomerfall's lots with their estate, salvage and exception
//            weapons), house containers, quest rewards (GunFor on weapons, magic items, artifact weapons and shields),
//            guild magic items and the Create Item spell's weapons: each at fixed loot seeds, then again; the two runs
//            must give the same items. No Daggerfall weapon or shield may be left in any of them.
//   each     conversion keeps the material (a shield's plate material), the enchantments, an artifact's flag and name.
//   rarity   the tiers of the converted guns from uncapped sources match ShopLots.txt convert_tier_weights (within 3
//            percentage points, or 25% of the expected share for small tiers); shop conversions never exceed the
//            shop's quality.

using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using DaggerfallConnect;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallWeaponLootTest : MonoBehaviour
    {
        const int Seeds = 150;
        static readonly string[] LootKeys = { "K", "N", "M", "S", "U", "Q" };
        static readonly MobileTypes[] Enemies = { MobileTypes.Knight, MobileTypes.Warrior, MobileTypes.Barbarian, MobileTypes.Spellsword, MobileTypes.Orc, MobileTypes.OrcWarlord, MobileTypes.Rogue };
        static readonly DFLocation.BuildingTypes[] Shops = { DFLocation.BuildingTypes.WeaponSmith, DFLocation.BuildingTypes.Armorer, DFLocation.BuildingTypes.GeneralStore, DFLocation.BuildingTypes.PawnShop };

        string dir;
        readonly StringBuilder report = new StringBuilder();
        int pass, fail;
        // Per source: conversions seen, and tiers of uncapped non-artifact guns.
        readonly Dictionary<string, int> tierCounts = new Dictionary<string, int>();
        int cap = DoomerfallWeaponLoot.AnyShop, conversions, badConversions;
        string source = "";
        readonly List<string> bad = new List<string>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfweaponloottest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallWeaponLootTest");
            DontDestroyOnLoad(host);
            host.AddComponent<DoomerfallWeaponLootTest>().dir = args[at + 1];
        }

        IEnumerator Start()
        {
            float giveUp = Time.realtimeSinceStartup + 100;
            // The start-up scene changes to the game scene: wait until the player has been there for 3 s.
            float since = -1;
            while (Time.realtimeSinceStartup < giveUp && (since < 0 || Time.realtimeSinceStartup - since < 3))
            {
                since = Ready() ? (since < 0 ? Time.realtimeSinceStartup : since) : -1;
                yield return null;
            }
            Directory.CreateDirectory(dir);
            try
            {
                DoomerfallDoomItems.Register();
                DoomerfallWeaponLoot.TestSession = true;
                DoomerfallWeaponLoot.Observer = Seen;
                foreach (string set in new[] { "DRLA", "Doom" })
                {
                    DoomerfallShopLots.GunSet = set;
                    Line("set {0}: {1} guns", set, DoomerfallShopLots.Guns().Count);
                    tierCounts.Clear();
                    string first = RunAll(set), second = RunAll(set + " again");
                    Check(first == second, "set {0}: fixed seeds give the same items twice ({1} chars of item signature)", set, first.Length);
                    Rarity(set);
                }
                Control();
            }
            catch (Exception e)
            {
                Line("FAIL error {0}", e);
                fail++;
            }
            finally
            {
                DoomerfallWeaponLoot.TestSession = false;
                DoomerfallWeaponLoot.Observer = null;
            }
            Line("result: {0} pass, {1} fail", pass, fail);
            File.WriteAllText(Path.Combine(dir, "report.txt"), report.ToString());
            Application.Quit();
        }

        static bool Ready()
        {
            if (DaggerfallUnity.Instance == null || !DaggerfallUnity.Instance.IsReady || string.IsNullOrEmpty(DaggerfallUnity.Instance.Arena2Path)
                || Questing.QuestMachine.Instance == null || GameObject.FindGameObjectWithTag("Player") == null)
                return false;
            try { return GameManager.Instance.IsReady && GameManager.Instance.PlayerEntity != null; }
            catch (Exception) { return false; }
        }

        void Line(string format, params object[] args) { report.AppendFormat(format, args).Append('\n'); }

        void Check(bool ok, string format, params object[] args)
        {
            if (ok) pass++; else fail++;
            Line((ok ? "PASS " : "FAIL ") + format, args);
        }

        static PlayerEntity Player { get { return GameManager.Instance.PlayerEntity; } }

        // ---------------------------------------------------------------- conversions

        void Seen(DaggerfallUnityItem from, DaggerfallUnityItem made)
        {
            conversions++;
            DoomerfallDoomItem gun = made as DoomerfallDoomItem;
            if (gun == null)
            {
                if (!(made is DoomerfallAmmoItem && from.IsOfTemplate(ItemGroups.Weapons, (int)Weapons.Arrow) && made.stackCount == Mathf.Max(1, from.stackCount)))
                    Bad("{0}: {1} became {2}", source, from.LongName, made.LongName);
                return;
            }
            string tier = TierOf(gun);
            bool materialOk = gun.Material == DoomerfallWeaponLoot.MaterialOf(from);
            bool magicOk = !from.HasLegacyEnchantments || Real(gun.LegacyEnchantments) == Real(from.LegacyEnchantments);
            bool artifactOk = !from.IsArtifact || (gun.IsArtifact && gun.LongName == from.LongName && tier == TopTier());
            bool capOk = DoomerfallShopLots.RarityOf(tier) <= cap || from.IsArtifact;
            if (!gun.IsGun || !materialOk || !magicOk || !artifactOk || !capOk || gun.value < 1)
                Bad("{0}: {1} (material {2}, {3} enchantments{4}) became {5} tier {6} material {7} {8} enchantments value {9}; cap {10}",
                    source, from.LongName, DoomerfallWeaponLoot.MaterialOf(from), Real(from.LegacyEnchantments), from.IsArtifact ? ", artifact" : "",
                    gun.LongName, tier, gun.Material, Real(gun.LegacyEnchantments), gun.value, cap);
            if (cap == DoomerfallWeaponLoot.AnyShop && !from.IsArtifact)
            {
                int c;
                tierCounts.TryGetValue(tier, out c);
                tierCounts[tier] = c + 1;
            }
        }

        void Bad(string format, params object[] args)
        {
            badConversions++;
            if (bad.Count < 20)
                bad.Add(string.Format(format, args));
        }

        static int Real(DaggerfallConnect.FallExe.DaggerfallEnchantment[] magic)
        {
            int n = 0;
            if (magic != null)
                foreach (var e in magic)
                    if (e.type != DaggerfallConnect.FallExe.EnchantmentTypes.None)
                        n++;
            return n;
        }

        static string TierOf(DoomerfallDoomItem gun)
        {
            DoomerfallWeaponValues.Entry e = gun != null ? DoomerfallWeaponValues.Find(gun.DoomClass) : null;
            return e != null ? e.tier : "?";
        }

        static string TopTier()
        {
            List<DoomerfallWeaponValues.Entry> guns = DoomerfallShopLots.Guns();
            for (int t = DoomerfallShopLots.Tiers.Length - 1; t >= 0; t--)
                if (guns.Exists(g => g.tier == DoomerfallShopLots.Tiers[t]))
                    return DoomerfallShopLots.Tiers[t];
            return "none";
        }

        // ---------------------------------------------------------------- sources

        string RunAll(string label)
        {
            StringBuilder sig = new StringBuilder();
            Source(label, "piles", sig, Piles);
            Source(label, "corpses", sig, Corpses);
            Source(label, "shop shelves", sig, Shelves);
            Source(label, "shop lots", sig, Lots);
            Source(label, "houses", sig, Houses);
            Source(label, "quest rewards", sig, Quests);
            Source(label, "guild and spell", sig, GuildAndSpell);
            return sig.ToString();
        }

        void Source(string label, string name, StringBuilder sig, Func<StringBuilder, int> run)
        {
            source = label + " " + name;
            conversions = badConversions = 0;
            bad.Clear();
            int length = sig.Length, weapons = run(sig);
            Check(weapons == 0 && conversions > 0 && badConversions == 0,
                "{0}: {1} conversions, {2} Daggerfall weapons or shields left, {3} bad conversions, {4} chars of signature",
                source, conversions, weapons, badConversions, sig.Length - length);
            foreach (string b in bad)
                Line("  bad: {0}", b);
            cap = DoomerfallWeaponLoot.AnyShop;
        }

        // Daggerfall weapons and shields left in the items; signs each item into sig.
        static int Scan(ItemCollection items, StringBuilder sig)
        {
            int left = 0;
            for (int i = 0; i < items.Count; i++)
            {
                DaggerfallUnityItem item = items.GetItem(i);
                if (DoomerfallWeaponLoot.IsDaggerfallWeapon(item))
                    left++;
                sig.Append(item.LongName).Append('/').Append(item.value).Append('/').Append(item.nativeMaterialValue).Append(';');
            }
            sig.Append('|');
            return left;
        }

        int Piles(StringBuilder sig)
        {
            int left = 0;
            foreach (int level in new[] { 1, 10, 20 })
                foreach (string key in LootKeys)
                    for (int s = 0; s < Seeds; s++)
                    {
                        ItemCollection items = new ItemCollection();
                        using (new WorldLevel.Scope(level))
                        using (new LootSeed.Scope(LootSeed.Of(8400, key, level, s)))
                            DaggerfallLoot.GenerateItems(key, items);
                        left += Scan(items, sig);
                    }
            return left;
        }

        int Corpses(StringBuilder sig)
        {
            int left = 0;
            foreach (int level in new[] { 1, 20 })
                foreach (MobileTypes type in Enemies)
                    for (int s = 1; s <= Seeds / 2; s++)
                        left += Scan(DoomerfallDrops.RollEnemy(type, level, null, LootSeed.Of(8401, null, (long)type, level, s)), sig);
            return left;
        }

        int Shelves(StringBuilder sig)
        {
            int left = 0;
            DaggerfallLoot shelf = new GameObject("Doomerfall weapon loot test shelf").AddComponent<DaggerfallLoot>();
            foreach (int quality in new[] { 20, 8 })
                foreach (DFLocation.BuildingTypes type in Shops)
                    for (int s = 0; s < Seeds / 3; s++)
                    {
                        cap = quality;
                        ItemCollection items = new ItemCollection();
                        PlayerGPS.DiscoveredBuilding building = new PlayerGPS.DiscoveredBuilding { buildingType = type, quality = quality, buildingKey = 7 + s };
                        using (new WorldLevel.Scope(15))
                        using (new LootSeed.Scope(LootSeed.Of(8402, null, (long)type, quality, s)))
                            shelf.AddShopDelivery(building, items);
                        left += Scan(items, sig);
                    }
            Destroy(shelf.gameObject);
            return left;
        }

        int Lots(StringBuilder sig)
        {
            int left = 0;
            DoomerfallShopLots.Place place = new DoomerfallShopLots.Place { region = "Daggerfall" };
            foreach (int quality in new[] { 20, 8 })
                foreach (DFLocation.BuildingTypes type in Shops)
                    for (int s = 0; s < Seeds / 3; s++)
                    {
                        cap = quality;
                        ItemCollection items = new ItemCollection();
                        PlayerGPS.DiscoveredBuilding building = new PlayerGPS.DiscoveredBuilding { buildingType = type, quality = quality, buildingKey = 7 + s };
                        List<DaggerfallUnityItem> classic = new List<DaggerfallUnityItem>();
                        using (new WorldLevel.Scope(15))
                        using (new LootSeed.Scope(LootSeed.Of(8403, null, (long)type, quality, s)))
                        {
                            for (int w = 0; w < 4; w++)
                                classic.Add(ItemBuilder.CreateRandomWeapon(15)); // a classic delivery with weapons in it
                            DoomerfallShopLots.Fill(items, building, classic, 40, 0, 1000 + s, 700 + s * 7, 15, place);
                        }
                        left += Scan(items, sig);
                    }
            return left;
        }

        int Houses(StringBuilder sig)
        {
            int left = 0;
            DaggerfallLoot container = new GameObject("Doomerfall weapon loot test container").AddComponent<DaggerfallLoot>();
            foreach (DFLocation.BuildingTypes type in new[] { DFLocation.BuildingTypes.House1, DFLocation.BuildingTypes.House2, DFLocation.BuildingTypes.House3, DFLocation.BuildingTypes.House4, DFLocation.BuildingTypes.Tavern })
                foreach (int model in new[] { 0, 3, 8, 12, 16 })
                    for (int s = 0; s < Seeds; s++)
                    {
                        container.TextureRecord = model;
                        PlayerGPS.DiscoveredBuilding building = new PlayerGPS.DiscoveredBuilding { buildingType = type, quality = 10, buildingKey = 3 };
                        using (new WorldLevel.Scope(12))
                        using (new LootSeed.Scope(LootSeed.Of(8404, null, (long)type, model, s)))
                            container.StockHouseContainer(building);
                        left += Scan(container.Items, sig);
                    }
            Destroy(container.gameObject);
            return left;
        }

        int Quests(StringBuilder sig)
        {
            int left = 0;
            List<DaggerfallUnityItem> made = new List<DaggerfallUnityItem>();
            for (int s = 0; s < Seeds; s++)
                using (new WorldLevel.Scope(1 + s % 20))
                using (new LootSeed.Scope(LootSeed.Of(8405, null, s)))
                {
                    made.Add(ItemBuilder.CreateRandomWeapon(1 + s % 20));
                    made.Add(ItemBuilder.CreateRandomMagicItem(1 + s % 20, Player.Gender, Player.Race));
                }
            for (int a = 0; a < Enum.GetValues(typeof(ArtifactsSubTypes)).Length - 1; a++)
            {
                DaggerfallUnityItem artifact;
                try { artifact = new DaggerfallUnityItem(ItemGroups.Artifacts, a); }
                catch (Exception) { continue; }
                if (artifact.ItemGroup == ItemGroups.Weapons || (artifact.ItemGroup == ItemGroups.Armor && artifact.IsShield))
                    made.Add(artifact);
            }
            ItemCollection items = new ItemCollection();
            int artifacts = 0;
            Dictionary<string, int> saved = new Dictionary<string, int>(tierCounts);
            for (int i = 0; i < made.Count; i++)
            {
                string note;
                if (made[i].IsArtifact) artifacts++;
                DaggerfallUnityItem gun = DoomerfallQuestRewards.GunFor("WLTEST01", "_item" + i + "_", made[i], made[i].IsArtifact, out note);
                if (gun != null)
                    Seen(made[i], gun);   // GunFor is the quest's own pick; checked the same way, but its tiers follow material
                items.AddItem(gun ?? made[i]);
                if (made[i].IsArtifact)
                    Line("  {0}: {1}", source, note);
            }
            // GunFor tiers follow material, not convert_tier_weights: take them back out of the rarity count.
            tierCounts.Clear();
            foreach (KeyValuePair<string, int> kv in saved)
                tierCounts[kv.Key] = kv.Value;
            Line("  {0}: {1} artifact weapons and shields", source, artifacts);
            // Arrows stay arrows in a quest (ammunition); everything else must be gone.
            for (int i = 0; i < items.Count; i++)
                if (DoomerfallWeaponLoot.IsDaggerfallWeapon(items.GetItem(i)) && !items.GetItem(i).IsOfTemplate(ItemGroups.Weapons, (int)Weapons.Arrow))
                    left++;
            Scan(items, sig);
            return left;
        }

        int GuildAndSpell(StringBuilder sig)
        {
            ItemCollection items = new ItemCollection();
            for (int s = 0; s < Seeds; s++)
                using (new LootSeed.Scope(LootSeed.Of(8406, null, s)))
                    items.AddItem(DoomerfallWeaponLoot.Convert(ItemBuilder.CreateRandomMagicItem(10, Player.Gender, Player.Race)));
            foreach (Weapons w in new[] { Weapons.Dagger, Weapons.Longsword, Weapons.Staff, Weapons.Short_Bow, Weapons.Arrow, Weapons.Battle_Axe })
                using (new LootSeed.Scope(LootSeed.Of(8407, null, (long)w)))
                    items.AddItem(DoomerfallWeaponLoot.Convert(ItemBuilder.CreateWeapon(w, WeaponMaterialTypes.Steel)));
            return Scan(items, sig);
        }

        // ---------------------------------------------------------------- rarity and control

        void Rarity(string set)
        {
            List<DoomerfallWeaponValues.Entry> guns = DoomerfallShopLots.Guns();
            float[] w = DoomerfallWeaponLoot.TierWeights();
            float total = 0, n = 0;
            for (int k = 0; k < w.Length; k++)
            {
                string tierName = DoomerfallShopLots.Tiers[k];
                if (!guns.Exists(g => g.tier == tierName))
                    w[k] = 0;
                total += w[k];
            }
            foreach (int c in tierCounts.Values)
                n += c;
            bool ok = n > 500;
            StringBuilder s = new StringBuilder();
            for (int k = 0; k < w.Length; k++)
            {
                int c;
                tierCounts.TryGetValue(DoomerfallShopLots.Tiers[k], out c);
                float want = w[k] / total, got = n > 0 ? c / n : 0;
                ok &= Mathf.Abs(got - want) <= Mathf.Max(0.03f, want * 0.25f);
                s.AppendFormat(" {0} {1} ({2:0.0}%, want {3:0.0}%)", DoomerfallShopLots.Tiers[k], c, got * 100, want * 100);
            }
            Check(ok, "rarity {0}: {1} uncapped conversions (both runs):{2}", set, n, s);
        }

        // Outside a bridge session nothing changes: plain Daggerfall Unity keeps its weapons.
        void Control()
        {
            DoomerfallWeaponLoot.TestSession = false;
            int weapons = 0, guns = 0;
            for (int s = 0; s < 40; s++)
            {
                ItemCollection items = new ItemCollection();
                using (new LootSeed.Scope(LootSeed.Of(8408, null, s)))
                    DaggerfallLoot.GenerateItems("N", items);
                for (int i = 0; i < items.Count; i++)
                {
                    if (items.GetItem(i) is DoomerfallDoomItem) guns++;
                    else if (items.GetItem(i).ItemGroup == ItemGroups.Weapons) weapons++;
                }
            }
            Check(guns == 0 && weapons > 0, "control (no bridge session): {0} Daggerfall weapons, {1} guns", weapons, guns);
        }
    }
}
