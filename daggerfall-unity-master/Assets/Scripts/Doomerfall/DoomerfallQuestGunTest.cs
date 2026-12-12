// Doomerfall test only (-dfquestguntest <dir>): quest weapons become Doom guns (DoomerfallQuestRewards). Runs at the
// title screen with no Doom, for the DRLA and stock Doom gun sets in turn (as the starter pistol would set them), and
// writes <dir>/report.txt, which tools/quest_rewards/run_quest_guns.py checks:
//   matrix  every Daggerfall weapon kind in every material through GunFor: a gun of the material's tier (or the nearest
//           tier the set has), the weapon's material, the same gun when asked again; arrows kept.
//   quest   a test quest with the shipped quests' reward lines ("Item _reward_ weapon", "Item _magic_ magic_item",
//           an artifact, gold), parsed by Daggerfall's quest parser at several fixed seeds and area levels, each item
//           given by Daggerfall's own "give pc X silently" action. Each Daggerfall weapon must reach the inventory as a
//           gun of its material's tier, still linked to the quest; other items unchanged; the artifact a legendary gun
//           that is still the artifact (weaponloot 01). The same
//           quest with a copy of the same Daggerfall weapon must give the same gun, and a quest save round trip must
//           keep the gun.
//   control the same quest with the hook off (plain Daggerfall Unity) gives Daggerfall weapons.

