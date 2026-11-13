"""Make compact 4×4 shop previews from the viewer's existing animation artwork."""
import json
from pathlib import Path

from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parents[1]
SHOP = ROOT / "Decoration-Shop"
ART = ROOT / "source/indra/newview/skins/default/textures/aurexa"


def source_frames(item):
    ident = item["id"]
    if item["kind"] == "sticker":
        count = item.get("frames", 1)
        if not 2 <= count <= 16:
            return []
        cols, rows = item["atlas_cols"], item["atlas_rows"]
        with Image.open(ART / "stickers" / f"{ident}.png") as atlas:
            width, height = atlas.width // cols, atlas.height // rows
            return [
                atlas.crop((i % cols * width, i // cols * height,
                            (i % cols + 1) * width, (i // cols + 1) * height)).convert("RGBA")
                for i in range(count)
            ]
    if ident == "contact_sheet_nametag":
        paths = [ART / "contact_sheet" / f"nametag_{index}.png" for index in range(12)]
    else:
        paths = [ART / "decorations" / f"{ident}_{index}.png" for index in range(12)]
    if not all(path.is_file() for path in paths):
        return []
    frames = []
    for path in paths:
        with Image.open(path) as source:
            frames.append(source.convert("RGBA"))
    return frames


def preview_atlas(item, frames):
    kind = item["kind"]
    width, height = (240, 60) if kind in ("banner", "nametag") else (84, 168) if kind in ("card", "frame") else (144, 144)
    atlas = Image.new("RGBA", (width * 4, height * 4))
    rendered = set()
    for index, frame in enumerate(frames):
        tile = ImageOps.contain(frame, (width, height), Image.Resampling.LANCZOS)
        rendered.add(tile.tobytes())
        x = index % 4 * width + (width - tile.width) // 2
        y = index // 4 * height + (height - tile.height) // 2
        atlas.paste(tile, (x, y))
    if len(rendered) > 1:
        return atlas.quantize(colors=256, method=Image.Quantize.FASTOCTREE)


def main():
    entries = json.loads((SHOP / "catalog.json").read_text(encoding="utf-8"))
    previews = SHOP / "previews"
    manifest = {}
    for item in entries:
        frames = source_frames(item)
        if not frames:
            continue
        atlas = preview_atlas(item, frames)
        if atlas is None:
            continue
        ident = item["id"]
        atlas.save(previews / f"{ident}.atlas.png", optimize=True)
        manifest[ident] = len(frames)
    (previews / "animations.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Generated {len(manifest)} animated product previews")


if __name__ == "__main__":
    main()
