// Doomerfall test only (-dfmagictest <file>, tools/magic): once the game runs, gives the player a spellbook with six
// caster-only test spells (Heal Health, Fortify Strength, Levitate, True Invisibility, Light, Shield), full magicka and
// half health. Doom's cast key (sent by the test) then casts them: before each cast this sets Daggerfall's last spell to
// the next one, so the key's Recast readies it and Daggerfall casts it. After each release it logs magicka, the school
// skill's uses, health, Strength and which effects are on. Once all six are cast, it uses a ring with Cast When Used
// (a classic caster-only Heal Health spell) as Daggerfall's inventory Use does, and logs health before and after.
// With "demo" after the file (the review play.bat), it only gives the spells, skills and magicka: no arming, no ring.
// Starts itself from the flag; no game class calls it.

using System;
using System.IO;
using System.Reflection;
using DaggerfallConnect;
using DaggerfallConnect.FallExe;
using DaggerfallConnect.Save;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Formulas;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.MagicAndEffects;
using DaggerfallWorkshop.Game.MagicAndEffects.MagicEffects;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallMagicTest : MonoBehaviour
    {
        static readonly FieldInfo LastSpell = typeof(EntityEffectManager).GetField("lastSpell", BindingFlags.NonPublic | BindingFlags.Instance);
        static readonly string[] Keys = { HealHealth.EffectKey, FortifyStrength.EffectKey, Levitate.EffectKey, InvisibilityTrue.EffectKey, LightNormal.EffectKey, Shield.EffectKey };
        static readonly DFCareer.MagicSkills[] Schools = { DFCareer.MagicSkills.Restoration, DFCareer.MagicSkills.Restoration, DFCareer.MagicSkills.Thaumaturgy,
            DFCareer.MagicSkills.Illusion, DFCareer.MagicSkills.Illusion, DFCareer.MagicSkills.Alteration };

        string path;
        DoomerfallPositionSync sync;
        EntityEffectManager manager;
        float readyAt, ringAt, ringCheckAt;
        bool prepared, ringDone, armPending, demo;
        int next;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfmagictest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallMagicTest");
            DontDestroyOnLoad(host);
            DoomerfallMagicTest test = host.AddComponent<DoomerfallMagicTest>();
            test.path = args[at + 1];
            test.demo = at + 2 < args.Length && args[at + 2] == "demo";
            File.WriteAllText(args[at + 1], "magic test: started\n");
        }

        void Write(string line)
        {
            File.AppendAllText(path, string.Format("{0:F2} {1}\n", Time.realtimeSinceStartup, line));
        }

        void LateUpdate()
        {
            try { Step(); }
            catch (Exception e) { Write("error " + e.GetType().Name + " " + e.Message); enabled = false; }
        }

        static EffectBundleSettings Spell(string key, int magnitude)
        {
            EffectSettings fx = new EffectSettings { DurationBase = 10, DurationPerLevel = 1, ChanceBase = 100, ChancePerLevel = 1, MagnitudeBaseMin = magnitude, MagnitudeBaseMax = magnitude, MagnitudePerLevel = 1 }; // per-level 0 divides by zero in Daggerfall's cost formula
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

        void Step()
        {
            if (!GameManager.HasInstance)
                return;
            if (!sync)
                sync = FindObjectOfType<DoomerfallPositionSync>();
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            if (!sync || !sync.InGame || GameManager.Instance.SaveLoadManager.LoadInProgress || player == null)
                return;
            if (readyAt == 0)
                readyAt = Time.realtimeSinceStartup + 1f;
            if (Time.realtimeSinceStartup < readyAt)
                return;
            manager = GameManager.Instance.PlayerEffectManager;
            if (!prepared)
            {
                prepared = true;
                if (player.Items.GetItem(ItemGroups.MiscItems, (int)MiscItems.Spellbook) == null)
                    player.Items.AddItem(ItemBuilder.CreateItem(ItemGroups.MiscItems, (int)MiscItems.Spellbook));
                for (int i = 0; i < Keys.Length; i++)
                    player.AddSpell(Spell(Keys[i], i == 5 ? 30 : i == 0 ? 15 : 10));
                foreach (DFCareer.MagicSkills school in Schools) // a level-1 character cannot afford most test spells
                    player.Skills.SetPermanentSkillValue((DFCareer.Skills)((int)school + (int)DFCareer.Skills.Destruction - (int)DFCareer.MagicSkills.Destruction), 100);
                player.CurrentMagicka = player.MaxMagicka;
                player.SetHealth(player.MaxHealth / 2);
                if (demo)
                {
                    enabled = false;
                    Write("demo: spells given");
                    return;
                }
                manager.OnCastReadySpell += Released;
                Arm();
                Write(string.Format("prepared: spells {0} magicka {1}/{2} hp {3}/{4} str {5}", player.SpellbookCount(), player.CurrentMagicka, player.MaxMagicka,
                    player.CurrentHealth, player.MaxHealth, player.Stats.LiveStrength));
                return;
            }
            if (armPending)
            {
                armPending = false; // Daggerfall sets its last spell after OnCastReadySpell, so arm a frame later
                Arm();
            }
            if (next >= Keys.Length && !ringDone && ringAt > 0 && Time.realtimeSinceStartup > ringAt)
                UseRing(player);
            if (ringDone && ringCheckAt > 0 && Time.realtimeSinceStartup > ringCheckAt)
            {
                ringCheckAt = 0;
                Write(string.Format("ring later: hp {0}/{1}", player.CurrentHealth, player.MaxHealth));
            }
        }

        void Arm()
        {
            if (next >= Keys.Length)
                return;
            EffectBundleSettings settings;
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            for (int i = 0; i < player.SpellbookCount(); i++)
                if (player.GetSpell(i, out settings) && settings.Name == "Test " + Keys[next])
                {
                    LastSpell.SetValue(manager, new EntityEffectBundle(settings, GameManager.Instance.PlayerEntityBehaviour));
                    Write("cost " + FormulaHelper.CalculateTotalEffectCosts(settings.Effects, settings.TargetType, player, settings.MinimumCastingCost).spellPointCost);
                }
            player.CurrentMagicka = player.MaxMagicka; // each test spell costs most of a level-1 pool
            Write(string.Format("armed {0} {1}, magicka {2}", next, Keys[next], player.CurrentMagicka));
        }

        void Released(EntityEffectBundle spell)
        {
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            int school = (int)Schools[Math.Min(next, Schools.Length - 1)] + (int)DFCareer.Skills.Destruction - (int)DFCareer.MagicSkills.Destruction;
            Write(string.Format("released {0} '{1}': magicka {2}/{3} uses {4} {5} hp {6}/{7} str {8} levitate {9} invisible {10} light {11} shield {12}",
                next, spell.Settings.Name, player.CurrentMagicka, player.MaxMagicka, (DFCareer.Skills)school, player.SkillUses[school],
                player.CurrentHealth, player.MaxHealth, player.Stats.LiveStrength, manager.FindIncumbentEffect<Levitate>() != null, player.IsInvisible,
                manager.FindIncumbentEffect<LightNormal>() != null, manager.FindIncumbentEffect<Shield>() != null));
            next++;
            armPending = true;
            if (next >= Keys.Length)
                ringAt = Time.realtimeSinceStartup + 8f;
        }

        void UseRing(PlayerEntity player)
        {
            ringDone = true;
            int id = -1;
            SpellRecord.SpellRecordData record;
            EffectBundleSettings settings;
            for (int i = 0; i < 120 && id < 0; i++)
                if (GameManager.Instance.EntityEffectBroker.GetClassicSpellRecord(i, out record) &&
                    GameManager.Instance.EntityEffectBroker.ClassicSpellRecordDataToEffectBundleSettings(record, BundleTypes.Spell, out settings) &&
                    settings.TargetType == TargetTypes.CasterOnly && Array.Exists(settings.Effects, e => e.Key == HealHealth.EffectKey))
                    id = i;
            DaggerfallUnityItem ring = ItemBuilder.CreateItem(ItemGroups.Jewellery, (int)Jewellery.Ring);
            ring.SetEnchantments(new[] { new EnchantmentSettings { Version = 1, EffectKey = CastWhenUsed.EffectKey, ClassicType = EnchantmentTypes.CastWhenUsed, ClassicParam = (short)id } }, player);
            player.Items.AddItem(ring);
            player.SetHealth(player.MaxHealth / 3);
            int before = player.CurrentHealth;
            manager.DoItemEnchantmentPayloads(EnchantmentPayloadFlags.Used, ring, player.Items);
            ringCheckAt = Time.realtimeSinceStartup + 6f;
            Write(string.Format("ring: classic spell {0}, hp {1} -> {2} (max {3})", id, before, player.CurrentHealth, player.MaxHealth));
        }
    }
}