using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.Questing;
using DaggerfallWorkshop.Game.Questing.Actions;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallQuestGunTest : MonoBehaviour
    {
        static readonly string[] Source =
        {
            "Quest: QGTEST01",
            "DisplayName: Quest gun test",
            "QRC:",
            "",
            "QBN:",
            "Item _reward_ weapon",
            "Item _magic_ magic_item",
            "Item _art_ artifact Mehrunes_Razor",
            "Item _gold_ gold",
        };
        static readonly string[] Symbols = { "_reward_", "_magic_", "_art_", "_gold_" };
        const int Seeds = 40;

        string dir;
        readonly StringBuilder report = new StringBuilder();
        int pass, fail;
        readonly Dictionary<string, DaggerfallUnityItem> before = new Dictionary<string, DaggerfallUnityItem>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfquestguntest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallQuestGunTest");
            DontDestroyOnLoad(host);
            host.AddComponent<DoomerfallQuestGunTest>().dir = args[at + 1];
        }

        IEnumerator Start()
        {
            // The start-up scene has no player; wait for the game scene's.
            float giveUp = Time.realtimeSinceStartup + 100;
            while (!Ready() && Time.realtimeSinceStartup < giveUp)
                yield return null;
            yield return null;
            Directory.CreateDirectory(dir);
            try
            {
                DoomerfallDoomItems.Register();
                foreach (string set in new[] { "DRLA", "Doom" })
                {
                    DoomerfallShopLots.GunSet = set;
                    Line("set {0}: {1} guns", set, DoomerfallShopLots.Guns().Count);
                    Matrix(set);
                    Quests(set);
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
                DoomerfallQuestRewards.Swap = null;
            }
            Line("result: {0} pass, {1} fail", pass, fail);
            File.WriteAllText(Path.Combine(dir, "report.txt"), report.ToString());
            Application.Quit();
        }

        static bool Ready()
        {
            if (DaggerfallUnity.Instance == null || !DaggerfallUnity.Instance.IsReady || string.IsNullOrEmpty(DaggerfallUnity.Instance.Arena2Path)
                || QuestMachine.Instance == null || GameObject.FindGameObjectWithTag("Player") == null)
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

        static string TierOf(DoomerfallDoomItem gun)
        {
            DoomerfallWeaponValues.Entry e = gun != null ? DoomerfallWeaponValues.Find(gun.DoomClass) : null;
            return e != null ? e.tier : "?";
        }

        // The tier GunFor must give: the material's, or the nearest the set has (lower first).
        static string Expected(WeaponMaterialTypes material)
        {
            List<DoomerfallWeaponValues.Entry> guns = DoomerfallShopLots.Guns();
            int want = DoomerfallQuestRewards.TierFor(material);
            for (int step = 0; step < DoomerfallShopLots.Tiers.Length; step++)
                foreach (int t in new[] { want - step, want + step })
                    if (t >= 0 && t < DoomerfallShopLots.Tiers.Length && guns.Exists(g => g.tier == DoomerfallShopLots.Tiers[t]))
                        return DoomerfallShopLots.Tiers[t];
            return "none";
        }

        static string ExpectedArtifactTier()
        {
            List<DoomerfallWeaponValues.Entry> guns = DoomerfallShopLots.Guns();
            for (int t = DoomerfallShopLots.Tiers.Length - 1; t >= 0; t--)
                if (guns.Exists(g => g.tier == DoomerfallShopLots.Tiers[t]))
                    return DoomerfallShopLots.Tiers[t];
            return "none";
        }

        void Matrix(string set)
        {
            Dictionary<string, int> tierCounts = new Dictionary<string, int>();
            for (int kind = (int)Weapons.Dagger; kind <= (int)Weapons.Long_Bow; kind++)
                for (int m = 0; m <= (int)WeaponMaterialTypes.Daedric; m++)
                {
                    WeaponMaterialTypes material = (WeaponMaterialTypes)m;
                    DaggerfallUnityItem weapon = ItemBuilder.CreateWeapon((Weapons)kind, material);
                    string note, again;
                    DoomerfallDoomItem gun = DoomerfallQuestRewards.GunFor("QGTEST01", "_reward_", weapon, false, out note);
                    DoomerfallDoomItem gun2 = DoomerfallQuestRewards.GunFor("QGTEST01", "_reward_", ItemBuilder.CreateWeapon((Weapons)kind, material), false, out again);
                    string tier = TierOf(gun);
                    bool ok = gun != null && gun.IsGun && tier == Expected(material) && gun.Material == material
                        && gun2 != null && gun2.DoomClass == gun.DoomClass;
                    Check(ok, "matrix {0} {1} {2} -> {3} tier {4} (want {5}) material {6}; again {7}",
                        set, (Weapons)kind, material, gun != null ? gun.DoomClass : "kept", tier, Expected(material),
                        gun != null ? gun.Material.ToString() : "-", gun2 != null ? gun2.DoomClass : "kept");
                    int c;
                    tierCounts.TryGetValue(tier, out c);
                    tierCounts[tier] = c + 1;
                }
            string arrowNote;
            Check(DoomerfallQuestRewards.GunFor("QGTEST01", "_reward_", ItemBuilder.CreateWeapon(Weapons.Arrow, WeaponMaterialTypes.Iron), false, out arrowNote) == null,
                "matrix {0} arrows kept: {1}", set, arrowNote);
            StringBuilder s = new StringBuilder();
            foreach (KeyValuePair<string, int> kv in tierCounts) s.AppendFormat(" {0}={1}", kv.Key, kv.Value);
            Line("matrix {0} tiers:{1}", set, s);
        }

        DaggerfallUnityItem Record(Quest q, Symbol s, DaggerfallUnityItem item, bool artifact)
        {
            before[s.Original] = item;   // "_reward_" (Name drops the underscores)
            return DoomerfallQuestRewards.SwapItem(q, s, item, artifact);
        }

        Quest Parse(int seed, int level)
        {
            before.Clear();
            using (new WorldLevel.Scope(level))
            using (new LootSeed.Scope(LootSeed.Of(8300, "questgun", seed)))
                return QuestMachine.Instance.ParseQuest("QGTEST01", Source);
        }

        void Quests(string set)
        {
            DoomerfallQuestRewards.Swap = Record;
            ItemCollection inventory = GameManager.Instance.PlayerEntity.Items;
            int weapons = 0, enchanted = 0;
            foreach (int level in new[] { 1, 20 })
                for (int seed = 0; seed < Seeds; seed++)
                {
                    Quest quest = Parse(seed, level);
                    Dictionary<string, DaggerfallUnityItem> original = new Dictionary<string, DaggerfallUnityItem>(before);
                    foreach (string name in Symbols)
                    {
                        Symbol symbol = new Symbol(name);
                        Item resource = quest.GetItem(symbol);
                        DaggerfallUnityItem was = original[name], now = resource.DaggerfallUnityItem;
                        // Daggerfall's own reward action gives it.
                        GivePc give = (GivePc)new GivePc(quest).CreateNew("give pc " + name + " silently", quest);
                        give.OfferImmediately();
                        give.Update(null);
                        DaggerfallUnityItem got = inventory.GetItem(now.UID);
                        bool inInventory = got != null && inventory.Contains(resource);
                        string label = string.Format("quest {0} level {1} seed {2} {3}", set, level, seed, name);
                        bool shield = was.ItemGroup == ItemGroups.Armor && was.IsShield; // weaponloot 01: shields become guns too
                        if ((was.ItemGroup == ItemGroups.Weapons || shield) && name != "_art_" && (shield || was.TemplateIndex != (int)Weapons.Arrow))
                        {
                            weapons++;
                            if (was.HasLegacyEnchantments) enchanted++;
                            WeaponMaterialTypes material = DoomerfallWeaponLoot.MaterialOf(was);
                            DoomerfallDoomItem gun = got as DoomerfallDoomItem;
                            string tier = TierOf(gun);
                            bool magicKept = !was.HasLegacyEnchantments || (gun != null && gun.HasLegacyEnchantments);
                            Check(gun != null && gun.IsGun && inInventory && tier == Expected(material) && gun.Material == material && magicKept
                                && gun.IsQuestItem && gun.QuestUID == quest.UID,
                                "{0}: Daggerfall {1} {2}{3} -> {4} \"{5}\" tier {6} (want {7}) material {8}, in inventory {9}, quest-linked {10}",
                                label, material, (Weapons)was.TemplateIndex, was.HasLegacyEnchantments ? " (enchanted)" : "", gun != null ? gun.DoomClass : got != null ? got.LongName : "none",
                                gun != null ? gun.LongName : "", tier, Expected(material), gun != null ? gun.Material.ToString() : "-", inInventory, got != null && got.IsQuestItem && got.QuestUID == quest.UID);
                            if (gun != null && seed < 4)
                                SaveRoundTrip(quest, resource, label);
                        }
                        else if (name == "_art_")
                        {
                            // weaponloot 01: the artifact becomes a legendary gun (or the nearest tier) that is still the artifact.
                            DoomerfallDoomItem gun = got as DoomerfallDoomItem;
                            WeaponMaterialTypes material = (WeaponMaterialTypes)was.nativeMaterialValue;
                            Check(gun != null && gun.IsGun && inInventory && gun.IsArtifact && gun.Material == material && gun.LongName == was.LongName
                                && gun.HasLegacyEnchantments && gun.IsQuestItem && TierOf(gun) == ExpectedArtifactTier(),
                                "{0}: artifact {1} ({2}) -> {3} \"{4}\" tier {5} (want {6}), artifact flag {7}, material {8}",
                                label, was.LongName, material, gun != null ? gun.DoomClass : "kept", got != null ? got.LongName : "none",
                                TierOf(gun), ExpectedArtifactTier(), gun != null && gun.IsArtifact, gun != null ? gun.Material.ToString() : "-");
                        }
                        else
                            Check(now == was && !(now is DoomerfallDoomItem), "{0}: {1} unchanged ({2})", label, was.LongName, was.ItemGroup);
                    }
                    // The same quest and the same Daggerfall roll again (a copy of the weapon Daggerfall rolled): the same gun.
                    // (Parsing the quest again does not repeat Daggerfall's own item rolls even from the same seed, so
                    // the copy stands in for "the same rolls".)
                    foreach (string name in new[] { "_reward_", "_magic_" })
                    {
                        DoomerfallDoomItem a = quest.GetItem(new Symbol(name)).DaggerfallUnityItem as DoomerfallDoomItem;
                        if (a == null)
                            continue;
                        DoomerfallDoomItem b = DoomerfallQuestRewards.SwapItem(quest, new Symbol(name), original[name].Clone(), false) as DoomerfallDoomItem;
                        Check(b != null && a.DoomClass == b.DoomClass && a.Material == b.Material && a.LongName == b.LongName,
                            "repeat {0} level {1} seed {2} {3}: {4} / {5}", set, level, seed, name, a.LongName, b != null ? b.LongName : "kept");
                    }
                    quest.Dispose();   // takes its quest items back out of the inventory, as when a quest ends
                }
            Line("quest {0}: {1} Daggerfall weapons rolled ({2} enchanted)", set, weapons, enchanted);
            Check(weapons > Seeds, "quest {0}: enough weapon rewards rolled ({1})", set, weapons);
        }

        void SaveRoundTrip(Quest quest, Item resource, string label)
        {
            DoomerfallDoomItem gun = (DoomerfallDoomItem)resource.DaggerfallUnityItem;
            Item copy = new Item(quest);
            copy.RestoreSaveData(resource.GetSaveData());
            DoomerfallDoomItem back = copy.DaggerfallUnityItem as DoomerfallDoomItem;
            Check(back != null && back.DoomClass == gun.DoomClass && back.Material == gun.Material && back.UID == gun.UID && back.IsQuestItem,
                "{0}: quest save round trip keeps {1} ({2})", label, gun.LongName, back != null ? back.LongName : copy.DaggerfallUnityItem.GetType().Name);
        }

        void Control()
        {
            DoomerfallQuestRewards.Swap = null;
            int weapons = 0, guns = 0;
            for (int seed = 0; seed < Seeds; seed++)
            {
                Quest quest = Parse(seed, 20);
                foreach (string name in new[] { "_reward_", "_magic_" })
                {
                    DaggerfallUnityItem item = quest.GetItem(new Symbol(name)).DaggerfallUnityItem;
                    if (item is DoomerfallDoomItem) guns++;
                    else if (item.ItemGroup == ItemGroups.Weapons) weapons++;
                }
                quest.Dispose();
            }
            Check(guns == 0 && weapons > 0, "control (hook off, plain Daggerfall Unity): {0} Daggerfall weapons, {1} guns", weapons, guns);
        }
    }
}
