"""Publish and deliver data-only themes."""
import base64
import binascii
import hashlib
import hmac
import io
import json
import os
import re
import stat
import time
import zipfile
from contextlib import closing
from functools import lru_cache

from PIL import Image, ImageDraw, ImageOps
import theme_quality


MAX_ZIP = 8 * 1024 * 1024
MAX_BODY = (MAX_ZIP * 4 + 2) // 3 + 4096
MAX_PNG = 4 * 1024 * 1024
MAX_PIXELS = 4 * 1024 * 1024
MAX_MANIFEST = 24 * 1024
MAX_PACKS = 64
PREVIEW_SIZE = (512, 256)  # The native texture loader requires power-of-two dimensions.
PREFIX = 'hudpack_'
ID = re.compile(r'[a-z0-9_][a-z0-9_-]{0,47}')
PNG = re.compile(r'[a-z0-9_-]{1,48}\.png')
ROLES = {'dock', 'button', 'hover', 'selected', 'compass', 'drawer', 'status', 'window', 'wallpaper', 'chat'}
MOTION_ROLE = 'motion_art'
SCENE_ROLE = 'scene_train'
SHAPES = {'round', 'capsule', 'bevel', 'blade', 'shield', 'ticket', 'step', 'stamp', 'square', 'oval'}
ALIGN = {'left', 'center', 'right'}


def initialize(c):
    c.execute('''CREATE TABLE IF NOT EXISTS hud_packs (
        id TEXT PRIMARY KEY, listing TEXT NOT NULL, version TEXT NOT NULL,
        payload TEXT NOT NULL, preview BLOB NOT NULL, published INTEGER NOT NULL,
        updated INTEGER NOT NULL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS hud_pack_settings (
        id INTEGER PRIMARY KEY CHECK(id=1), creator_upload_preference INTEGER NOT NULL DEFAULT 0)''')
    c.execute('INSERT OR IGNORE INTO hud_pack_settings(id) VALUES (1)')
    theme_quality.initialize(c)


def listing_id(ident):
    return PREFIX + ident.replace('-', '_')


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def check_map(value, fields):
    if not isinstance(value, dict) or value.keys() - fields:
        raise ValueError('Unexpected fields in theme.json.')


def optional_ints(value, bounds):
    for key, (low, high) in bounds.items():
        if key in value and not integer(value[key], low, high):
            raise ValueError(f'{key} must be a whole number between {low} and {high}.')


def luminance(color):
    rgb = [value / 255 for value in color]
    return sum(weight * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4)
               for weight, v in zip((.2126, .7152, .0722), rgb))


