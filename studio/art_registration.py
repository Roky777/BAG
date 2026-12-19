"""Compare a registered layered character against its independently authored master."""
from PIL import Image, ImageChops, ImageDraw
from .production import local_file, require, ident, vec
from .tools import record


def registration_inputs(root, spec):
    """Resolve the editable layer manifest and all inputs used by the review."""
    require(isinstance(spec, dict), "Provide a character registration object.")
    master = local_file(root, spec.get("master"), {".png", ".webp"})
    layers = spec.get("layers")
    require(isinstance(layers, list) and 1 <= len(layers) <= 200,
            "List the character layers in back-to-front order.")
    names = set()
    resolved = []
    for layer in layers:
        require(isinstance(layer, dict) and ident(layer.get("name")) and layer["name"] not in names,
                "Each registered layer needs a unique name.")
        names.add(layer["name"])
        offset = layer.get("offset")
        require(vec(offset, 2) and all(type(v) is int for v in offset),
                "Use integer layer offsets in the master image coordinate system.")
        path = local_file(root, layer.get("image"), {".png", ".webp"})
        require(path != master, "Use individual layered artwork and a separate full-character master.")
        resolved.append((layer, path))
    return master, resolved


def registration_review(root, spec, scratch):
    master, layers = registration_inputs(root, spec)
    with Image.open(master) as image:
        require("A" in image.getbands(), "The full-character master needs transparent alpha.")
        require(16 <= image.width <= 4096 and 16 <= image.height <= 4096,
                "Master dimensions must be between 16 and 4096 pixels.")
        reference = image.convert("RGBA")
    require(reference.getchannel("A").getextrema() == (0, 255),
            "Master must have transparent background and opaque character pixels.")
    assembled = Image.new("RGBA", reference.size)
    findings = []
    for layer, path in layers:
        with Image.open(path) as image:
            require("A" in image.getbands(), "Registered layer needs alpha: " + layer["name"])
            require(image.width <= reference.width and image.height <= reference.height,
                    "Layer exceeds master size: " + layer["name"])
            art = image.convert("RGBA")
        x, y = layer["offset"]
        box = art.getchannel("A").getbbox()
        require(box is not None, "Empty registered layer: " + layer["name"])
        inside = 0 <= x + box[0] and 0 <= y + box[1] and x + box[2] <= reference.width and y + box[3] <= reference.height
        findings.append({"id": "layer_" + layer["name"], "passed": inside, "detail": "Opaque artwork lies inside master canvas."})
        if inside:
            assembled.alpha_composite(art, (x, y))
    ref_mask = reference.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
    actual_mask = assembled.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
    union = ImageChops.lighter(ref_mask, actual_mask)
    intersection = ImageChops.darker(ref_mask, actual_mask)
    count = union.histogram()[255]
    require(count > 0, "The character has no opaque silhouette.")
    overlap = intersection.histogram()[255] / count
    # Composite against the same neutral ground so hidden RGB in transparent pixels is ignored.
    def flatten(image):
        background = Image.new("RGBA", image.size, "#303747")
        background.alpha_composite(image)
        return background.convert("RGB")
    a, b = flatten(reference), flatten(assembled)
    delta = ImageChops.difference(a, b)
    total = 0
    for channel in delta.split():
        histogram = Image.composite(channel, Image.new("L", reference.size), union).histogram()
        total += sum(value * amount for value, amount in enumerate(histogram))
    error = total / (count * 3 * 255)
    findings.extend([
        {"id": "master_silhouette", "passed": overlap >= .92, "actual": round(overlap, 4), "expected_min": .92},
        {"id": "master_paint_match", "passed": error <= .08, "actual": round(error, 4), "expected_max": .08},
    ])
    size = (min(reference.width, 600), min(reference.height, 600))
    panels = []
    for image in (a, b, delta):
        image.thumbnail(size)
        panels.append(image)
    board = Image.new("RGB", (sum(image.width for image in panels), max(image.height for image in panels) + 28), "#171c29")
    draw = ImageDraw.Draw(board)
    x = 0
    for image, label in zip(panels, ("MASTER", "REGISTERED LAYERS", "PIXEL DIFFERENCE")):
        draw.text((x + 6, 7), label, fill="white")
        board.paste(image, (x, 28))
        x += image.width
    board_path = scratch / "registration.png"
    board.save(board_path)
    report = {"checks": findings, "evidence": "Alpha silhouette and rendered paint comparison of registered artwork with its full character master."}
    report_path = record(scratch, "registration.json", report)
    return [("registration_board", "Master and registered layers.png", "image", board_path),
            ("registration_report", "Art registration report.json", "report", report_path)], report
