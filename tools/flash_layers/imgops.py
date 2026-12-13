"""Small image helpers shared by the flash-layer code. Images are HxWx4 uint8 RGBA; masks are HxW bool."""
import numpy as np

# OKLab (same matrices as tools/material_tint/material_tint_F14.py)
_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]])
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]])


def to_linear(rgb8):
    c = rgb8.astype(float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb8(lin):
    c = np.clip(lin, 0, 1)
    return np.floor(np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055) * 255 + .5).astype(np.uint8)


def lightness(rgb8):
    """OKLab L, 0..1."""
    return (np.cbrt(to_linear(rgb8) @ _M1.T) @ _M2.T)[..., 0]


def saturation(rgb8):
    """HSV saturation, 0..1."""
    rgb = rgb8.astype(float); mx, mn = rgb.max(-1), rgb.min(-1)
    return np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)


def hue(rgb8):
    """HSV hue in degrees (red = 0, gold about 40, green 120)."""
    rgb = rgb8.astype(float) / 255
    mx, mn = rgb.max(-1), rgb.min(-1); c = mx - mn + 1e-9
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return np.where(mx == r, ((g - b) / c) % 6, np.where(mx == g, (b - r) / c + 2, (r - g) / c + 4)) * 60


def grow(m, n):
    """Mask grown by n px (4-neighbour steps)."""
    for _ in range(n):
        p = np.pad(m, 1); m = m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m


def flood(seed, within):
    """The pixels of `within` connected to `seed` (a mask inside it)."""
    while True:
        more = grow(seed, 1) & within
        if (more == seed).all(): return seed
        seed = more


def biggest_piece(m):
    """The largest connected piece of mask m."""
    best, left = np.zeros_like(m), m.copy()
    while left.sum() > best.sum():
        seed = np.zeros_like(m); seed[tuple(np.argwhere(left)[0])] = True
        piece = flood(seed, left); left &= ~piece
        if piece.sum() > best.sum(): best = piece
    return best


def shift_slices(shape, sy, sx):
    """(source, destination) slices that move an image of this shape by (sy, sx) px."""
    H, W = shape[:2]
    ys, yd = (slice(0, H - sy), slice(sy, H)) if sy >= 0 else (slice(-sy, H), slice(0, H + sy))
    xs, xd = (slice(0, W - sx), slice(sx, W)) if sx >= 0 else (slice(-sx, W), slice(0, W + sx))
    return (ys, xs), (yd, xd)


def shift(img, sy, sx):
    """img moved by (sy, sx) px; empty where nothing lands."""
    out = np.zeros_like(img); src, dst = shift_slices(img.shape, sy, sx)
    out[dst] = img[src]
    return out


def packed(rgba, empty):
    """Each pixel's colour as one integer, or `empty` where nothing is drawn: "same colour" becomes one comparison."""
    c = rgba.astype(np.int32)
    return np.where(c[..., 3] > 0, (c[..., 0] << 16) | (c[..., 1] << 8) | c[..., 2], np.int32(empty))


def differs(a, b, n):
    """Pixels where some channel of RGBA images a and b differs by n or more (0-255)."""
    return np.abs(a[..., :3].astype(int) - b[..., :3].astype(int)).max(-1) >= n
