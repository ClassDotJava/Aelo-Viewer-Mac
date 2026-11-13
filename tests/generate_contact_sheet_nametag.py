"""Render the Contact Sheet portrait strip for the viewer and Decoration Shop."""
import argparse
import base64
import hashlib
import io
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont
from generate_shop_motion_previews import ART, ROOT, SHOP, preview_atlas


PRODUCT = "contact_sheet_nametag"
COUNT = 12
FPS = 8
UPLOAD_COUNT = 16
UPLOAD_FPS = FPS * UPLOAD_COUNT / COUNT
FOLDER = ART / "contact_sheet"
DESIGN = ROOT / "Premium-Previews/contact_sheet_nametag.svg"
SVG = "http://www.w3.org/2000/svg"


def render(inkscape, folder, count):
    ET.register_namespace("", SVG)
    design = ET.parse(DESIGN)
    for image in design.iter(f"{{{SVG}}}image"):
        image.set("href", (FOLDER / "banner_0.png").as_uri())
    layers = {layer.get("id"): layer for layer in design.iter() if layer.get("id")}
    inputs = []
    for index in range(count):
        phase = math.tau * index / count
        drift = 4 * math.sin(phase)
        layers["left-photo"].set("viewBox", f"{100 + drift:.2f} 17 150 118")
        layers["right-photo"].set("viewBox", f"{653 - drift:.2f} 18 78 124")
        layers["proof-mark"].set("stroke-dashoffset", f"{-242.98 * index / count:.2f}")
        path = folder / f"nametag_{index}.svg"
        design.write(path, encoding="utf-8", xml_declaration=True)
        inputs.append(path)
    subprocess.run([inkscape, "--export-type=png", *map(str, inputs)], check=True)
    frames = []
    for path in inputs:
        with Image.open(path.with_suffix(".png")) as png:
            frames.append(png.convert("RGBA"))
    return frames


def publish_assets(frames, upload_frames):
    for index, frame in enumerate(frames):
        frame.save(FOLDER / f"nametag_{index}.png", optimize=True)

    thumbnail_atlas = preview_atlas({"kind": "nametag"}, frames)
    for shop in (SHOP, SHOP / "Decoration-Shop"):
        previews = shop / "previews"
        frames[0].save(previews / f"{PRODUCT}.png", optimize=True)
        thumbnail_atlas.save(previews / f"{PRODUCT}.atlas.png", optimize=True)
        manifest = previews / "animations.json"
        entries = json.loads(manifest.read_text(encoding="utf-8"))
        entries[PRODUCT] = COUNT
        manifest.write_text(json.dumps(entries, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    # Older previews may traverse the whole 4x4 grid. Fill it with one loop.
    atlas = Image.new("RGBA", (2048, 512))
    for index, frame in enumerate(upload_frames):
        atlas.paste(frame.resize((512, 128), Image.Resampling.LANCZOS),
                    (index % 4 * 512, index // 4 * 128))
    output = io.BytesIO()
    atlas.save(output, format="PNG", optimize=True)
    png = output.getvalue()
    pack = {"format": "aelo-nametag-art-v1", "items": [{
        "id": PRODUCT, "frames": UPLOAD_COUNT, "fps": UPLOAD_FPS,
        "sha256": hashlib.sha256(png).hexdigest(), "png": base64.b64encode(png).decode("ascii"),
    }]}
    bundle = ROOT / "NameTag-Art-Repair-0.83/UPLOAD_CONTACT_SHEET_NAME_TAG.json"
    bundle.write_text(json.dumps(pack, indent=2) + "\n", encoding="utf-8")

    sheet = ROOT / "Premium-Previews/contact_sheet_collection.png"
    with Image.open(sheet) as previous:
        board = previous.convert("RGBA")
    ImageDraw.Draw(board).rectangle((996, 383, 1239, 463), fill=board.getpixel((993, 379)))
    board.alpha_composite(frames[0].resize((244, 76), Image.Resampling.LANCZOS), (996, 385))
    board.save(sheet, optimize=True)


def preview(frames, destination):
    title = ImageFont.truetype("segoeuib.ttf", 24)
    label = ImageFont.truetype("segoeui.ttf", 15)
    name = ImageFont.truetype("segoeuib.ttf", 18)
    detail = ImageFont.truetype("segoeui.ttf", 12)
    board = Image.new("RGB", (730, 348), "#282426")
    draw = ImageDraw.Draw(board)
    draw.text((28, 18), "Contact Sheet", font=title, fill="#f2e7d6")
    draw.text((28, 55), "Profile banner", font=label, fill="#d7c8b7")
    with Image.open(FOLDER / "banner_0.png") as banner:
        board.paste(banner.convert("RGB").resize((674, 168), Image.Resampling.LANCZOS), (28, 79))
    draw.text((28, 278), "Animated nametag", font=label, fill="#d7c8b7")
    result = []
    for frame in frames:
        panel = board.copy()
        x, y = 228, 253
        tag = frame.resize((274, 85), Image.Resampling.LANCZOS)
        panel.paste(tag, (x, y), tag)
        ink = ImageDraw.Draw(panel)
        ink.rounded_rectangle((x + 12, y + 23, x + 51, y + 62), radius=6, fill="#3d3331", outline="#c6aa91")
        ink.text((x + 32, y + 41), "KS", font=detail, fill="#f0e4d1", anchor="mm")
        ink.text((x + 153, y + 23), "OWNER", font=detail, fill="#ffc1b4", anchor="mt")
        ink.text((x + 153, y + 39), "Keno Slain Faygo", font=name, fill="#fff7ee", anchor="mt")
        ink.text((x + 153, y + 61), "coin.doge", font=detail, fill="#eee1d5", anchor="mt")
        result.append(panel)
    palette = result[0].quantize(colors=256)
    indexed = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in result]
    indexed[0].save(destination, save_all=True, append_images=indexed[1:], duration=1000 // FPS,
                    loop=0, optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default_inkscape = shutil.which("inkscape") or "C:/Program Files/Inkscape/bin/inkscape.com"
    parser.add_argument("--inkscape", default=default_inkscape)
    parser.add_argument("--preview", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        frames = render(args.inkscape, Path(tmp), COUNT)
        upload_frames = render(args.inkscape, Path(tmp), UPLOAD_COUNT)
    publish_assets(frames, upload_frames)
    if args.preview:
        preview(frames, args.preview)


if __name__ == "__main__":
    main()
