// Doomerfall test only (-dfloadaudittest <save file>), read by tools/load_audit. Starts itself from the flag; no game
// class calls it.
// Doom's -dfloadtest cycle:<save file> saves, changes the game and loads the save about 2.5 s later. When the save file
// appears, this sends Doom a quest move (DoomerfallQuestStandIns.Follow, as a quest's teleport does) to a dungeon door
// that is not there, at the player's own place, so the move is still under way when Doom's load starts. The bridge log
// then shows whether both games dropped it (and nothing of it ran after the load).

using System;
using System.IO;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallLoadAuditTest : MonoBehaviour
    {
        string save;
        float sendAt = -1;
        bool sent;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-dfloadaudittest");
            if (at < 0 || at + 1 >= args.Length)
                return;
            GameObject host = new GameObject("DoomerfallLoadAuditTest");
            DontDestroyOnLoad(host);
            host.AddComponent<DoomerfallLoadAuditTest>().save = args[at + 1];
        }

        void Update()
        {
            if (sent)
                return;
            if (sendAt < 0)
            {
                if (File.Exists(save))
                    sendAt = Time.realtimeSinceStartup + 0.2f;
                return;
            }
            if (Time.realtimeSinceStartup < sendAt)
                return;
            sent = true;
            DoomerfallQuestStandIns standIns = FindObjectOfType<DoomerfallQuestStandIns>();
            if (standIns == null)
            {
                Debug.Log("loadaudittest: no quest stand-ins, nothing sent");
                return;
            }
            string where;
            DfbPlainLoad place = DoomerfallPlainLoad.Place(out where);
            place.context = Dfb.WORLD_DUNGEON;
            place.dungeonMapId = 999999;
            place.startX = place.startY = place.startZ = place.startYaw = float.NaN;
            standIns.Follow(place, "loadaudittest: a dungeon that is not there, at " + where);
        }
    }
}
