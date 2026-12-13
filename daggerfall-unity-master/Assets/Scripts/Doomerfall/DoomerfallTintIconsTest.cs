// Doomerfall test only (-dftinticonstest <folder>, in a -dfflow session; tools/material_tint/paired.py run).
// Shop and quest reward gun icons in their material (material tint, card materialtint 02). When <folder>/go appears it
// makes guns through the game's own functions: two shop-shelf guns (DoomerfallDoomItem.Create, as DoomerfallShopLots
// stocks them, here with a fixed material), one of which is "bought" (moved from the shelf collection into the player's
// inventory, as the trade window does), and a quest reward gun (DoomerfallQuestRewards.GunFor on a Mithril longsword).
// Every frame it asks ItemHelper.GetInventoryImage for each, the call the inventory and trade windows draw with. Checks:
// the image is never the plain (untinted) class picture, and within 20 s it is the tinted picture Doom sent for the
// gun's material, with pixels that differ from the plain picture, and then that its name and Info text hold no Doom
// class name (bugfix 30). Writes TI lines, PASS/FAIL checks and TIDONE to
// <folder>/result.txt and each icon to <folder>/<label>.png. Attached from DoomerfallGunEnchantsTest.Attach.

using System;
using System.Collections.Generic;
using System.IO;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallTintIconsTest : MonoBehaviour
    {
        string folder;
        float startedAt = -1;
        int failed;
        readonly List<Entry> entries = new List<Entry>();

        sealed class Entry
        {
            public string label;
            public DoomerfallDoomItem item;
            public bool sawPlain, done;
        }

        internal static void Attach(GameObject host, string[] args)
        {
            int at = Array.IndexOf(args, "-dftinticonstest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            var test = host.AddComponent<DoomerfallTintIconsTest>();
            test.folder = args[at + 1];
            Directory.CreateDirectory(test.folder);
            File.WriteAllText(Path.Combine(test.folder, "result.txt"), "");
        }

        void Log(string line) { File.AppendAllText(Path.Combine(folder, "result.txt"), line + "\n"); }

        void Check(bool ok, string what)
        {
            if (!ok) failed++;
            Log((ok ? "PASS " : "FAIL ") + what);
        }

        void Begin()
        {
            ItemCollection shelf = new ItemCollection();
            var stocked = DoomerfallDoomItem.Create("RLShotgunPickup", Dfb.DOOM_ITEM_GUN, 0, (int)WeaponMaterialTypes.Ebony);
            var bought = DoomerfallDoomItem.Create("RLChaingunPickup", Dfb.DOOM_ITEM_GUN, 0, (int)WeaponMaterialTypes.Orcish);
            shelf.AddItem(stocked);
            shelf.AddItem(bought);
            GameManager.Instance.PlayerEntity.Items.Transfer(bought, shelf);
            entries.Add(new Entry { label = "shop-shelf", item = stocked });
            entries.Add(new Entry { label = "shop-bought", item = bought });
            string note;
            if (string.IsNullOrEmpty(DoomerfallShopLots.GunSet)) // a session started on a map (no New Game) never got Doom's DFB_KIND_STARTER
            {
                DoomerfallShopLots.OnStarter("RLPistolPickup");
                Log("TI no gun set loaded; loaded it as Doom's starter message would: " + DoomerfallShopLots.GunSet);
            }
            DaggerfallUnityItem sword = ItemBuilder.CreateWeapon(Weapons.Longsword, WeaponMaterialTypes.Mithril);
            DoomerfallDoomItem reward = DoomerfallQuestRewards.GunFor("TintIconsTest", "_reward_", sword, false, out note);
            Log("TI quest reward: " + note);
            if (reward != null)
            {
                GameManager.Instance.PlayerEntity.Items.AddItem(reward);
                entries.Add(new Entry { label = "quest-reward", item = reward });
            }
            Check(reward != null, "the quest reward became a Doom gun");
            foreach (Entry e in entries)
                Log(string.Format("TI {0}: {1} {2} ({3}), in the player's inventory: {4}", e.label, e.item.DoomClass, e.item.Material, e.item.ItemName,
                    GameManager.Instance.PlayerEntity.Items.Contains(e.item)));
        }

        void Update()
        {
            if (startedAt < 0)
            {
                if (!File.Exists(Path.Combine(folder, "go")))
                    return;
                startedAt = Time.unscaledTime;
                Begin();
            }
            bool all = true;
            foreach (Entry e in entries)
            {
                if (e.done)
                    continue;
                all = false;
                ImageData plain, tinted;
                bool hasPlain = DoomerfallDoomItems.TryGetImage(e.item.DoomClass, out plain);
                bool hasTinted = DoomerfallDoomItems.TryGetImage(DoomerfallDoomItems.ArtKey(e.item.DoomClass, e.item.Material), out tinted);
                ImageData shown = DaggerfallUnity.Instance.ItemHelper.GetInventoryImage(e.item);
                if (hasPlain && shown.texture == plain.texture)
                    e.sawPlain = true;
                if (hasTinted && hasPlain && shown.texture == tinted.texture)
                {
                    e.done = true;
                    int differ = Differ(plain.texture, tinted.texture);
                    File.WriteAllBytes(Path.Combine(folder, e.label + ".png"), tinted.texture.EncodeToPNG());
                    Check(!e.sawPlain && differ > 0, string.Format("{0}: {1} {2} icon is the tinted picture ({3} pixels differ from plain), never the plain one, after {4:F1} s",
                        e.label, e.item.DoomClass, e.item.Material, differ, Time.unscaledTime - startedAt));
                    // bugfix 30: once the tinted picture is in, the gun's name and Info text are its real name, not its class.
                    string info = string.Join(" / ", Array.ConvertAll(e.item.GetInfoTokens(), t => t.text));
                    Check(!e.item.ItemName.Contains(e.item.DoomClass) && !info.Contains(e.item.DoomClass), string.Format("{0}: named \"{1}\", Info \"{2}\"", e.label, e.item.ItemName, info));
                }
                else if (Time.unscaledTime - startedAt > 20)
                {
                    e.done = true;
                    Check(false, string.Format("{0}: no tinted icon in 20 s (plain known {1}, tinted known {2}, saw plain {3})", e.label, hasPlain, hasTinted, e.sawPlain));
                }
            }
            if (all && entries.Count > 0)
            {
                Log(string.Format("TIDONE {0}", failed == 0 ? "PASS" : "FAIL"));
                enabled = false;
            }
        }

        static int Differ(Texture2D a, Texture2D b)
        {
            if (a.width != b.width || a.height != b.height)
                return a.width * a.height;
            Color32[] pa = a.GetPixels32(), pb = b.GetPixels32();
            int n = 0;
            for (int i = 0; i < pa.Length; i++)
                if (pa[i].r != pb[i].r || pa[i].g != pb[i].g || pa[i].b != pb[i].b || pa[i].a != pb[i].a)
                    n++;
            return n;
        }
    }
}
