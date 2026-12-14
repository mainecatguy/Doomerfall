// Doomerfall test only (-dfhotkeyarmortest <log file>, with -dfsynctest): once in game, assigns an enchanted cuirass
// (Enhances Skill, Running +15) to a hotkey and presses it on and off several times (DoomerfallHotkeys.Press, the path a
// real key press takes). Its power must be on only while it is worn and never stack: one held bundle and +15 while on,
// none and +0 while off. A control then takes it off through ItemEquipTable.UnequipItem(item), the call the hotkey used
// before, and checks that call leaves the power running, so this test would catch the old bug.
// Run by tools/hotkey_armor/run_hotkey_armor.py.

using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Reflection;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.MagicAndEffects;
using DaggerfallWorkshop.Game.MagicAndEffects.MagicEffects;
using DaggerfallWorkshop.Game.Serialization;
using DaggerfallConnect;
using DaggerfallConnect.FallExe;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallHotkeyArmorTest : MonoBehaviour
    {
        const int Key = 5;
        const int Presses = 8;   // four times on, four times off
        const DFCareer.Skills Skill = DFCareer.Skills.Running;

        DoomerfallPositionSync sync;
        string path;
        int passed, failed;

        internal static void Attach(GameObject host, DoomerfallPositionSync positionSync, string[] args)
        {
            int at = Array.IndexOf(args, "-dfhotkeyarmortest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            var test = host.AddComponent<DoomerfallHotkeyArmorTest>();
            test.sync = positionSync;
            test.path = args[at + 1];
            File.WriteAllText(test.path, "");
        }

        void Log(string s) { File.AppendAllText(path, s + "\n"); }

        void Check(string what, bool ok, string detail)
        {
            if (ok) passed++; else failed++;
            Log(string.Format("{0} {1}: {2}", ok ? "PASS" : "FAIL", what, detail));
        }

        static PlayerEntity P { get { return GameManager.Instance.PlayerEntity; } }

        IEnumerator Start()
        {
            while (!sync.InGame || !GameManager.HasInstance || P == null || DoomerfallHotkeys.Instance == null)
                yield return null;
            for (int i = 0; i < 30; i++)
                yield return null;
            Log("START");
            DoomerfallHotkeys hotkeys = DoomerfallHotkeys.Instance;

            DaggerfallUnityItem cuirass = ItemBuilder.CreateArmor(P.Gender, P.Race, Armor.Cuirass, ArmorMaterialTypes.Iron);
            cuirass.SetEnchantments(new[] { new EnchantmentSettings { EffectKey = EnhancesSkill.EffectKey, ClassicType = EnchantmentTypes.EnhancesSkill, ClassicParam = (short)Skill } }, P);
            cuirass.IdentifyItem();
            P.Items.AddItem(cuirass);
            DaggerfallUnityItem worn = P.ItemEquipTable.GetItem(EquipSlots.ChestArmor);
            if (worn != null)
            {
                P.ItemEquipTable.UnequipItem(EquipSlots.ChestArmor); // start with the chest slot empty
                P.UpdateEquippedArmorValues(worn, false);
            }
            yield return null;
            Refresh();
            int baseSkill = P.Skills.GetLiveSkillValue(Skill);
            int baseArmor = P.ArmorValues[(int)BodyParts.Chest];
            Log(string.Format("base {0} {1}, chest armor {2}, Doom playing {3}", Skill, baseSkill, baseArmor, Playing()));
            hotkeys.Assign(Key, 0, cuirass);

            for (int n = 1; n <= Presses; n++)
            {
                Press(hotkeys, cuirass);
                yield return null;
                Refresh();
                bool on = n % 2 == 1;
                int bundles = Bundles(cuirass);
                int rise = P.Skills.GetLiveSkillValue(Skill) - baseSkill;
                Check(string.Format("press {0} ({1})", n, on ? "on" : "off"),
                    cuirass.IsEquipped == on && bundles == (on ? 1 : 0) && rise == (on ? 15 : 0),
                    string.Format("equipped {0}, held bundles {1}, {2} {3:+0;-0;+0}, chest armor {4}", cuirass.IsEquipped, bundles, Skill, rise, P.ArmorValues[(int)BodyParts.Chest]));
            }
            Check("armor value back to base", P.ArmorValues[(int)BodyParts.Chest] == baseArmor, P.ArmorValues[(int)BodyParts.Chest] + " vs " + baseArmor);

            // Control: the item overload the hotkey used before leaves the power running.
            Press(hotkeys, cuirass);
            yield return null;
            Refresh();
            P.ItemEquipTable.UnequipItem(cuirass);
            yield return null;
            Refresh();
            int leaked = Bundles(cuirass);
            Check("control: UnequipItem(item) leaves the power on", !cuirass.IsEquipped && leaked == 1,
                string.Format("equipped {0}, held bundles {1}, {2} {3:+0;-0;+0}", cuirass.IsEquipped, leaked, Skill, P.Skills.GetLiveSkillValue(Skill) - baseSkill));
            // Clean up: equip and take off through the slot, which stops every bundle from this item.
            P.ItemEquipTable.EquipItem(cuirass, true, false);
            P.ItemEquipTable.UnequipItem(EquipSlots.ChestArmor);
            yield return null;
            Refresh();
            Check("control cleaned up", Bundles(cuirass) == 0, Bundles(cuirass) + " bundles");

            hotkeys.Clear(Key, 0);
            P.Items.RemoveItem(cuirass);
            if (worn != null && P.ItemEquipTable.EquipItem(worn, true, false) != null)
                P.UpdateEquippedArmorValues(worn, true);
            Log(string.Format("DONE passed {0} failed {1}", passed, failed));
        }

        // The real key press when Daggerfall counts as in play; otherwise the same Use call the press makes.
        void Press(DoomerfallHotkeys hotkeys, DaggerfallUnityItem item)
        {
            if (Playing())
                hotkeys.Press(Key, Dfb.HOTKEY_PLAIN);
            else
                hotkeys.Use(Key, 0, item);
        }

        bool Playing() { return GameManager.Instance.IsPlayingGame() && !sync.LoadRunning && !SaveLoadManager.Instance.LoadInProgress; }

        static int Bundles(DaggerfallUnityItem item)
        {
            return GameManager.Instance.PlayerEffectManager.EffectBundles.Count(b => b.fromEquippedItem != null && b.fromEquippedItem.UID == item.UID);
        }

        // Daggerfall removes stopped bundles and refreshes effect mods only while in play (EntityEffectManager.Update);
        // do the same two steps here, as DoomerfallEnchantSkillsTest does.
        static void Refresh()
        {
            EntityEffectManager manager = GameManager.Instance.PlayerEffectManager;
            typeof(EntityEffectManager).GetMethod("RemovePendingBundles", BindingFlags.Instance | BindingFlags.NonPublic).Invoke(manager, null);
            manager.UpdateEntityMods();
        }
    }
}
