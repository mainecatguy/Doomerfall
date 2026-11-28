// Doomerfall: Daggerfall's pictures for Doom's HUD: the character's head (as HUDLarge picks it), the compass strip and
// the three vital bars HUDVitals draws (health red and fatigue green, as the owner orders them).
// Written into DFB_HUD_ART_SLOT whenever the head changes; checked once a second.

using System;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.MagicAndEffects.MagicEffects;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallHudArt
    {
        readonly DoomerfallBridge bridge;
        readonly byte[] buffer = new byte[Dfb.BULK_BYTES];
        string published;
        float nextCheck;

        public DoomerfallHudArt(DoomerfallBridge owner)
        {
            bridge = owner;
        }

        internal void Publish()
        {
            if (Time.realtimeSinceStartup < nextCheck)
                return;
            nextCheck = Time.realtimeSinceStartup + 1f;
            PlayerEntity player = GameManager.Instance.PlayerEntity;
            if (player == null || player.RaceTemplate == null)
                return;
            RacialOverrideEffect racial = GameManager.Instance.PlayerEffectManager.GetRacialOverrideEffect();
            string key = string.Format("{0}:{1}:{2}:{3}", player.RaceTemplate.ID, player.Gender, player.FaceIndex,
                racial != null ? racial.GetType().Name : "");
            if (key == published)
                return;

            ImageData head = default(ImageData);
            if (racial == null || !racial.GetCustomHeadImageData(player, out head))
                head = ImageReader.GetImageData(player.Gender == Genders.Female ? player.RaceTemplate.PaperDollHeadsFemale :
                    player.RaceTemplate.PaperDollHeadsMale, player.FaceIndex, 0, true);
            Texture2D compass = DaggerfallUI.GetTextureFromImg("COMPASS.IMG");

            int at = 8;
            uint count = 0;
            if (Add(ref at, Dfb.HUD_ART_PORTRAIT, head.texture, (int)Dfb.HUD_PORTRAIT_MAX_SIDE))
                count++;
            if (Add(ref at, Dfb.HUD_ART_COMPASS, compass, 1024))
                count++;
            if (Add(ref at, Dfb.HUD_ART_BAR_HEALTH, DaggerfallUI.GetTextureFromImg("MAIN04I0.IMG"), 256))
                count++;
            if (Add(ref at, Dfb.HUD_ART_BAR_FATIGUE, DaggerfallUI.GetTextureFromImg("MAIN03I0.IMG"), 256))
                count++;
            if (Add(ref at, Dfb.HUD_ART_BAR_MAGICKA, DaggerfallUI.GetTextureFromImg("MAIN05I0.IMG"), 256))
                count++;
            Put(0, Dfb.HUD_ART_FORMAT_VERSION);
            Put(4, count);
            uint version;
            if (DfbNative.dfb_bulk_write(bridge.Session, Dfb.HUD_ART_SLOT, buffer, (uint)at, out version) != Dfb.OK)
                return; // Retried in a second.
            published = key;
            bridge.LogLine(string.Format("hud: published art v{0}, {1} picture(s), {2} bytes, head {3}", version, count, at, key));
        }

        bool Add(ref int at, uint kind, Texture2D texture, int maxSide)
        {
            if (texture == null)
                return false;
            int w = Math.Min(texture.width, maxSide);
            int h = Math.Min(texture.height, maxSide);
            if (at + 12 + w * h * 4 > buffer.Length)
                return false;
            Put(at, kind);
            Put(at + 4, (uint)w);
            Put(at + 8, (uint)h);
            at += 12;
            Color32[] pixels = DoomerfallFaces.Pixels(texture, w, h);
            for (int y = 0; y < h; y++)
            {
                int row = (h - 1 - y) * w; // Unity's rows run bottom up, the slot's top down.
                for (int x = 0; x < w; x++)
                {
                    Color32 c = pixels[row + x];
                    buffer[at++] = c.b;
                    buffer[at++] = c.g;
                    buffer[at++] = c.r;
                    buffer[at++] = c.a;
                }
            }
            return true;
        }

        void Put(int at, uint value)
        {
            buffer[at] = (byte)value;
            buffer[at + 1] = (byte)(value >> 8);
            buffer[at + 2] = (byte)(value >> 16);
            buffer[at + 3] = (byte)(value >> 24);
        }
    }
}
