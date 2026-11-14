"""Render theme component fixtures without starting a viewer or signing into SL."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageFont

import theme_quality as quality
from validate_theme import archive_report
from hud_packs import manifest, luminance, MAX_PNG, MAX_MANIFEST

SCENES = ('Chat · grouped', 'Chat · framed', 'Chat · compact', 'Floater',
          'Preferences', 'Edit / Build', 'Inventory', 'Menu', 'System toast',
          'Dock notification', 'Theme gallery', 'HUD')
MIN_SIZES = ((294, 102), (260, 77), (240, 51), (240, 119), (240, 119), (220, 119),
             (220, 119), (198, 100), (212, 89), (146, 58), (240, 105), (248, 57))


def nine_slice(image, size, margins):
    left, top, right, bottom = margins
    sw, sh = image.size
    w, h = size
    if left + right >= min(w, sw) or top + bottom >= min(h, sh):
        return None
    sx, sy = (0, left, sw - right, sw), (0, top, sh - bottom, sh)
    dx, dy = (0, left, w - right, w), (0, top, h - bottom, h)
    output = Image.new('RGBA', size)
    for y in range(3):
        for x in range(3):
            cell = image.crop((sx[x], sy[y], sx[x + 1], sy[y + 1]))
            needed = (dx[x + 1] - dx[x], dy[y + 1] - dy[y])
            if cell.size != needed:
                cell = cell.resize(needed, Image.Resampling.LANCZOS)
            output.paste(cell, (dx[x], dy[y]))
    return output


def check_corners(image, margins, dest):
    result = nine_slice(image, dest, margins)
    if result is None:
        return True  # Native fallback uses the token surface for this size.
    w, h = image.size
    dw, dh = dest
    l, t, r, b = margins
    for source, target in (
        ((0, 0, l, t), (0, 0, l, t)),
        ((w - r, 0, w, t), (dw - r, 0, dw, t)),
        ((0, h - b, l, h), (0, dh - b, l, dh)),
        ((w - r, h - b, w, h), (dw - r, dh - b, dw, dh)),
    ):
        # Compare all bands, not only alpha. PIL getbbox defaults to alpha
        # for RGBA and would miss a corner whose RGB alone changed.
        if ImageChops.difference(image.crop(source), result.crop(target)).getbbox(alpha_only=False):
            return False
    return True


def fixture(theme, images, viewport, scale):
    ratio = scale / 100
    px = lambda n: round(n * ratio)
    image = Image.new('RGB', viewport, tuple(theme['palette']['surface']))
    ui = ImageDraw.Draw(image)
    foreground, background, edge = [tuple(theme['palette'][k]) for k in ('text', 'raised', 'edge')]
    failures = []
    luma = sorted((luminance(foreground), luminance(background)))
    if (luma[1] + .05) / (luma[0] + .05) < 4.5:
        failures.append('Text contrast is below 4.5:1.')
    gap = max(12, px(12))
    columns = 4 if viewport[0] >= px(300) * 4 + gap * 5 else 3
    span = (viewport[0] - gap * (columns + 1)) // columns
    rowheight = max(px(119) + gap, 40)
    frames = theme.get('quality', {}).get('frames', {})
    font = ImageFont.load_default(size=max(7, px(12)))
    occupied = []
    for index, (scene, (minwidth, minheight)) in enumerate(zip(SCENES, MIN_SIZES)):
        x = gap + (index % columns) * (span + gap)
        y = 60 + (index // columns) * rowheight
        width, height = min(span, px(minwidth)), px(minheight)
        destination = (x, y, x + width, y + height)
        if (destination[2] >= viewport[0] or destination[3] >= viewport[1] or any(
                x < r and x + width > l and y < b and y + height > t for l, t, r, b in occupied)):
            failures.append(f'{scene}: component overlaps or clips at the viewport edge.')
        occupied.append(destination)
        # Compact chat draws a flat row and divider in the viewer. Applying
        # window ornaments here can falsely reject an otherwise valid theme.
        role = 'chat' if index < 2 else None if index == 2 else 'button' if index == 9 else 'window'
        spec = frames.get(role)
        ui.rounded_rectangle(destination, max(3, px(7)), fill=background, outline=edge)
        padding = max(5, px(10))
        if spec and spec['tier'] >= ratio:
            source = images[theme['artwork'][role]]
            aspect = width * 100 / height
            limit = spec['min_aspect'] <= aspect <= spec['max_aspect']
            art = nine_slice(source, (width, height), spec['margins']) if limit else None
            if art:
                if not check_corners(source, spec['margins'], (width, height)):
                    failures.append(f'{scene}: corner pixels changed.')
                image.paste(art, (x, y), art)
                padding += max(spec['margins'])
        lines = (scene,)
        if index < 2:
            pending = 'Resident name: a longer message to verify wrapping.'.split()
            line = ''
            for word in pending:
                candidate = (line + ' ' + word).strip()
                if line and ui.textlength(candidate, font=font) > width - 2 * padding:
                    lines += (line,)
                    line = word
                else:
                    line = candidate
            lines += (line,)
        elif index == 2:
            lines += ('Someone arrived.',)
        for row, label in enumerate(lines):
            start = (x + padding, y + padding + row * max(9, px(16)))
            box = ui.textbbox(start, label, font=font)
            if destination[2] < box[2] + padding or destination[3] < box[3] + 2:
                failures.append(f'{scene}: label clips or lacks padding.')
                ui.rectangle(destination, outline='#ff4036', width=2)
            ui.text(start, label, font=font, fill=foreground)
    ui.text((gap, 15), f"{theme['name']} · {viewport[0]}×{viewport[1]} · {scale}% · offline component fixtures",
            fill=foreground)
    if failures:
        ui.multiline_text((gap, 32), ' | '.join(failures), fill='#ff4036')
    return image, failures


def run(archives, output):
    output.mkdir(parents=True, exist_ok=True)
    reports = []
    for path in archives:
        if path.is_dir():
            try:
                path_manifest = path / 'theme.json'
                if path_manifest.stat().st_size > MAX_MANIFEST:
                    raise ValueError('Manifest exceeds its byte budget.')
                theme = json.loads(path_manifest.read_text(encoding='utf-8'))
                manifest(theme)
                images = {}
                for filename in set(theme.get('artwork', {}).values()):
                    file = path / filename
                    if file.stat().st_size > MAX_PNG:
                        raise ValueError('Artwork exceeds its PNG budget.')
                    with Image.open(file) as texture:
                        if texture.format != 'PNG' or max(texture.size) > 2048:
                            raise ValueError('Expected a PNG up to 2048 pixels per side.')
                        images[filename] = texture.convert('RGBA')
                entry = quality.check(theme, {name: texture.size for name, texture in images.items()})
            except (OSError, ValueError, KeyError) as exc:
                entry = quality.report({'id': path.name}, [str(exc)], [])
        else:
            entry = archive_report(path)
            if entry['status'] != 'fail':
                with ZipFile(path) as archive:
                    files = {Path(name).name: name for name in archive.namelist()}
                    theme = json.loads(archive.read(files['theme.json']))
                    images = {}
                    for filename in set(theme.get('artwork', {}).values()):
                        with archive.open(files[filename]) as stream, Image.open(stream) as texture:
                            images[filename] = texture.convert('RGBA')
        if entry['status'] == 'fail':
            reports.append(entry)
            continue
        for viewport in quality.VIEWPORTS:
            for scale in quality.SCALES:
                screenshot, errors = fixture(theme, images, viewport, scale)
                if errors or (viewport == quality.VIEWPORTS[0] and scale == 100):
                    screenshot.save(output / f"{theme['id']}-{viewport[1]}p-{scale}.png")
                entry['errors'].extend(f'{viewport[1]}p / {scale}% · {e}' for e in errors)
        if entry['errors']:
            entry['status'] = 'fail'
        reports.append(entry)
    (output / 'matrix.json').write_text(json.dumps(reports, indent=2) + '\n', encoding='utf-8')
    return reports


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archives', nargs='+', type=Path)
    cli.add_argument('--output', type=Path, required=True)
    options = cli.parse_args()
    return int(any(row['status'] == 'fail' for row in run(options.archives, options.output)))


if __name__ == '__main__':
    raise SystemExit(main())
