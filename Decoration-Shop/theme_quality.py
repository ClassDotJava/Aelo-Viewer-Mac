"""Theme geometry rules shared by the shop, CLI and nightly job."""
from datetime import datetime, timezone
import base64
import hashlib
import io
import json
import sqlite3
from pathlib import Path

from PIL import Image

FRAME_ROLES = frozenset(('dock', 'button', 'hover', 'selected', 'drawer', 'status', 'window', 'chat'))
DECORATION_ROLES = frozenset(('compass', 'wallpaper', 'motion_art', 'scene_train'))
ANCHORS = frozenset(('left', 'right', 'top', 'bottom', 'center', 'top_left', 'top_right',
                     'bottom_left', 'bottom_right'))
LAYOUT_METRICS = frozenset(('align', 'compass_align', 'button_shape', 'dock_shape', 'gap', 'arc',
                            'split', 'inset', 'radius'))
SCALES = (60, 100, 125, 150, 175, 200)
VIEWPORTS = ((1920, 1080), (2560, 1440), (3840, 2160))
RULESET = 2
MOTION_DEFAULTS = dict(style='scale', open_ms=300, close_ms=200, stiffness=320,
                       damping=30, overshoot_pct=2, stagger_ms=24, shadow=True)
MOTION_BOUNDS = dict(open_ms=(120, 540), close_ms=(100, 440), stiffness=(180, 620),
                     damping=(18, 52), overshoot_pct=(0, 5), stagger_ms=(0, 30))


def bounded(value, low, high):
    return type(value) is int and low <= value <= high


def pair(value, low, high):
    return isinstance(value, list) and len(value) == 2 and all(bounded(n, low, high) for n in value)


def window_motion(theme):
    overrides = theme.get('window_motion', {})
    if not isinstance(overrides, dict) or overrides.keys() - MOTION_DEFAULTS.keys():
        raise ValueError('window_motion contains unsupported settings.')
    effective = MOTION_DEFAULTS | overrides
    if effective['style'] not in ('scale', 'genie', 'fade') or type(effective['shadow']) is not bool:
        raise ValueError('Window motion needs Scale, Genie, or Fade and a true or false shadow setting.')
    for key, (low, high) in MOTION_BOUNDS.items():
        if not bounded(effective[key], low, high):
            raise ValueError(f'Window motion {key} must be a whole number from {low} to {high}.')
    return effective


def check(theme, sizes, *, strict=False):
    errors, warnings = [], []
    try:
        window_motion(theme)
    except ValueError as exc:
        errors.append(str(exc))
    quality = theme.get('quality')
    roles = theme.get('artwork', {})
    if quality is None:
        (errors if strict else warnings).append(
            'Legacy manifest: declare frame margins, source DPI, icon size and decoration sizes. '
            'Unsupported frames use a simplified surface.')
        return report(theme, errors, warnings)
    if not isinstance(quality, dict) or set(quality) != {'frames', 'decorations', 'source_dpi',
                                                         'icon_slot', 'chat_inset'}:
        errors.append('quality needs frames, decorations, source_dpi, icon_slot and chat_inset.')
        return report(theme, errors, warnings)
    if not bounded(quality['source_dpi'], 72, 768):
        errors.append('source_dpi must be a whole number from 72 to 768.')
    if not pair(quality['icon_slot'], 12, 64):
        errors.append('icon_slot needs a width and height from 12 to 64 UI units.')
    if not bounded(quality['chat_inset'], 8, 24):
        errors.append('chat_inset must be from 8 to 24 UI units.')
    if LAYOUT_METRICS - set(theme.get('layout', {})):
        errors.append('Declare every layout metric: ' + ', '.join(sorted(LAYOUT_METRICS - set(theme['layout']))) + '.')
    frames = quality['frames']
    if not isinstance(frames, dict) or frames.keys() != roles.keys() & FRAME_ROLES:
        errors.append('Declare pixel margins and aspect limits for every frame role, including chat if present.')
    else:
        for role, frame in frames.items():
            if not isinstance(frame, dict) or set(frame) != {'margins', 'tier', 'min_aspect', 'max_aspect'}:
                errors.append(f'{role}: a frame needs margins, tier, min_aspect and max_aspect.')
                continue
            limits = (frame['min_aspect'], frame['max_aspect'])
            tier = frame['tier']
            if not all(bounded(n, 20, 2400) for n in limits) or limits[0] > limits[1]:
                errors.append(f'{role}: aspect bounds must be ordered percentages from 20 to 2400.')
            if type(tier) is not int or tier not in (1, 2, 4):
                errors.append(f'{role}: use tier 1, 2 or 4.')
            elif tier < 2:
                warnings.append(f'{role}: low-resolution art above 100%; supply a higher tier.')
            margins = frame['margins']
            w, h = sizes.get(roles[role], (0, 0))
            if not isinstance(margins, list) or len(margins) != 4 or not all(bounded(n, 1, 256) for n in margins):
                errors.append(f'{role}: margins must be four positive source-pixel values, in L/T/R/B order.')
            elif margins[0] + margins[2] >= w or margins[1] + margins[3] >= h:
                errors.append(f'{role}: frame margins exceed the source image.')
            elif role == 'chat' and bounded(quality['chat_inset'], 8, 24) and (
                    max(margins) / .60 + quality['chat_inset'] > 36):
                errors.append('chat: frame margins exceed the message inset at 60% scale.')
    decorations = quality['decorations']
    if not isinstance(decorations, dict) or decorations.keys() != roles.keys() & DECORATION_ROLES:
        errors.append('Declare anchor, size and resolution tier for each decoration.')
    else:
        for role, decoration in decorations.items():
            if (not isinstance(decoration, dict) or set(decoration) != {'anchor', 'size', 'tier'} or
                    not isinstance(decoration['anchor'], str) or decoration['anchor'] not in ANCHORS or
                    not pair(decoration['size'], 1, 2048) or type(decoration['tier']) is not int or
                    decoration['tier'] not in (1, 2, 4)):
                errors.append(f'{role}: invalid anchor, logical size or resolution tier.')
                continue
            width, height = sizes.get(roles[role], (0, 0))
            if role == 'motion_art':
                width, height = width // 4, height // 4
            if any(source < n * decoration['tier'] for source, n in
                   zip((width, height), decoration['size'])):
                errors.append(f'{role}: the authored image is smaller than its declared tier and size.')
            elif decoration['tier'] < 2:
                warnings.append(f'{role}: low-resolution art above 100%; supply a higher tier.')
    return report(theme, errors, warnings)


