// Doomerfall, TEMPORARY (owner, 2026-11-28): character creation's "Add bonus points" screen shows Daggerfall's attribute
// bonuses (DAM, MAX ENC, SPELL PTS, MAGIC RESIST, TO HIT, HIT PTS, HEALING RATE), which are wrong for Doomerfall. In a
// bridge session this hides them: the numbers are switched off, and the captions painted into CHAR02I0.IMG are covered
// with blank stone cut from the right-hand side of the same slab. Plain Daggerfall Unity is unchanged.
//
// To undo (backlog item creation-attribute-bonuses): remove the one call in CreateCharAddBonusStats.Setup and delete
// this file and DoomerfallCreationBonusPanelTest.cs.

using DaggerfallConnect.Utility;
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

        internal static void Hide(Panel nativePanel, string nativeImgName, params TextLabel[] numbers)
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
        }
    }
}
