"""Render editable original courier part shapes and synthesize its foley."""
from pathlib import Path
import math
import random
import wave
from array import array

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1] / "game" / "art"
ROOT.mkdir(parents=True, exist_ok=True)
S = 3


def layer(name, size, shapes):
    sprite = Image.new("RGBA", (size[0] * S, size[1] * S))
    pen = ImageDraw.Draw(sprite)
    for shape, coordinates, fill in shapes:
        if shape == "poly":
            pen.polygon([(x * S, y * S) for x, y in coordinates], fill=fill)
        else:
            getattr(pen, shape)(tuple(v * S for v in coordinates), fill=fill)
    sprite.save(ROOT / f"{name}.png")


layer("helmet", (90, 78), [
    ("ellipse", (4, 6, 85, 72), "#251b21"), ("ellipse", (7, 4, 83, 67), "#e4a84b"),
    ("ellipse", (8, 5, 82, 61), "#f8c766"), ("ellipse", (12, 12, 79, 66), "#c28a3e"),
    ("ellipse", (12, 16, 74, 67), "#28252c"), ("ellipse", (17, 20, 71, 64), "#3b2e33"),
    ("poly", [(72, 15), (86, 7), (81, 25), (67, 30)], "#ffedb0"),
    ("poly", [(71, 32), (83, 27), (79, 35), (66, 39)], "#fff1c7"),
    ("ellipse", (69, 33, 86, 55), "#492e2a"), ("ellipse", (72, 37, 83, 51), "#edb25b"),
    ("ellipse", (12, 6, 32, 26), "#413139"), ("ellipse", (15, 8, 30, 23), "#8facac"),
    ("ellipse", (15, 9, 23, 13), "#d7dcca"), ("ellipse", (29, 4, 49, 24), "#413139"),
    ("ellipse", (32, 6, 46, 21), "#97adb0"), ("ellipse", (32, 7, 40, 12), "#d7dcca"),
])
layer("coat", (68, 55), [
    ("poly", [(12, 0), (46, 1), (65, 36), (55, 49), (35, 42), (17, 53), (2, 38)], "#172429"),
    ("poly", [(14, 2), (44, 4), (62, 36), (55, 45), (34, 39), (17, 49), (4, 36)], "#426667"),
    ("poly", [(18, 5), (27, 7), (19, 39), (6, 37)], "#65918a"),
    ("poly", [(39, 9), (46, 10), (56, 33), (46, 30), (37, 32)], "#2d4b51"),
    ("poly", [(22, 0), (47, 2), (48, 10), (20, 13), (13, 8)], "#ab503d"),
    ("poly", [(27, 15), (33, 14), (33, 19), (28, 20)], "#f0b85f"),
    ("poly", [(33, 27), (45, 26), (48, 34), (34, 36)], "#253f46"),
])
layer("boot", (29, 21), [
    ("poly", [(4, 1), (18, 1), (21, 10), (27, 13), (27, 19), (4, 20), (1, 15)], "#251d24"),
    ("poly", [(5, 3), (16, 2), (20, 11), (26, 14), (24, 16), (4, 17)], "#9e6844"),
    ("poly", [(14, 7), (20, 5), (20, 9), (16, 11)], "#f7d078"),
    ("poly", [(4, 17), (26, 16), (26, 19), (5, 20)], "#d69752"),
])
layer("glove", (20, 18), [
    ("ellipse", (1, 1, 19, 17), "#29202b"), ("ellipse", (2, 2, 18, 15), "#aa6642"),
    ("ellipse", (5, 3, 15, 9), "#e1aa6a"),
    ("poly", [(5, 10), (10, 10), (14, 14), (7, 16)], "#79513d")
])


def sound(name, seconds, notes, noise=0.0, rate=24000):
    rng = random.Random(name)
    samples = array("h")
    for i in range(int(seconds * rate)):
        t = i / rate
        level = noise * rng.uniform(-1, 1) * math.exp(-t * 14)
        for delay, frequency, weight, falloff in notes:
            local = t - delay
            if local >= 0:
                attack = min(1, local * 240)
                signal = math.sin(2 * math.pi * (frequency * local - 9 * local * local))
                level += weight * attack * signal * math.exp(-local * falloff)
        samples.append(int(max(-.95, min(.95, level)) * 32767))
    with wave.open(str(ROOT / f"{name}.wav"), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        out.writeframes(samples.tobytes())


sound("grip", .43, [(0, 116, .43, 30), (.015, 340, .32, 23), (.032, 570, .22, 18)], .11)
sound("launch", .38, [(0, 167, .30, 12), (.035, 249, .24, 11), (.082, 391, .16, 13)], .10)
sound("miss", .57, [(0, 151, .43, 11), (.07, 78, .26, 14), (.15, 54, .15, 12)], .11)
sound("signal", 1.75, [(0, 329, .28, 3), (.12, 440, .22, 3.4), (.24, 554, .19, 2.8),
                       (.36, 660, .21, 2.5), (.46, 880, .13, 2.8)])
