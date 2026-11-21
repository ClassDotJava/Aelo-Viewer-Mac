"""Prepare the Arcade Cabinet ImageGen artwork for Orbit and Decoration Shop."""
import argparse
import hashlib
import json
from math import cos, pi, sin
from pathlib import Path
import zipfile

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
PACK = ROOT / "arcade_cabinet"
SHOP = ROOT.parents[1] / "Decoration-Shop"
CYAN = (72, 240, 236)
PINK = (255, 89, 202)
INK = (10, 10, 25)
WHITE = (240, 249, 255)
STICKERS = ("cabinet", "joystick", "tokens", "robot", "rocket", "heart")


def rgba(path):
    with Image.open(path) as image:
        return image.convert("RGBA")


def trim(image, alpha_floor=90):
    alpha = image.getchannel("A")
    image.putalpha(alpha.point(lambda value: value if value >= alpha_floor else 0))
    return image.crop(image.getbbox())


def crop(image, region):
    return trim(image.crop(tuple(round(part * side) for part, side in
                                 zip(region, (image.width, image.height) * 2))))


def fit(image, size):
    # Match the native slot bounds and retain all artwork on the edges.
    return image.resize(size, Image.Resampling.LANCZOS)


def contain(image, size, padding=0):
    result = Image.new("RGBA", size)
    art = ImageOps.contain(image, tuple(side - padding * 2 for side in size))
    result.alpha_composite(art, ((result.width - art.width) // 2, (result.height - art.height) // 2))
    return result


def light(image, phase, amplitude=.20):
    # Modulate the generated cyan and magenta highlights. The silhouette and
    # alpha stay identical, so a frame can never blink out or expose its fill.
    red, green, blue, alpha = image.split()
    wave = amplitude * sin(phase)
    red = red.point(lambda n: round(n * (1 - wave)))
    green = green.point(lambda n: round(n * (1 + wave)))
    return Image.merge("RGBA", (red, green, blue, alpha))


def cover(image, size, position=(.5, .5)):
    return ImageOps.fit(image, size, method=Image.Resampling.LANCZOS, centering=position)


def space_background(hero, size):
    image = cover(hero, size, (.91, .50))
    return Image.blend(image, Image.new("RGBA", size, (*INK, 255)), .39)


def marquee(ship, frame, size, tag=False):
    base = fit(frame, size)
    w, h = size
    art = fit(ship, (round(w * .79), round(h * .64)))
    scene = Image.new("RGBA", size)
    scene.alpha_composite(art, (round(w * .13), round(h * .18)))
    window = Image.new("L", size)
    draw = ImageDraw.Draw(window)
    x, y = (round(w * (.18 if tag else .10)), round(h * .18))
    draw.rounded_rectangle((x, y, round(w * .91), round(h * .82)), round(h * .11), fill=255)
    art = Image.blend(scene, Image.new("RGBA", size, (*INK, 255)), .46 if tag else .12)
    base.paste(art, (0, 0), window)
    return base


def window_art(dark_frame, hero):
    size = (512, 256)
    panel = fit(dark_frame, size)
    # A wider open center and slim edges keep the artwork clear of controls.
    region = (9, 13, 503, 242)
    body = cover(hero, (region[2] - region[0], region[3] - region[1]), (.7, .42))
    body = Image.blend(body, Image.new("RGBA", body.size, (*INK, 255)), .91)
    panel.paste(body, region[:2])
    return panel


def glyph_plate(kind, frame):
    image = fit(frame, (256, 256))
    fonts = Path("C:/Windows/Fonts")
    font = ImageFont.truetype(str(fonts / "consolab.ttf"), 76)
    draw = ImageDraw.Draw(image)
    draw.text((128, 123), "Aa" if kind == "font_effect" else "GG", anchor="mm",
              font=font, fill=(*WHITE, 255), stroke_width=2, stroke_fill=(*CYAN, 255))
    return image


def profile_frame(frame):
    # Keep the crown and coin slot compact, extending the chrome to either side.
    source = fit(frame, (128, 256))
    result = Image.new("RGBA", (256, 256))
    source_x = (0, 34, 46, 83, 94, 128)
    target_x = (0, 7, 108, 148, 249, 256)
    for source_y, target_y in (((0, 58), (0, 12)), ((203, 256), (245, 256))):
        for i in range(len(source_x) - 1):
            cap = source.crop((source_x[i], source_y[0], source_x[i + 1], source_y[1]))
            size = (target_x[i + 1] - target_x[i], target_y[1] - target_y[0])
            result.paste(fit(cap, size), (target_x[i], target_y[0]))
    # Only the rails go alongside the profile text. The center stays clear.
    for left, right, x in ((0, 34, 0), (94, 128, 249)):
        rail = source.crop((left, 58, right, 203))
        result.paste(fit(rail, (7, 233)), (x, 12))
    return result


def animated(image, count, floating=False):
    for index in range(count):
        phase = index * 2 * pi / count
        rendered = light(image, phase, .24)
        if floating:
            tile = Image.new("RGBA", image.size)
            tile.alpha_composite(rendered, (round(2 * sin(phase)), round(5 * cos(phase))))
            rendered = tile
        yield rendered


def emit_product(shop, products, item, image, count=12, floating=False):
    previews = shop / "previews"
    blobs = previews / "arcade-assets"
    blobs.mkdir(parents=True, exist_ok=True)
    width, height = image.size
    atlas = Image.new("RGBA", (width * 4, height * 4))
    for i, frame in enumerate(animated(image, count, floating)):
        atlas.paste(frame, ((i % 4) * width, (i // 4) * height))
        if i == 0:
            frame.save(previews / (item["id"] + ".png"), optimize=True)
    import io
    buffer = io.BytesIO()
    atlas.save(buffer, "PNG", optimize=True)
    payload = buffer.getvalue()
    if item["kind"] == "sticker" and len(payload) > 1024 * 1024:
        raise ValueError("Sticker atlas exceeds 1 MiB")
    digest = hashlib.sha256(payload).hexdigest()
    (blobs / (digest + ".png")).write_bytes(payload)
    products.append(dict(item, asset=digest, frames=count, fps=8, premium=True,
                         collection="arcade_cabinet", theme="arcade_cabinet"))


def write_catalog(shop, products):
    path = shop / "catalog.json"
    entries = json.loads(path.read_text(encoding="utf-8"))
    entries = [row for row in entries if not row["id"].startswith("arcade_cabinet_")]
    path.write_text(json.dumps(entries + products, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def make_pack(hero, hud, frames):
    chrome, console, button, crt = hud
    _, _, nameplate, badge = frames
    # Reserve the center for the live dock buttons. The speaker grilles at
    # the ends are retained from the generated arcade controller.
    dock = fit(badge, (1024, 128))
    for left, source in ((12, (.03, .20)), (955, (.80, .97))):
        speaker = console.crop((int(console.width * source[0]), int(console.height * .25),
                                int(console.width * source[1]), int(console.height * .78)))
        dock.alpha_composite(fit(speaker, (55, 69)), (left, 29))
    assets = {
        "compass": fit(chrome, (1024, 256)),
        "dock": dock,
        "button": fit(button, (256, 256)),
        "hover": ImageEnhance.Brightness(fit(light(button, pi / 2), (256, 256))).enhance(1.20),
        "selected": fit(light(button, 3 * pi / 2, .55), (256, 256)),
        "status": fit(crt, (256, 256)),
        "drawer": fit(nameplate, (512, 256)),
        "window": window_art(badge, hero),
        "wallpaper": fit(hero, (1600, 900)),
    }
    for key, image in assets.items():
        image.save(PACK / (key + ".png"), optimize=True)
    theme = json.loads((PACK / "theme.json").read_text(encoding="utf-8"))
    with zipfile.ZipFile(ROOT / "Arcade-Cabinet.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for name in ("theme.json", *sorted(theme["artwork"].values())):
            archive.write(PACK / name, f"{theme['id']}/{name}")
    return assets


def make_collection(ship, hero, frames, stickers):
    avatar, frame, nameplate, badge = frames
    card = space_background(hero, (256, 512))
    art = {
        "banner": marquee(ship, badge, (512, 128)),
        "border": fit(avatar, (256, 256)),
        "card": card,
        "frame": profile_frame(frame),
        "nametag": marquee(ship, nameplate, (512, 128), True),
        "chat": fit(badge, (512, 128)),
        "font_effect": glyph_plate("font_effect", avatar),
        "text_effect": glyph_plate("text_effect", avatar),
    }
    labels = {
        "banner": ("Starship Marquee", 150, "Animated starship side art with a polished chrome marquee."),
        "border": ("CRT Avatar Border", 125, "A clear portrait bezel with cyan glass, hot pink LEDs and metal vents."),
        "card": ("After Hours Profile Background", 200, "A dim arcade hall with slow-shifting neon reflections."),
        "frame": ("High Score Profile Frame", 125, "Chrome cabinet rails, a marquee crown and a gold coin slot."),
        "nametag": ("Player One Name Tag", 125, "A looping starship plate with dark room for your name and picture."),
        "chat": ("Credit In Chat Pack", 250, "Low-profile arcade chat frames with a moving neon edge."),
        "font_effect": ("Scoreboard Name Effect", 100, "Cool animated scoreboard ink for your avatar name."),
        "text_effect": ("Pixel Sweep Text Effect", 250, "A magenta scan sweeps across cyan letters with square pixel sparks."),
    }
    products = []
    for kind, image in art.items():
        name, price, description = labels[kind]
        emit_product(SHOP, products, dict(id="arcade_cabinet_" + kind, kind=kind,
                     name="Arcade Cabinet " + name, price=price, description=description), image)
    sticker_names = ("Lightning Cabinet", "Player Two Joystick", "Bonus Tokens",
                     "Pocket Invader", "Boost Rocket", "Pixel Heart")
    for key, name, sprite in zip(STICKERS, sticker_names, stickers):
        image = contain(sprite, (256, 256), 14)
        art["sticker_" + key] = image
        emit_product(SHOP, products, dict(id="arcade_cabinet_sticker_" + key, kind="sticker",
                     name="Arcade Cabinet " + name, price=150,
                     description="An animated " + name.lower() + " sticker for your profile."), image, 8, True)
    bundle = dict(id="arcade_cabinet_bundle", kind="bundle", name="Arcade Cabinet Decoration Collection",
                  price=950, description="The full Arcade Cabinet set with eight decorations and six animated profile stickers.",
                  components={key: "arcade_cabinet_" + key for key in art})
    emit_product(SHOP, products, bundle, art["banner"])
    write_catalog(SHOP, products)
    return art


def preview_board(assets, art, hero):
    size = (1440, 1040)
    board = Image.new("RGBA", size, (*INK, 255))
    draw = ImageDraw.Draw(board)
    fonts = Path("C:/Windows/Fonts")
    title = ImageFont.truetype(str(fonts / "consolab.ttf"), 36)
    label = ImageFont.truetype(str(fonts / "segoeuib.ttf"), 16)
    small = ImageFont.truetype(str(fonts / "segoeui.ttf"), 15)
    draw.text((38, 31), "ARCADE CABINET", font=title, fill=WHITE)
    draw.text((40, 81), "HUD and Decoration Shop collection", font=small, fill=(179, 192, 217))
    backdrop = cover(hero, (1364, 468), (.5, .36))
    board.alpha_composite(backdrop, (38, 116))
    board.alpha_composite(fit(assets["compass"], (350, 87)), (545, 124))
    draw.text((720, 155), "NW    N    NE", font=label, anchor="mm", fill=WHITE)
    draw.text((720, 179), "Arcade District", font=small, anchor="mm", fill=WHITE)
    board.alpha_composite(fit(assets["window"], (332, 192)), (178, 258))
    draw.text((199, 283), "Inventory", font=label, fill=WHITE)
    for i, key in enumerate(("button", "hover", "selected")):
        x = 393 + i * 33
        board.alpha_composite(fit(assets[key], (28, 26)), (x, 273))
        draw.text((x + 14, 286), ("−", "□", "×")[i], font=small, anchor="mm", fill=WHITE)
    draw.line((197, 313, 491, 313), fill=(86, 90, 137))
    for i, label_text in enumerate(("Search inventory…", "Clothing", "Objects", "Received items")):
        draw.text((199, 323 + 24 * i), label_text, font=small, fill=(200, 207, 232))
    cursor = SHOP.parent / "source/indra/newview/cursors_mac/aelo_arcade_cabinet_pointer_64.png"
    if cursor.is_file():
        board.alpha_composite(fit(rgba(cursor), (43, 43)), (463, 391))
    board.alpha_composite(fit(assets["dock"], (495, 66)), (890, 505))
    for i, key in enumerate(("button", "hover", "button", "selected", "button", "button", "button")):
        x = 955 + i * 55
        board.alpha_composite(fit(assets[key], (41, 38)), (x, 519))
        draw.text((x + 21, 537), ("+", "M", "I", "P", "S", "C", "…")[i], font=label, anchor="mm", fill=WHITE)
    for i, name in enumerate(("Wallet", "Lights", "Alerts")):
        y = 124 + i * 55
        board.alpha_composite(fit(assets["status"], (58, 51)), (1334, y))
        draw.text((1363, y + 25), name, font=small, anchor="mm", fill=WHITE)
    draw.text((38, 609), "PROFILE AND CHAT", font=label, fill=CYAN)
    sizes = (("banner", (302, 76)), ("border", (125, 125)), ("card", (72, 144)),
             ("frame", (72, 144)), ("nametag", (280, 70)), ("chat", (226, 62)),
             ("font_effect", (94, 94)), ("text_effect", (94, 94)))
    xs = (38, 369, 522, 627, 732, 1034, 732, 857)
    for index, (key, dimension) in enumerate(sizes):
        x, y = xs[index], 648 if index < 6 else 747
        board.alpha_composite(fit(art[key], dimension), (x, y))
        draw.text((x, y + dimension[1] + 5), key.replace("_", " ").title(), font=small, fill=WHITE)
    draw.text((38, 852), "ANIMATED STICKERS", font=label, fill=PINK)
    for index, key in enumerate(STICKERS):
        x = 102 + index * 216
        board.alpha_composite(fit(art["sticker_" + key], (118, 118)), (x, 882))
        draw.text((x + 59, 1006), key.title(), font=small, anchor="mt", fill=WHITE)
    board.convert("RGB").save(ROOT / "Arcade-Cabinet-Preview.png", optimize=True)


def motion_sample(assets, art):
    base = Image.new("RGBA", (756, 316), (*INK, 255))
    font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 23)
    ImageDraw.Draw(base).text((24, 19), "ARCADE CABINET", font=font, fill=WHITE)
    frames = []
    for i in range(24):
        phase = 2 * pi * i / 24
        frame = base.copy()
        frame.alpha_composite(fit(light(assets["compass"], phase), (304, 76)), (427, 17))
        frame.alpha_composite(fit(light(art["nametag"], phase), (356, 89)), (24, 76))
        frame.alpha_composite(fit(light(art["banner"], phase), (356, 89)), (24, 180))
        for j, key in enumerate(STICKERS):
            icon = fit(light(art["sticker_" + key], phase + j * .4), (96, 96))
            frame.alpha_composite(icon, (423 + (j % 3) * 104, 104 + (j // 3) * 102 + round(4 * sin(phase + j))))
        frames.append(frame.convert("RGB").quantize(colors=192))
    frames[0].save(ROOT / "Arcade-Cabinet-Motion.gif", save_all=True, append_images=frames[1:],
                   duration=100, loop=0, optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("masters", type=Path, help="Folder containing the five generated masters")
    args = parser.parse_args()
    hero, ship, hud, frames, sticker_sheet = (
        rgba(args.masters / (name + ".png"))
        for name in ("arcade-hall", "starship", "hud-atlas", "frames-atlas", "stickers-atlas")
    )
    hud = [crop(hud, area) for area in ((0, .12, .5, .43), (.5, .12, 1, .44),
                                       (0, .50, .49, .98), (.495, .50, 1, .98))]
    frames = [crop(frames, area) for area in ((.05, 0, .45, .68), (.62, 0, .88, .68),
                                              (0, .69, .5, 1), (.5, .70, 1, 1))]
    stickers = [crop(sticker_sheet, (x / 3, y / 2, (x + 1) / 3, (y + 1) / 2))
                for y in range(2) for x in range(3)]
    assets = make_pack(hero, hud, frames)
    art = make_collection(ship, hero, frames, stickers)
    preview_board(assets, art, hero)
    motion_sample(assets, art)


if __name__ == "__main__":
    main()
