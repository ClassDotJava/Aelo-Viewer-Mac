"""Build the five bundled premium skins from their original wallpaper artwork."""

import argparse
import json
import math
import os
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageEnhance, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parent
TEXTURES = ROOT.parents[1] / 'source/indra/newview/skins/default/textures/aurexa'
FRAMES = {
    'dock': ((512, 96), [78, 16, 78, 16], 180),
    'button': ((512, 96), [12, 12, 12, 12], 65),
    'hover': ((512, 96), [12, 12, 12, 12], 65),
    'selected': ((512, 96), [12, 12, 12, 12], 65),
    'drawer': ((320, 236), [28, 28, 28, 28], 50),
    'status': ((256, 256), [22, 21, 22, 21], 60),
    'window': ((1024, 256), [30, 19, 30, 19], 25),
    'chat': ((192, 80), [10, 10, 10, 10], 30),
}


@dataclass(frozen=True)
class Theme:
    id: str
    name: str
    subtitle: str
    colors: tuple
    shape: str
    track: str
    roof: tuple
    floor: tuple
    motion: str
    period: int

    @property
    def palette(self):
        return dict(zip(('surface', 'raised', 'edge', 'text', 'accent'),
                        (ImageColor.getrgb(value) for value in self.colors)))


THEMES = (
    Theme('deep_current', 'Deep Current', 'ABYSSAL GLASS',
          ('#041920', '#10353B', '#3D8992', '#E4FFF9', '#72EADB'), 'capsule', 'arc',
          (22, 9, 4, 1, 0, 0, 0, 1, 4, 9, 22), (80, 93, 98, 100, 100, 100, 100, 100, 98, 93, 80),
          'ripple', 7),
    Theme('velvet_hour', 'Velvet Hour', 'ART DECO THEATER',
          ('#210C16', '#482136', '#A26569', '#FFF0DC', '#F6BA74'), 'ticket', 'steps',
          (21, 13, 13, 6, 6, 0, 6, 6, 13, 13, 21), (82, 90, 90, 96, 96, 100, 96, 96, 90, 90, 82),
          'glint', 8),
    Theme('crimson_court', 'Crimson Court', 'GARNET & BRONZE',
          ('#23090F', '#4A151D', '#A25845', '#FFF1D7', '#FFB773'), 'shield', 'split',
          (22, 11, 8, 8, 4, 0, 4, 8, 8, 11, 22), (80, 87, 89, 92, 96, 100, 96, 92, 89, 87, 80),
          'embers', 6),
    Theme('gothic_eclipse', 'Gothic Eclipse', 'SILVER CATHEDRAL',
          ('#100E1A', '#252035', '#77719D', '#F3EFFF', '#CEC2FF'), 'blade', 'film',
          (22, 15, 14, 10, 6, 0, 6, 10, 14, 15, 22), (80, 91, 93, 94, 95, 100, 95, 94, 93, 91, 80),
          'glint', 9),
    Theme('velvet_senpai', 'Velvet Senpai', 'ROSE SATIN',
          ('#210E26', '#452344', '#A3639B', '#FFF0FA', '#FFC0D7'), 'oval', 'dots',
          (22, 10, 5, 4, 5, 1, 5, 4, 5, 10, 22), (80, 93, 98, 97, 100, 100, 100, 97, 98, 93, 80),
          'glint', 7),
)


CROP_SPLITS = {
    'deep_current': (271, 581, 510),
    'velvet_hour': (275, 595, 559),
    'crimson_court': (265, 587, 546),
    'gothic_eclipse': (275, 571, 478),
    'velvet_senpai': (292, 608, 570),
}
CHROME = {
    'dock': ((512, 96), 0),
    'compass': ((512, 80), 384),
    'button': ((512, 96), 704),
    'window': ((512, 128), 1088),
    'wallpaper': ((256, 144), 1600),
}
LANCZOS = Image.Resampling.LANCZOS
PNG_LIMIT = 4 * 1024 * 1024


def crop_art(sheet, bounds):
    art = sheet.crop(bounds)
    alpha = art.getchannel('A').point(lambda a: max(0, min(255, round((a - 7) * 255 / 246))))
    art.putalpha(alpha)
    silhouette = alpha.point(lambda a: 255 if a >= 29 else 0).getbbox()
    if not silhouette:
        raise ValueError(f'Missing artwork in region {bounds}')
    return art.crop(silhouette)


