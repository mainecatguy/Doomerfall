// Doomerfall test only.
// -dftraveltest DEST[/DEST...]: whenever Daggerfall's travel map is open (Doom opens it through its real command, for
// example with -dfuitest), picks the next destination and presses Begin on Daggerfall's own travel pop-up, so the whole
// fast travel runs as a player's would: gold check, time advance, teleport, and DaggerfallTravelPopUp.OnPostFastTravel
// (Doom follows it). One trip to each destination in turn. DEST is quest:QUEST:_place_ (the location that running quest
// chose for that Place) or X,Y (a map pixel); "day" after a trip waits there until 10:00.
// Travel is on foot, reckless, camping out (no gold needed).

using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallConnect.Utility;
using DaggerfallWorkshop.Game.Questing;
using DaggerfallWorkshop.Game.UserInterfaceWindows;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallTravelTest : MonoBehaviour
    {
        DoomerfallBridge bridge;
        DaggerfallTravelPopUp popup;
        int trips;
        string[] plan = new string[0];

        public void Init(DoomerfallBridge owner)
        {
            bridge = owner;
            string[] args = System.Environment.GetCommandLineArgs();
            int at = System.Array.IndexOf(args, "-dftraveltest");
            if (at + 1 < args.Length && !args[at + 1].StartsWith("-"))
                plan = args[at + 1].Split('/');
            DaggerfallTravelPopUp.OnPostFastTravel += Arrived;
        }

        void OnDestroy() { DaggerfallTravelPopUp.OnPostFastTravel -= Arrived; }

        void Arrived()
        {
            DaggerfallDateTime now = DaggerfallUnity.Instance.WorldTime.Now;
            bridge.LogLine(string.Format("traveltest: trip {0} arrived at pixel {1},{2}, day {3} {4:00}:{5:00}", trips,
                GameManager.Instance.StreamingWorld.MapPixelX, GameManager.Instance.StreamingWorld.MapPixelY, now.DayOfYear, now.Hour, now.Minute));
            // DEST "day": stands in for the player waiting until morning (houses are closed at night and their people
            // gone, DaggerfallInterior), by raising the clock to 10:00.
            if (trips < plan.Length && plan[trips] == "day")
            {
                trips++;
                if (now.Hour < 10 || now.Hour >= 18)
                    now.RaiseTime(((24 + 10 - now.Hour) % 24) * 3600f - now.Minute * 60f);
                bridge.LogLine(string.Format("traveltest: waited until day {0} {1:00}:{2:00}", now.DayOfYear, now.Hour, now.Minute));
            }
        }

        void Update()
        {
            DaggerfallTravelMapWindow map = DaggerfallUI.UIManager.TopWindow as DaggerfallTravelMapWindow;
            if (popup != null)
            {
                if (DaggerfallUI.UIManager.TopWindow == popup)
                {
                    popup.BeginButtonOnClickHandler(null, Vector2.zero);
                    popup = null;
                }
                return;
            }
            if (map == null || trips >= plan.Length)
                return;
            DFPosition here = new DFPosition(GameManager.Instance.StreamingWorld.MapPixelX, GameManager.Instance.StreamingWorld.MapPixelY);
            DFPosition target = Destination(plan[trips]);
            if (target == null)
            {
                bridge.LogLine("traveltest: no destination found for " + plan[trips]);
                trips = plan.Length;
                return;
            }
            trips++;
            DaggerfallDateTime now = DaggerfallUnity.Instance.WorldTime.Now;
            bridge.LogLine(string.Format("traveltest: trip {0} from pixel {1},{2} to {3},{4}, day {5} {6:00}:{7:00}", trips, here.X, here.Y, target.X, target.Y, now.DayOfYear, now.Hour, now.Minute));
            popup = new DaggerfallTravelPopUp(DaggerfallUI.UIManager, map, map);
            popup.EndPos = target;
            popup.SpeedCautious = false;
            popup.SleepModeInn = false;
            popup.TravelShip = false;
            DaggerfallUI.UIManager.PushWindow(popup);
        }

        DFPosition Destination(string dest)
        {
            string[] parts = dest.Split(':');
            if (parts.Length == 3 && parts[0] == "quest")
            {
                ulong[] running = QuestMachine.Instance.FindQuests(parts[1], true);
                Place place = running != null && running.Length > 0 ? QuestMachine.Instance.GetQuest(running[0]).GetPlace(new Symbol(parts[2])) : null;
                DFLocation location;
                if (place == null || !DaggerfallUnity.Instance.ContentReader.GetLocation(place.SiteDetails.regionName, place.SiteDetails.locationName, out location))
                    return null;
                bridge.LogLine(string.Format("traveltest: {0}'s {1} is {2} in {3}", parts[1], parts[2], place.SiteDetails.locationName, place.SiteDetails.regionName));
                return MapsFile.LongitudeLatitudeToMapPixel(location.MapTableData.Longitude, location.MapTableData.Latitude);
            }
            string[] xy = dest.Split(',');
            int x, y;
            return xy.Length == 2 && int.TryParse(xy[0], out x) && int.TryParse(xy[1], out y) ? new DFPosition(x, y) : null;
        }
    }
}
