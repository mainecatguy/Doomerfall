// Doomerfall (owner, 2026-11-28 and 2026-12-06): character creation's "Add bonus points" screen shows Daggerfall's
// attribute bonuses (DAM, MAX ENC, SPELL PTS, MAGIC RESIST, TO HIT, HIT PTS, HEALING RATE), which are wrong for
// Doomerfall. In a bridge session this hides them: the numbers are switched off, and the captions painted into
// CHAR02I0.IMG are covered with blank stone cut from the right-hand side of the same slab. Then each of the eight
// attributes gets a stone box beside its row (the five painted ones and three more) that describes what it does
// (DoomerfallAttributeText), and the Save Roll / Load Roll buttons move right to make room. Plain Daggerfall Unity is
// unchanged.
//
// To undo: remove the one call in CreateCharAddBonusStats.Setup, restore its two roll button rectangles, and delete this
// file and DoomerfallCreationBonusPanelTest.cs.

using DaggerfallConnect;
using DaggerfallConnect.Utility;
using DaggerfallWorkshop.Game.Entity;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class DoomerfallCreationBonusPanel
    {
        /// <summary>Test only: hide the panel's text without a bridge session (DoomerfallCreationBonusPanelTest).</summary>
        internal static bool HideWithoutSession;

        // Native 320x200 pixels. Each row of captions starts at x = CaptionLeft; from CleanLeft on, the slab is blank.
        const int CaptionLeft = 61, CaptionRight = 123, CleanLeft = 123, CleanWidth = 40;
        static readonly Vector2Int[] CaptionRows = // (top, height) for each of the five slabs
        {
            new Vector2Int(21, 18), new Vector2Int(48, 9), new Vector2Int(70, 9), new Vector2Int(92, 9), new Vector2Int(108, 19),
        };

        // Attribute row i (the rows of STR..LUC) starts at y = RowTop + RowStep * i and is 20 high; its box is BoxWidth wide.
        const int RowTop = 20, RowStep = 22, RowHeight = 20, BoxLeft = 61, BoxWidth = 104;
        const int RollMove = 8; // the roll buttons (painted at x 158..236, y 159..183) move this far right
        static readonly Rect RollArt = new Rect(158, 159, 78, 24);

        /// <summary>Test only: the labels drawn into the boxes, in attribute order.</summary>
        internal static readonly TextLabel[] BoxLabels = new TextLabel[DaggerfallStats.Count];

        /// <summary>
        /// In a bridge session: hides the bonus numbers and captions, draws the eight description boxes and moves the roll
        /// button rectangles (saveRoll, loadRoll) to where the buttons are now painted. Otherwise changes nothing.
        /// </summary>
        internal static void Apply(Panel nativePanel, string nativeImgName, ref Rect saveRoll, ref Rect loadRoll, params TextLabel[] numbers)
        {
            if (!DoomerfallBridge.SessionActive && !HideWithoutSession)
                return;
            foreach (TextLabel label in numbers)
                label.Enabled = false;

            Texture2D art = DaggerfallUI.GetTextureFromImg(nativeImgName, TextureFormat.ARGB32, false); // readable
            var size = new DFSize(320, 200);
            foreach (Vector2Int row in CaptionRows)
            {
                for (int x = CaptionLeft; x < CaptionRight; x += CleanWidth)
                {
                    int width = Mathf.Min(CleanWidth, CaptionRight - x);
                    Panel cover = DaggerfallUI.AddPanel(new Rect(x, row.x, width, row.y), nativePanel);
                    cover.BackgroundTexture = ImageReader.GetSubTexture(art, new Rect(CleanLeft, row.x, width, row.y), size);
                }
            }

            // Move the roll buttons: clear their old left edge with map from beside it, paint them again further right.
            Panel edge = DaggerfallUI.AddPanel(new Rect(RollArt.x, RollArt.y, RollMove, RollArt.height), nativePanel);
            edge.BackgroundTexture = ImageReader.GetSubTexture(art, new Rect(RollArt.x - RollMove, RollArt.y, RollMove, RollArt.height), size);
            Panel buttons = DaggerfallUI.AddPanel(new Rect(RollArt.x + RollMove, RollArt.y, RollArt.width, RollArt.height), nativePanel);
            buttons.BackgroundTexture = ImageReader.GetSubTexture(art, RollArt, size);
            saveRoll.x += RollMove;
            loadRoll.x += RollMove;

            // One blank stone box for every attribute row, with its description at half the usual text size.
            Texture2D blank = BlankSlab(art);
            for (int i = 0; i < DaggerfallStats.Count; i++)
            {
                int top = RowTop + RowStep * i;
                if (i >= CaptionRows.Length)
                {
                    Panel box = DaggerfallUI.AddPanel(new Rect(BoxLeft, top, BoxWidth, RowHeight), nativePanel);
                    box.BackgroundTexture = blank;
                }
                TextLabel text = DaggerfallUI.AddTextLabel(DaggerfallUI.DefaultFont, new Vector2(BoxLeft + 4, top + 2),
                    DoomerfallAttributeText.For((DFCareer.Stats)i), nativePanel);
                text.TextScale = 0.5f;
                text.MaxWidth = BoxWidth - 8;
                text.WrapText = true;
                text.WrapWords = true;
                text.ShadowColor = DaggerfallUI.DaggerfallAlternateShadowColor1;
                BoxLabels[i] = text;
            }
        }

        // A blank copy of the first slab: its art with the caption area (left of CleanLeft) filled from the blank stone beside it.
        static Texture2D BlankSlab(Texture2D art)
        {
            int bottom = art.height - (RowTop + RowHeight); // textures count rows from the bottom
            Color[] slab = art.GetPixels(BoxLeft, bottom, BoxWidth, RowHeight);
            Color[] stone = art.GetPixels(CleanLeft, bottom, CleanWidth, RowHeight);
            for (int y = 0; y < RowHeight; y++)
                for (int x = 0; x < CleanLeft - BoxLeft; x++)
                    slab[y * BoxWidth + x] = stone[y * CleanWidth + x % CleanWidth];
            var texture = new Texture2D(BoxWidth, RowHeight, TextureFormat.ARGB32, false);
            texture.filterMode = FilterMode.Point;
            texture.SetPixels(slab);
            texture.Apply(false);
            return texture;
        }
    }
}