def source_art(theme, filename):
    with Image.open(filename) as original:
        sheet = original.convert('RGBA')
    if sheet.size != (1536, 1024):
        raise ValueError(f'{filename} needs the 1536 x 1024 layout')
    dock_end, compass_end, column = CROP_SPLITS[theme.id]
    if theme.id == 'crimson_court':
        # The crown peaks above the lowest points on the two dock brackets.
        dock = sheet.crop((0, 0, 1536, dock_end))
        cutout = ImageDraw.Draw(dock)
        cutout.rectangle((600, 252, 930, dock_end), fill=(0, 0, 0, 0))
        compass = sheet.crop((0, 252, 1536, compass_end))
        cutout = ImageDraw.Draw(compass)
        cutout.rectangle((0, 0, 600, 13), fill=(0, 0, 0, 0))
        cutout.rectangle((930, 0, 1536, 13), fill=(0, 0, 0, 0))
        dock = crop_art(dock, (0, 0, *dock.size))
        compass = crop_art(compass, (0, 0, *compass.size))
    else:
        dock = crop_art(sheet, (0, 0, 1536, dock_end))
        compass = crop_art(sheet, (0, dock_end, 1536, compass_end))
    return {
        'dock': dock,
        'compass': compass,
        'key': crop_art(sheet, (0, compass_end, column, 1024)),
        'window': crop_art(sheet, (column, compass_end, 1536, 1024)),
    }


def plate(art, size, dim_center=0):
    size_x, size_y = size
    art = art.resize((size_x - 4, size_y - 4), LANCZOS)
    image = Image.new('RGBA', size)
    image.alpha_composite(art, (2, 2))
    if dim_center:
        alpha = image.getchannel('A')
        shade = Image.new('L', (128, 48))
        shade.putdata([
            round(255 * dim_center * math.exp(-((x / 127 - .5) / .27)**6 - ((y / 47 - .52) / .39)**8))
            for y in range(48) for x in range(128)
        ])
        image = Image.composite(ImageEnhance.Brightness(image).enhance(.30), image, shade.resize(size, LANCZOS))
        image.putalpha(alpha)
    return image


def light_field(theme, phase, size):
    w, h = size
    columns = min(w, 96)
    rows = min(h, 26)
    t = math.tau * phase
    def brightness(x, y):
        if theme.shape == 'capsule':
            primary = max(0, math.cos(x * 22 - y * 10 - t + 2.5 * math.sin(15 * y + t))) ** 5
            secondary = max(0, math.cos(x * 17 + y * 10 + t)) ** 8
            return .92 * primary + .46 * secondary
        if theme.shape == 'ticket':
            bulb = round(21 * x)
            return (.5 + .5 * math.cos(t - bulb * .84)) ** 5 * (1.22 if y < .31 or y > .69 else .80)
        if theme.shape == 'shield':
            return max(0, math.cos(t - y * 14 + x * 17)) ** 6 * (.67 + .47 * math.cos(t + x * 22)**2)
        if theme.shape == 'blade':
            orbit = abs(((x + .13 * math.sin(y * 8) - phase + .5) % 1) - .5)
            return 1.3 * math.exp(-(orbit / .09)**2) + .24 * math.cos(t + y * 9)**4
        ribbon = math.cos(t - x * 19 + 7 * math.sin(y * 4 - .91))
        return .97 * max(0, ribbon) ** 6 + .30 * (math.cos(t + 17 * x + 4 * y)**6)

    field = Image.new('L', (columns, rows))
    field.putdata([
        min(255, round(230 * brightness(x / (columns - 1), y / (rows - 1))))
        for y in range(rows) for x in range(columns)
    ])
    return field.resize(size, Image.Resampling.BILINEAR)


