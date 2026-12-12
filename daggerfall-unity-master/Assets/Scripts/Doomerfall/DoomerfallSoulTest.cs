// Doomerfall test only (-dfsoultest <file> [demo], tools/magic/souls.py): Soul Trap (goal magic 5). Once the game runs it
// gives the player a spellbook, an empty soul gem and a "Test Soul Trap" spell (the nearest monster within 4 m, 20 s,
// around the caster), full magicka, and arms the spell as the last one, so Doom's cast key (DoomerfallSoulTest.zs) casts
// it. When the gem fills it logs the gem's name, the item maker's Soul Bound list (DaggerfallItemMakerWindow reads
// GetEnchantmentSettings) and binds the soul into a dagger as the item maker does (SetEnchantments). Then it gives and
// equips an empty Azura's Star; Doom kills untrapped monsters (a bullet, a rocket's blast, a punch, a monster's kill, a
// death with no killer), and each star fill is logged, then the star is emptied again. Health is kept full.
// Starts itself from the flag; no game class calls it.

using System;
using System.IO;
using System.Reflection;
using DaggerfallConnect.FallExe;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.MagicAndEffects;
using DaggerfallWorkshop.Game.MagicAndEffects.MagicEffects;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallSoulTest : MonoBehaviour
    {
        static readonly FieldInfo LastCrowd = typeof(DoomerfallMagic).GetField("lastCrowd", BindingFlags.NonPublic | BindingFlags.Static);
        static readonly FieldInfo LastWasCrowd = typeof(DoomerfallMagic).GetField("lastWasCrowd", BindingFlags.NonPublic | BindingFlags.Static);

        string path;
        bool demo;
        DoomerfallPositionSync sync;
        float readyAt, healAt, emptyAt;
        int stage, starFills;
        DaggerfallUnityItem gem, star;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfsoultest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallSoulTest");
            DontDestroyOnLoad(host);
            DoomerfallSoulTest test = host.AddComponent<DoomerfallSoulTest>();
            test.path = args[at + 1];
            test.demo = at + 2 < args.Length && args[at + 2] == "demo";
            File.WriteAllText(args[at + 1], "soul test: started\n");
        }

        void Write(string line)
        {
            File.AppendAllText(path, string.Format("{0:F2} {1}\n", Time.realtimeSinceStartup, line));
        }

        void LateUpdate()
        {
            try { Step(); }
            catch (Exception e) { Write("error " + e.GetType().Name + " " + e.Message + " " + e.StackTrace); enabled = false; }
        }

        static EffectBundleSettings Spell()
        {
            EffectSettings fx = new EffectSettings
            {
                ChanceBase = 1, ChancePlus = 1, ChancePerLevel = 20,
                DurationBase = 20, DurationPlus = 1, DurationPerLevel = 20,
                MagnitudeBaseMin = 4, MagnitudeBaseMax = 4, MagnitudePlusMin = 1, MagnitudePlusMax = 1, MagnitudePerLevel = 20,
            };
            return new EffectBundleSettings
            {
                Version = EntityEffectBroker.CurrentSpellVersion,
                BundleType = BundleTypes.Spell,
                TargetType = TargetTypes.CasterOnly,
                ElementType = ElementTypes.Magic,
                Name = "Test Soul Trap",
                Tag = DoomerfallCrowdSpells.Marker,
                Effects = new[] { new EffectEntry(SoulTrap.EffectKey, fx) },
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
            if (!demo && Time.realtimeSinceStartup > healAt)
            {
                healAt = Time.realtimeSinceStartup + 0.25f;
                player.SetHealth(player.MaxHealth);
                player.SetMagicka(player.MaxMagicka);
            }
            if (stage == 0)
            {
                stage = 1;
                if (!player.Items.Contains(ItemGroups.MiscItems, (int)MiscItems.Spellbook))
                    player.Items.AddItem(ItemBuilder.CreateItem(ItemGroups.MiscItems, (int)MiscItems.Spellbook));
                gem = ItemBuilder.CreateItem(ItemGroups.MiscItems, (int)MiscItems.Soul_trap);
                gem.TrappedSoulType = MobileTypes.None;
                player.Items.AddItem(gem);
                EffectBundleSettings spell = Spell();
                player.AddSpell(spell);
                player.SetMagicka(player.MaxMagicka);
                LastCrowd.SetValue(null, spell);
                LastWasCrowd.SetValue(null, true);
                Write(string.Format("armed '{0}', cost {1:0.000}, empty gem '{2}'", spell.Name,
                    DoomerfallCrowdSpells.BundleCost(spell.Effects, spell.TargetType), gem.LongName));
                if (demo)
                {
                    stage = 99;
                    enabled = false;
                }
                return;
            }
            if (stage == 1 && gem.TrappedSoulType != MobileTypes.None)
            {
                stage = 2;
                Write(string.Format("gem filled: type {0} doom soul {1} value {2} name '{3}' soul '{4}'", (int)gem.TrappedSoulType,
                    DoomerfallSouls.IsDoomSoul(gem.TrappedSoulType), (int)gem.TrappedSoulType - DoomerfallSouls.Base, gem.LongName, DoomerfallSouls.SoulName(gem)));
                IEntityEffect bound = GameManager.Instance.EntityEffectBroker.GetEffectTemplate(SoulBound.EffectKey);
                EnchantmentSettings[] list = bound.GetEnchantmentSettings();
                EnchantmentSettings? pick = null;
                foreach (EnchantmentSettings s in list)
                {
                    Write(string.Format("item maker lists: {0} '{1}' param {2} cost {3}", s.PrimaryDisplayName, s.SecondaryDisplayName, s.ClassicParam, s.EnchantCost));
                    if (s.ClassicParam == (short)gem.TrappedSoulType) pick = s;
                }
                if (pick == null)
                {
                    Write("error: the item maker does not list the soul");
                    return;
                }
                DaggerfallUnityItem dagger = ItemBuilder.CreateWeapon(Weapons.Dagger, WeaponMaterialTypes.Iron);
                player.Items.AddItem(dagger);
                dagger.SetEnchantments(new[] { pick.Value }, player);
                bool gemGone = !player.Items.Contains(gem);
                string powers = "";
                foreach (DaggerfallConnect.Arena2.TextFile.Token t in dagger.GetMacroDataSource().MagicPowers(DaggerfallConnect.Arena2.TextFile.Formatting.Text) ?? new DaggerfallConnect.Arena2.TextFile.Token[0])
                    powers += t.text + ";";
                Write(string.Format("bound into a dagger: gem used up {0}, dagger powers '{1}'", gemGone, powers));

                star = new DaggerfallUnityItem(ItemGroups.Artifacts, (int)ArtifactsSubTypes.Azuras_Star);
                player.Items.AddItem(star);
                player.ItemEquipTable.EquipItem(star, true, false);
                Write(string.Format("star equipped: '{0}' is star {1}, waiting {2}", star.LongName,
                    star.ContainsEnchantment(EnchantmentTypes.SpecialArtifactEffect, (short)ArtifactsSubTypes.Azuras_Star), DoomerfallSouls.StarWaiting(player)));
                return;
            }
            // Each fill is logged, then the star is emptied a second later so Doom's next kill can fill it again.
            if (stage == 2 && star != null && star.TrappedSoulType != MobileTypes.None)
            {
                stage = 3;
                emptyAt = Time.realtimeSinceStartup + 1f;
                Write(string.Format("star filled {0}: value {1} name '{2}', waiting {3}", ++starFills, (int)star.TrappedSoulType - DoomerfallSouls.Base, star.LongName,
                    DoomerfallSouls.StarWaiting(player)));
                return;
            }
            if (stage == 3 && Time.realtimeSinceStartup > emptyAt)
            {
                stage = 2;
                star.TrappedSoulType = MobileTypes.None;
                Write(string.Format("star emptied: waiting {0}", DoomerfallSouls.StarWaiting(player)));
            }
        }
    }
}
