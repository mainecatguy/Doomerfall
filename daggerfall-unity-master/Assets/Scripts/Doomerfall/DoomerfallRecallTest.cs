// Doomerfall test only (-dfrecalltest <log file> <Doom QA folder>, with -dfsynctest; tools/magic/recall.py, goal magic 2):
// Mark and Recall in a paired run. Gives the player Daggerfall's classic Teleport spell, then for a dungeon (Privateer's
// Hold), the wilderness and a town: goes there, casts the spell from the cast key's code and picks Set Anchor in
// Daggerfall's own prompt (Mark), goes somewhere else, casts again and picks Teleport (Recall), and logs where both games
// are once Doom has followed. The town anchor is then saved through Doom's save command (written to Doom's QA inbox,
// -ddqa), cleared, and brought back by Doom's load command, before the last Recall.
// Moves between places for setup use Daggerfall's respawner and the same follow-the-move hold as a quest teleport.
// With "demo" after the folder (the review play.bat), it only gives the spell and Mysticism 100.
// Starts itself from the flag; no game class calls it.

using System;
using System.Collections;
using System.IO;
using System.Reflection;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallConnect.Save;
using DaggerfallConnect.Utility;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.Items;
using DaggerfallWorkshop.Game.MagicAndEffects;
using DaggerfallWorkshop.Game.MagicAndEffects.MagicEffects;
using DaggerfallWorkshop.Game.Serialization;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallRecallTest : MonoBehaviour
    {
        static readonly FieldInfo LastSpell = typeof(EntityEffectManager).GetField("lastSpell", BindingFlags.NonPublic | BindingFlags.Instance);
        static readonly MethodInfo RaiseClick = typeof(DaggerfallMessageBox).GetMethod("RaiseOnButtonClickEvent", BindingFlags.NonPublic | BindingFlags.Instance);
        const string SaveName = "recalltest.zds";

        string path, qaDir;
        int qaId;
        DoomerfallPositionSync sync;
        DoomerfallBridge bridge;
        EffectBundleSettings spell;
        bool loaded, demo, fail;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfrecalltest");
            if (at < 0 || at + 2 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallRecallTest");
            DontDestroyOnLoad(host);
            DoomerfallRecallTest test = host.AddComponent<DoomerfallRecallTest>();
            test.path = args[at + 1];
            test.qaDir = args[at + 2];
            test.demo = at + 3 < args.Length && args[at + 3] == "demo";
            test.fail = at + 3 < args.Length && args[at + 3] == "fail";
            File.WriteAllText(test.path, "recall test: started\n");
            test.StartCoroutine(test.Run());
        }

        void Write(string line)
        {
            File.AppendAllText(path, string.Format("{0:F2} {1}\n", Time.realtimeSinceStartup, line));
        }

        IEnumerator Run()
        {
            IEnumerator steps = Steps();
            while (true)
            {
                bool more;
                try { more = steps.MoveNext(); }
                catch (Exception e) { Write("error " + e.GetType().Name + " " + e.Message + " " + e.StackTrace.Replace('\n', ' ')); more = false; }
                if (!more)
                    break;
                yield return steps.Current;
            }
            Write("RECALLDONE");
        }

        static WaitForSecondsRealtime Wait(float s) { return new WaitForSecondsRealtime(s); }

        IEnumerator Steps()
        {
            while (!GameManager.HasInstance || !(sync = FindObjectOfType<DoomerfallPositionSync>()) || !sync.InGame || sync.Phase != Dfb.DF_PHASE_PLAY)
                yield return null;
            bridge = FindObjectOfType<DoomerfallBridge>();
            SaveLoadManager.OnLoad += data => loaded = true;
            yield return Wait(8f);   // Doom's first place settles
            Prepare();
            if (demo)
                yield break;
            if (fail)
            {
                // Doom has -dfquestmovefail travelonce: its first move fails, later ones are left alone. Mark outdoors, walk
                // away within the same pixel, Recall (fails: message, anchor kept, player stays), Recall again (arrives).
                yield return Cast(DaggerfallMessageBox.MessageBoxButtons.Anchor, "mark failstart");
                yield return Walk("failstart");
                yield return Cast(DaggerfallMessageBox.MessageBoxButtons.Teleport, "recall fail");
                yield return Wait(2f);
                yield return Cast(DaggerfallMessageBox.MessageBoxButtons.Teleport, "recall afterfail");
                yield break;
            }
            DFPosition home = GameManager.Instance.PlayerGPS.CurrentMapPixel;
            DFPosition wild = FindWild(home), town = FindTown(home);
            ContentReader.MapSummary townSummary;
            DaggerfallUnity.Instance.ContentReader.HasLocation(town.X, town.Y, out townSummary);
            Write(string.Format("places: start {0},{1} wilderness {2},{3} town {4},{5} ({6})", home.X, home.Y, wild.X, wild.Y, town.X, town.Y, townSummary.LocationType));

            // Dungeon: mark inside Privateer's Hold, recall from the wilderness.
            yield return Go("dungeon", home, dungeon: true);
            yield return Wait(3f);
            yield return Walk("markdungeon");   // mark away from the arrival spot
            yield return Cast(DaggerfallMessageBox.MessageBoxButtons.Anchor, "mark dungeon");
            yield return Go("wilderness", wild);
            yield return Cast(DaggerfallMessageBox.MessageBoxButtons.Teleport, "recall dungeon");

            // Same dungeon: Daggerfall only moves its player (its same-interior branch); Doom still follows.
            yield return Wait(2f);
            yield return Walk("marksamedungeon");   // mark away from the arrival spot
            yield return Cast(DaggerfallMessageBox.MessageBoxButtons.Anchor, "mark samedungeon");
            yield return Walk("samedungeon");
            yield return Cast(DaggerfallMessageBox.MessageBoxButtons.Teleport, "recall samedungeon");

            // Wilderness: mark there, recall from the town.
            yield return Go("wilderness", wild);
            yield return Wait(2f);
            yield return Walk("markwilderness");   // mark away from the arrival spot
            yield return Cast(DaggerfallMessageBox.MessageBoxButtons.Anchor, "mark wilderness");
            yield return Go("town", town, startMarker: true);
            yield return Cast(DaggerfallMessageBox.MessageBoxButtons.Teleport, "recall wilderness");

            // Same town pixel: mark, walk across, recall.
            yield return Go("town", town, startMarker: true);
            yield return Wait(2f);
            yield return Walk("marksametown");   // mark away from the arrival spot
            yield return Cast(DaggerfallMessageBox.MessageBoxButtons.Anchor, "mark sametown");
            yield return Walk("sametown");
            yield return Cast(DaggerfallMessageBox.MessageBoxButtons.Teleport, "recall sametown");

            // Town: mark there, go to the wilderness, save, clear the anchor, load it back, recall.
            yield return Wait(2f);
            yield return Walk("marktown");   // mark away from the arrival spot
            yield return Cast(DaggerfallMessageBox.MessageBoxButtons.Anchor, "mark town");
            yield return Go("wilderness", wild);
            yield return Wait(3f);
            PlayerPositionData_v1 saved = GameManager.Instance.PlayerEntity.AnchorPosition;
            Qa("con save " + SaveName);
            Write("save asked");
            yield return Wait(10f);
            GameManager.Instance.PlayerEntity.AnchorPosition = null;
            Write("anchor cleared before load: " + (GameManager.Instance.PlayerEntity.AnchorPosition == null));
            loaded = false;
            Qa("con load " + SaveName);
            float until = Time.realtimeSinceStartup + 60f;
            while (!loaded && Time.realtimeSinceStartup < until)
                yield return null;
            yield return Wait(8f);
            PlayerPositionData_v1 back = GameManager.Instance.PlayerEntity.AnchorPosition;
            Write(string.Format("after load: loaded {0} anchor {1} same {2} player {3}", loaded, Describe(back),
                back != null && saved != null && back.worldPosX == saved.worldPosX && back.worldPosZ == saved.worldPosZ && back.insideBuilding == saved.insideBuilding &&
                back.insideDungeon == saved.insideDungeon && (back.position - saved.position).magnitude < 0.01f, Here()));
            yield return Cast(DaggerfallMessageBox.MessageBoxButtons.Teleport, "recall town");
        }

        void Prepare()
        {
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            if (player.Items.GetItem(ItemGroups.MiscItems, (int)MiscItems.Spellbook) == null)
                player.Items.AddItem(ItemBuilder.CreateItem(ItemGroups.MiscItems, (int)MiscItems.Spellbook));
            SpellRecord.SpellRecordData record;
            EffectBundleSettings settings;
            int id = -1;
            for (int i = 0; i < 120 && id < 0; i++)
                if (GameManager.Instance.EntityEffectBroker.GetClassicSpellRecord(i, out record) &&
                    GameManager.Instance.EntityEffectBroker.ClassicSpellRecordDataToEffectBundleSettings(record, BundleTypes.Spell, out settings) &&
                    settings.Effects != null && Array.Exists(settings.Effects, e => e.Key == Teleport.EffectKey))
                {
                    id = i;
                    spell = settings;
                }
            if (id < 0)
            {
                Write("error: no classic spell has Teleport");
                return;
            }
            player.AddSpell(spell);
            player.Skills.SetPermanentSkillValue(DFCareer.Skills.Mysticism, 100);
            Write(string.Format("prepared: classic spell {0} '{1}', target {2}, spells {3}", id, spell.Name, spell.TargetType, player.SpellbookCount()));
        }

        // Nearest land pixel with no location, two or more pixels away, on the travel map.
        static DFPosition FindWild(DFPosition from)
        {
            MapsFile maps = DaggerfallUnity.Instance.ContentReader.MapFileReader;
            for (int r = 2; r < 30; r++)
                for (int dy = -r; dy <= r; dy++)
                    for (int dx = -r; dx <= r; dx++)
                    {
                        int x = from.X + dx, y = from.Y + dy;
                        if (Math.Max(Math.Abs(dx), Math.Abs(dy)) != r || x < 1 || y < 1 || x >= MapsFile.MaxMapPixelX - 1 || y >= MapsFile.MaxMapPixelY - 1)
                            continue;
                        int region = maps.GetPoliticIndex(x, y) - 128;
                        if (region < 0 || region >= maps.RegionCount || maps.GetClimateIndex(x, y) == (int)MapsFile.Climates.Ocean)
                            continue;
                        if (!DaggerfallUnity.Instance.ContentReader.HasLocation(x, y))
                            return new DFPosition(x, y);
                    }
            return from;
        }

        // Nearest town, city or village.
        static DFPosition FindTown(DFPosition from)
        {
            for (int r = 1; r < 60; r++)
                for (int dy = -r; dy <= r; dy++)
                    for (int dx = -r; dx <= r; dx++)
                    {
                        int x = from.X + dx, y = from.Y + dy;
                        ContentReader.MapSummary summary;
                        if (Math.Max(Math.Abs(dx), Math.Abs(dy)) != r || x < 0 || y < 0 || x >= MapsFile.MaxMapPixelX || y >= MapsFile.MaxMapPixelY)
                            continue;
                        if (DaggerfallUnity.Instance.ContentReader.HasLocation(x, y, out summary) &&
                            (summary.LocationType == DFRegion.LocationTypes.TownCity || summary.LocationType == DFRegion.LocationTypes.TownHamlet || summary.LocationType == DFRegion.LocationTypes.TownVillage))
                            return new DFPosition(x, y);
                    }
            return from;
        }

        // Setup move: Daggerfall's respawner takes its player there, and Doom follows as for a quest teleport.
        IEnumerator Go(string label, DFPosition pixel, bool dungeon = false, bool startMarker = false)
        {
            DFPosition world = MapsFile.MapPixelToWorldCoord(pixel.X, pixel.Y);
            int x = world.X + (dungeon || startMarker ? 0 : MapsFile.WorldMapTerrainDim / 2), z = world.Y + (dungeon || startMarker ? 0 : MapsFile.WorldMapTerrainDim / 2);
            Write(string.Format("go {0}: pixel {1},{2} world {3},{4}", label, pixel.X, pixel.Y, x, z));
            bool done = false;
            PlayerEnterExit.OnRespawnerCompleteEventHandler complete = null;
            complete = () => { PlayerEnterExit.OnRespawnerComplete -= complete; done = true; };
            PlayerEnterExit.OnRespawnerComplete += complete;
            DoomerfallQuestStandIns.SpellMoving?.Invoke();
            GameManager.Instance.PlayerEnterExit.RespawnPlayer(x, z, dungeon, false, null, startMarker, true);
            while (!done)
                yield return null;
            DoomerfallQuestStandIns.SpellMoved?.Invoke();
            yield return Follow("go " + label);
        }

        // Waits for the follow-the-move hold to end, then logs both games' places.
        IEnumerator Follow(string label)
        {
            yield return null;
            yield return null;
            float until = Time.realtimeSinceStartup + 200f;
            while ((sync.QuestMoveHold || GameManager.Instance.PlayerEnterExit.IsRespawning) && Time.realtimeSinceStartup < until)
                yield return null;
            yield return Wait(2f);
            Write(label + " arrived: " + Here());
        }

        // Casts the Teleport spell as Doom's cast key does, then picks the prompt's button after a moment.
        IEnumerator Cast(DaggerfallMessageBox.MessageBoxButtons button, string label)
        {
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            player.CurrentMagicka = player.MaxMagicka;
            LastSpell.SetValue(GameManager.Instance.PlayerEffectManager, new EntityEffectBundle(spell, GameManager.Instance.PlayerEntityBehaviour));
            PlayerPositionData_v1 anchor = player.AnchorPosition;
            Write(label + ": casting, magicka " + player.CurrentMagicka + ", anchor " + Describe(anchor) + ", " + Here());
            if (button == DaggerfallMessageBox.MessageBoxButtons.Teleport)
                Write(label + ": before " + Compare(anchor));
            DoomerfallMagic.OnEvent(bridge, Dfb.MAGIC_CAST);
            float until = Time.realtimeSinceStartup + 10f;
            DaggerfallMessageBox box = null;
            while (Time.realtimeSinceStartup < until && (box = DaggerfallUI.Instance.UserInterfaceManager.TopWindow as DaggerfallMessageBox) == null)
                yield return null;
            if (box == null)
            {
                Write(label + ": error, no prompt");
                yield break;
            }
            Write(label + ": prompt open, magicka " + player.CurrentMagicka + ", Doom showing it " + DoomerfallUi.OwnWindowShown);
            yield return Wait(1.5f);
            Write(label + ": Doom showing the prompt " + DoomerfallUi.OwnWindowShown);
            RaiseClick.Invoke(box, new object[] { box, button });
            if (button == DaggerfallMessageBox.MessageBoxButtons.Anchor)
            {
                yield return Wait(1f);
                Write(label + ": anchor " + Describe(player.AnchorPosition) + ", " + Here());
                yield break;
            }
            yield return Follow(label);
            Write(label + ": target " + Describe(anchor) + ", " + Compare(anchor) + ", anchor now " + Describe(player.AnchorPosition));
        }

        static string Describe(PlayerPositionData_v1 a)
        {
            if (a == null)
                return "none";
            DFPosition pixel = MapsFile.WorldCoordToMapPixel(a.worldPosX, a.worldPosZ);
            return string.Format("[pixel {0},{1} world {2},{3} dungeon {4} building {5} pos {6:F1},{7:F1},{8:F1}]", pixel.X, pixel.Y, a.worldPosX, a.worldPosZ,
                a.insideDungeon, a.insideBuilding, a.position.x, a.position.y, a.position.z);
        }

        // Where Daggerfall's player is (its own place record, as Doom is sent it) and where Doom reports its player.
        string Here()
        {
            string where;
            DfbPlainLoad place = DoomerfallPlainLoad.Place(out where);
            DfbUzState peer;
            bridge.ReadPeerState(out peer);
            DFPosition pixel = GameManager.Instance.PlayerGPS.CurrentMapPixel;
            return string.Format("DF {0} context {1} pixel {2},{3} world {4:F0},{5:F0} space {6:F1},{7:F1} | UZ context {8} pixel {9},{10} world {11:F0},{12:F0} space {13:F1},{14:F1} target {15} valid {16} | dungeonId {17}",
                where, place.context, pixel.X, pixel.Y, place.worldX, place.worldZ, place.startX, place.startY,
                peer.worldContext, peer.mapPixelX, peer.mapPixelY, peer.worldX, peer.worldZ, peer.spaceX, peer.spaceY, peer.spaceTarget, peer.spaceValid, place.dungeonMapId);
        }

        // After a Recall: Daggerfall's player against the anchor, and Doom's against Daggerfall's.
        string Compare(PlayerPositionData_v1 anchor)
        {
            if (anchor == null)
                return "RESULT no anchor";
            string where;
            DfbPlainLoad place = DoomerfallPlainLoad.Place(out where);
            DfbUzState peer;
            bridge.ReadPeerState(out peer);
            PlayerEnterExit pee = GameManager.Instance.PlayerEnterExit;
            DFPosition anchorPixel = MapsFile.WorldCoordToMapPixel(anchor.worldPosX, anchor.worldPosZ);
            DFPosition pixel = GameManager.Instance.PlayerGPS.CurrentMapPixel;
            bool sameKind = anchor.insideDungeon == pee.IsPlayerInsideDungeon && anchor.insideBuilding == pee.IsPlayerInsideBuilding;
            bool samePixel = anchorPixel.X == pixel.X && anchorPixel.Y == pixel.Y;
            double dfOff, uzOff;
            if (anchor.insideDungeon || anchor.insideBuilding)
            {
                dfOff = (GameManager.Instance.PlayerObject.transform.position - anchor.position).magnitude / MeshReader.GlobalScale; // Daggerfall units
                uzOff = Math.Sqrt((peer.spaceX - place.startX) * (peer.spaceX - place.startX) + (peer.spaceY - place.startY) * (peer.spaceY - place.startY)); // Doom units
            }
            else
            {
                dfOff = Math.Sqrt(Math.Pow(GameManager.Instance.PlayerGPS.WorldX - anchor.worldPosX, 2) + Math.Pow(GameManager.Instance.PlayerGPS.WorldZ - anchor.worldPosZ, 2));
                uzOff = Math.Sqrt((peer.worldX - place.worldX) * (peer.worldX - place.worldX) + (peer.worldZ - place.worldZ) * (peer.worldZ - place.worldZ));
            }
            bool uzArea = peer.worldContext == place.context && peer.mapPixelX == pixel.X && peer.mapPixelY == pixel.Y &&
                (place.context != Dfb.WORLD_DUNGEON || peer.spaceTarget == place.dungeonMapId);
            return string.Format("RESULT kind {0} pixel {1} df_off {2:F1} uz_area {3} uz_off {4:F1}", sameKind, samePixel, dfOff, uzArea, uzOff);
        }

        // Walks Doom's player away through its real input (QA move_to), trying up to twelve directions, each from where it stopped, until it is 300 units from the start.
        IEnumerator Walk(string label)
        {
            double[] start = null, now = null;
            yield return Pos(r => start = r);
            if (start == null)
            {
                Write("walk " + label + ": error, no position from Doom");
                yield break;
            }
            int[,] dirs = { { 1, 0 }, { 0, 1 }, { -1, 0 }, { 0, -1 }, { 1, 1 }, { -1, 1 }, { -1, -1 }, { 1, -1 }, { 1, 0 }, { 0, 1 }, { -1, 0 }, { 0, -1 } };
            double moved = 0;
            for (int i = 0; i < dirs.GetLength(0) && moved < 300; i++)
            {
                double[] from = now ?? start;
                Qa(string.Format(System.Globalization.CultureInfo.InvariantCulture, "move_to {0:F1} {1:F1} 24 6", from[0] + 480 * dirs[i, 0], from[1] + 480 * dirs[i, 1]));
                yield return Wait(7f);
                yield return Pos(r => now = r);
                if (now != null)
                    moved = Math.Sqrt((now[0] - start[0]) * (now[0] - start[0]) + (now[1] - start[1]) * (now[1] - start[1]));
            }
            yield return Wait(1.5f);
            Write(string.Format("walk {0}: Doom moved {1:F0} units, {2}", label, moved, Here()));
        }

        // Asks Doom's QA channel for the player's x, y.
        IEnumerator Pos(Action<double[]> done)
        {
            string id = "p" + (++qaId);
            File.AppendAllText(Path.Combine(qaDir, "inbox.txt"), id + " pos\n");
            float until = Time.realtimeSinceStartup + 5f;
            string file = Path.Combine(qaDir, "outbox.jsonl");
            while (Time.realtimeSinceStartup < until)
            {
                yield return Wait(0.2f);
                if (!File.Exists(file))
                    continue;
                foreach (string line in File.ReadAllLines(file))
                    if (line.Contains("\"id\":\"" + id + "\""))
                    {
                        var m = System.Text.RegularExpressions.Regex.Match(line, "\"x\":(-?[0-9.]+),\"y\":(-?[0-9.]+)");
                        if (m.Success)
                        {
                            done(new[] { double.Parse(m.Groups[1].Value, System.Globalization.CultureInfo.InvariantCulture), double.Parse(m.Groups[2].Value, System.Globalization.CultureInfo.InvariantCulture) });
                            yield break;
                        }
                    }
            }
            done(null);
        }

        void Qa(string command)
        {
            Directory.CreateDirectory(qaDir);
            File.AppendAllText(Path.Combine(qaDir, "inbox.txt"), string.Format("r{0} {1}\n", ++qaId, command));
        }
    }
}
