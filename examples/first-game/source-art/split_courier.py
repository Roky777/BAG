"""Extract cell contents from the original rig sheet without changing its alpha."""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
PARTS = ["helmet", "coat", "boot", "grip", "glove", "scarf"]


def export_parts(sheet, destination):
    with Image.open(sheet) as image:
        if image.mode != "RGBA" or image.width % 3 or image.height % 2:
            raise ValueError("Expected the three-column, two-row RGBA character sheet.")
        width, height = image.width // 3, image.height // 2
        for i, name in enumerate(PARTS):
            x, y = (i % 3) * width, (i // 3) * height
            cell = image.crop((x, y, x + width, y + height))
            bounds = cell.getchannel("A").point(lambda value: 255 if value >= 38 else 0).getbbox()
            if bounds is None:
                raise ValueError(f"The {name} cell has no visible artwork.")
            left, top, right, bottom = bounds
            padded = (max(0, left - 3), max(0, top - 3), min(width, right + 3), min(height, bottom + 3))
            cell.crop(padded).save(destination / f"courier-{name}-v2.png", optimize=True)


def export_sleeve(destination):
    """Draw the shaded sleeve surface that the original mesh deforms."""
    from PIL import ImageDraw
    sleeve = Image.new("RGBA", (160, 48))
    pen = ImageDraw.Draw(sleeve)
    for row in range(48):
        light = 0.72 + 0.35 * max(0.0, 1.0 - abs((row - 14) / 36))
        for column in range(160):
            if column < 88:
                base = (49, 76, 71)
            elif column < 102:
                base = (127, 104, 74)
            else:
                base = (133, 85, 57)
            grain = ((column * 11 + row * 7) % 13 - 6) / 2.0
            pen.point((column, row), fill=tuple(int(min(255, channel * light + grain)) for channel in base) + (255,))
    pen.line((3, 13, 83, 15), fill=(103, 128, 104, 255), width=2)
    pen.line((88, 0, 88, 47), fill=(174, 136, 91, 255), width=3)
    pen.line((7, 39, 83, 40), fill=(34, 56, 53, 255), width=2)
    sleeve.save(destination / "courier-sleeve-v2.png")


if __name__ == "__main__":
    destination = ROOT.parent / "game" / "art"
    export_parts(ROOT / "courier-parts-v2.png", destination)
    export_sleeve(destination)
