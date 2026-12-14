"""The gun itself in a Daggerfall metal, so ammo flashes can be judged on it. Follows the owner-approved weapon tint
(material_tint_F14.py, lights left alone, highlights kept), applied to a Decomp's gun layer plus the light this ammo's flash throws on it."""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'material_tint'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'material_tint', 'final'))   # the final F14 first (owner)
import imgops as I, material_tint_F14 as F14

F14.LIGHT.clear()                 # owner: no recolouring of lights
KEEP = (.85, .97)                 # OKLab L over which a highlight fades back to its own colour


def tint(rgba, metal):
    """-> RGBA of a gun without flash, in this metal (a name in F14.MATERIALS)."""
    ys, xs = np.nonzero(rgba[..., 3])
    if not len(ys): return rgba
    box = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; gun = rgba[box]
    new = np.array(F14.tint(Image.fromarray(gun, 'RGBA'), metal))
    k = F14.ss(*KEEP, I.lightness(gun[..., :3]))[..., None]
    new[..., :3] = np.floor(new[..., :3] * (1 - k) + gun[..., :3] * k + .5).astype(np.uint8)
    out = rgba.copy(); out[box] = new
    return out


def lit_gun(d, change, metal):
    """-> the gun layer in this metal with the shot's light (`change`, linear) on it. Lit metal is split as the approved tint does it:
    its grey part is tinted and the coloured rest, the flash's own light, goes back on top. Adding all of `change` to dark
    metal instead leaves nothing but the flash colour, because on a pale gun much of the change is grey going down."""
    light = d.labels['light']
    if not light.any(): return tint(d.gun, metal)
    grey_metal = light & (F14.analyse(d.gun)['m'] > .5)
    lit = np.clip(I.to_linear(d.gun[..., :3]) + change, 0, 1); grey = lit.min(-1, keepdims=True)
    base = d.gun.copy(); base[grey_metal, :3] = I.to_srgb8(np.repeat(grey, 3, -1)[grey_metal])
    out = tint(base, metal); new = I.to_linear(out[..., :3])
    white = F14.ss(.80, .98, lit.max(-1, keepdims=True))             # blown out to white: stays so
    new = np.where(grey_metal[..., None], (new + lit - grey) * (1 - white) + lit * white, new + change)
    out[light, :3] = I.to_srgb8(new[light])
    return out
