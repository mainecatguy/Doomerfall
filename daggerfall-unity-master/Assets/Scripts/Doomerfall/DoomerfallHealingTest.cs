// Doomerfall test only (-dfhealtest <file>, tools/healing): once the game runs, measures how much HP each of
// Daggerfall's heals restores to the player, first with the Doomerfall scale at 1 (Daggerfall's own amount) and then
// as the bridge session has it. Potions are drunk as the inventory drinks them; spells are assigned as casting a
// caster-only spell does. Then it watches the career Regenerate Health special and a Regenerates Health ring tick.
// With "demo" after the file (the review play.bat), it only gives potions and the spell and lowers health.
// Starts itself from the flag; no game class calls it.

using System;
using System.Collections.Generic;
using System.IO;
using DaggerfallConnect;
using DaggerfallConnect.FallExe;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Formulas;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.MagicAndEffects;
using DaggerfallWorkshop.Game.MagicAndEffects.MagicEffects;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallHealingTest : MonoBehaviour
    {
        const float WatchSeconds = 70f;

        string path;
        DoomerfallPositionSync sync;
        PlayerEntity player;
        EntityEffectManager manager;
        float readyAt, watchUntil;
        int phase, lastHp;
        bool demo;
        readonly List<int> steps = new List<int>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfhealtest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallHealingTest");
            DontDestroyOnLoad(host);
            DoomerfallHealingTest test = host.AddComponent<DoomerfallHealingTest>();
            test.path = args[at + 1];
            test.demo = at + 2 < args.Length && args[at + 2] == "demo";
            File.WriteAllText(test.path, "heal test: started\n");
        }

        void Write(string line)
        {
            File.AppendAllText(path, string.Format("{0:F2} {1}\n", Time.realtimeSinceStartup, line));
        }

        void LateUpdate()
        {
            try { Step(); }
            catch (Exception e) { Write("error " + e); enabled = false; }
        }

        static EffectBundleSettings Spell(string key, int magnitude)
        {
            EffectSettings fx = new EffectSettings { DurationBase = 3, DurationPerLevel = 1, ChanceBase = 100, ChancePerLevel = 1, MagnitudeBaseMin = magnitude, MagnitudeBaseMax = magnitude, MagnitudePerLevel = 1 };
            return new EffectBundleSettings
            {
                Version = EntityEffectBroker.CurrentSpellVersion,
                BundleType = BundleTypes.Spell,
                TargetType = TargetTypes.CasterOnly,
                ElementType = ElementTypes.Magic,
                Name = "Test " + key,
                Effects = new EffectEntry[] { new EffectEntry(key, fx) },
            };
        }

        void Cast(string key, int magnitude)
        {
            manager.AssignBundle(new EntityEffectBundle(Spell(key, magnitude), player.EntityBehaviour));
        }

        // HP gained by one use, from a known starting HP, all in this frame so nothing else can touch HP.
        int Gain(int scale, int from, Action use)
        {
            int session = FormulaHelper.DoomerfallHealthRecoveryScale;
            if (scale > 0)
                FormulaHelper.DoomerfallHealthRecoveryScale = scale;
            try
            {
                manager.ClearSpellBundles();
                player.SetHealth(from);
                use();
                return player.CurrentHealth - from;
            }
            finally
            {
                FormulaHelper.DoomerfallHealthRecoveryScale = session;
                manager.ClearSpellBundles();
            }
        }

        void Measure(string name, int from, Action use)
        {
            int maxBefore = player.MaxHealth;
            int daggerfall = Gain(1, from, use);
            int ours = Gain(0, from, use); // 0: leave the scale as the session set it
            Write(string.Format("measure '{0}': daggerfall {1} doomerfall {2} from {3} max {4} -> {5}", name, daggerfall, ours, from, maxBefore, player.MaxHealth));
        }

        List<int> HealingPotions()
        {
            EntityEffectBroker broker = GameManager.Instance.EntityEffectBroker;
            List<int> keys = new List<int>();
            foreach (int key in broker.GetPotionRecipeKeys())
            {
                PotionRecipe recipe = broker.GetPotionRecipe(key);
                bool secondary = recipe.SecondaryEffects != null && recipe.SecondaryEffects.Contains(HealHealth.EffectKey);
                if (secondary || broker.GetPotionRecipeEffect(recipe).Key == HealHealth.EffectKey)
                    keys.Add(key);
            }
            return keys;
        }

        void Step()
        {
            if (!GameManager.HasInstance)
                return;
            if (!sync)
                sync = FindObjectOfType<DoomerfallPositionSync>();
            player = GameManager.Instance.PlayerEntity;
            if (!sync || !sync.InGame || GameManager.Instance.SaveLoadManager.LoadInProgress || player == null)
                return;
            if (readyAt == 0)
                readyAt = Time.realtimeSinceStartup + 3f;
            if (Time.realtimeSinceStartup < readyAt)
                return;
            manager = GameManager.Instance.PlayerEffectManager;

            if (phase == 0 && demo)
            {
                enabled = false;
                if (player.Items.GetItem(ItemGroups.MiscItems, (int)MiscItems.Spellbook) == null)
                    player.Items.AddItem(ItemBuilder.CreateItem(ItemGroups.MiscItems, (int)MiscItems.Spellbook));
                player.AddSpell(Spell(HealHealth.EffectKey, 10));
                foreach (int key in HealingPotions())
                    player.Items.AddItem(ItemBuilder.CreatePotion(key, 3));
                player.Skills.SetPermanentSkillValue(DFCareer.Skills.Restoration, 100);
                player.CurrentMagicka = player.MaxMagicka;
                player.SetHealth(Math.Max(1, player.MaxHealth / 5));
                Write("demo: potions and spell given");
            }
            else if (phase == 0)
            {
                Write(string.Format("prepared: level {0} hp {1}/{2} session scale {3}", player.Level, player.CurrentHealth, player.MaxHealth, FormulaHelper.DoomerfallHealthRecoveryScale));
                EntityEffectBroker broker = GameManager.Instance.EntityEffectBroker;
                foreach (int key in HealingPotions())
                {
                    int recipeKey = key;
                    Measure("potion " + broker.GetPotionRecipe(key).DisplayName, 1, () => manager.DrinkPotion(ItemBuilder.CreatePotion(recipeKey)));
                }
                Measure("spell Heal Health", 1, () => Cast(HealHealth.EffectKey, 15));
                Measure("spell Regenerate (one round)", 1, () => Cast(Regenerate.EffectKey, 5));
                // On the player's own self: 10 damage and the caster's heal, so Daggerfall nets 0.
                Measure("spell Transfer Health, on self (heal minus 10 damage)", 40, () => Cast(TransferHealth.EffectKey, 10));
                DaggerfallUnityItem sword = ItemBuilder.CreateItem(ItemGroups.Weapons, (int)Weapons.Longsword);
                sword.SetEnchantments(new[] { new EnchantmentSettings { Version = 1, EffectKey = VampiricEffect.EffectKey, ClassicType = EnchantmentTypes.VampiricEffect, ClassicParam = 1 } }, player);
                Measure("Vampiric when strikes, 10 damage", 1, () => manager.DoItemEnchantmentPayloads(EnchantmentPayloadFlags.Strikes, sword, player.Items, player.EntityBehaviour, 10));

                player.Career.Regeneration = DFCareer.RegenerationFlags.Always;
                StartWatch();
                phase = 1;
            }
            else
            {
                int hp = player.CurrentHealth;
                if (hp > lastHp)
                    steps.Add(hp - lastHp);
                lastHp = hp;
                if (Time.realtimeSinceStartup < watchUntil)
                    return;
                string name = phase == 1 ? "career Regenerate Health" : "Regenerates Health ring";
                Write(string.Format("ticks '{0}': {1} heals of [{2}]", name, steps.Count, string.Join(",", steps.ConvertAll(s => s.ToString()).ToArray())));
                if (phase == 1)
                {
                    player.Career.Regeneration = DFCareer.RegenerationFlags.None;
                    DaggerfallUnityItem ring = ItemBuilder.CreateItem(ItemGroups.Jewellery, (int)Jewellery.Ring);
                    ring.SetEnchantments(new[] { new EnchantmentSettings { Version = 1, EffectKey = RegensHealth.EffectKey, ClassicType = EnchantmentTypes.RegensHealth, ClassicParam = 0 } }, player);
                    player.Items.AddItem(ring);
                    player.ItemEquipTable.EquipItem(ring);
                    StartWatch();
                    phase = 2;
                }
                else
                {
                    Write("done");
                    enabled = false;
                }
            }
        }

        void StartWatch()
        {
            steps.Clear();
            player.SetHealth(player.MaxHealth / 3);
            lastHp = player.CurrentHealth;
            watchUntil = Time.realtimeSinceStartup + WatchSeconds;
        }
    }
}