def report(theme, errors, warnings):
    return dict(theme=theme.get('id', 'unknown'), name=theme.get('name', 'Unknown theme'),
                status='fail' if errors else 'warning' if warnings else 'pass',
                errors=errors, warnings=warnings)


def initialize(connection):
    connection.execute('''CREATE TABLE IF NOT EXISTS hud_pack_validation (
        id TEXT NOT NULL, version TEXT NOT NULL, ruleset INTEGER NOT NULL,
        status TEXT NOT NULL, report TEXT NOT NULL, checked TEXT NOT NULL,
        PRIMARY KEY(id, version))''')


def save(connection, ident, version, result):
    connection.execute('''INSERT INTO hud_pack_validation VALUES(?,?,?,?,?,?)
        ON CONFLICT(id,version) DO UPDATE SET ruleset=excluded.ruleset, status=excluded.status,
        report=excluded.report, checked=excluded.checked''',
        (ident, version, RULESET, result['status'], json.dumps(result),
         datetime.now(timezone.utc).isoformat()))


def inspect_payload(payload):
    from hud_packs import manifest, MAX_BODY, MAX_PNG, MAX_PIXELS

    if not payload or len(payload) > MAX_BODY:
        raise ValueError('Stored theme payload exceeds its byte budget.')
    data = json.loads(payload)
    theme, files = data['manifest'], data['files']
    manifest(theme)
    if set(files) != set(theme.get('artwork', {}).values()):
        raise ValueError('The stored artwork files do not match the manifest.')
    sizes, images = {}, {}
    pixels = 0
    for filename, encoded in files.items():
        binary = base64.b64decode(encoded, validate=True)
        if not binary or len(binary) > MAX_PNG:
            raise ValueError('Invalid PNG size.')
        with Image.open(io.BytesIO(binary)) as image:
            if image.format != 'PNG' or getattr(image, 'n_frames', 1) != 1 or not pair(list(image.size), 1, 2048):
                raise ValueError('Expected a single-frame PNG up to 2048 pixels on each side.')
            sizes[filename] = image.size
            pixels += (1 << (image.width - 1).bit_length()) * (1 << (image.height - 1).bit_length())
            if pixels > MAX_PIXELS:
                raise ValueError('The texture budget was exceeded.')
            images[filename] = image.convert('RGBA')
    result = check(theme, sizes)
    if result['status'] != 'fail':
        # Keep paid art on the private volume. Only text results leave it.
        from theme_visual_fixtures import fixture
        for viewport in VIEWPORTS:
            for scale in SCALES:
                _, failures = fixture(theme, images, viewport, scale)
                result['errors'].extend(f'{viewport[1]}p / {scale}% · {reason}' for reason in failures)
        if result['errors']:
            result['status'] = 'fail'
    return result


def audit_database(path):
    # mode=rw prevents a typo from creating an empty database and “passing.”
    connection = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=rw', uri=True, timeout=10)
    try:
        with connection:
            initialize(connection)
        entries = connection.execute('SELECT id, version FROM hud_packs ORDER BY id').fetchall()
        results = []
        for ident, version in entries:
            row = connection.execute('SELECT payload FROM hud_packs WHERE id=? AND version=?',
                                     (ident, version)).fetchone()
            if not row:
                continue
            try:
                if hashlib.sha256(row[0].encode()).hexdigest() != version:
                    raise ValueError('Stored theme artwork no longer matches its published version.')
                result = inspect_payload(row[0])
            except (ValueError, KeyError, TypeError, AttributeError, OSError, Image.DecompressionBombError) as exc:
                result = report({'id': ident}, [str(exc)[:180]], [])
            with connection:
                save(connection, ident, version, result)
            results.append(dict(result, version=version))
        return results
    finally:
        connection.close()
