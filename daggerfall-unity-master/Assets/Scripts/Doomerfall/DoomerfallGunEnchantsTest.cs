// Doomerfall test only (-dfgunenchanttest <log file>, in a -dfflow session; tools/gunenchant/gunenchant.py run).
// Once Daggerfall holds an active gun, it enchants that gun with three Cast When Strikes powers (Wizard's Fire and Ice
// Bolt, two damage enchantments, and Paralysis, which guns cannot use yet), and checks the gun's condition, enchantment
// power, item maker listing and 3x picker names and info lines. DoomerfallGunEnchants then sends the spec to Doom on its
// own; Doom's harness (tools/gunenchant/harness.zs) hits a monster and the wear comes back through the normal path. The
// test logs the condition every 5 s and writes GEDONE after 75 s.

using System;
using System.Collections.Generic;
using System.IO;
using DaggerfallConnect;
using DaggerfallConnect.FallExe;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.MagicAndEffects;
using DaggerfallWorkshop.Game.MagicAndEffects.MagicEffects;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallGunEnchantsTest : MonoBehaviour
    {
        DoomerfallHotkeys hotkeys;
        string path;
        float enchantedAt = -1, readySince = -1, nextLog;
        DoomerfallDoomItem gun;
        int failed;

        internal static void Attach(GameObject host, DoomerfallHotkeys keys, string[] args)
        {
            DoomerfallGunEnchantAttrTest.Attach(host, keys, args); // -dfgunenchattrtest
            DoomerfallMakerOffersTest.Attach(host, args); // -dfmakerofferstest
            DoomerfallTintIconsTest.Attach(host, args); // -dftinticonstest
            int at = Array.IndexOf(args, "-dfgunenchanttest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            var test = host.AddComponent<DoomerfallGunEnchantsTest>();
            test.hotkeys = keys;
            test.path = args[at + 1];
            File.WriteAllText(test.path, "");
        }

        void Log(string line) { File.AppendAllText(path, line + "\n"); }

        void Check(bool ok, string what)
        {
            if (!ok) failed++;
            Log((ok ? "PASS " : "FAIL ") + what);
        }

        static EnchantmentSettings Strikes(short spell)
        {
            return new EnchantmentSettings { Version = 1, EffectKey = CastWhenStrikes.EffectKey, ClassicType = EnchantmentTypes.CastWhenStrikes, ClassicParam = spell, SecondaryDisplayName = TextManager.Instance.GetLocalizedSpellName(spell) };
        }

        void Update()
        {
            if (enchantedAt < 0)
            {
                if (!GameManager.HasInstance || !GameManager.Instance.IsPlayingGame() || hotkeys.ActiveGun == null || hotkeys.SwapInFlight)
                {
                    readySince = -1;
                    return;
                }
                if (readySince < 0) readySince = Time.unscaledTime;
                if (Time.unscaledTime - readySince < 3f) return;
                Enchant();
                return;
            }
            if (Time.unscaledTime < nextLog) return;
            nextLog = Time.unscaledTime + 5f;
            Log(string.Format("GECOND t {0:F0} condition {1}/{2} active {3}", Time.unscaledTime - enchantedAt, gun.currentCondition, gun.maxCondition, hotkeys.ActiveGun == gun));
            if (Time.unscaledTime - enchantedAt > 75f)
            {
                Log(string.Format("GEDONE failed {0}", failed));
                enabled = false;
            }
        }

        void Enchant()
        {
            gun = hotkeys.ActiveGun;
            enchantedAt = Time.unscaledTime;
            nextLog = enchantedAt + 5f;
            Log(string.Format("GUN \"{0}\" material {1} level {2} condition {3}/{4}", gun.ItemName, gun.Material, GameManager.Instance.PlayerEntity.Level, gun.currentCondition, gun.maxCondition));
            int expect = DoomerfallGunEnchants.Longsword.hitPoints * new[] { 4, 6, 6, 8, 12, 16, 20, 24, 28, 32 }[(int)gun.Material] / 4;
            Check(gun.maxCondition == expect && expect > 0, string.Format("condition is a longsword's: {0} (expected {1})", gun.maxCondition, expect));
            Check(DoomerfallGunEnchants.IsGun(gun), "the item maker lists the gun with weapons and allows weapon-only powers");
            Check(DoomerfallGunEnchants.MakerName(gun) == gun.ItemName, "the item maker's name box shows \"" + DoomerfallGunEnchants.MakerName(gun) + "\"");
            Log(string.Format("POWER {0}", gun.GetEnchantmentPower()));
            Check(gun.GetEnchantmentPower() > 0, "the gun has enchantment power");

            DaggerfallUnityItem sword = ItemBuilder.CreateWeapon(Weapons.Longsword, WeaponMaterialTypes.Steel);
            foreach (short spell in new short[] { 7, 16, 50 })
            {
                DoomerfallGunEnchants.Magic m;
                DoomerfallGunEnchants.TryRead(spell, out m);
                string onGun = DoomerfallGunEnchants.PickerName(gun, Strikes(spell)), onSword = DoomerfallGunEnchants.PickerName(sword, Strikes(spell));
                Log(string.Format("PICKER {0}: gun \"{1}\", longsword \"{2}\"; base {3}-{4} plus {5}-{6} x{7} element {8} cost {9}", spell, onGun, onSword, m.baseMin, m.baseMax, m.plusMin, m.plusMax, m.mult, m.element, m.cost));
                if (m.damage)
                    Check(m.Min == 3 * (m.baseMin + m.plusMin * m.mult) && m.Max == 3 * (m.baseMax + m.plusMax * m.mult) && onGun.EndsWith(m.Min + "-" + m.Max) && onSword == m.name,
                        "the picker shows " + m.name + " at 3x on the gun only");
                else
                    Check(!DoomerfallGunEnchants.Offers(gun, Strikes(spell)) && DoomerfallGunEnchants.Offers(sword, Strikes(spell)), m.name + " is offered for the longsword, not the gun");
            }

            gun.SetEnchantments(new[] { Strikes(7), Strikes(16), Strikes(50) }, GameManager.Instance.PlayerEntity);
            Log("ENCHANTED " + DoomerfallGunEnchants.Describe(gun));
            Log("SPEC " + DoomerfallGunEnchants.Spec(gun));
            List<string> info = DoomerfallGunEnchants.InfoLines(gun);
            Log("INFO " + string.Join(" / ", info.ToArray()));
            Check(info.Count == 4, "the info box shows the condition and three powers");
        }
    }
}
