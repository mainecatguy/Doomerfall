// Doomerfall test only (-dftestsavemagic <log file>; tools/test_saves/magic_test.py, which makes the "Magic Test" save).
// Once a game runs, fills the spellbook with every spell the player can get, gathered from the game's own tables so new
// spells appear by themselves:
// - every spell the Mages Guild sells (DaggerfallSpellBookWindow's buy list: SPELLS.STD without the '!' spells, plus
//   any custom spells for sale), converted as the shop converts them;
// - one spellmaker spell for every spellmaker effect that Doomerfall can cast (DoomerfallMagic.CanCast): on the caster
//   when the effect allows it, and Paralyze, Silence, Pacify and Charm at range, with the standard crowd numbers. Other
//   numbers are the middle of the spellmaker's range, as a player would set them.
// Also gives a spellbook, makes the player a Mages Guild member (the spellmaker needs it, MagesGuild.CanAccessService)
// and fills magicka. Skills, attributes and gold are written into the save by the script. Logs one line per spell and
// "testsave magic: ready" when done.
// Starts itself from the flag; no game class calls it.

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Formulas;
using DaggerfallWorkshop.Game.Guilds;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.MagicAndEffects;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallTestSaveMagic : MonoBehaviour
    {
        string path;
        DoomerfallPositionSync sync;
        float readyAt;
        bool done;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dftestsavemagic");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallTestSaveMagic");
            DontDestroyOnLoad(host);
            host.AddComponent<DoomerfallTestSaveMagic>().path = args[at + 1];
            File.WriteAllText(args[at + 1], "testsave magic: started\n");
        }

        void Write(string line)
        {
            File.AppendAllText(path, line + "\n");
        }

        void LateUpdate()
        {
            if (done || !GameManager.HasInstance)
                return;
            if (!sync)
                sync = FindObjectOfType<DoomerfallPositionSync>();
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            if (!sync || !sync.InGame || GameManager.Instance.SaveLoadManager.LoadInProgress || player == null)
            {
                readyAt = 0;
                return;
            }
            if (readyAt == 0)
                readyAt = Time.realtimeSinceStartup + 1f;
            if (Time.realtimeSinceStartup < readyAt)
                return;
            done = true;
            try { Prepare(player); }
            catch (Exception e) { Write("testsave magic: error " + e.GetType().Name + " " + e.Message); }
        }

        void Prepare(PlayerEntity player)
        {
            if (!player.Items.Contains(ItemGroups.MiscItems, (int)MiscItems.Spellbook))
                player.Items.AddItem(ItemBuilder.CreateItem(ItemGroups.MiscItems, (int)MiscItems.Spellbook));
            while (player.SpellbookCount() > 0)
                player.DeleteSpell(0);

            EntityEffectBroker broker = GameManager.Instance.EntityEffectBroker;
            var shop = new List<EffectBundleSettings>();
            foreach (var record in broker.StandardSpells)
            {
                EffectBundleSettings bundle;
                if (!record.spellName.StartsWith("!") && broker.ClassicSpellRecordDataToEffectBundleSettings(record, BundleTypes.Spell, out bundle))
                    shop.Add(bundle);
            }
            shop.AddRange(broker.GetCustomSpellBundles(EntityEffectBroker.CustomSpellBundleOfferUsage.SpellsForSale));
            foreach (EffectBundleSettings spell in shop.OrderBy(s => s.Name))
                Add(player, "shop", spell);

            int maker = 0;
            foreach (string group in broker.GetGroupNames(true, MagicCraftingStations.SpellMaker))
                foreach (IEntityEffect template in broker.GetEffectTemplates(group, MagicCraftingStations.SpellMaker))
                {
                    EffectBundleSettings spell;
                    string reason;
                    if (MakerSpell(template, out spell, out reason))
                    {
                        Add(player, "maker", spell);
                        maker++;
                    }
                    else
                        Write(string.Format("testsave magic: maker skipped {0}: {1}", template.Key, reason));
                }

            if (!GameManager.Instance.GuildManager.GetMemberships().Any(g => g is MagesGuild))
            {
                IGuild guild = GameManager.Instance.GuildManager.JoinGuild(FactionFile.GuildGroups.MagesGuild);
                guild.Join();
                GameManager.Instance.GuildManager.AddMembership(FactionFile.GuildGroups.MagesGuild, guild);
            }
            IGuild mages = GameManager.Instance.GuildManager.GetMemberships().FirstOrDefault(g => g is MagesGuild);
            player.CurrentMagicka = player.MaxMagicka;
            Write(string.Format("testsave magic: ready: {0} spells ({1} shop, {2} maker), magicka {3}/{4}, mages guild rank {5}, gold {6}",
                player.SpellbookCount(), shop.Count, maker, player.CurrentMagicka, player.MaxMagicka, mages == null ? -1 : mages.Rank, player.GoldPieces));
        }

        void Add(PlayerEntity player, string source, EffectBundleSettings spell)
        {
            player.AddSpell(spell);
            string reason;
            bool castable = DoomerfallMagic.CanCast(spell, out reason);
            int cost = FormulaHelper.CalculateTotalEffectCosts(spell.Effects, spell.TargetType, null, spell.MinimumCastingCost).spellPointCost;
            Write(string.Format("testsave magic: spell {0} | {1} | {2} | {3} | cost {4} | {5}", source, spell.Name, spell.TargetType,
                string.Join(",", spell.Effects.Select(e => e.Key).ToArray()), cost, castable ? "castable" : "refused: " + reason));
        }

        static bool MakerSpell(IEntityEffect template, out EffectBundleSettings spell, out string reason)
        {
            spell = new EffectBundleSettings();
            bool crowd = DoomerfallCrowdSpells.Index(template.Key) >= 0;
            TargetTypes allowed = template.Properties.AllowedTargets;
            TargetTypes target = crowd && (allowed & TargetTypes.SingleTargetAtRange) != 0 ? TargetTypes.SingleTargetAtRange
                : (allowed & TargetTypes.CasterOnly) != 0 ? TargetTypes.CasterOnly
                : crowd && (allowed & TargetTypes.ByTouch) != 0 ? TargetTypes.ByTouch : TargetTypes.None;
            if (target == TargetTypes.None)
            {
                reason = "no target Doomerfall casts (allowed " + allowed + ")";
                return false;
            }
            var settings = new EffectSettings();
            if (template.Properties.SupportDuration) { settings.DurationBase = 10; settings.DurationPlus = 2; settings.DurationPerLevel = 1; }
            if (template.Properties.SupportChance) { settings.ChanceBase = 50; settings.ChancePlus = 5; settings.ChancePerLevel = 1; }
            if (template.Properties.SupportMagnitude && !crowd)
            {
                settings.MagnitudeBaseMin = 5; settings.MagnitudeBaseMax = 10;
                settings.MagnitudePlusMin = 1; settings.MagnitudePlusMax = 2; settings.MagnitudePerLevel = 1;
            }
            var entry = new EffectEntry(template.Key, settings);
            DoomerfallCrowdSpells.ConvertClassic(ref entry);   // crowd effects: magnitude 0 is the old form, so this gives the standard numbers
            ElementTypes element = (template.Properties.AllowedElements & ElementTypes.Magic) != 0 ? ElementTypes.Magic : template.Properties.AllowedElements;
            spell = new EffectBundleSettings
            {
                Version = EntityEffectBroker.CurrentSpellVersion,
                BundleType = BundleTypes.Spell,
                TargetType = target,
                ElementType = LowestElement(element),
                Name = "Maker " + template.DisplayName,
                IconIndex = 0,
                Icon = new SpellIcon(),
                Effects = new[] { entry },
            };
            DoomerfallCrowdSpells.Mark(ref spell);
            return DoomerfallMagic.CanCast(spell, out reason);
        }

        static ElementTypes LowestElement(ElementTypes flags)
        {
            foreach (ElementTypes e in new[] { ElementTypes.Magic, ElementTypes.Fire, ElementTypes.Cold, ElementTypes.Poison, ElementTypes.Shock })
                if ((flags & e) != 0)
                    return e;
            return ElementTypes.Magic;
        }
    }
}
