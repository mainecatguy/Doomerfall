// Doomerfall test only (-dfhudshots, tools/hud/): drives Daggerfall's side of the HUD screenshots on a fixed clock while
// Doom takes pictures. It gives a magazine gun and a shotgun with Regular and Daedric ammo, shows two escort faces,
// changes the ammo tier, lowers HP, stamina and magicka, sends HUD messages, and swaps to the shotgun and back.

using System;
using System.Collections;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Questing;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallHudShotsTest : MonoBehaviour
    {
        DoomerfallBridge bridge;
        DoomerfallPositionSync sync;

        internal static void Attach(DoomerfallBridge owner, DoomerfallPositionSync positionSync)
        {
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-dfhudshots") < 0)
                return;
            DoomerfallHudShotsTest test = owner.gameObject.AddComponent<DoomerfallHudShotsTest>();
            test.bridge = owner;
            test.sync = positionSync;
            test.StartCoroutine(test.Run());
        }

        void Log(string what)
        {
            PlayerEntity p = GameManager.Instance.PlayerEntity;
            bridge.LogLine(string.Format("hud test: {0}; hp {1}/{2} st {3}/{4} mp {5}/{6}", what, p.CurrentHealth, p.MaxHealth,
                p.CurrentFatigue / 64, p.MaxFatigue / 64, p.CurrentMagicka, p.MaxMagicka));
        }

        IEnumerator Run()
        {
            while (!sync.InGame || DaggerfallUI.Instance == null || DaggerfallUI.Instance.DaggerfallHUD == null || DoomerfallHotkeys.Instance == null)
                yield return null;
            yield return new WaitForSecondsRealtime(7f); // The starting gun is adopted first, and would take the rifle's place.
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            DoomerfallHotkeys hotkeys = DoomerfallHotkeys.Instance;
            DoomerfallDoomItem rifle = new DoomerfallDoomItem("RLBattleRifle", true);
            DoomerfallDoomItem shotgun = new DoomerfallDoomItem("RLShotgun", true);
            player.Items.AddItem(rifle);
            player.Items.AddItem(shotgun);
            player.Items.AddItem(new DoomerfallAmmoItem(0, 0, 80));
            player.Items.AddItem(new DoomerfallAmmoItem(0, 9, 60));
            player.Items.AddItem(new DoomerfallAmmoItem(1, 0, 30));
            hotkeys.Assign(3, 0, shotgun);
            hotkeys.Assign(4, 0, rifle);
            Quest quest = new Quest(); // Never started: only its UID ties the faces together.
            DaggerfallUI.Instance.DaggerfallHUD.EscortingFaces.AddFace(new Person(quest, "Person _dfhuda_ face 5 group Noble male"));
            DaggerfallUI.Instance.DaggerfallHUD.EscortingFaces.AddFace(new Person(quest, "Person _dfhudb_ face 1 faction Children"));
            yield return new WaitForSecondsRealtime(1f);
            hotkeys.Press(4, 0);
            Log("full vitals, rifle, Regular bullets, two faces");

            yield return new WaitForSecondsRealtime(8f);
            DoomerfallAmmo ammo = bridge.AmmoForTest;
            ammo.OnChangeKey(); // The next tier carried for the rifle: Daedric.
            player.CurrentHealth = player.MaxHealth * 3 / 4;
            player.CurrentFatigue = player.MaxFatigue / 2;
            player.CurrentMagicka = player.MaxMagicka / 4;
            DaggerfallUI.AddHUDText("You see a test message from Daggerfall.", 8f);
            Log("Daedric bullets, HP 3/4, stamina 1/2, magicka 1/4, message");

            yield return new WaitForSecondsRealtime(9f);
            hotkeys.Press(3, 0);
            DaggerfallUI.AddHUDText("Your skill in Testing has improved.", 8f);
            Log("shotgun");

            yield return new WaitForSecondsRealtime(9f);
            hotkeys.Press(4, 0);
            Log("rifle again");

            yield return new WaitForSecondsRealtime(7f);
            hotkeys.Press(1, 0);
            Log("fists");
        }
    }
}
