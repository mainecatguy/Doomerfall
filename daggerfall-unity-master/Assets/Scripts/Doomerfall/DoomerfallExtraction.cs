// Doomerfall: Extraction Playtest (-dfextraction; card "Extraction Playtest", owner 2026-12-15). Daggerfall's side.
//
// - A slain player blacks out instead of dying. Daggerfall's own death fade runs (PlayerDeath), and Doom shows its death
//   view without the death menu (UZDoom/src/dd_extraction.cpp). After BlackoutSeconds the player wakes: every item is
//   destroyed except quest items (DaggerfallUnityItem.IsQuestItem), with the wagon, gold, bank gold, houses and ship.
//   Skills, stats, spells and quests are untouched. Health, fatigue and magicka come back full.
// - They wake outdoors in the City of Daggerfall (at a start marker), or at their homebase. Daggerfall moves its player
//   the way a Recall does (Teleport.cs) and Doom follows (DoomerfallQuestStandIns, SpellMoving and SpellMoved).
// - Set Homebase (Doom's dd_sethomebase, DFB_KIND_EXTRACTION_HOMEBASE) keeps the player's world x and z as home. Only
//   outdoors in a town that is not hostile: no crime on record and no enemy nearby (the rest window's test).
//   A town that turns hostile later stays home (owner, 2026-12-15).
// - The homebase is part of the game: written into the bundled save (WriteFile), read back on load (ReadFile), and
//   cleared for a new character.
// - The flag belongs to each game (card extraction 03, owner 2026-12-15). A new character takes the startup menu's
//   choice (-dfextraction); a bundled save of a game with the flag holds DoomerfallExtraction.json, and loading it turns
//   the mode on, whatever the startup menu said; loading any other save turns it off. Doom follows DFB_KIND_GAME_FLAGS.
// Nothing here runs without a bridge session, or while the game in play does not have the flag.

