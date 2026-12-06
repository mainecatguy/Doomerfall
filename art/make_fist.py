"""Draws art/fist.png, the whole-fist picture for the hotkey bar (a closed fist, knuckles up). Original art, no game data.
Drawn on a 32x24 grid, then each pixel made 2x2 so it matches the chunky look of the other pictures."""
from PIL import Image, ImageDraw
W, H = 32, 24
im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
OUT = (40, 20, 10, 255)
SKIN, LIGHT, SHADE = (214, 154, 108, 255), (240, 190, 140, 255), (160, 100, 66, 255)
CUFF, CUFFS = (120, 120, 130, 255), (80, 80, 92, 255)
# forearm and cuff
d.rectangle([9, 17, 22, 23], fill=SKIN, outline=OUT)
d.rectangle([9, 20, 22, 23], fill=CUFF, outline=OUT)
d.line([10, 22, 21, 22], fill=CUFFS)
# back of the hand
d.rectangle([6, 8, 25, 18], fill=SKIN, outline=OUT)
# four fingers' knuckles along the top
for i in range(4):
    x = 6 + i * 5
    d.rectangle([x, 2, x + 5, 10], fill=SKIN, outline=OUT)
    d.line([x + 1, 3, x + 4, 3], fill=LIGHT)
    d.line([x + 1, 8, x + 4, 8], fill=SHADE)
# thumb across the front
d.rectangle([3, 11, 17, 16], fill=SKIN, outline=OUT)
d.line([4, 12, 16, 12], fill=LIGHT)
d.line([4, 15, 16, 15], fill=SHADE)
im = im.resize((W * 2, H * 2), Image.NEAREST)
im.save(__file__.replace("make_fist.py", "fist.png"))
