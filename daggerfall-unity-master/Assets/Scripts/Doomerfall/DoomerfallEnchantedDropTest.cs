// Doomerfall test only (-dfenchanteddrop magic|named|watch, with -dfgundroptest; tools/enchantedguns/enchantedguns.py).
// The first shotgun Daggerfall holds is made an enchanted gun before DoomerfallGunDropTest drops it on Doom's floor:
//   magic  it takes a Daggerfall magic weapon's enchantments and MAGIC.DEF name (DoomerfallGunCarry.TakeDaggerfallIdentity,
//          as the inventory translation will), the first regular magic item template that is always a weapon;
//   named  the item maker's way: Wizard's Fire and Ice Bolt (Cast When Strikes) and the typed name "Thunder Stick";
//   watch  nothing is changed (a run that loads the save of an earlier one).
// Either way its condition is set to 37%, so a free repair shows. Every later shotgun (the same gun taken back from the
// floor, a new Daggerfall item) is logged with its name, enchantments and condition for the script to compare.

using System;
using DaggerfallConnect.FallExe;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.MagicAndEffects;
using DaggerfallWorkshop.Game.MagicAndEffects.MagicEffects;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallEnchantedDropTest : MonoBehaviour
    {
        DoomerfallBridge bridge;
        string mode;
        ulong setUid;
        readonly System.Collections.Generic.HashSet<ulong> logged = new System.Collections.Generic.HashSet<ulong>();

        internal static void Attach(DoomerfallBridge owner, string[] args)
        {
            int at = Array.IndexOf(args, "-dfenchanteddrop");
            if (at < 0 || at + 1 >= args.Length)
                return;
            DoomerfallEnchantedDropTest test = owner.gameObject.AddComponent<DoomerfallEnchantedDropTest>();
            test.bridge = owner;
            test.mode = args[at + 1];
        }

        internal static string Identity(DoomerfallDoomItem gun)
        {
            System.Text.StringBuilder magic = new System.Text.StringBuilder();
            foreach (DaggerfallEnchantment e in gun.LegacyEnchantments ?? new DaggerfallEnchantment[0])
                magic.AppendFormat("{0}{1}:{2}", magic.Length > 0 ? "," : "", (int)e.type, e.param);
            return string.Format("name \"{0}\" pattern \"{1}\" magic [{2}] condition {3}/{4} material {5} identified {7} info \"{6}\"", gun.ItemName, gun.NamePattern, magic, gun.currentCondition, gun.maxCondition, gun.Material,
                string.Join(" / ", Array.FindAll(Array.ConvertAll(gun.GetInfoTokens(), t => t.text), t => !string.IsNullOrEmpty(t))), gun.IsIdentified);
        }

        // The gun's stored enchantment pools and ammo tier: "pools [DoomerfallGunMagicPool0=123] ammotier 33".
        internal static string Pools(DoomerfallDoomItem gun)
        {
            string[] lines = Array.FindAll((gun.GunState ?? "").Split(';'), l => l.StartsWith("DoomerfallGunMagicPool"));
            return string.Format("pools [{0}] ammotier {1}", string.Join(",", lines), gun.typeDependentData);
        }

        static EnchantmentSettings Strikes(short spell)
        {
            return new EnchantmentSettings { Version = 1, EffectKey = CastWhenStrikes.EffectKey, ClassicType = EnchantmentTypes.CastWhenStrikes, ClassicParam = spell };
        }

        void Update()
        {
            if (!GameManager.HasInstance || !GameManager.Instance.IsPlayingGame())
                return;
            ItemCollection items = GameManager.Instance.PlayerEntity.Items;
            for (int i = 0; i < items.Count; i++)
            {
                DoomerfallDoomItem gun = items.GetItem(i) as DoomerfallDoomItem;
                if (gun == null || !gun.IsGun || !(gun.DoomClass.StartsWith("RLShotgun") || gun.DoomClass == "Shotgun") || logged.Contains(gun.UID))
                    continue;
                logged.Add(gun.UID);
                if (setUid == 0 && mode != "watch")
                {
                    setUid = gun.UID;
                    Set(gun);
                    bridge.LogLine("enchantedguntest: EGSET " + Identity(gun));
                }
                else
                {
                    bridge.LogLine("enchantedguntest: EGTAKEN " + Identity(gun));
                    bridge.LogLine("enchantedguntest: EGPOOLS " + Pools(gun));
                }
            }
        }

        void Set(DoomerfallDoomItem gun)
        {
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            if (mode == "magic")
            {
                MagicItemTemplate[] all = DaggerfallUnity.Instance.ItemHelper.MagicItemTemplates;
                int regular = 0;
                foreach (MagicItemTemplate t in all)
                {
                    if (t.type != MagicItemTypes.RegularMagicItem)
                        continue;
                    if (t.group == 2)
                    {
                        DaggerfallUnityItem weapon = ItemBuilder.CreateRegularMagicItem(regular, player.Level, player.Gender, player.Race);
                        bridge.LogLine(string.Format("enchantedguntest: magic weapon \"{0}\" (MAGIC.DEF \"{1}\", identified name \"{2}\")", weapon.shortName, t.name, weapon.LongName));
                        DoomerfallGunCarry.TakeDaggerfallIdentity(gun, weapon);
                        break;
                    }
                    regular++;
                }
            }
            else if (mode == "named")
            {
                gun.SetEnchantments(new[] { Strikes(7), Strikes(16) }, player);
                gun.RenameGun("Thunder Stick"); // as DaggerfallItemMakerWindow does with the typed name
            }
            gun.currentCondition = gun.maxCondition * 37 / 100;
        }
    }
}