def manifest(value):
    check_map(value, {'schema', 'id', 'name', 'palette', 'layout', 'compass', 'motion', 'artwork', 'quality', 'window_motion'})
    theme_quality.window_motion(value)
    ident, name = value.get('id'), value.get('name')
    if not integer(value.get('schema'), 1, 1) or not isinstance(ident, str) or not ID.fullmatch(ident):
        raise ValueError('Use schema 1 and a lowercase pack ID with up to 48 characters.')
    if not isinstance(name, str) or not name.strip() or len(name.encode('utf-8')) > 48 or any(ord(ch) < 32 or ord(ch) == 127 for ch in name):
        raise ValueError('Enter a short display name in theme.json.')
    palette = value.get('palette')
    colors = {'surface', 'raised', 'edge', 'text', 'accent'}
    check_map(palette, colors)
    if palette.keys() != colors or any(not isinstance(rgb, list) or len(rgb) != 3 or
                                        not all(integer(v, 0, 255) for v in rgb) for rgb in palette.values()):
        raise ValueError('The palette needs five RGB colors with values from 0 to 255.')
    for color in ('surface', 'raised'):
        a, b = sorted((luminance(palette['text']), luminance(palette[color])))
        if (b + .05) / (a + .05) < 4.5:
            raise ValueError('Text needs more contrast against both surface colors.')
    layout = value.get('layout')
    bounds = dict(gap=(4, 22), arc=(0, 24), split=(0, 46), inset=(8, 36), radius=(4, 24))
    check_map(layout, set(bounds) | {'align', 'compass_align', 'button_shape', 'dock_shape'})
    optional_ints(layout, bounds)
    for field, choices in (('align', ALIGN), ('compass_align', ALIGN),
                           ('button_shape', SHAPES), ('dock_shape', SHAPES)):
        if field in layout and (not isinstance(layout[field], str) or layout[field] not in choices):
            raise ValueError(f'Invalid {field} in theme.json.')
    if 'compass' in value:
        compass = value['compass']
        check_map(compass, {'width', 'track', 'roof', 'floor', 'curved'})
        optional_ints(compass, {'width': (84, 125)})
        if 'track' in compass and compass['track'] not in ('straight', 'arc', 'steps', 'dots', 'split', 'film'):
            raise ValueError('Invalid compass track.')
        if 'roof' in compass or 'floor' in compass or 'curved' in compass:
            for field, low, high in (('roof', 0, 23), ('floor', 80, 100)):
                points = compass.get(field)
                if not isinstance(points, list) or len(points) != 11 or not all(integer(p, low, high) for p in points):
                    raise ValueError('The compass roof and floor need eleven valid points each.')
            if 'curved' in compass and type(compass['curved']) is not bool:
                raise ValueError('Compass curved must be true or false.')
    if 'motion' in value:
        motion = value['motion']
        check_map(motion, {'style', 'period'})
        optional_ints(motion, {'period': (3, 15)})
        if motion.get('style') not in ('none', 'glint', 'embers', 'ripple'):
            raise ValueError('Choose a supported motion style.')
    artwork = value.get('artwork', {})
    check_map(artwork, ROLES | {MOTION_ROLE, SCENE_ROLE})
    if any(not isinstance(file, str) or not PNG.fullmatch(file) for file in artwork.values()):
        raise ValueError('Artwork must use lowercase PNG filenames.')
    if MOTION_ROLE in artwork and artwork[MOTION_ROLE] in {file for role, file in artwork.items() if role != MOTION_ROLE}:
        raise ValueError('The motion atlas needs its own PNG.')
    if SCENE_ROLE in artwork and ('wallpaper' not in artwork or
                                  sum(file == artwork[SCENE_ROLE] for file in artwork.values()) != 1):
        raise ValueError('The train scene needs a wallpaper and a separate train PNG.')
    return ident


