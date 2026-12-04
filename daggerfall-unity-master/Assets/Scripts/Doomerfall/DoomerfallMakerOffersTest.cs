// Doomerfall test only (-dfmakerofferstest <log file>, in a -dfflow session; tools/gunenchant/maker_offers.py).
// Gives the player a gun, a longsword and a cuirass, opens the real item maker window, and for each item reads the powers
// and side-effects pickers and every secondary list behind them. The longsword must be offered everything the window
// enumerates, the cuirass everything but weapon-only effects, and the gun everything but what does nothing on it. A gun
// that already has such enchantments must keep and list them. Writes MOLIST lines, PASS/FAIL checks and MODONE.
// Attached from DoomerfallGunEnchantsTest.Attach, so no game class carries a hook for it.

using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using DaggerfallConnect.FallExe;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.MagicAndEffects;
using DaggerfallWorkshop.Game.MagicAndEffects.MagicEffects;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallMakerOffersTest : MonoBehaviour
    {
        const BindingFlags Private = BindingFlags.Instance | BindingFlags.NonPublic;
        string path;
        int failed;
        DaggerfallItemMakerWindow window;
        bool demo;

        internal static void Attach(GameObject host, string[] args)
        {
            if (Array.IndexOf(args, "-dfmakerdemo") >= 0) // the review demo: the same items, gold, and the window left open
                host.AddComponent<DoomerfallMakerOffersTest>().demo = true;
            int at = Array.IndexOf(args, "-dfmakerofferstest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            var test = host.AddComponent<DoomerfallMakerOffersTest>();
            test.path = args[at + 1];
            File.WriteAllText(test.path, "");
        }

        void Log(string line) { File.AppendAllText(path, line + "\n"); }

        void Check(bool ok, string what)
        {
            if (!ok) failed++;
            Log((ok ? "PASS " : "FAIL ") + what);
        }

        IEnumerator Start()
        {
            if (demo) // after a normal New Game: a character held for Doom, then released on arrival
            {
                while (!DoomerfallNewGame.HoldingCharacter)
                    yield return null;
                while (DoomerfallNewGame.HoldingCharacter)
                    yield return null;
            }
            while (!GameManager.HasInstance || !GameManager.Instance.IsPlayingGame())
                yield return null;
            yield return new WaitForSecondsRealtime(demo ? 10f : 5f);

            var gun = new DoomerfallDoomItem("RLShotgunPickup", true);
            DoomerfallGunEnchants.EnsureCondition(gun);
            DaggerfallUnityItem sword = ItemBuilder.CreateWeapon(Weapons.Longsword, WeaponMaterialTypes.Daedric);
            DaggerfallUnityItem cuirass = ItemBuilder.CreateArmor(GameManager.Instance.PlayerEntity.Gender, GameManager.Instance.PlayerEntity.Race, Armor.Cuirass, ArmorMaterialTypes.Daedric);
            foreach (DaggerfallUnityItem item in new[] { gun, sword, cuirass })
                GameManager.Instance.PlayerEntity.Items.AddItem(item);

            if (demo)
                GameManager.Instance.PlayerEntity.GoldPieces += 200000;

            window = new DaggerfallItemMakerWindow(DaggerfallUI.UIManager);
            DaggerfallUI.UIManager.PushWindow(window);
            if (demo)
                yield break;
            yield return new WaitForSecondsRealtime(1f);

            try { Run(gun, sword, cuirass); }
            catch (Exception e) { Check(false, "exception " + e); }
            Log("MODONE failed " + failed);
        }

        T Field<T>(string name) { return (T)typeof(DaggerfallItemMakerWindow).GetField(name, Private).GetValue(window); }

        void Call(string name, params object[] args) { typeof(DaggerfallItemMakerWindow).GetMethod(name, Private).Invoke(window, args); }

        static string Name(EnchantmentSettings e) { return e.EffectKey + ":" + (string.IsNullOrEmpty(e.CustomParam) ? e.ClassicParam.ToString() : e.CustomParam); }

        // Everything the two pickers offer for the item, as "effect:param".
        SortedSet<string> Offered(DaggerfallUnityItem item)
        {
            var found = new SortedSet<string>(StringComparer.Ordinal);
            var primary = Field<DaggerfallListPickerWindow>("enchantmentPrimaryPicker");
            var secondary = Field<DaggerfallListPickerWindow>("enchantmentSecondaryPicker");
            foreach (string button in new[] { "PowersButton_OnMouseClick", "SideEffectsButton_OnMouseClick" })
            {
                for (int i = 0; ; i++)
                {
                    Call("ItemListScroller_OnItemClick", item); // selects the item and clears the chosen lists
                    Call(button, null, Vector2.zero);
                    if (i >= primary.ListBox.Count)
                    {
                        primary.CloseWindow();
                        break;
                    }
                    primary.ListBox.SelectedIndex = i;
                    IEntityEffect effect = (IEntityEffect)primary.ListBox.SelectedValue.tag;
                    Call("EnchantmentPrimaryPicker_OnUseSelectedItem");
                    if (DaggerfallUI.UIManager.TopWindow == secondary)
                    {
                        Check(secondary.ListBox.Count > 0, item.LongName + ": " + effect.Key + " has a non-empty secondary list");
                        for (int k = 0; k < secondary.ListBox.Count; k++)
                        {
                            secondary.ListBox.SelectedIndex = k;
                            found.Add(Name((EnchantmentSettings)secondary.ListBox.SelectedValue.tag));
                        }
                        secondary.CloseWindow();
                        primary.CloseWindow();
                    }
                    else // a single choice goes straight onto the item's list
                    {
                        string list = button.StartsWith("Powers") ? "itemPowers" : "itemSideEffects";
                        List<EnchantmentSettings> chosen = Field<List<EnchantmentSettings>>(list);
                        found.Add(Name(chosen[chosen.Count - 1]));
                    }
                }
            }
            Log(string.Format("MOLIST {0} ({1}): {2}", item.LongName, found.Count, string.Join(" ", found.ToArray())));
            return found;
        }

        void Run(DoomerfallDoomItem gun, DaggerfallUnityItem sword, DaggerfallUnityItem cuirass)
        {
            List<EnchantmentSettings> all = Field<List<EnchantmentSettings>>("enumeratedPowerEnchantments")
                .Concat(Field<List<EnchantmentSettings>>("enumeratedSideEffectEnchantments")).ToList();
            var everything = new SortedSet<string>(all.Select(Name), StringComparer.Ordinal);
            var weaponOnly = new HashSet<string>(all.Where(e => GameManager.Instance.EntityEffectBroker.GetEffectTemplate(e.EffectKey).HasItemMakerFlags(ItemMakerFlags.WeaponOnly)).Select(Name));

            foreach (EnchantmentSettings e in all.Where(e => e.EffectKey == CastWhenStrikes.EffectKey))
            {
                DaggerfallConnect.Save.SpellRecord.SpellRecordData record;
                EffectBundleSettings bundle;
                EntityEffectBroker broker = GameManager.Instance.EntityEffectBroker;
                if (broker.GetClassicSpellRecord(e.ClassicParam, out record) && broker.ClassicSpellRecordDataToEffectBundleSettings(record, BundleTypes.Spell, out bundle))
                    Log(string.Format("MOLIST strike spell {0} {1}: {2}", e.ClassicParam, e.SecondaryDisplayName, string.Join(", ", bundle.Effects.Select(f => f.Key).ToArray())));
            }

            // The expected hidden set, from the owner's four kinds; spells 7 16 20 25 are the Damage-Health ones (Wildfire,
            // 33, is continuous damage, which guns do not read: see the strike spell lines above).
            var damageSpells = new[] { "7", "16", "20", "25" };
            var hidden = new SortedSet<string>(all.Where(e => e.EffectKey == PotentVs.EffectKey || e.EffectKey == LowDamageVs.EffectKey ||
                e.EffectKey == VampiricEffect.EffectKey && e.ClassicParam == 1 ||
                e.EffectKey == CastWhenStrikes.EffectKey && !damageSpells.Contains(e.ClassicParam.ToString())).Select(Name), StringComparer.Ordinal);
            Log(string.Format("MOLIST hidden on guns ({0}): {1}", hidden.Count, string.Join(" ", hidden.ToArray())));
            foreach (string key in new[] { PotentVs.EffectKey, LowDamageVs.EffectKey, VampiricEffect.EffectKey, CastWhenStrikes.EffectKey })
                Check(hidden.Any(h => h.StartsWith(key + ":")), "the window enumerates " + key + " choices that guns lose");

            SortedSet<string> onSword = Offered(sword), onCuirass = Offered(cuirass), onGun = Offered(gun);
            Check(onSword.SetEquals(everything), string.Format("the longsword is offered everything ({0} of {1})", onSword.Count, everything.Count));
            Check(onCuirass.SetEquals(everything.Where(n => !weaponOnly.Contains(n))), string.Format("the cuirass is offered everything but weapon-only effects ({0})", onCuirass.Count));
            Check(onGun.SetEquals(everything.Where(n => !hidden.Contains(n))), string.Format("the gun is offered everything but the {0} that do nothing on it ({1}); extra [{2}] missing [{3}]",
                hidden.Count, onGun.Count, string.Join(" ", onGun.Where(hidden.Contains).ToArray()), string.Join(" ", everything.Where(n => !hidden.Contains(n) && !onGun.Contains(n)).ToArray())));

            // All five damage spells chosen on a gun: Cast When Strikes leaves the picker, with no empty list behind it.
            var primary = Field<DaggerfallListPickerWindow>("enchantmentPrimaryPicker");
            Call("ItemListScroller_OnItemClick", (DaggerfallUnityItem)gun);
            foreach (EnchantmentSettings e in all.Where(e => e.EffectKey == CastWhenStrikes.EffectKey && damageSpells.Contains(e.ClassicParam.ToString())))
            {
                Field<List<EnchantmentSettings>>("itemPowers").Add(e);
                Field<DaggerfallWorkshop.Game.UserInterface.EnchantmentListPicker>("powersList").AddEnchantment(e);
            }
            Call("PowersButton_OnMouseClick", null, Vector2.zero);
            bool listed = Enumerable.Range(0, primary.ListBox.Count).Any(i => { primary.ListBox.SelectedIndex = i; return ((IEntityEffect)primary.ListBox.SelectedValue.tag).Key == CastWhenStrikes.EffectKey; });
            Check(!listed, "with every damage spell chosen, Cast When Strikes is no longer listed for the gun");
            primary.CloseWindow();
            window.CloseWindow();

            // A gun enchanted before this change keeps what it has.
            var old = new DoomerfallDoomItem("RLShotgunPickup", true);
            DoomerfallGunEnchants.EnsureCondition(old);
            var had = new[] { PotentVs.EffectKey + ":0", LowDamageVs.EffectKey + ":1", VampiricEffect.EffectKey + ":1", CastWhenStrikes.EffectKey + ":50" };
            old.SetEnchantments(had.Select(n => all.First(e => Name(e) == n)).ToArray(), GameManager.Instance.PlayerEntity);
            old.IdentifyItem();
            List<string> info = DoomerfallGunEnchants.InfoLines(old);
            Log("MOLIST old gun info: " + string.Join(" / ", info.ToArray()));
            Check(old.LegacyEnchantments.Count(m => m.type != EnchantmentTypes.None) == 4 && info.Count == 5, "an already enchanted gun keeps all four and lists them");
        }
    }
}
