// Doomerfall test only (-dfqalevitate <log file>, tools/qa/qa.py start --levitate): setup for the QA bot. Once the game
// runs, gives the player a spellbook with a caster-only Levitate spell (Daggerfall's own Levitate effect) and makes it
// Daggerfall's last spell, so Doom's cast key (netevent df_cast, which the bot sends exactly as the key does) recasts it
// through the normal cast path. Thaumaturgy is set to 100 and magicka is refilled after every cast, so the bot never runs
// dry. Starts itself from the flag; no game class calls it.

using System;
using System.IO;
using System.Reflection;
using DaggerfallConnect;
using DaggerfallConnect.Save;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.MagicAndEffects;
using DaggerfallWorkshop.Game.MagicAndEffects.MagicEffects;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallQaLevitateTest : MonoBehaviour
    {
        static readonly FieldInfo LastSpell = typeof(EntityEffectManager).GetField("lastSpell", BindingFlags.NonPublic | BindingFlags.Instance);

        string path;
        DoomerfallPositionSync sync;
        EntityEffectManager manager;
        EntityEffectBundle bundle;
        float readyAt;
        bool prepared, wasOn;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfqalevitate");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallQaLevitateTest");
            DontDestroyOnLoad(host);
            DoomerfallQaLevitateTest test = host.AddComponent<DoomerfallQaLevitateTest>();
            test.path = args[at + 1];
            File.WriteAllText(test.path, "qa levitate: started\n");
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
                // Daggerfall's own Levitate spell from SPELLS.STD, as a spell maker or guild would sell it.
                EffectBundleSettings spell = new EffectBundleSettings();
                bool found = false;
                SpellRecord.SpellRecordData record;
                for (int i = 0; i < 120 && !found; i++)
                    found = GameManager.Instance.EntityEffectBroker.GetClassicSpellRecord(i, out record) &&
                        GameManager.Instance.EntityEffectBroker.ClassicSpellRecordDataToEffectBundleSettings(record, BundleTypes.Spell, out spell) &&
                        spell.TargetType == TargetTypes.CasterOnly && spell.Effects.Length == 1 && spell.Effects[0].Key == Levitate.EffectKey;
                if (!found)
                {
                    Write("error: no classic Levitate spell");
                    enabled = false;
                    return;
                }
                player.AddSpell(spell);
                player.Skills.SetPermanentSkillValue(DFCareer.Skills.Thaumaturgy, 100);
                player.CurrentMagicka = player.MaxMagicka;
                bundle = new EntityEffectBundle(spell, GameManager.Instance.PlayerEntityBehaviour);
                manager.OnCastReadySpell += Released;
                Arm();
                Write(string.Format("prepared: spells {0} magicka {1}/{2}", player.SpellbookCount(), player.CurrentMagicka, player.MaxMagicka));
                return;
            }
            bool on = manager.FindIncumbentEffect<Levitate>() != null;
            if (on != wasOn)
            {
                wasOn = on;
                Write("levitate " + (on ? "on" : "off"));
            }
        }

        void Arm()
        {
            LastSpell.SetValue(manager, bundle);
        }

        void Released(EntityEffectBundle spell)
        {
            Write("cast " + spell.Settings.Name);
            GameManager.Instance.PlayerEntity.CurrentMagicka = GameManager.Instance.PlayerEntity.MaxMagicka;
            Arm();
        }
    }
}
