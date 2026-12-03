// Doomerfall test only (-dfhaulingtest <file>, with -dfsynctest): checks the Hauling skill (DoomerfallHauling.cs) in a
// paired run and writes "ok"/"FAIL" lines to <file>, ending with "RESULT PASS" or "RESULT FAIL (n)".
// Checks: the skill's name, sheet listing, governing attribute and guild training; the class cards; carry weight at a
// few Strength/Willpower/Hauling values against the formula written here separately; each perk at its level; training
// through DoomerfallRunning.OnRunTime (the entry Doom's running reports use) at empty, half, full and over-full loads;
// and a save and load keeping the skill value and practice. Saves go to the portable install's private folder.
// Starts itself from the flag; no game class calls it.

using System;
using System.Collections;
using System.IO;
using System.Reflection;
using System.Runtime.Serialization;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Guilds;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.Serialization;
using UnityEngine;
using S = DaggerfallConnect.DFCareer.Skills;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallHaulingTest : MonoBehaviour
    {
        string path;
        int failures;
        bool loaded;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfhaulingtest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallHaulingTest");
            DontDestroyOnLoad(host);
            DoomerfallHaulingTest test = host.AddComponent<DoomerfallHaulingTest>();
            test.path = args[at + 1];
            File.WriteAllText(test.path, "hauling test: started\n");
            test.StartCoroutine(test.Run());
        }

        void Write(string line) { File.AppendAllText(path, line + "\n"); }

        void Check(bool ok, string what)
        {
            Write((ok ? "ok    " : "FAIL  ") + what);
            if (!ok)
                failures++;
        }

        IEnumerator Run()
        {
            DoomerfallPositionSync sync = null;
            while (sync == null || !sync.InGame || !GameManager.HasInstance || GameManager.Instance.PlayerEntity == null)
            {
                sync = FindObjectOfType<DoomerfallPositionSync>();
                yield return null;
            }
            yield return new WaitForSecondsRealtime(3f);
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            Exception error = null;
            try
            {
                Basics(player);
                Cards();
                Formula(player);
                Perks(player);
                WindowPaths(player);
                Training(player);
            }
            catch (Exception e) { error = e; }
            if (error != null)
                Check(false, "no exception: " + error);
            yield return SaveLoad(player);
            Write(failures == 0 ? "RESULT PASS" : "RESULT FAIL (" + failures + ")");
        }

        void Basics(PlayerEntity player)
        {
            Check(DaggerfallUnity.Instance.TextProvider.GetSkillName(S.Hauling) == "Hauling", "skill 11 is named Hauling");
            Check(!DFCareer.IsRemovedSkill(S.Hauling) && DFCareer.IsRemovedSkill(S.Impish), "Hauling is a real skill; slot 12 stays removed");
            Check(DaggerfallSkills.GetPrimaryStat(S.Hauling) == DFCareer.Stats.Strength, "Hauling is governed by Strength");
            bool listed = player.GetPrimarySkills().Contains(S.Hauling) || player.GetMajorSkills().Contains(S.Hauling)
                || player.GetMinorSkills().Contains(S.Hauling) || player.GetMiscSkills().Contains(S.Hauling);
            Check(listed, "the character sheet lists Hauling");
            Check(DoomerfallClassCards.OfferedInClassMaker(S.Hauling), "the class maker offers Hauling");
            Check(DoomerfallSkillXp.Buyable(S.Hauling), "Hauling can be bought with skill XP");
            Check(new FightersGuild().TrainingSkills.Contains(S.Hauling) && new DarkBrotherhood().TrainingSkills.Contains(S.Hauling),
                "Fighters Guild and Dark Brotherhood train Hauling");
            // Classic language powers keep their targets (work/notes/20261128-005209.md): Hauling does not move the table.
            S[] targets = { S.Medical, S.Jumping, S.Pistols, S.Melee, S.Stealth, S.Backstabbing, S.Restoration, S.Thaumaturgy, S.HandToHand };
            var got = new S[9];
            for (int k = 0; k < 9; k++)
                got[k] = DoomerfallSkillPowers.LanguageTarget((S)((int)S.Shotguns + k));
            Check(string.Join(",", got) == string.Join(",", targets), "classic language powers keep their targets (Dragonish Melee, Nymph Stealth): " + string.Join(",", got));
            foreach (Temple.Divines d in Enum.GetValues(typeof(Temple.Divines)))
            {
                var skills = Temple.GetTrainingSkills(d);
                if (skills != null)
                    Check(skills.Contains(S.Running) == skills.Contains(S.Hauling), "temple of " + d + ": trains Hauling exactly when it trains Running");
            }
        }

        void Cards()
        {
            // Classic class data still identifies its preset; five presets carry Hauling.
            int[] hauling = { 7, 10, 15, 16, 17 };
            for (int c = 0; c < DoomerfallClassCards.PresetCount; c++)
            {
                string cfg = Path.Combine(DaggerfallUnity.Instance.Arena2Path, "CLASS" + c.ToString("00") + ".CFG");
                DFCareer career = new ClassFile(cfg).Career;
                S[] classic = career.SkillLists();
                S[] card = DoomerfallClassCards.Apply(classic, S.Shotguns);
                bool same = string.Join(",", card) == string.Join(",", DoomerfallClassCards.CardOf(c));
                bool has = Array.IndexOf(card, S.Hauling) >= 0;
                Check(same && has == (Array.IndexOf(hauling, c) >= 0), string.Format("class {0} ({1}): classic data gets its card; Hauling {2}",
                    c, career.Name, has ? "on it" : "not on it"));
            }
        }

        // The formula, written separately from DoomerfallHauling.
        static int Expected(int str, int wil, int hau)
        {
            double v = Math.Floor(str * 1.5) * (1 + (wil - 50) / 250.0) * 1.3 * (1 + hau / 100.0) * (hau >= 100 ? 1.3 : 1);
            return (int)Math.Floor(v + 1e-6);
        }

        void SetValues(PlayerEntity player, int str, int wil, int hau)
        {
            player.Stats.SetPermanentStatValue(DFCareer.Stats.Strength, str);
            player.Stats.SetPermanentStatValue(DFCareer.Stats.Willpower, wil);
            player.Skills.SetPermanentSkillValue(S.Hauling, (short)hau);
        }

        void Formula(PlayerEntity player)
        {
            int[,] cases = { { 60, 50, 100, 304 }, { 60, 50, 0, 117 }, { 60, 0, 0, -1 }, { 60, 100, 50, -1 }, { 100, 50, 99, -1 },
                { 100, 50, 100, -1 }, { 40, 25, 30, -1 } };
            for (int i = 0; i < cases.GetLength(0); i++)
            {
                SetValues(player, cases[i, 0], cases[i, 1], cases[i, 2]);
                int str = player.Stats.LiveStrength, wil = player.Stats.LiveWillpower, hau = player.Skills.GetLiveSkillValue(S.Hauling);
                int want = cases[i, 3] >= 0 && str == cases[i, 0] && wil == cases[i, 1] && hau == cases[i, 2] ? cases[i, 3] : Expected(str, wil, hau);
                int got = player.MaxEncumbrance;
                Check(got == want && Expected(str, wil, hau) == want, string.Format("carry: Strength {0} Willpower {1} Hauling {2} -> {3} kg (want {4})",
                    str, wil, hau, got, want));
            }
        }

        void Perks(PlayerEntity player)
        {
            var test = new ItemCollection();
            test.AddItem(new DoomerfallAmmoItem(0, 500));
            DaggerfallUnityItem arrows = ItemBuilder.CreateWeapon(Weapons.Arrow, WeaponMaterialTypes.Iron);
            arrows.stackCount = 200;
            test.AddItem(arrows);
            DaggerfallUnityItem sword = ItemBuilder.CreateWeapon(Weapons.Longsword, WeaponMaterialTypes.Iron);
            test.AddItem(sword);
            float ammo = 0, other = sword.EffectiveUnitWeightInKg();
            for (int i = 0; i < test.Count; i++)
                if (test.GetItem(i) != sword)
                    ammo += test.GetItem(i).stackCount * test.GetItem(i).EffectiveUnitWeightInKg();
            int gold = player.GoldPieces;
            player.GoldPieces = 4000;
            foreach (int h in new[] { 0, 24, 25, 49, 50, 74, 75, 99, 100 })
            {
                SetValues(player, 60, 50, h);
                float wantAmmo = ammo * (h >= 50 ? 0.5f : h >= 25 ? 0.75f : 1f);
                float items = DoomerfallHauling.ItemsWeight(player, test);
                float goldKg = player.GoldPieces * DoomerfallHauling.GoldPieceWeight(player);
                float wantGold = h >= 75 ? 0 : 4000 * DaggerfallBankManagerWeight();
                float carried = player.CarriedWeight;
                float recount = DoomerfallHauling.ItemsWeight(player, player.Items) + goldKg;
                Check(Math.Abs(items - (wantAmmo + other)) < 0.001f && Math.Abs(goldKg - wantGold) < 0.001f && Math.Abs(carried - recount) < 0.001f,
                    string.Format("perks at Hauling {0}: ammo {1:F3} kg of {2:F3} (want {3:F3}), sword {4:F2} kg, 4000 gold {5:F2} kg (want {6:F2}), carried weight counts them",
                        h, items - other, ammo, wantAmmo, other, goldKg, wantGold));
                if (h == 99 || h == 100)
                    Check(player.MaxEncumbrance == Expected(60, 50, h), string.Format("carry perk at Hauling {0}: {1} kg", h, player.MaxEncumbrance));
            }
            player.GoldPieces = gold;
        }

        // The windows' own code: the inventory's can-carry check for a gold pile (loot pick-up) with the player over the
        // limit, and the trade window's carried weight with ammo in the buy basket. Window objects are made without
        // their constructors (no UI); the methods read only the fields set here.
        void WindowPaths(PlayerEntity player)
        {
            const BindingFlags Any = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
            var inventory = (DaggerfallInventoryWindow)FormatterServices.GetUninitializedObject(typeof(DaggerfallInventoryWindow));
            typeof(DaggerfallInventoryWindow).GetField("playerEntity", Any).SetValue(inventory, player);
            MethodInfo canCarry = typeof(DaggerfallInventoryWindow).GetMethod("CanCarryAmount", Any);
            MethodInfo canHold = typeof(DaggerfallInventoryWindow).GetMethod("ComputeCanHoldAmount", Any);
            var held = new ItemCollection();
            held.TransferAll(player.Items);
            int gold = player.GoldPieces;
            try
            {
                DaggerfallUnityItem weight = ItemBuilder.CreateWeapon(Weapons.Longsword, WeaponMaterialTypes.Iron);
                player.Items.AddItem(weight);
                DaggerfallUnityItem pile = ItemBuilder.CreateGoldPieces(500);
                foreach (int h in new[] { 74, 75 })
                {
                    SetValues(player, 60, 50, h);
                    player.GoldPieces = 0;
                    weight.weightInKg = player.MaxEncumbrance + 5; // over the limit
                    int units = h >= 75 ? (int)canCarry.Invoke(inventory, new object[] { pile }) // no message box: it succeeds
                        : (int)canHold.Invoke(inventory, new object[] { pile.stackCount, DoomerfallHauling.CarriedUnitWeight(player, pile),
                            (float)player.MaxEncumbrance, player.CarriedWeight });
                    Check(units == (h >= 75 ? 500 : 0) || (h < 75 && units < 0), string.Format(
                        "gold pick-up over the limit at Hauling {0}: can take {1} of 500 (want {2})", h, units, h >= 75 ? "500" : "none"));
                }

                var trade = (DaggerfallTradeWindow)FormatterServices.GetUninitializedObject(typeof(DaggerfallTradeWindow));
                typeof(DaggerfallInventoryWindow).GetField("playerEntity", Any).SetValue(trade, player);
                var basket = new ItemCollection();
                basket.AddItem(new DoomerfallAmmoItem(0, 500));
                typeof(DaggerfallTradeWindow).GetField("basketItems", Any).SetValue(trade, basket);
                float ammo = basket.GetWeight();
                MethodInfo carried = typeof(DaggerfallTradeWindow).GetMethod("GetCarriedWeight", Any);
                weight.weightInKg = 10;
                foreach (int h in new[] { 0, 25, 50 })
                {
                    SetValues(player, 60, 50, h);
                    float want = player.CarriedWeight + ammo * (h >= 50 ? 0.5f : h >= 25 ? 0.75f : 1f);
                    float got = (float)carried.Invoke(trade, null);
                    Check(Math.Abs(got - want) < 0.001f, string.Format("trade window at Hauling {0}: carried with {1:F2} kg of ammo in the basket {2:F2} kg (want {3:F2})",
                        h, ammo, got, want));
                }
            }
            finally
            {
                player.GoldPieces = gold;
                player.Items.Clear();
                player.Items.TransferAll(held);
            }
        }

        static float DaggerfallBankManagerWeight() { return Banking.DaggerfallBankManager.goldPieceWeightInKg; }

        void Training(PlayerEntity player)
        {
            DoomerfallBridge bridge = FindObjectOfType<DoomerfallBridge>();
            // Skills at 100 keep their uses (no rise resets them), so the tallies can be compared. Load from one heavy item.
            SetValues(player, 60, 50, 100);
            player.Skills.SetPermanentSkillValue(S.Running, 100);
            int max = player.MaxEncumbrance;
            int gold = player.GoldPieces;
            player.GoldPieces = 0;
            var held = new ItemCollection();
            held.TransferAll(player.Items); // an empty pack for the run; given back in this frame
            try
            {
                foreach (double load in new[] { 0.0, 0.5, 1.0, 2.0 })
                {
                    player.Items.Clear();
                    if (load > 0)
                    {
                        DaggerfallUnityItem weight = ItemBuilder.CreateWeapon(Weapons.Longsword, WeaponMaterialTypes.Iron);
                        weight.weightInKg = (float)(load * max);
                        player.Items.AddItem(weight);
                    }
                    short running0 = player.SkillUses[(int)S.Running], hauling0 = player.SkillUses[(int)S.Hauling];
                    DoomerfallRunning.OnRunTime(bridge, 2100); // a minute of running, as Doom reports it
                    int running = player.SkillUses[(int)S.Running] - running0, hauling = player.SkillUses[(int)S.Hauling] - hauling0;
                    double want = running * 2 * Math.Min(1, load);
                    Check(running > 200 && Math.Abs(hauling - want) <= 2.01, string.Format(
                        "training at load {0:F1} ({1:F1} of {2} kg): {3} Running uses, {4} Hauling uses (want {5:F1})",
                        load, player.CarriedWeight, max, running, hauling, want));
                }
            }
            finally
            {
                player.GoldPieces = gold;
                player.Items.Clear();
                player.Items.TransferAll(held);
            }
        }

        IEnumerator SaveLoad(PlayerEntity player)
        {
            if (!DaggerfallUnityApplication.IsPortableInstall)
            {
                Check(false, "save and load: needs a portable install");
                yield break;
            }
            player.Skills.SetPermanentSkillValue(S.Hauling, 63);
            player.SkillUses[(int)S.Hauling] = 17;
            SaveLoadManager saves = GameManager.Instance.SaveLoadManager;
            string character = player.Name;
            saves.Save(character, "HaulingTest");
            yield return new WaitForSecondsRealtime(1.5f);
            loaded = false;
            SaveLoadManager.OnLoad += OnLoaded;
            saves.EnumerateSaves();
            saves.Load(character, "HaulingTest");
            float deadline = Time.unscaledTime + 12f;
            while (!loaded && Time.unscaledTime < deadline)
                yield return null;
            SaveLoadManager.OnLoad -= OnLoaded;
            GameManager.Instance.PauseGame(false);
            yield return new WaitForSecondsRealtime(1f);
            player = GameManager.Instance.PlayerEntity;
            Check(loaded && player.Skills.GetPermanentSkillValue(S.Hauling) == 63 && player.SkillUses[(int)S.Hauling] == 17,
                string.Format("save and load keep Hauling: value {0} (want 63), practice {1} (want 17)",
                    player.Skills.GetPermanentSkillValue(S.Hauling), player.SkillUses[(int)S.Hauling]));
        }

        void OnLoaded(SaveData_v1 data) { loaded = true; }
    }
}
