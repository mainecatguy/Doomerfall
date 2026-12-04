// Doomerfall: town lamps follow Daggerfall's clock. Daggerfall Unity turns city lights on and off with
// WorldTime.Now.IsCityLightsOn (DaggerfallLight). Doom draws the lamps, so this tells Doom with the bridge text
// "citylights 1" or "citylights 0" when the flag changes, and again every few seconds in case Doom restarted its map.
// The player torch goes the same way ("torch ...", TorchLine).

using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    public class DoomerfallCityLights : MonoBehaviour
    {
        const float ResendSeconds = 5f;

        DoomerfallBridge bridge;
        int sent = -1;
        string sentWindows, sentTorch;
        float nextSend;
        GameObject torchObject;
        Light torchLight;

        public void Init(DoomerfallBridge owner) { bridge = owner; }

        void Update()
        {
            DaggerfallUnity dfUnity = DaggerfallUnity.Instance;
            if (bridge == null || dfUnity == null || !dfUnity.IsReady || dfUnity.WorldTime == null) return;
            int on = dfUnity.WorldTime.Now.IsCityLightsOn ? 1 : 0;
            string windows = WindowLine(dfUnity, on != 0);
            string torch = TorchLine();
            if (on == sent && windows == sentWindows && torch == sentTorch && Time.unscaledTime < nextSend) return;
            if (on != sent) bridge.LogLine("city lights " + (on != 0 ? "on" : "off") + " at " + dfUnity.WorldTime.Now.MinuteOfDay / 60 + "h");
            if (windows != sentWindows) bridge.LogLine(windows);
            if (torch != null && (sentTorch == null || torch[6] != sentTorch[6])) bridge.LogLine(torch + " at " + dfUnity.WorldTime.Now.MinuteOfDay / 60 + "h");
            sent = on;
            sentWindows = windows;
            sentTorch = torch;
            nextSend = Time.unscaledTime + ResendSeconds;
            bridge.SendText("citylights " + on);
            bridge.SendText(windows);
            if (torch != null) bridge.SendText(torch);
        }

        // The player torch as Daggerfall Unity's own EnablePlayerTorch leaves it: on outdoors while city lights are on
        // and in dungeons by default, or from the equipped light source with PlayerTorchFromItems; intensity includes
        // PlayerTorchLightScale and guttering. Sent as "torch <on> <intensity> <range in metres>"; null before the
        // player exists. Doom draws it (UZDoom/src/playsim/dd_lights.cpp).
        string TorchLine()
        {
            if (!torchLight)
            {
                GameManager game = GameManager.HasInstance ? GameManager.Instance : null;
                EnablePlayerTorch enabler = game && game.PlayerObject ? game.PlayerObject.GetComponent<EnablePlayerTorch>() : null;
                if (!enabler || !enabler.PlayerTorch) return null;
                torchObject = enabler.PlayerTorch;
                torchLight = torchObject.GetComponent<Light>();
                if (!torchLight) return null;
            }
            return string.Format(System.Globalization.CultureInfo.InvariantCulture, "torch {0} {1:0.00} {2:0.0}",
                torchObject.activeSelf ? 1 : 0, torchLight.intensity, torchLight.range);
        }

        // Window glow: the emission colour MaterialReader gives window materials for the style DaggerfallLocation
        // picks (Night while city lights are on, otherwise Day; Day only without automated texture swaps), and
        // DaggerfallInterior's Disabled style inside buildings and dungeons. Sent as "windows <r> <g> <b>", 0 to 255.
        static string WindowLine(DaggerfallUnity dfUnity, bool lightsOn)
        {
            MaterialReader reader = dfUnity.MaterialReader;
            PlayerEnterExit enterExit = GameManager.HasInstance ? GameManager.Instance.PlayerEnterExit : null;
            Color c = Color.black;
            if (reader != null && (enterExit == null || !enterExit.IsPlayerInside))
                c = lightsOn && dfUnity.Option_AutomateTextureSwaps
                    ? reader.NightWindowColor * reader.NightWindowIntensity
                    : reader.DayWindowColor * reader.DayWindowIntensity;
            return string.Format(System.Globalization.CultureInfo.InvariantCulture, "windows {0:F0} {1:F0} {2:F0}",
                Mathf.Clamp01(c.r) * 255f, Mathf.Clamp01(c.g) * 255f, Mathf.Clamp01(c.b) * 255f);
        }
    }
}
