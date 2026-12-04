// Doomerfall test only (-dfdoomguytest <file>, with -dfsynctest): checks the Doomguy preset class (DoomerfallClassCards,
// CreateCharClassSelect) in a paired run and writes "ok"/"FAIL" lines to <file>, ending with "RESULT PASS" or
// "RESULT FAIL (n)". Checks: the class list offers Doomguy after the 18 and before Custom in guns mode, and not with
// guns mode off; picking it gives the Doomguy class with the Warrior's index; the class has the owner's skills at the
// right tiers, 25 hit points per level, the lowest spell point multiplier, the advancement multiplier the class maker
// computes for those, and no advantages or disadvantages; a new Doomguy's character sheet lists those skills and has the
// matching Endurance bonus, max HP and max spell points (a screenshot of the sheet goes next to <file>); the starting
// gun follows the starting gun rules; the 18 classic classes still get their cards; and a save and load keep the class.
// Saves go to the portable install's private folder. Starts itself from the flag.

using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Formulas;
using DaggerfallWorkshop.Game.Player;
using DaggerfallWorkshop.Game.Serialization;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;
using S = DaggerfallConnect.DFCareer.Skills;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallDoomguyTest : MonoBehaviour
    {
        static readonly S[] Primary = { S.EnergyWeapons, S.Automatics, S.Explosives };
        static readonly S[] Major = { S.Shotguns, S.Pistols, S.Hauling };
        static readonly S[] Minor = { S.Rifles, S.Running, S.Jumping, S.Climbing, S.Swimming, S.HandToHand };
        static readonly S[] StartingGunSkills = { S.Pistols, S.Rifles, S.Automatics, S.Shotguns, S.Explosives, S.Melee };

        // 25 hit points per level and nothing else: 17 difficulty points, 0.3 + 2.7 x 29 / 52.
        const int HpPerLevel = 25;
        const float Advancement = 1.805769f;

        string path;
        int failures;
        bool loaded;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfdoomguytest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallDoomguyTest");
            DontDestroyOnLoad(host);
            DoomerfallDoomguyTest test = host.AddComponent<DoomerfallDoomguyTest>();
            test.path = args[at + 1];
            File.WriteAllText(test.path, "doomguy test: started\n");
            test.StartCoroutine(test.Run());
        }

        void Write(string line) { File.AppendAllText(path, line + "\n"); }

        void Check(bool ok, string what)
        {
            Write((ok ? "ok    " : "FAIL  ") + what);
            if (!ok)
                failures++;
        }

        static string Names(IEnumerable<S> skills)
        {
            var names = new List<string>();
            foreach (S s in skills)
                names.Add(DaggerfallUnity.Instance.TextProvider.GetSkillName(s));
            return string.Join(",", names.ToArray());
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
            Exception error = null;
            try
            {
                ClassList();
                OtherClasses();
                NewDoomguy();
            }
            catch (Exception e) { error = e; }
            if (error != null)
                Check(false, "no exception: " + error);
            yield return Sheet();
            yield return SaveLoad();
            Write(failures == 0 ? "RESULT PASS" : "RESULT FAIL (" + failures + ")");
        }

        static CreateCharClassSelect SetUpClassSelect()
        {
            var window = new CreateCharClassSelect(DaggerfallUI.UIManager);
            typeof(CreateCharClassSelect).GetMethod("Setup", BindingFlags.NonPublic | BindingFlags.Instance).Invoke(window, null);
            return window;
        }

        static List<string> Items(CreateCharClassSelect window)
        {
            var items = new List<string>();
            foreach (var item in window.ListBox.ListItems)
                items.Add(item.textLabel.Text);
            return items;
        }

        DFCareer Warrior()
        {
            string cfg = Path.Combine(DaggerfallUnity.Instance.Arena2Path, "CLASS16.CFG");
            return new ClassFile(cfg).Career;
        }

        void ClassList()
        {
            var window = SetUpClassSelect();
            List<string> items = Items(window);
            Write("class list: " + string.Join(", ", items.ToArray()));
            Check(items.Count == 20 && items[18] == "Doomguy" && window.ClassList.Count == 18,
                "guns mode: the class list offers Doomguy after the 18 classes and before Custom; the 18 stay the affinity list");

            // Picking it: the Doomguy class, with the Warrior's index for the classic per-class new-game data.
            typeof(CreateCharClassSelect).GetMethod("DaggerfallClassSelectWindow_OnItemPicked", BindingFlags.NonPublic | BindingFlags.Instance)
                .Invoke(window, new object[] { 18, "Doomguy" });
            DFCareer picked = window.SelectedClass;
            Check(picked != null && picked.Name == "Doomguy" && window.SelectedClassIndex == 16,
                string.Format("picking Doomguy selects it with class index 16 (got {0}, {1})", picked == null ? "null" : picked.Name, window.SelectedClassIndex));
            if (DaggerfallUI.UIManager.TopWindow is DaggerfallMessageBox)
                DaggerfallUI.UIManager.PopWindow(); // the description popup
            GameManager.Instance.PauseGame(false);
            Write("after the pick, top window: " + DaggerfallUI.UIManager.TopWindow);

            // A future no-guns mode does not offer it.
            DoomerfallClassCards.GunsMode = false;
            try
            {
                List<string> noGuns = Items(SetUpClassSelect());
                Check(noGuns.Count == 19 && !noGuns.Contains("Doomguy"), "guns mode off: no Doomguy (" + noGuns.Count + " items)");
            }
            finally { DoomerfallClassCards.GunsMode = true; }

            DFCareer warrior = Warrior();
            DFCareer d = DoomerfallClassCards.MakeDoomguy(warrior);
            Write(string.Format("warrior for comparison: hit points per level {0}, advancement {1}, spell points x{2}",
                warrior.HitPointsPerLevel, warrior.AdvancementMultiplier, warrior.SpellPointMultiplierValue));
            CheckNumbers(d, "Doomguy class");
            ClassMaker(d);
            bool none = d.Paralysis == DFCareer.Tolerance.Normal && d.Magic == DFCareer.Tolerance.Normal && d.Poison == DFCareer.Tolerance.Normal
                && d.Fire == DFCareer.Tolerance.Normal && d.Frost == DFCareer.Tolerance.Normal && d.Shock == DFCareer.Tolerance.Normal
                && d.Disease == DFCareer.Tolerance.Normal && d.ShortBlades == DFCareer.Proficiency.Normal && d.LongBlades == DFCareer.Proficiency.Normal
                && d.HandToHand == DFCareer.Proficiency.Normal && d.Axes == DFCareer.Proficiency.Normal && d.BluntWeapons == DFCareer.Proficiency.Normal
                && d.MissileWeapons == DFCareer.Proficiency.Normal && d.UndeadAttackModifier == DFCareer.AttackModifier.Normal
                && d.DaedraAttackModifier == DFCareer.AttackModifier.Normal && d.HumanoidAttackModifier == DFCareer.AttackModifier.Normal
                && d.AnimalsAttackModifier == DFCareer.AttackModifier.Normal && d.DarknessPoweredMagery == DFCareer.DarknessMageryFlags.Normal
                && d.LightPoweredMagery == DFCareer.LightMageryFlags.Normal && d.ForbiddenMaterials == 0 && d.ForbiddenShields == 0
                && d.ForbiddenArmors == 0 && d.ForbiddenProficiencies == 0 && d.ExpertProficiencies == 0
                && d.SpellPointMultiplier == DFCareer.SpellPointMultipliers.Times_0_50 && d.SpellAbsorption == DFCareer.SpellAbsorptionFlags.None
                && !d.NoRegenSpellPoints && !d.AcuteHearing && !d.Athleticism && !d.AdrenalineRush && d.Regeneration == DFCareer.RegenerationFlags.None
                && d.RapidHealing == DFCareer.RapidHealingFlags.None && !d.DamageFromSunlight && !d.DamageFromHolyPlaces;
            Check(none, "Doomguy has no advantages or disadvantages");
        }

        void CheckNumbers(DFCareer c, string label)
        {
            Check(c.HitPointsPerLevel == HpPerLevel, label + ": hit points per level " + c.HitPointsPerLevel);
            Check(c.SpellPointMultiplier == DFCareer.SpellPointMultipliers.Times_0_50 && c.SpellPointMultiplierValue == 0.5f,
                label + ": spell point multiplier " + c.SpellPointMultiplierValue);
            Check(Mathf.Abs(c.AdvancementMultiplier - Advancement) < 0.0001f, label + ": advancement multiplier " + c.AdvancementMultiplier);
        }

        // The real custom class maker, set to 25 hit points per level, computes Doomguy's numbers.
        void ClassMaker(DFCareer doomguy)
        {
            var window = new CreateCharCustomClass(DaggerfallUI.UIManager);
            typeof(CreateCharCustomClass).GetMethod("Setup", BindingFlags.NonPublic | BindingFlags.Instance).Invoke(window, null);
            DFCareer made = window.CreatedClass;
            while (made.HitPointsPerLevel < HpPerLevel)
                window.HitPointsUpButton_OnMouseClick(null, Vector2.zero);
            Check(made.AdvancementMultiplier == doomguy.AdvancementMultiplier && made.SpellPointMultiplierValue == doomguy.SpellPointMultiplierValue,
                string.Format("class maker at {0} hit points per level: advancement {1}, spell points x{2}", made.HitPointsPerLevel,
                    made.AdvancementMultiplier, made.SpellPointMultiplierValue));
        }

        // What the new character shows, a few frames after assignment so the per-frame HP rule has run.
        IEnumerator Sheet()
        {
            yield return new WaitForSecondsRealtime(1f);
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            CheckNumbers(player.Career, "new Doomguy");
            int endurance = Warrior().Endurance + HpPerLevel - 8;
            Check(player.Stats.PermanentEndurance == endurance && player.Stats.DoomerfallEnduranceMaxBonus == HpPerLevel - 8,
                string.Format("new Doomguy: endurance {0} (want {1}), endurance max bonus {2}", player.Stats.PermanentEndurance, endurance,
                    player.Stats.DoomerfallEnduranceMaxBonus));
            int hp = DoomerfallEndurance.MaxHealth(player.Level, player.Stats.LiveEndurance);
            Check(player.RawMaxHealth == hp, string.Format("new Doomguy: max HP {0} (want {1})", player.RawMaxHealth, hp));
            Check(player.RawMaxMagicka == player.Stats.LiveIntelligence / 2,
                string.Format("new Doomguy: max spell points {0} at intelligence {1}", player.RawMaxMagicka, player.Stats.LiveIntelligence));
            Write(string.Format("skill uses to advance a value-50 skill (multiplier 2, level 1): Doomguy {0}, Warrior {1}",
                FormulaHelper.CalculateSkillUsesForAdvancement(50, 2, player.Career.AdvancementMultiplier, 1),
                FormulaHelper.CalculateSkillUsesForAdvancement(50, 2, Warrior().AdvancementMultiplier, 1)));
            var sheet = new DaggerfallCharacterSheetWindow(DaggerfallUI.UIManager);
            DaggerfallUI.UIManager.PushWindow(sheet);
            yield return new WaitForSecondsRealtime(2f);
            ScreenCapture.CaptureScreenshot(Path.ChangeExtension(path, ".png"));
            yield return new WaitForSecondsRealtime(2f);
            sheet.CloseWindow();
            yield return new WaitForSecondsRealtime(1f);
            GameManager.Instance.PauseGame(false);
        }

        void OtherClasses()
        {
            // The 18 classic classes still identify and get their own cards; none is read as Doomguy or the reverse.
            S[] doomguy = DoomerfallClassCards.DoomguyCardOf();
            for (int c = 0; c < DoomerfallClassCards.PresetCount; c++)
            {
                string cfg = Path.Combine(DaggerfallUnity.Instance.Arena2Path, "CLASS" + c.ToString("00") + ".CFG");
                DFCareer career = new ClassFile(cfg).Career;
                S[] card = DoomerfallClassCards.Apply(career.SkillLists(), S.Shotguns);
                Check(string.Join(",", card) == string.Join(",", DoomerfallClassCards.CardOf(c)) && string.Join(",", card) != string.Join(",", doomguy),
                    string.Format("class {0} ({1}) keeps its card: {2}", c, career.Name, Names(card)));
            }
            Check(string.Join(",", DoomerfallClassCards.Apply(doomguy, S.Shotguns)) == string.Join(",", doomguy)
                && string.Join(",", DoomerfallClassCards.Apply(doomguy, S.Impish)) == string.Join(",", doomguy),
                "Doomguy's lists survive the class card conversion in both save formats");
        }

        // A new Doomguy the way a new game assigns one (as DoomerfallClassCardTest does).
        void NewDoomguy()
        {
            DFCareer career = DoomerfallClassCards.MakeDoomguy(Warrior());
            var doc = new CharacterDocument();
            doc.name = GameManager.Instance.PlayerEntity.Name;
            doc.career = career;
            doc.classIndex = DoomerfallClassCards.DoomguyBaseIndex;
            doc.isCustom = false;
            doc.workingStats.SetPermanentFromCareer(career);
            DoomerfallEndurance.AddCreationBonus(doc.workingStats, career); // as the creation roll does
            var rollout = new SkillsRollout();
            rollout.SetClassSkills(career);
            doc.workingSkills.Copy(rollout.WorkingSkills);
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            player.AssignCharacter(doc);
            player.SetCurrentLevelUpSkillSum();
            player.StartingLevelUpSkillSum = player.CurrentLevelUpSkillSum;

            CheckSheet(player, "new Doomguy");

            // Starting gun: the guns of the highest of the six starting gun skills (DoomerfallStartingGun's rules).
            int best = 0;
            foreach (S s in StartingGunSkills)
                best = Math.Max(best, player.Skills.GetPermanentSkillValue(s));
            string why;
            var kit = DoomerfallStartingGun.Kit(player.Skills, "RLPistolPickup", 2, 0, 50, out why);
            bool ok = kit.Count > 0;
            var got = new List<string>();
            foreach (var g in kit)
            {
                got.Add(g.cls ?? "starter pistol");
                ok &= player.Skills.GetPermanentSkillValue(g.skill) == best;
            }
            Write("starting gun: " + why);
            Check(ok, string.Format("starting gun follows the highest starting gun skill ({0}): {1}", best, string.Join(", ", got.ToArray())));
        }

        void CheckSheet(PlayerEntity player, string label)
        {
            Check(player.Career.Name == "Doomguy", label + ": class name Doomguy (" + player.Career.Name + ")");
            Check(Names(player.GetPrimarySkills()) == Names(Primary), label + ": primary " + Names(player.GetPrimarySkills()));
            Check(Names(player.GetMajorSkills()) == Names(Major), label + ": major " + Names(player.GetMajorSkills()));
            Check(Names(player.GetMinorSkills()) == Names(Minor), label + ": minor " + Names(player.GetMinorSkills()));
        }

        IEnumerator SaveLoad()
        {
            if (!DaggerfallUnityApplication.IsPortableInstall)
            {
                Check(false, "save and load: needs a portable install");
                yield break;
            }
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            SaveLoadManager saves = GameManager.Instance.SaveLoadManager;
            string character = player.Name;
            saves.Save(character, "DoomguyTest");
            yield return new WaitForSecondsRealtime(5f);
            player.Career.Name = "Not loaded"; // only a real load brings "Doomguy" back
            Write("before load, top window: " + DaggerfallUI.UIManager.TopWindow);
            loaded = false;
            SaveLoadManager.OnLoad += OnLoaded;
            saves.EnumerateSaves();
            saves.Load(character, "DoomguyTest");
            float deadline = Time.unscaledTime + 30f;
            while (!loaded && Time.unscaledTime < deadline)
                yield return null;
            SaveLoadManager.OnLoad -= OnLoaded;
            GameManager.Instance.PauseGame(false);
            yield return new WaitForSecondsRealtime(1f);
            Check(loaded, "the save loads");
            CheckSheet(GameManager.Instance.PlayerEntity, "after save and load");
            CheckNumbers(GameManager.Instance.PlayerEntity.Career, "after save and load");
        }

        void OnLoaded(SaveData_v1 data) { loaded = true; }
    }
}
