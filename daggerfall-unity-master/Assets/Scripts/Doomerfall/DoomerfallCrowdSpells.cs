// Doomerfall: spells on enemies (goal magic 6; owner design gamedesign/decisions/20261205-crowd-control-spells-owner.md,
// full note work/notes/20261205-enemy-spell-effects-fun-proposal.md). Paralyze, Silence (Ranged Attack Suppression),
// Pacify and Charm (Turncoat) each hit the X nearest monsters within Z metres for Y seconds, with no Chance roll and no
// saving throw. Daggerfall's three spellmaker sliders hold the numbers: Chance is "Enemies" (X), Duration counts seconds
// (Y), and Magnitude's minimum is "Radius" in metres (Z, one value). Each is "base + plus per N levels" at the caster's
// level. This class holds the rules: the caps, the cost (fractional, no 5-point minimum), the standard settings that
// the shop spells and old spells are converted to, the spellmaker's labels and the fraction carry of magicka.
// DoomerfallMagic casts these spells; Doom (DoomerfallCrowd.zs) picks the monsters. Nothing here runs outside a bridge
// session: Daggerfall's own rules apply then.

using System;
using DaggerfallConnect;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Formulas;
using DaggerfallWorkshop.Game.MagicAndEffects;
using DaggerfallWorkshop.Game.Serialization;
using DaggerfallWorkshop.Game.UserInterface;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallCrowdSpells
    {
        internal const int EnemiesCap = 100, RadiusCap = 20;
        // Soul Trap (goal magic 5) is the fifth: it uses the same numbers, and a trapped monster's death fills a soul gem
        // (DoomerfallSouls). Its share is Pacify's: it does nothing to the fight.
        static readonly int[] SecondsCap = { 60, 120, 120, 120, 120 };       // Dfb.CROWD_* order
        static readonly double[] CostShare = { 1.0, 0.5, 1.0 / 3, 0.75, 1.0 / 3 };
        static readonly string[] Names = { "Paralyze", "Silence", "Pacify", "Charm", "Soul Trap" };

        // Standard settings (shops and converted spells): base, plus, per N levels for enemies, seconds, radius.
        static readonly int[][] Standard =
        {
            new[] { 2, 1, 2, 3, 1, 4, 5, 1, 4 },    // Paralyze
            new[] { 4, 1, 2, 6, 1, 2, 6, 1, 4 },    // Ranged Attack Suppression
            new[] { 3, 1, 2, 20, 2, 1, 6, 1, 4 },   // Pacify
            new[] { 1, 1, 4, 8, 1, 2, 4, 1, 4 },    // Charm
            new[] { 1, 1, 4, 10, 2, 1, 4, 1, 4 },   // Soul Trap
        };

        internal static bool Active { get { return DoomerfallBridge.SessionActive; } }

        /// <summary>Dfb.CROWD_* for an effect key, or -1 for any other effect.</summary>
        internal static int Index(string key)
        {
            if (string.IsNullOrEmpty(key)) return -1;
            if (key == "Paralyze") return Dfb.CROWD_PARALYZE;
            if (key == "Silence") return Dfb.CROWD_SILENCE;
            if (key.StartsWith("Pacify-")) return Dfb.CROWD_PACIFY;
            if (key == "Charm") return Dfb.CROWD_CHARM;
            if (key == "SoulTrap") return Dfb.CROWD_SOUL_TRAP;
            return -1;
        }

        internal static int CrowdCount(EffectEntry[] effects)
        {
            int n = 0;
            if (effects != null)
                foreach (EffectEntry e in effects)
                    if (Index(e.Key) >= 0) n++;
            return n;
        }

        internal struct Size { public int Enemies, Seconds, Radius; }

        static int Grow(int b, int plus, int per, int level)
        {
            return b + plus * (level / Math.Max(1, per));
        }

        /// <summary>The spell's numbers at this level, capped.</summary>
        internal static Size SizeAt(EffectSettings s, int index, int level)
        {
            return new Size
            {
                Enemies = Mathf.Clamp(Grow(s.ChanceBase, s.ChancePlus, s.ChancePerLevel, level), 1, EnemiesCap),
                Seconds = Mathf.Clamp(Grow(s.DurationBase, s.DurationPlus, s.DurationPerLevel, level), 1, SecondsCap[index]),
                Radius = Mathf.Clamp(Grow(s.MagnitudeBaseMin, s.MagnitudePlusMin, s.MagnitudePerLevel, level), 1, RadiusCap),
            };
        }

        static double Knee(double v) { return v <= 10 ? v : 10 * Math.Sqrt(v / 10); }

        /// <summary>The owner's cost formula: Paralyze's price times the effect's share.</summary>
        internal static double Cost(int index, int enemies, int seconds, int radius, int skill)
        {
            double paralyze = (Math.Pow(Knee(enemies) * Knee(seconds), 1.25) / 160 + 0.02 * radius) * (1 - Mathf.Clamp(skill, 0, 100) / 200.0);
            return paralyze * CostShare[index];
        }

        static int Level(DaggerfallEntity caster) { return caster != null ? caster.Level : GameManager.Instance.PlayerEntity.Level; }

        /// <summary>Magicka for one crowd effect at the caster's level and live school skill, or -1 for another effect.</summary>
        internal static double EffectCost(EffectEntry entry, DaggerfallEntity caster = null)
        {
            int index = Index(entry.Key);
            if (index < 0) return -1;
            IEntityEffect template = GameManager.Instance.EntityEffectBroker.GetEffectTemplate(entry.Key);
            DaggerfallEntity who = caster ?? GameManager.Instance.PlayerEntity;
            int skill = template != null ? who.Skills.GetLiveSkillValue((DFCareer.Skills)template.Properties.MagicSkill) : 0;
            Size size = SizeAt(entry.Settings, index, Level(caster));
            return Cost(index, size.Enemies, size.Seconds, size.Radius, skill);
        }

        /// <summary>A spell's magicka when it holds crowd effects: theirs exactly, plus Daggerfall's own price for the
        /// rest. -1 when it holds none, so Daggerfall's own cost stands.</summary>
        internal static double BundleCost(EffectEntry[] effects, TargetTypes target, DaggerfallEntity caster = null)
        {
            if (!Active || CrowdCount(effects) == 0) return -1;
            double total = 0;
            var others = new System.Collections.Generic.List<EffectEntry>();
            foreach (EffectEntry e in effects)
            {
                double c = EffectCost(e, caster);
                if (c >= 0) total += c;
                else if (!string.IsNullOrEmpty(e.Key)) others.Add(e);
            }
            if (others.Count > 0)
                total += FormulaHelper.CalculateTotalEffectCosts(others.ToArray(), target, caster).spellPointCost;
            return total;
        }

        internal static string Format(double cost)
        {
            return cost < 10 ? cost.ToString("0.00") : cost < 100 ? cost.ToString("0.0") : cost.ToString("0");
        }

        // ---- display hooks (one line each in Daggerfall's windows) ----

        /// <summary>The spellmaker's and spellbook's cost text: fractional for spells with crowd effects.</summary>
        internal static string CostText(EffectEntry[] effects, TargetTypes target, int daggerfallCost)
        {
            double c = BundleCost(effects, target);
            return c >= 0 ? Format(c) : daggerfallCost.ToString();
        }

        /// <summary>The effect editor's cost text for one effect.</summary>
        internal static string CostText(EffectEntry entry, int daggerfallCost)
        {
            double c = Active ? EffectCost(entry) : -1;
            return c >= 0 ? Format(c) : daggerfallCost.ToString();
        }

        static Panel editorParent;
        static Panel[] editorLabels;

        /// <summary>DaggerfallEffectSettingsEditorWindow.InitControlState: for a crowd effect, all three rows on, labelled
        /// Seconds, Enemies and Radius, with one radius value and the caps as ranges. Spinners in the window's order:
        /// duration base, plus, per; chance base, plus, per; magnitude base min, base max, plus min, plus max, per.</summary>
        internal static void EditorShown(IEntityEffect template, Panel parent, UpDownSpinner[] s)
        {
            int index = Active && template != null ? Index(template.Key) : -1;
            if (parent != editorParent)
            {
                editorParent = parent;
                editorLabels = new Panel[3];
                string[] text = { "Seconds", "Enemies", "Radius" };
                for (int i = 0; i < 3; i++)
                {
                    editorLabels[i] = DaggerfallUI.AddPanel(new Rect(3, 93 + 20 * i, 58, 15), parent);
                    editorLabels[i].BackgroundColor = new Color32(36, 28, 20, 255);
                    TextLabel label = DaggerfallUI.AddTextLabel(DaggerfallUI.DefaultFont, new Vector2(3, 4), text[i], editorLabels[i]);
                    label.TextColor = DaggerfallUI.DaggerfallDefaultTextColor;
                }
            }
            foreach (Panel p in editorLabels)
                p.Enabled = index >= 0;
            if (index < 0)
            {
                s[0].SetRange(1, 60); s[1].SetRange(1, 60);
                s[6].SetRange(1, 100); s[7].SetRange(1, 100); s[8].SetRange(1, 100); s[9].SetRange(1, 100);
                return;
            }
            foreach (UpDownSpinner spinner in s)
                spinner.Enabled = true;
            s[7].Enabled = false;   // one radius value: the minimum spinners hold it
            s[9].Enabled = false;
            s[0].SetRange(1, SecondsCap[index]); s[1].SetRange(1, SecondsCap[index]);
            s[3].SetRange(1, EnemiesCap); s[4].SetRange(1, EnemiesCap);
            s[6].SetRange(1, RadiusCap); s[8].SetRange(1, RadiusCap);
        }

        // ---- conversion ----

        static EffectSettings StandardSettings(int index)
        {
            int[] v = Standard[index];
            return new EffectSettings
            {
                ChanceBase = v[0], ChancePlus = v[1], ChancePerLevel = v[2],
                DurationBase = v[3], DurationPlus = v[4], DurationPerLevel = v[5],
                MagnitudeBaseMin = v[6], MagnitudeBaseMax = v[6], MagnitudePlusMin = v[7], MagnitudePlusMax = v[7], MagnitudePerLevel = v[8],
            };
        }

        /// <summary>An old crowd effect has no radius: Daggerfall never used Magnitude for these effects, and the
        /// spellmaker's radius is at least 1.</summary>
        static bool Old(EffectEntry e)
        {
            return Index(e.Key) >= 0 && e.Settings.MagnitudeBaseMin <= 0 && e.Settings.MagnitudePlusMin <= 0;
        }

        /// <summary>EntityEffectBroker.ClassicEffectRecordToEffectEntry: a classic spell's crowd effect (the shop spells
        /// from SPELLS.STD, and classic spells on items) gets the standard settings.</summary>
        internal static void ConvertClassic(ref EffectEntry entry)
        {
            if (Active && Old(entry))
                entry.Settings = StandardSettings(Index(entry.Key));
        }

        /// <summary>The Tag of a spellbook spell whose crowd effects already use the new numbers. Daggerfall's own
        /// spellmaker also wrote a radius of 1 or more for these effects (its magnitude spinners never go below 1), so the
        /// numbers alone cannot tell an old spell from a new one.</summary>
        internal const string Marker = "doomerfall-crowd-1";

        /// <summary>DaggerfallSpellMakerWindow: a spell made in the new spellmaker keeps its numbers on load.</summary>
        internal static void Mark(ref EffectBundleSettings spell)
        {
            if (Active && CrowdCount(spell.Effects) > 0 && string.IsNullOrEmpty(spell.Tag))
                spell.Tag = Marker;
        }

        static void Note(string line)
        {
            Debug.Log(line);
            DoomerfallBridge bridge = UnityEngine.Object.FindObjectOfType<DoomerfallBridge>();   // only after a load, rarely
            if (bridge != null)
                bridge.LogLine(line);
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Init()
        {
            SaveLoadManager.OnLoad += OnLoad;
        }

        /// <summary>After a load: every crowd effect of a spellbook spell without the Marker (an old Daggerfall spell, or a
        /// shop spell not yet marked) gets the standard settings for its effect, since its Chance, its Duration in rounds and
        /// its magnitude do not translate; the spell is then marked. A spell that cannot be converted is dropped. A load
        /// never fails because of a spell.</summary>
        static void OnLoad(SaveData_v1 data)
        {
            if (!Active)
                return;
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            for (int i = player.SpellbookCount() - 1; i >= 0; i--)
            {
                EffectBundleSettings spell;
                string name = "?";
                try
                {
                    if (!player.GetSpell(i, out spell) || spell.Effects == null || spell.Tag == Marker)
                        continue;
                    name = spell.Name;
                    bool changed = false;
                    EffectEntry[] effects = (EffectEntry[])spell.Effects.Clone();
                    for (int k = 0; k < effects.Length; k++)
                    {
                        if (Index(effects[k].Key) < 0)
                            continue;
                        int index = Index(effects[k].Key);
                        EffectSettings before = effects[k].Settings;
                        effects[k].Settings = StandardSettings(index);
                        changed = true;
                        Note(string.Format("Doomerfall spells: converted '{0}' {1} (chance {2}+{3}/{4}, duration {5}+{6}/{7}) to enemies {8}+{9}/{10}, seconds {11}+{12}/{13}, radius {14}+{15}/{16}",
                            name, effects[k].Key, before.ChanceBase, before.ChancePlus, before.ChancePerLevel, before.DurationBase, before.DurationPlus, before.DurationPerLevel,
                            effects[k].Settings.ChanceBase, effects[k].Settings.ChancePlus, effects[k].Settings.ChancePerLevel,
                            effects[k].Settings.DurationBase, effects[k].Settings.DurationPlus, effects[k].Settings.DurationPerLevel,
                            effects[k].Settings.MagnitudeBaseMin, effects[k].Settings.MagnitudePlusMin, effects[k].Settings.MagnitudePerLevel));
                    }
                    if (changed)
                    {
                        spell.Effects = effects;
                        if (string.IsNullOrEmpty(spell.Tag))
                            spell.Tag = Marker;
                        player.SetSpell(i, spell);
                    }
                }
                catch (Exception e)
                {
                    try { player.DeleteSpell(i); } catch (Exception) { }
                    Note(string.Format("Doomerfall spells: dropped '{0}' from the spellbook, it could not be converted: {1}", name, e.Message));
                }
            }
        }

        // ---- magicka with fractions ----

        /// <summary>The pool with its fraction: Daggerfall's whole points less what has been spent past them.</summary>
        internal static double Pool(PlayerEntity player) { return player.CurrentMagicka - player.MagickaDebt; }

        /// <summary>Spends a fractional cost: whole points come off Daggerfall's pool, the rest is carried.</summary>
        internal static void Spend(PlayerEntity player, double cost)
        {
            double total = player.MagickaDebt + Math.Max(0, cost);
            int whole = (int)Math.Floor(total + 1e-9);
            if (whole > 0)
                player.DecreaseMagicka(whole);
            player.MagickaDebt = Math.Max(0, total - whole);
        }

        internal static string Name(int index) { return Names[index]; }
    }
}
