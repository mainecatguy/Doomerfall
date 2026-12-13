using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    /// <summary>
    /// Doomerfall: paints the reflex list (enemy speed in Daggerfall) out of the New Game summary sheet art (CHAR04I0.IMG).
    /// The labels are part of the background, so the slab is redrawn from the empty portrait slab above it.
    /// </summary>
    public static class DoomerfallSummarySheet
    {
        // Slab bounds in 320x200 art pixels, y from the top.
        const int X0 = 242, W = 74, Y0 = 84, H = 59;

        /// <summary>Source row (art y from top) for row r of the covered slab.</summary>
        static int SourceRow(int r)
        {
            if (r < 8) return 20 + r;                   // slab top and inset top edge
            if (r >= H - 6) return 64 + (r - (H - 6));  // inset bottom edge and slab strip
            const int n = 28;                           // interior rows 28..55, mirrored to fill the height
            int k = (r - 8) % (2 * n);
            if (k >= n) k = 2 * n - 1 - k;
            return 28 + k;
        }

        /// <summary>Returns false (texture untouched) when the art is not the stock 320x200 sheet or is not readable.</summary>
        public static bool HideReflexList(Texture2D tex)
        {
            if (tex == null || tex.width != 320 || tex.height != 200 || !tex.isReadable)
                return false;

            Color32[] px = tex.GetPixels32();
            Color32[] src = (Color32[])px.Clone();
            for (int r = 0; r < H; r++)
            {
                int dy = 199 - (Y0 + r);
                int sy = 199 - SourceRow(r);
                for (int x = 0; x < W; x++)
                    px[dy * 320 + X0 + x] = src[sy * 320 + X0 + x];
            }
            tex.SetPixels32(px);
            tex.Apply(false, true);
            return true;
        }
    }
}