using System;
using System.IO;
using System.Text;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallConnect.Utility;
using DaggerfallWorkshop.Game.Banking;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.Serialization;
using DaggerfallWorkshop.Game.Utility;
using FullSerializer;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallExtraction : MonoBehaviour
    {
        internal const string Flag = "-dfextraction";
        const string FileName = "DoomerfallExtraction.json";
        const float BlackoutSeconds = 3f; // as long as Daggerfall's own death fade before it would restart (PlayerDeath)
        internal const string WakeText = "You wake up, robbed of everything you carried.";
        internal const string HomeSetText = "This is now your homebase.";
        internal const string HomeRefusedText = "You can only set your homebase outdoors in a town that is not hostile.";

        [fsObject("v1")]
        public sealed class Data
        {
            public bool hasHome;
            public int homeX, homeZ;
            public string homeName = "";
        }

        static DoomerfallExtraction instance;
        DoomerfallBridge bridge;
        Data data = new Data();
        bool startupOn, on; // the startup menu's choice (for the next new character); the game in play's flag
        float wakeAt = -1;
        bool moving;

        internal static void Attach(DoomerfallBridge owner)
        {
            if (instance != null)
                return;
            instance = owner.gameObject.AddComponent<DoomerfallExtraction>();
            instance.bridge = owner;
            instance.startupOn = Array.IndexOf(Environment.GetCommandLineArgs(), Flag) >= 0;
            StartGameBehaviour.OnNewGame += () => instance.SetGame(instance.startupOn, new Data(), 1, "a new character");
            if (instance.startupOn)
                owner.LogLine("extraction: Extraction Playtest on");
            instance.SetGame(instance.startupOn, new Data(), 0, "the startup menu");
        }

        // The game in play's flag, and its homebase. Doom follows (DFB_KIND_GAME_FLAGS, dd_extraction.cpp).
        void SetGame(bool flag, Data home, uint why, string source)
        {
            on = flag;
            data = home;
            wakeAt = -1;
            bridge.LogLine("extraction: game flags from " + source + ": Extraction Playtest " + (on ? "on" : "off"));
            DfbEvent e = default(DfbEvent);
            e.kind = Dfb.KIND_GAME_FLAGS;
            e.tic = (uint)Time.frameCount;
            e.gameFlags.flags = on ? Dfb.GAME_FLAG_EXTRACTION : 0;
            e.gameFlags.why = why;
            bridge.Send(ref e);
        }

        // DoomerfallPlainLoad: a plain Daggerfall save has no Doom half and no flags.
        internal static void PlainLoad()
        {
            if (instance != null)
                instance.SetGame(false, new Data(), 2, "a plain Daggerfall save");
        }

        // DoomerfallSave: the flag and the homebase go into the bundled save, and come back from it. The file is the flag:
        // only a game with Extraction Playtest writes it.
        internal static void WriteFile(string folder)
        {
            if (instance != null && instance.on)
                File.WriteAllText(Path.Combine(folder, FileName), SaveLoadManager.Serialize(typeof(Data), instance.data, false), new UTF8Encoding(false));
        }

        internal static void ReadFile(string folder)
        {
            if (instance == null)
                return;
            string path = Path.Combine(folder, FileName);
            bool flag = File.Exists(path);
            instance.SetGame(flag, flag ? (Data)SaveLoadManager.Deserialize(typeof(Data), File.ReadAllText(path)) ?? new Data() : new Data(), 2, "the loaded save");
            if (flag)
                instance.bridge.LogLine(instance.data.hasHome ? string.Format("extraction: homebase restored, {0} at {1},{2}", instance.data.homeName, instance.data.homeX, instance.data.homeZ) : "extraction: no homebase in this save");
        }

        // DFB_KIND_EXTRACTION_HOMEBASE.
        internal static void OnSetHomebase()
        {
            if (instance != null && instance.on)
                instance.SetHomebase();
        }

        void SetHomebase()
        {
            GameManager game = GameManager.Instance;
            PlayerEntity player = game.PlayerEntity;
            PlayerGPS gps = game.PlayerGPS;
            string why = null;
            if (player == null || player.CurrentHealth <= 0 || wakeAt >= 0 || moving)
                why = "the player is not in play";
            else if (game.PlayerEnterExit.IsPlayerInside)
                why = "the player is indoors";
            else if (!gps.HasCurrentLocation || !gps.IsPlayerInLocationRect || !IsTown(gps.CurrentLocationType))
                why = "not in a town";
            else if (player.CrimeCommitted != PlayerEntity.Crimes.None)
                why = "the town is hostile: a crime is on record (" + player.CrimeCommitted + ")";
            else if (game.AreEnemiesNearby(true))
                why = "the town is hostile: enemies are nearby";
            if (why != null)
            {
                DaggerfallUI.AddHUDText(HomeRefusedText);
                bridge.LogLine("extraction: Set Homebase refused, " + why);
                return;
            }
            data.hasHome = true;
            data.homeX = gps.WorldX;
            data.homeZ = gps.WorldZ;
            data.homeName = gps.CurrentLocation.Name;
            DaggerfallUI.AddHUDText(HomeSetText);
            bridge.LogLine(string.Format("extraction: homebase set in {0} at {1},{2}", data.homeName, data.homeX, data.homeZ));
        }

        static bool IsTown(DFRegion.LocationTypes type)
        {
            return type == DFRegion.LocationTypes.TownCity || type == DFRegion.LocationTypes.TownHamlet || type == DFRegion.LocationTypes.TownVillage;
        }

        void Update()
        {
            PlayerEntity player = GameManager.HasInstance ? GameManager.Instance.PlayerEntity : null;
            if (!on || player == null || moving)
                return;
            if (wakeAt < 0)
            {
                if (player.CurrentHealth <= 0 && GameManager.Instance.PlayerDeath.DeathInProgress)
                {
                    wakeAt = Time.unscaledTime + BlackoutSeconds;
                    bridge.LogLine("extraction: the player blacked out");
                }
                return;
            }
            if (Time.unscaledTime < wakeAt)
                return;
            wakeAt = -1;
            try
            {
                Wake(player);
            }
            catch (Exception e)
            {
                moving = false;
                bridge.LogLine("extraction: waking failed, " + e);
                Debug.LogError("Doomerfall extraction: waking failed: " + e);
            }
        }

        void Wake(PlayerEntity player)
        {
            int kept = 0, lost = 0;
            for (int i = player.Items.Count - 1; i >= 0; i--)
            {
                DaggerfallUnityItem item = player.Items.GetItem(i);
                if (item.IsQuestItem)
                {
                    kept++;
                    continue;
                }
                if (item.IsEquipped)
                    player.ItemEquipTable.UnequipItem(item);
                player.Items.RemoveItem(item);
                lost++;
            }
            int wagon = player.WagonItems.Count;
            player.WagonItems.Clear();
            int gold = player.GoldPieces, bank = 0;
            player.GoldPieces = 0;
            foreach (BankRecordData_v1 account in DaggerfallBankManager.BankAccounts)
            {
                bank += account.accountGold;
                account.accountGold = 0;
            }
            DaggerfallBankManager.SetupHouses();
            DaggerfallBankManager.ResetShip();
            player.SetHealth(player.MaxHealth);
            player.SetFatigue(player.MaxFatigue);
            player.SetMagicka(player.MaxMagicka);
            GameManager.Instance.PlayerDeath.ClearDeathAnimation();
            bridge.LogLine(string.Format("extraction: woke, {0} items destroyed, {1} quest items kept, wagon {2} items, gold {3}, bank gold {4}; hp {5}/{6}",
                lost, kept, wagon, gold, bank, player.CurrentHealth, player.MaxHealth));
            MoveHome();
            DaggerfallUI.AddHUDText(WakeText);
        }

        // Out to the home spot, as a Recall to an outdoor anchor (Teleport.TeleportPlayer); Doom follows.
        void MoveHome()
        {
            int x, z;
            bool reposition;
            string where;
            if (data.hasHome)
            {
                x = data.homeX;
                z = data.homeZ;
                reposition = false;
                where = "homebase in " + data.homeName;
            }
            else
            {
                DFLocation city;
                if (!DaggerfallUnity.Instance.ContentReader.GetLocation("Daggerfall", "Daggerfall", out city))
                    throw new InvalidOperationException("the City of Daggerfall was not found");
                DFPosition pixel = MapsFile.LongitudeLatitudeToMapPixel(city.MapTableData.Longitude, city.MapTableData.Latitude);
                DFPosition world = MapsFile.MapPixelToWorldCoord(pixel.X, pixel.Y);
                x = world.X;
                z = world.Y;
                reposition = true; // to the city's start marker
                where = "the City of Daggerfall";
            }
            PlayerEnterExit enterExit = GameManager.Instance.PlayerEnterExit;
            GameManager.Instance.StreamingWorld.RestoreWorldCompensationHeight(0);
            if (!enterExit.IsPlayerInside)
                SaveLoadManager.CacheScene(GameManager.Instance.StreamingWorld.SceneName);
            else if (enterExit.IsPlayerInsideBuilding)
                SaveLoadManager.CacheScene(enterExit.Interior.name);
            else
                enterExit.TransitionDungeonExteriorImmediate();
            bridge.LogLine(string.Format("extraction: moving the player to {0}, world {1},{2}", where, x, z));
            moving = true;
            DoomerfallQuestStandIns.SpellMoving?.Invoke();
            PlayerEnterExit.OnRespawnerComplete += Arrived;
            enterExit.RespawnPlayer(x, z, false, false, null, reposition);
            DaggerfallUI.Instance.FadeBehaviour.FadeHUDFromBlack();
        }

        void Arrived()
        {
            PlayerEnterExit.OnRespawnerComplete -= Arrived;
            moving = false;
            SaveLoadManager.RestoreCachedScene(GameManager.Instance.StreamingWorld.SceneName);
            DoomerfallQuestStandIns.SpellMoved?.Invoke();
            bridge.LogLine(string.Format("extraction: arrived at world {0},{1}; Doom follows", GameManager.Instance.PlayerGPS.WorldX, GameManager.Instance.PlayerGPS.WorldZ));
        }

        void OnDestroy()
        {
            PlayerEnterExit.OnRespawnerComplete -= Arrived;
            if (instance == this)
                instance = null;
        }
    }
}