def quiet_span(art, cap_x, cap_y=0):
    """Keep the materials on the ends and make the stretchable spans continuous."""
    def blend_span(image, cap, sample_at):
        w, h = image.size
        x = round(w * sample_at)
        edge = image.crop((x, 0, x + 1, h)).resize((w, h))
        feather = max(2, min(18, cap // 3))
        mask = Image.new('L', (w, 1))
        mask.putdata([
            round(255 * max(0, min(1, (min(x, w - 1 - x) - cap + feather) / feather)))
            for x in range(w)
        ])
        return Image.composite(edge, image, mask.resize((w, h), Image.Resampling.NEAREST))

    result = blend_span(art, cap_x, .39)
    if cap_y:
        swapped = result.transpose(Image.Transpose.TRANSPOSE)
        result = blend_span(swapped, cap_y, .42).transpose(Image.Transpose.TRANSPOSE)
    return result


def reflected_light(art, theme, count, active=False):
    alpha = art.getchannel('A')
    luminance = art.convert('L')
    limit = 205 if active else 178
    material = luminance.point(lambda a: round(limit * ((a - 18) / 237)**.90) if a > 18 else 0)
    material = ImageChops.multiply(material, alpha)
    light_color = Image.new('RGBA', art.size, theme.palette['accent'])
    for frame in range(count):
        image = light_color.copy()
        image.putalpha(ImageChops.multiply(light_field(theme, frame / count, art.size), material))
        yield image


def export_atlas(atlas, dest):
    atlas.save(dest, optimize=True)
    if dest.stat().st_size <= PNG_LIMIT:
        return
    # Bound the PNG payload while preserving the original alpha edge. Dither
    # only on the original visual material, never on the alpha cutout.
    for colors in (240, 160):
        reduced = atlas.convert('RGB').quantize(colors=colors, dither=Image.Dither.NONE).convert('RGBA')
        reduced.putalpha(atlas.getchannel('A'))
        reduced.save(dest, optimize=True)
        if dest.stat().st_size <= PNG_LIMIT:
            return
    raise ValueError(f'{dest} exceeds the viewer PNG limit')


def lit_preview(base, lights, intensity):
    color = base.convert('RGB')
    black = Image.new('RGB', color.size)
    images = []
    for light in lights:
        glow = light.getchannel('A').point(lambda a: round(a * intensity))
        frame = ImageChops.add(color, Image.composite(light.convert('RGB'), black, glow))
        frame.putalpha(base.getchannel('A'))
        images.append(frame)
    return images


def pack_frames(theme, plates, dest):
    sheet = Image.new('RGBA', (2048, 2048))
    keys = Image.new('RGBA', (1024, 1024))
    loops = {}
    for role, ((w, h), top) in CHROME.items():
        base = plates[role].resize((w, h), LANCZOS)
        images = list(reflected_light(base, theme, 16))
        loops[role] = images if role == 'wallpaper' else lit_preview(base, images, .94)
        columns = sheet.width // w
        for i, frame in enumerate(images):
            sheet.paste(frame, (i % columns * w, top + i // columns * h))
    frames = list(reflected_light(plates['key'], theme, 32))
    frames += list(reflected_light(plates['key'], theme, 32, active=True))
    loops['key'] = lit_preview(plates['key'], frames[:32], .94) + lit_preview(plates['key'], frames[32:], 1)
    for i, frame in enumerate(frames):
        keys.paste(frame, (i % 8 * 128, i // 8 * 128))
    export_atlas(sheet, dest / 'chrome-motion.png')
    export_atlas(keys, dest / 'dock-keys.png')
    return loops


def build(theme, masters):
    dest = TEXTURES / 'premium-refresh' / theme.id
    dest.mkdir(parents=True, exist_ok=True)
    with Image.open(masters / (theme.id + '.png')) as source:
        wallpaper = ImageOps.fit(source.convert('RGB'), (1536, 864), LANCZOS)
    masters = source_art(theme, masters / 'chrome' / (theme.id + '.png'))
    plates = {
        'dock': quiet_span(plate(masters['dock'], FRAMES['dock'][0]), 78),
        'compass': plate(masters['compass'], (1024, 160), .71),
        'button': quiet_span(plate(masters['dock'], FRAMES['button'][0]), 66),
        'window': quiet_span(plate(masters['window'], FRAMES['window'][0]), 72, 56),
        'wallpaper': wallpaper.convert('RGBA'),
        'key': plate(masters['key'], (128, 128), .45),
    }
    loops = pack_frames(theme, plates, dest)
    art = {role: plates[role] for role in CHROME}
    art['hover'] = ImageEnhance.Brightness(plates['button']).enhance(1.09)
    art['selected'] = ImageEnhance.Brightness(plates['button']).enhance(1.16)
    art['drawer'] = quiet_span(plate(masters['window'], FRAMES['drawer'][0]), 36, 27)
    art['chat'] = quiet_span(plate(masters['window'], FRAMES['chat'][0]), 10, 10)
    art['status'] = plate(masters['key'], FRAMES['status'][0], .48)
    art['wallpaper'] = wallpaper
    for role, image in art.items():
        image.save(dest / (role + '.png'), optimize=True)

    manifest = dict(schema=1, id=theme.id, name=theme.name, palette=theme.palette,
                    layout=dict(align='center', compass_align='center', gap=7, inset=17, radius=16,
                                button_shape=theme.shape, dock_shape=theme.shape, arc=0, split=0),
                    compass=dict(width=122, track=theme.track, curved=theme.shape in ('capsule', 'oval'),
                                 roof=theme.roof, floor=theme.floor),
                    motion=dict(style=theme.motion, period=theme.period),
                    artwork={role: role + '.png' for role in art},
                    quality=dict(source_dpi=192, icon_slot=[24, 24], chat_inset=10,
                                 frames={role: dict(margins=margins, tier=2, min_aspect=aspect, max_aspect=2400)
                                         for role, (_, margins, aspect) in FRAMES.items()},
                                 decorations=dict(compass=dict(anchor='top', size=[512,80],tier=2),
                                                  wallpaper=dict(anchor='center', size=[768,432],tier=2))))
    (dest / 'theme.json').write_bytes((json.dumps(manifest, indent=2) + chr(10)).encode())
    print(f'{theme.name}: generated artwork, dock rails, buttons, compass and panels', flush=True)
    return wallpaper, loops


ICONS = (
    (((-10, 0), (0, -9), (10, 0)), ((-7, -2), (-7, 8), (7, 8), (7, -2))),
    (((-9, -6), (9, -6), (9, 4), (1, 4), (-5, 8), (-5, 4), (-9, 4), (-9, -6)),),
    (((-9, -5), (-2, -5), (0, -2), (9, -2), (9, 7), (-9, 7), (-9, -5)),),
    (((-10, -6), (-4, -9), (4, -6), (10, -9), (10, 7), (4, 9), (-4, 6), (-10, 9), (-10, -6)),
     ((-4, -9), (-4, 6)), ((4, -6), (4, 9))),
    (((-9, -6), (9, -6), (9, 7), (-9, 7), (-9, -6)), ((-4, -6), (-2, -9), (3, -9), (5, -6)),
     ((-3, -1), (3, -1), (3, 4), (-3, 4), (-3, -1))),
    (((-8, -5), (8, -5)), ((-8, 0), (8, 0)), ((-8, 5), (8, 5))),
)


def preview(scenes):
    fonts = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
    heading = ImageFont.truetype(str(fonts / 'segoeuib.ttf'), 36)
    title = ImageFont.truetype(str(fonts / 'segoeuib.ttf'), 23)
    label = ImageFont.truetype(str(fonts / 'segoeui.ttf'), 12)

    def paint_card(theme, backdrop, loops, tick):
        light = ImageOps.fit(loops['wallpaper'][tick % 16], backdrop.size, LANCZOS)
        card = lit_preview(backdrop, [light], .92)[0]
        scene = ImageDraw.Draw(card)
        ink = theme.palette['text']
        keyframes = loops['key']
        card.alpha_composite(loops['compass'][tick % 16].resize((420, 68), LANCZOS), (122, 12))
        scene.text((332, 37), 'NW     N     NE     E', font=label, fill=ink, anchor='mm')
        scene.text((332, 55), theme.name, font=label, fill=ink, anchor='mm')
        track = loops['dock'][(tick + 3) % 16]
        card.alpha_composite(track.resize((404, 64), LANCZOS), (130, 238))
        card.alpha_composite(track.transpose(Image.Transpose.ROTATE_90).resize((44, 189), LANCZOS), (14, 86))
        for i, icon in enumerate(ICONS):
            x, y = 163 + i * 55, 247
            k = (tick * 2 + i * 5) % 32 + (32 if i == 2 else 0)
            art = keyframes[k]
            card.alpha_composite(art.resize((46, 46), LANCZOS), (x, y))
            for stroke in icon:
                scene.line([(x + 23 + dx, y + 23 + dy) for dx, dy in stroke], fill=ink, width=2, joint='curve')
            if i < 4:
                px, py = 19, 98 + i * 44
                card.alpha_composite(art.resize((34, 34), LANCZOS), (px, py))
                for stroke in icon:
                    scene.line([(px + 17 + dx * .7, py + 17 + dy * .7) for dx, dy in stroke],
                               fill=ink, width=2, joint='curve')
        return card

    ready = [(theme, ImageOps.fit(wallpaper, (665, 316), LANCZOS).convert('RGBA'), loops)
             for theme, wallpaper, loops in scenes]
    preview_frames = []
    for tick in range(24):
        sheet = Image.new('RGB', (1408, 1172), (11, 13, 19))
        draw = ImageDraw.Draw(sheet)
        draw.text((30, 21), 'Aelo Premium Themes', font=heading, fill='white')
        for i, (theme, backdrop, loops) in enumerate(ready):
            card = paint_card(theme, backdrop, loops, (tick * 2) // 3)
            x, y = 30 + (i % 2) * 688, 84 + (i // 2) * 354
            sheet.paste(card, (x, y))
            draw.text((x, y + 320), theme.name, font=title, fill='white')
            draw.text((x + 661, y + 327), theme.subtitle, font=label,
                      fill=theme.palette['accent'], anchor='ra')
            if tick == 6:
                card.convert('RGB').resize((512, 243), LANCZOS).save(
                    TEXTURES / 'premium-refresh' / theme.id / 'thumbnail.png', optimize=True)
        if tick == 6:
            sheet.save(ROOT / 'Premium-Refresh-Preview.png', optimize=True)
        preview_frames.append(sheet.resize((960, 799), LANCZOS))
    preview_frames[0].save(ROOT / 'Premium-Refresh-Motion.gif', save_all=True,
                           append_images=preview_frames[1:], duration=85, loop=0, optimize=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--masters', type=Path, default=ROOT / 'refresh-masters')
    options = parser.parse_args()
    preview([(theme, *build(theme, options.masters)) for theme in THEMES])
