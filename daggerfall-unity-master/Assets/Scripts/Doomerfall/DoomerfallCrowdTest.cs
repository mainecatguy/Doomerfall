// Doomerfall test only (-dfcrowdtest <file>, tools/magic/crowd.py): spells on enemies (goal magic 6). Once the game
// runs it logs the owner's price table from the cost formula, shows the spellmaker's effect editor for Paralyze and logs
// its labels and cost, then gives the player a spellbook with six test spells (the touch one last, so the key recasts it) on enemies and casts the first through the
// spellbook's choice path. After each cast it arms the next as the last spell, so Doom's cast key (sent by
// DoomerfallCrowdTest.zs) casts it; the last step is left unarmed, so the key recasts. Health is kept full.
// Starts itself from the flag; no game class calls it.

using System;
using System.IO;
using System.Reflection;
using DaggerfallConnect;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.MagicAndEffects;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallCrowdTest : MonoBehaviour
    {
        static readonly Type Magic = typeof(DoomerfallMagic);
        static readonly FieldInfo LastCrowd = Magic.GetField("lastCrowd", BindingFlags.NonPublic | BindingFlags.Static);
        static readonly FieldInfo LastWasCrowd = Magic.GetField("lastWasCrowd", BindingFlags.NonPublic | BindingFlags.Static);
        static readonly FieldInfo CrowdCasts = Magic.GetField("crowdCasts", BindingFlags.NonPublic | BindingFlags.Static);

        // name, effect key, target, enemies, seconds, radius (flat: plus 1 per 20 levels adds nothing at level 1)
        static readonly object[][] Spells =
        {
            new object[] { "Test Paralyze", "Paralyze", TargetTypes.CasterOnly, 3, 4, 10 },
            new object[] { "Test Silence", "Silence", TargetTypes.CasterOnly, 8, 5, 10 },
            new object[] { "Test Pacify", "Pacify-Humanoid", TargetTypes.CasterOnly, 8, 8, 10 },
            new object[] { "Test Charm", "Charm", TargetTypes.CasterOnly, 2, 10, 10 },
            new object[] { "Test Range Paralyze", "Paralyze", TargetTypes.SingleTargetAtRange, 2, 3, 4 },
            new object[] { "Test Touch Paralyze", "Paralyze", TargetTypes.ByTouch, 1, 3, 2 },
        };
        static readonly int[][] Table =
        {
            new[] { 1, 5, 2 }, new[] { 1, 10, 2 }, new[] { 1, 60, 2 }, new[] { 3, 3, 5 }, new[] { 5, 3, 6 }, new[] { 5, 5, 6 },
            new[] { 5, 10, 8 }, new[] { 10, 5, 10 }, new[] { 10, 10, 10 }, new[] { 15, 10, 15 }, new[] { 20, 20, 15 }, new[] { 30, 10, 15 },
            new[] { 30, 30, 20 }, new[] { 60, 10, 20 }, new[] { 60, 60, 20 }, new[] { 100, 60, 20 },
        };

        string path;
        DoomerfallPositionSync sync;
        float readyAt, healAt;
        int stage, seenCasts, armed;
        bool demo;
        DaggerfallEffectSettingsEditorWindow editor;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfcrowdtest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallCrowdTest");
            DontDestroyOnLoad(host);
            DoomerfallCrowdTest test = host.AddComponent<DoomerfallCrowdTest>();
            test.path = args[at + 1];
            test.demo = at + 2 < args.Length && args[at + 2] == "demo";   // play.bat: only the spellbook and full magicka, once
            File.WriteAllText(args[at + 1], "crowd test: started\n");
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

        static EffectBundleSettings Spell(object[] s)
        {
            int enemies = (int)s[3], seconds = (int)s[4], radius = (int)s[5];
            EffectSettings fx = new EffectSettings
            {
                ChanceBase = enemies, ChancePlus = 1, ChancePerLevel = 20,
                DurationBase = seconds, DurationPlus = 1, DurationPerLevel = 20,
                MagnitudeBaseMin = radius, MagnitudeBaseMax = radius, MagnitudePlusMin = 1, MagnitudePlusMax = 1, MagnitudePerLevel = 20,
            };
            return new EffectBundleSettings
            {
                Version = EntityEffectBroker.CurrentSpellVersion,
                BundleType = BundleTypes.Spell,
                TargetType = (TargetTypes)s[2],
                ElementType = ElementTypes.Magic,
                Name = (string)s[0],
                Effects = new[] { new EffectEntry((string)s[1], fx) },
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
            }
            if (stage == 0)
            {
                stage = 1;
                foreach (int[] row in Table)
                    Write(string.Format("table {0} {1} {2}: {3:0.0000} {4:0.0000}", row[0], row[1], row[2],
                        DoomerfallCrowdSpells.Cost(0, row[0], row[1], row[2], 0), DoomerfallCrowdSpells.Cost(0, row[0], row[1], row[2], 100)));
                if (!demo)
                    ShowEditor();
                return;
            }
            if (stage == 1)
            {
                stage = 2;
                ReadEditor();
                if (player.Items.GetItem(ItemGroups.MiscItems, (int)MiscItems.Spellbook) == null)
                    player.Items.AddItem(ItemBuilder.CreateItem(ItemGroups.MiscItems, (int)MiscItems.Spellbook));
                foreach (object[] s in Spells)
                    player.AddSpell(Spell(s));
                for (int k = 0; k < player.SpellbookCount(); k++)
                {
                    EffectBundleSettings b;
                    if (player.GetSpell(k, out b) && b.Name.StartsWith("Test "))
                        Write(string.Format("spellbook {0}: {1}", b.Name, DoomerfallCrowdSpells.CostText(b.Effects, b.TargetType, -1)));
                }
                player.CurrentMagicka = 10;
                Write(string.Format("prepared: level {0} magicka {1} alteration {2} mysticism {3} thaumaturgy {4}", player.Level, player.CurrentMagicka,
                    player.Skills.GetLiveSkillValue(DFCareer.Skills.Alteration), player.Skills.GetLiveSkillValue(DFCareer.Skills.Mysticism),
                    player.Skills.GetLiveSkillValue(DFCareer.Skills.Thaumaturgy)));
                if (demo)
                {
                    player.CurrentMagicka = player.MaxMagicka;
                    Write("demo: spellbook ready");
                    enabled = false;
                    return;
                }
                Arm(0);
                return;
            }
            int now = (int)CrowdCasts.GetValue(null);
            if (now != seenCasts)
            {
                seenCasts = now;
                Write(string.Format("cast seen {0}: magicka {1}", now, player.CurrentMagicka));
                if (armed + 1 < Spells.Length)
                    Arm(armed + 1);
                else
                    Write("last step: not armed, the key recasts");
            }
        }

        void Arm(int i)
        {
            armed = i;
            LastCrowd.SetValue(null, Spell(Spells[i]));
            LastWasCrowd.SetValue(null, true);
            GameManager.Instance.PlayerEntity.CurrentMagicka = 10;
            Write(string.Format("armed {0} {1}", i, Spells[i][0]));
        }

        void ShowEditor()
        {
            try
            {
                // Set up as a push would, without pushing: a pushed window opens a Daggerfall menu in Doom.
                editor = new DaggerfallEffectSettingsEditorWindow(DaggerfallUI.UIManager);
                editor.EffectTemplate = GameManager.Instance.EntityEffectBroker.GetEffectTemplate("Paralyze");
                typeof(DaggerfallEffectSettingsEditorWindow).GetMethod("Setup", BindingFlags.NonPublic | BindingFlags.Instance).Invoke(editor, null);
                Write("editor set up");
            }
            catch (Exception e) { Write("editor setup problem " + (e.InnerException ?? e).ToString().Replace('\n', '|')); editor = null; }
        }

        void ReadEditor()
        {
            if (editor == null)
                return;
            try
            {
                EffectSettings fx = new EffectSettings { ChanceBase = 5, ChancePlus = 1, ChancePerLevel = 20, DurationBase = 10, DurationPlus = 1, DurationPerLevel = 20,
                    MagnitudeBaseMin = 8, MagnitudeBaseMax = 8, MagnitudePlusMin = 1, MagnitudePlusMax = 1, MagnitudePerLevel = 20 };
                editor.EffectEntry = new EffectEntry("Paralyze", fx);
                MethodInfo update = typeof(DaggerfallEffectSettingsEditorWindow).GetMethod("UpdateCosts", BindingFlags.NonPublic | BindingFlags.Instance);
                update.Invoke(editor, null);
                TextLabel cost = (TextLabel)typeof(DaggerfallEffectSettingsEditorWindow).GetField("spellCostLabel", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(editor);
                string labels = "";
                foreach (BaseScreenComponent c in editor.NativePanel.Components)
                {
                    Panel p = c as Panel;
                    if (p != null && p.Enabled)
                        foreach (BaseScreenComponent l in p.Components)
                            if (l is TextLabel && (((TextLabel)l).Text == "Seconds" || ((TextLabel)l).Text == "Enemies" || ((TextLabel)l).Text == "Radius"))
                                labels += ((TextLabel)l).Text + " ";
                }
                UpDownSpinner baseMax = (UpDownSpinner)typeof(DaggerfallEffectSettingsEditorWindow).GetField("magnitudeBaseMaxSpinner", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(editor);
                Write(string.Format("editor Paralyze 5 enemies 10 s 8 m: cost '{0}' labels '{1}' radius max spinner {2}", cost.Text, labels.Trim(), baseMax.Enabled ? "shown" : "hidden"));
            }
            catch (Exception e) { Write("editor problem " + (e.InnerException ?? e).ToString().Replace('\n', '|')); }
        }
    }
}
