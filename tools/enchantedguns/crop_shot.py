"""Crops the floor band of the newest glow_shot.py screenshot to <shots>/crop.png (test only)."""
import sys
from pathlib import Path

from PIL import Image

shots = Path(sys.argv[1])
newest = sorted(shots.glob("Screenshot*.png"))[-1]
im = Image.open(newest)
w, h = im.size
im.crop((int(w * 0.2), int(h * 0.55), int(w * 0.8), int(h * 0.75))).save(shots / "crop.png")
print("cropped", newest.name)
