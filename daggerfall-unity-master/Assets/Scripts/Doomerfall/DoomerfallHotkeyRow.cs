// Doomerfall: the hotkey row of Doom's HUD (card hud 02). Daggerfall owns the hotkey table (DoomerfallHotkeys); this
// writes what the row shows into DFB_HOTKEY_ROW_SLOT whenever it changes: per key, the plain squares that hold
// something usable now, which one the item in hand came from, and the newest plain press. Doom items go by their pickup
// class (Doom draws its own picture); a Daggerfall item (a potion, armor) goes with its inventory picture.
// Checked ten times a second, and at once after a press.

using System;
using System.Collections.Generic;
using System.Text;
using DaggerfallWorkshop.Game.Items;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal sealed class DoomerfallHotkeyRow
    {
        const int RowHeader = 20, EntryHeader = 60, ClassBytes = 40;

        readonly DoomerfallBridge bridge;
        readonly byte[] buffer = new byte[Dfb.BULK_BYTES];
        readonly StringBuilder key = new StringBuilder();
        readonly Dictionary<ulong, Color32[]> pictures = new Dictionary<ulong, Color32[]>(); // By item UID, at its sent size
        readonly Dictionary<ulong, Vector2Int> sizes = new Dictionary<ulong, Vector2Int>();
        string published;
        internal static string LastPublished { get; private set; } // The newest signature written, for the logs and DoomerfallHotkeyRowTest
        uint publishedPress;
        float nextCheck;

        public DoomerfallHotkeyRow(DoomerfallBridge owner)
        {
            bridge = owner;
        }

        internal void Publish()
        {
            DoomerfallHotkeys hotkeys = DoomerfallHotkeys.Instance;
            if (hotkeys == null || !GameManager.HasInstance || !GameManager.Instance.IsPlayingGame())
                return;
            bool pressed = hotkeys.PressSerial != publishedPress;
            if (!pressed && Time.realtimeSinceStartup < nextCheck)
                return;
            nextCheck = Time.realtimeSinceStartup + 0.1f;

            key.Length = 0;
            key.Append(hotkeys.PressSerial).Append('|');
            for (int k = 0; k < DoomerfallHotkeys.Keys; k++)
                for (int q = 0; q < 3; q++)
                {
                    DoomerfallHotkeys.Square sq = hotkeys.table[k, q];
                    if (sq == null) continue;
                    DaggerfallUnityItem item = sq.kind == 'f' ? null : hotkeys.Peek(sq); // Only looks: never rebinds a square
                    if (sq.kind != 'f' && item == null) continue; // None left: skipped, as a press skips it.
                    key.Append(k).Append('.').Append(q).Append(Hand(hotkeys, k, q, item) ? "*" : "").Append(':').Append(item != null ? item.UID : 0).Append(' ');
                }
            string now = key.ToString();
            if (now == published)
                return;

            int at = RowHeader;
            uint count = 0;
            List<ulong> used = new List<ulong>();
            for (int k = 0; k < DoomerfallHotkeys.Keys; k++)
                for (int q = 0; q < 3; q++)
                {
                    DoomerfallHotkeys.Square sq = hotkeys.table[k, q];
                    if (sq == null) continue;
                    DaggerfallUnityItem item = sq.kind == 'f' ? null : hotkeys.Peek(sq);
                    if (sq.kind != 'f' && item == null) continue;
                    if (item != null) used.Add(item.UID);
                    if (Add(ref at, k, q, sq.kind == 'f', Hand(hotkeys, k, q, item), item))
                        count++;
                }
            Put(0, Dfb.HOTKEY_ROW_FORMAT_VERSION);
            Put(4, count);
            Put(8, hotkeys.PressSerial);
            Put(12, (uint)(hotkeys.PressSerial != 0 ? hotkeys.PressKey : -1));
            Put(16, (uint)(hotkeys.PressSerial != 0 ? hotkeys.PressSquare : -1));
            uint version;
            if (DfbNative.dfb_bulk_write(bridge.Session, Dfb.HOTKEY_ROW_SLOT, buffer, (uint)at, out version) != Dfb.OK)
                return; // Retried next frame.
            published = now;
            LastPublished = now;
            publishedPress = hotkeys.PressSerial;
            Forget(used);
            bridge.LogLine(string.Format("hotkey row: published v{0}, {1} entr(ies), {2} bytes: {3}", version, count, at, now));
        }

        // The square the item in hand came from, and it still holds that item: the fist, or the gun Doom holds.
        static bool Hand(DoomerfallHotkeys hotkeys, int k, int q, DaggerfallUnityItem item)
        {
            if (hotkeys.ActiveKey != k || hotkeys.ActiveSquare != q) return false;
            return hotkeys.table[k, q].kind == 'f' || (item != null && item == hotkeys.ActiveGun);
        }

        bool Add(ref int at, int k, int q, bool fist, bool hand, DaggerfallUnityItem item)
        {
            DoomerfallDoomItem doom = item as DoomerfallDoomItem;
            Color32[] pixels = null;
            Vector2Int size = Vector2Int.zero;
            if (item != null && doom == null && !Picture(item, out pixels, out size))
                size = Vector2Int.zero; // No picture: the number alone.
            int bytes = size.x * size.y * 4;
            if (at + EntryHeader + bytes > buffer.Length)
            {
                if (at + EntryHeader > buffer.Length) return false;
                size = Vector2Int.zero; // Out of room: this one goes without its picture.
                bytes = 0;
            }
            Put(at, (uint)k);
            Put(at + 4, (uint)q);
            Put(at + 8, (fist ? Dfb.HOTKEY_FIST : 0) | (hand ? Dfb.HOTKEY_HAND : 0));
            Put(at + 12, (uint)size.x);
            Put(at + 16, (uint)size.y);
            Array.Clear(buffer, at + 20, ClassBytes);
            if (doom != null)
            {
                byte[] name = Encoding.UTF8.GetBytes(doom.DoomClass ?? "");
                Array.Copy(name, 0, buffer, at + 20, Math.Min(name.Length, ClassBytes - 1));
            }
            at += EntryHeader;
            for (int y = 0; y < size.y; y++)
            {
                int row = (size.y - 1 - y) * size.x; // Unity's rows run bottom up, the slot's top down.
                for (int x = 0; x < size.x; x++)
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

        // A Daggerfall item's inventory picture, fitted inside DFB_HOTKEY_ART_MAX_SIDE with its proportions.
        bool Picture(DaggerfallUnityItem item, out Color32[] pixels, out Vector2Int size)
        {
            if (pictures.TryGetValue(item.UID, out pixels))
            {
                size = sizes[item.UID];
                return true;
            }
            size = Vector2Int.zero;
            Texture2D texture = DaggerfallUnity.Instance.ItemHelper.GetInventoryImage(item).texture;
            if (texture == null || texture.width <= 0 || texture.height <= 0)
                return false;
            float fit = Math.Min(1f, (float)Dfb.HOTKEY_ART_MAX_SIDE / Math.Max(texture.width, texture.height));
            size = new Vector2Int(Math.Max(1, (int)(texture.width * fit + 0.5f)), Math.Max(1, (int)(texture.height * fit + 0.5f)));
            pixels = DoomerfallFaces.Pixels(texture, size.x, size.y);
            pictures[item.UID] = pixels;
            sizes[item.UID] = size;
            return true;
        }

        void Forget(List<ulong> used)
        {
            if (pictures.Count <= used.Count) return;
            List<ulong> old = new List<ulong>();
            foreach (ulong uid in pictures.Keys) if (!used.Contains(uid)) old.Add(uid);
            foreach (ulong uid in old) { pictures.Remove(uid); sizes.Remove(uid); }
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
