"""Fits Doom's linear dynamic light falloff to Unity's point light falloff for the player torch on open ground.

Unity's built-in pipeline attenuates a point light about as 1 / (1 + 25 (d/range)^2), cut to 0 at the range; Doom's
attenuated lights fall off linearly to their reach (material_normal.fp). Both multiply by the surface's facing
(Lambert). The torch hangs about 1.5 m above the ground. Prints the Doom reach (in Daggerfall Unity metres) and the
intensity factor that best match Unity's light on the ground from 2.5 to 6 m (what the camera sees at pitch 0),
with the nearer ground weighted less.
"""
import math

RANGE, HEIGHT = 6.0, 1.5


def unity(d):
    x = d / RANGE
    return 0.0 if x >= 1 else 1 / (1 + 25 * x * x)


def doom(d, reach, k):
    return k * max(0.0, 1 - d / reach)


def error(reach, k):
    total = 0.0
    for i in range(1, 61):
        d = i / 10
        facing = HEIGHT / math.hypot(d, HEIGHT)
        weight = 1.0 if d >= 2.5 else 0.3
        total += weight * ((unity(d) - doom(d, reach, k)) * facing) ** 2
    return total


def main():
    fits = sorted((error(r / 10, k / 100), r / 10, k / 100) for r in range(15, 61) for k in range(50, 205, 5))
    _, reach, k = fits[0]
    print(f"best: reach {reach} m (of {RANGE}), intensity x{k}")
    _, reach1 = min((error(r / 10, 1.0), r / 10) for r in range(15, 61))
    print(f"best at intensity x1: reach {reach1} m")
    print("d (m)        " + " ".join(f"{d:5}" for d in (1, 2, 3, 4, 5)))
    print("unity        " + " ".join(f"{unity(d):5.2f}" for d in (1, 2, 3, 4, 5)))
    for label, r, kk in (("doom 6 m x1", 6, 1), (f"doom {reach1} m x1", reach1, 1), (f"doom {reach} m x{k}", reach, k)):
        print(f"{label:<13}" + " ".join(f"{doom(d, r, kk):5.2f}" for d in (1, 2, 3, 4, 5)))


if __name__ == "__main__":
    main()