def preview(theme, artwork):
    colors = theme['palette']
    width, height = PREVIEW_SIZE
    files = theme.get('artwork', {})
    if 'wallpaper' in files:
        image = ImageOps.fit(artwork[files['wallpaper']].convert('RGB'), PREVIEW_SIZE, Image.Resampling.LANCZOS)
        if 'compass' in files:
            trim = ImageOps.contain(artwork[files['compass']], (232, 82))
            image.paste(trim, ((width - trim.width) // 2, 12), trim)
        if 'dock' in files:
            trim = ImageOps.contain(artwork[files['dock']], (320, 48))
            image.paste(trim, ((width - trim.width) // 2, height - trim.height - 12), trim)
    else:
        image = Image.new('RGB', PREVIEW_SIZE, tuple(colors['surface']))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((56, 72, 456, 184), radius=20, fill=tuple(colors['raised']),
                               outline=tuple(colors['edge']), width=2)
        for role in ('compass', 'dock', 'button'):
            if role in files:
                trim = ImageOps.contain(artwork[files[role]], (390, 104))
                image.paste(trim, ((width - trim.width) // 2, (height - trim.height) // 2), trim)
                break
        draw.line((206, 153, 306, 153), fill=tuple(colors['accent']), width=2)
    return encode_preview(image)


def encode_preview(image):
    out = io.BytesIO()
    image.save(out, 'PNG')
    return out.getvalue()


@lru_cache(maxsize=16)
def viewer_preview(png):
    with Image.open(io.BytesIO(png)) as image:
        if image.size == PREVIEW_SIZE:
            return png
        # Pad previously published cards so their artwork keeps its original proportions.
        return encode_preview(ImageOps.pad(image, PREVIEW_SIZE, color=image.getpixel((0, 0))))


def prepare(data, api):
    try:
        mode, price = data.get('access'), data.get('price')
        description = data.get('description', '')
        if mode not in ('free', 'premium') or not integer(price, 0 if mode == 'free' else 1, 0 if mode == 'free' else 100000):
            raise ValueError('Choose Free or set a premium price from L$1 to L$100,000.')
        if not isinstance(description, str) or len(description) > 300:
            raise ValueError('Use a description up to 300 characters.')
        encoded = data.get('archive')
        if not isinstance(encoded, str):
            raise ValueError('Choose a ZIP containing theme.json and its PNG artwork.')
        raw = base64.b64decode(encoded, validate=True)
        if not raw or len(raw) > MAX_ZIP:
            raise ValueError('The ZIP must be at most 8 MiB.')
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries = archive.infolist()
            if not 1 <= len(entries) <= len(ROLES) + 4:
                raise ValueError('The ZIP must contain one theme.json and its referenced PNGs.')
            files = {}
            folders = set()
            for entry in entries:
                parts = entry.filename.removesuffix('/').split('/')
                if len(parts) > 2 or any(not part or part in ('.', '..') for part in parts):
                    raise ValueError('Use a flat ZIP or a ZIP with one pack folder.')
                if entry.flag_bits & 1 or stat.S_ISLNK(entry.external_attr >> 16):
                    raise ValueError('The ZIP cannot contain links or encrypted files.')
                if entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                    raise ValueError('Create the ZIP with standard ZIP compression.')
                if entry.is_dir():
                    if len(parts) != 1 or not ID.fullmatch(parts[0]):
                        raise ValueError('Use a single pack folder.')
                    folders.add(parts[0])
                    continue
                name = parts[-1]
                if len(parts) == 2 and not ID.fullmatch(parts[0]):
                    raise ValueError('Invalid pack folder name.')
                folders.add(parts[0] if len(parts) == 2 else '')
                limit = MAX_MANIFEST if name == 'theme.json' else MAX_PNG
                if name in files or not 0 < entry.file_size <= limit or (name != 'theme.json' and not PNG.fullmatch(name)):
                    raise ValueError('The ZIP contains an unexpected, duplicate, or oversized file.')
                files[name] = entry
            if len(folders) != 1 or 'theme.json' not in files or sum(entry.file_size for entry in files.values()) > MAX_ZIP:
                raise ValueError('Use a single pack folder and keep the files below 8 MiB total.')
            theme = json.loads(archive.read(files.pop('theme.json')))
            ident = manifest(theme)
            if folders != {''} and folders != {ident}:
                raise ValueError('The pack folder must match the ID in theme.json.')
            if set(files) != set(theme.get('artwork', {}).values()):
                raise ValueError('The ZIP must include exactly the PNGs named in theme.json.')
            art = {}
            images = {}
            pixels = 0
            for name, entry in files.items():
                png = archive.read(entry)
                with Image.open(io.BytesIO(png)) as image:
                    if image.format != 'PNG' or getattr(image, 'n_frames', 1) != 1 or not all(1 <= side <= 2048 for side in image.size):
                        raise ValueError('Artwork must use single-frame PNGs up to 2048 × 2048.')
                    if name == theme.get('artwork', {}).get(MOTION_ROLE) and image.size not in ((256, 256), (512, 512)):
                        raise ValueError('Use a 256 or 512 pixel square PNG with 16 cells for motion art.')
                    if name == theme.get('artwork', {}).get(SCENE_ROLE) and image.size != (1024, 128):
                        raise ValueError('Use a 1024 × 128 PNG for the train scene.')
                    width, height = (1 << (side - 1).bit_length() for side in image.size)
                    pixels += width * height
                    if pixels > MAX_PIXELS:
                        raise ValueError('The pack exceeds the 4-megapixel texture budget.')
                    images[name] = image.convert('RGBA')
                normalized = io.BytesIO()
                images[name].save(normalized, 'PNG')
                value = normalized.getvalue()
                if len(value) > MAX_PNG:
                    raise ValueError('A normalized PNG exceeds 4 MiB.')
                art[name] = base64.b64encode(value).decode('ascii')
        quality = theme_quality.check(theme, {name: image.size for name, image in images.items()})
        if quality['errors']:
            raise ValueError(quality['errors'][0])
        payload = json.dumps({'manifest': theme, 'files': art}, sort_keys=True, separators=(',', ':'))
        if len(payload) > MAX_BODY:
            raise ValueError('The normalized artwork is too large.')
        listing = dict(id=listing_id(ident), pack=ident, name=theme['name'], price=price,
                       description=description.strip(), kind='hud_pack', theme='hud', collection='Themes',
                       quality=quality)
        return listing, payload, preview(theme, images)
    except (ValueError, UnicodeError, binascii.Error, OSError, EOFError, RuntimeError,
            zipfile.BadZipFile, NotImplementedError, Image.DecompressionBombError) as exc:
        raise api.Problem(400, str(exc)[:180] or 'Invalid theme ZIP.') from exc


def rows(c):
    return c.execute('''SELECT p.id,p.listing,p.version,p.published,p.updated,v.status AS validation_status,
        v.report AS validation_report FROM hud_packs p
        LEFT JOIN hud_pack_validation v ON v.id=p.id AND v.version=p.version
        LEFT JOIN deleted_products d ON d.id=p.id WHERE d.id IS NULL ORDER BY p.updated DESC,p.id''')


def listing(row):
    product = json.loads(row['listing'])
    product.pop('quality', None)
    status = row['validation_status'] or 'unchecked'
    return dict(product, collection='Themes', version=row['version'],
                available=bool(row['published']) and status != 'fail', published=bool(row['published']),
                quality_status=status, updated=row['updated'])


def products(c, include_hidden=False):
    return [listing(row) for row in rows(c) if row['published'] or (include_hidden and json.loads(row['listing'])['price'] > 0)]


def private_validation_report(method, env, api):
    secret = os.environ.get('SHOP_THEME_REPORT_TOKEN', '')
    supplied = env.get('HTTP_AUTHORIZATION', '')
    if (method != 'GET' or len(secret) < 32 or not supplied.isascii() or not secret.isascii() or
            not hmac.compare_digest(supplied, 'Bearer ' + secret)):
        raise api.Problem(404, 'Report unavailable.')
    with api.db(write=False) as c:
        items = []
        for row in rows(c):
            if row['validation_report']:
                result = json.loads(row['validation_report'])
                items.append(dict(result, version=row['version']))
            else:
                items.append(dict(theme=row['id'], version=row['version'], status='unchecked',
                                  errors=[], warnings=['No private audit result yet.']))
        return {'ruleset': theme_quality.RULESET, 'items': items}


def optional_account(c, env, api):
    try:
        return api.account(c, env)
    except api.Problem as exc:
        if exc.status != 401:
            raise
        return None


def install(c, prepared, api, replacing=None):
    product, payload, thumbnail = prepared
    quality = product.pop('quality')
    ident = product['id']
    if replacing and replacing != ident:
        raise api.Problem(409, 'This ZIP belongs to a different theme. Choose a ZIP with the existing pack ID.')
    if c.execute('SELECT 1 FROM deleted_products WHERE id=?', (ident,)).fetchone():
        raise api.Problem(409, 'This pack ID was deleted. Choose a new ID.')
    old = c.execute('SELECT listing,published FROM hud_packs WHERE id=?', (ident,)).fetchone()
    if replacing and not old:
        raise api.Problem(404, 'theme not found.')
    if old:
        previous = json.loads(old['listing'])
        if previous['pack'] != product['pack'] or bool(previous['price']) != bool(product['price']):
            raise api.Problem(409, 'Use a different ID to publish a separate free or premium edition.')
    elif c.execute('SELECT COUNT(*) FROM hud_packs WHERE id NOT IN (SELECT id FROM deleted_products)').fetchone()[0] >= MAX_PACKS:
        raise api.Problem(409, 'The shop has reached its theme limit.')
    version = hashlib.sha256(payload.encode()).hexdigest()
    published = old['published'] if replacing else 1
    c.execute('''INSERT INTO hud_packs VALUES (?,?,?,?,?,?,?)
        ON CONFLICT(id) DO UPDATE SET listing=excluded.listing,version=excluded.version,
        payload=excluded.payload,preview=excluded.preview,published=excluded.published,updated=excluded.updated''',
        (ident, json.dumps(product), version, payload, thumbnail, published, int(time.time())))
    theme_quality.save(c, ident, version, quality)
    api.audit(c, 'hud_pack_update' if replacing else 'hud_pack_publish', api.OWNER, ident, version)
    return {'item': dict(product, version=version, available=bool(published), quality_status=quality['status'],
                         validation=quality)}


def delete(c, ident, confirmation, api):
    if not isinstance(ident, str) or not ident.startswith(PREFIX) or confirmation != 'DELETE':
        raise api.Problem(400, 'Select a theme and confirm DELETE.')
    if not c.execute('SELECT 1 FROM hud_packs WHERE id=? AND id NOT IN (SELECT id FROM deleted_products)', (ident,)).fetchone():
        raise api.Problem(404, 'theme not found.')
    now = int(time.time())
    direct = c.execute("SELECT 1 FROM shop_direct_orders WHERE item=? AND status='pending' AND expires>? LIMIT 1", (ident, now)).fetchone()
    quote = c.execute('SELECT 1 FROM checkout_quotes WHERE item=? AND expires>? LIMIT 1', (ident, now)).fetchone()
    if direct or quote:
        raise api.Problem(409, 'A customer is checking out. Hide the pack and wait for that checkout to finish.')
    c.execute('DELETE FROM hud_packs WHERE id=?', (ident,))
    c.execute('INSERT INTO deleted_products VALUES(?,?)', (ident, now))
    for table in ('owned', 'equipped', 'checkout_quotes', 'vendors'):
        c.execute(f'DELETE FROM {table} WHERE item=?', (ident,))
    c.execute('DELETE FROM product_overrides WHERE id=?', (ident,))
    api.audit(c, 'hud_pack_delete', api.OWNER, ident, 'Permanently deleted')


def admin(method, path, data, env, api):
    if method == 'GET' and path == '/admin/hud-packs':
        with api.db(write=False) as c:
            return {'items': [dict(listing(row), validation=json.loads(row['validation_report'])
                                   if row['validation_report'] else None) for row in rows(c)]}
    if path == '/admin/hud-packs/settings':
        if env.get('aelo.staff', {}).get('permission') != 'owner':
            raise api.Problem(403, 'Only the owner may change creator upload settings.')
        with api.db(write=method == 'POST') as c:
            if method == 'POST':
                enabled = data.get('allow_when_available')
                if type(enabled) is not bool:
                    raise api.Problem(400, 'Choose whether to allow creator theme uploads when available.')
                c.execute('UPDATE hud_pack_settings SET creator_upload_preference=? WHERE id=1', (int(enabled),))
                api.audit(c, 'hud_pack_creator_preference', api.OWNER, '', 'On' if enabled else 'Off')
            elif method != 'GET':
                raise api.Problem(404, 'Unknown theme route.')
            setting = c.execute('SELECT creator_upload_preference FROM hud_pack_settings WHERE id=1').fetchone()
            return {'allow_when_available': bool(setting[0]), 'creator_uploads_available': False}
    if method == 'POST' and path == '/admin/hud-packs':
        replacing = data.get('replace')
        if replacing is not None and (not isinstance(replacing, str) or not replacing.startswith(PREFIX)):
            raise api.Problem(400, 'Select a theme to update.')
        prepared = prepare(data, api)
        with api.db() as c:
            return install(c, prepared, api, replacing)
    if method == 'POST' and path == '/admin/hud-packs/delete':
        if env.get('aelo.staff', {}).get('permission') != 'owner':
            raise api.Problem(403, 'Only the owner may permanently delete a theme.')
        with api.db() as c:
            delete(c, data.get('item'), data.get('confirmation'), api)
        return {'ok': True}
    if method == 'POST' and path == '/admin/hud-packs/visibility':
        ident, published = data.get('item'), data.get('published')
        if not isinstance(ident, str) or type(published) is not bool:
            raise api.Problem(400, 'Select a theme and visibility.')
        with api.db() as c:
            updated = c.execute('UPDATE hud_packs SET published=? WHERE id=? AND id NOT IN (SELECT id FROM deleted_products)',
                                (int(published), ident))
            if not updated.rowcount:
                raise api.Problem(404, 'theme not found.')
            api.audit(c, 'hud_pack_visibility', api.OWNER, ident, 'Published' if published else 'Hidden')
        return {'ok': True}
    raise api.Problem(404, 'Unknown theme route.')


def customer(method, path, env, api):
    if method != 'GET':
        raise api.Problem(404, 'Unknown theme route.')
    with api.db(write=False) as c:
        avatar = optional_account(c, env, api)
        owned = api.effective_owned(c, avatar) if avatar else set()
        if path == '/v1/hud-packs':
            items = [dict(listing(row), owned=row['id'] in owned) for row in rows(c)
                     if row['published'] or row['id'] in owned]
            return {'items': items, 'linked': bool(avatar)}
        ident = path.removeprefix('/v1/hud-packs/')
        row = c.execute('''SELECT p.listing,p.version,p.published,p.updated,v.status AS validation_status
                           FROM hud_packs p LEFT JOIN deleted_products d ON d.id=p.id
                           LEFT JOIN hud_pack_validation v ON v.id=p.id AND v.version=p.version
                           WHERE p.id=? AND d.id IS NULL''', (ident,)).fetchone()
        if not row or (not row['published'] and ident not in owned):
            raise api.Problem(404, 'theme unavailable.')
        product = listing(row)
        if product['quality_status'] == 'fail':
            raise api.Problem(409, 'This theme needs an artwork update before it can be installed.')
        if product['price'] and not avatar:
            raise api.Problem(401, 'Connect your shop account to download a premium theme.')
        if product['price'] and ident not in owned:
            raise api.Problem(403, 'Buy this theme before downloading it.')
        payload = c.execute('SELECT payload FROM hud_packs WHERE id=?', (ident,)).fetchone()[0]
        data = json.loads(payload)
        artwork_version = {'artwork=5': 5, 'artwork=4': 4, 'artwork=3': 3, 'artwork=2': 2}.get(env.get('QUERY_STRING'), 1)
        if artwork_version < 5:
            roles = data['manifest'].get('artwork', {})
            roles.pop('chat', None)
        if artwork_version < 4:
            roles = data['manifest'].get('artwork', {})
            roles.pop(SCENE_ROLE, None)
            if artwork_version < 3:
                roles.pop(MOTION_ROLE, None)
            if artwork_version < 2:
                for role in ('window', 'wallpaper'):
                    roles.pop(role, None)
        if artwork_version < 5:
            data['files'] = {name: data['files'][name] for name in set(roles.values())}
        return dict(data, item=ident, version=row['version'], premium=bool(product['price']),
                    artwork_version=artwork_version)


def thumbnail(c, ident):
    row = c.execute('''SELECT p.preview FROM hud_packs p LEFT JOIN deleted_products d ON d.id=p.id
                       WHERE p.id=? AND d.id IS NULL''', (ident,)).fetchone()
    return viewer_preview(row['preview']) if row else None
