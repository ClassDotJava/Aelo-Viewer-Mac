"""Build premium theme motion maps: which parts of the artwork move, and how.

Each theme gets three maps, matching its three pieces of artwork:
  <id>.png          the 4x4 GUI sheet (native-premium-gui-v2/<id>.png)
  <id>-compass.png  the compass original   (AeloNativeOriginals)
  <id>-dock.png     the dock original
written at half size to skins/default/textures/aurexa/native-premium-motion/.
The viewer cuts and crops them exactly like the artwork (llaelonativepremium.cpp)
and its UI shader (uiF.glsl) animates by them.

Channels
  R  material class: 0 still, 40 glow, 80 flame, 110 deep water, 150 neon,
     190 screen, 220 flowing ribbon, 250 mist or fabric
  G  sheen: 1..200 gloss, above 200 iridescent
  B  sway: how far a plant, ribbon or drape moves (0 at a root)
  A  always 255 (the artwork keeps its own alpha)

Rules are colour tests per theme (hue in degrees, saturation and value 0..1).
'scope' limits a rule: 'orn' = ornament pieces only (sheet cells 4, 5, 8, 9, 10,
13, 14 and the compass and dock), 'sheet' = sheet ornaments only, 'skyline' =
the top third of the compass and dock (paper planes, clouds), 'all' = anywhere.
Docks sway only at their decorated ends and centre crest; a dock end cap's
joining half and everything under labels stay still, with at most soft gloss. Area materials (water
wells, screens, mist) never fill a button's text well or the compass's
reading area, and nothing sways there: text and controls stay steady.

    python build_motion_map.py            # every theme
    python build_motion_map.py moonveil   # one theme
    python build_motion_map.py --check    # also write review images
"""
import os, re, struct, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
TEX = os.path.join(ROOT, 'source', 'indra', 'newview', 'skins', 'default', 'textures')
OUT = os.path.join(TEX, 'aurexa', 'native-premium-motion')
ORIGINALS_H = os.path.join(ROOT, 'source', 'indra', 'llui', 'llaelonativeoriginals.h')

GLOW, FLAME, WELL, NEON, SCREEN, RIBBON, MIST = 40, 80, 110, 150, 190, 220, 250
AREA = {WELL, SCREEN, MIST}
ORNAMENT_CELLS = {4, 5, 8, 9, 10, 13, 14}
HAZY = {'sakura_daydream', 'sample_room', 'glasshouse'}   # sheets whose grey haze the viewer removes
BUTTON_CELLS = {0, 1, 2, 3, 7}


def R(h=(0, 360), s=(0, 1), v=(0, 1), cls=0, sheen=0, sway=0, scope='all'):
    hs = [h] if isinstance(h[0], (int, float)) else list(h)
    return dict(h=hs, s=s, v=v, cls=cls, sheen=sheen, sway=sway, scope=scope)


GOLD = R(h=(28, 58), s=(.32, .95), v=(.55, 1), sheen=60)
SILVER = R(s=(0, .13), v=(.72, 1), sheen=50)

THEMES = {
    'deep_current': dict(rules=[
        R(h=(165, 235), s=(.38, 1), v=(.42, 1), cls=RIBBON),
        R(h=(185, 245), s=(.35, 1), v=(0, .42), cls=WELL),
        R(h=(170, 320), s=(.08, .45), v=(.78, 1), sheen=230, scope='orn'),
        R(h=(170, 290), s=(.08, .45), v=(.86, 1), sheen=150)],
        # Hand-placed areas on the sheet, in 1254-pixel sheet units.
        sway=[((30, 370, 210, 505), 'bottom'), ((470, 370, 620, 505), 'bottom'),
              ((80, 640, 230, 770), 'bottom'), ((430, 640, 580, 775), 'bottom'),
              ((943, 420, 990, 495), 'bottom'), ((1192, 420, 1240, 495), 'bottom'),
              ((655, 705, 715, 800), 'right'), ((862, 705, 925, 800), 'left'),
              ((640, 1090, 735, 1200), 'bottom'), ((640, 975, 770, 1100), 'right', 'any'),
              ((375, 1040, 600, 1215), 'top', 'any')],
        sheen=[(55, 455, 175, 570), (490, 455, 615, 570), (110, 745, 245, 885), (395, 745, 525, 885),
               (705, 680, 860, 800), (360, 940, 600, 1070), (700, 965, 935, 1205)],
        dry=[(355, 935, 605, 1220), (640, 975, 770, 1100)]),
    'mecha_pulse': dict(rules=[
        R(h=(170, 205), s=(.45, 1), v=(.5, 1), cls=NEON),
        R(h=(22, 52), s=(.55, 1), v=(.7, 1), cls=GLOW),
        R(s=(0, .15), v=(.68, 1), sheen=55)]),
    'crimson_court': dict(rules=[
        R(h=((340, 360), (0, 14)), s=(.5, 1), v=(.5, 1), sway=110, sheen=50, scope='orn'),
        R(h=((340, 360), (0, 14)), s=(.45, 1), v=(.12, .5), cls=MIST),
        GOLD, R(h=((345, 360), (0, 10)), s=(.6, 1), v=(.55, 1), sheen=140)]),
    'velvet_hour': dict(rules=[
        R(h=((338, 360), (0, 16)), s=(.45, 1), v=(.18, .75), sway=105, scope='orn'),
        R(h=((338, 360), (0, 16)), s=(.45, 1), v=(.12, .55), cls=MIST),
        GOLD, R(s=(0, .2), v=(.82, 1), sheen=130)]),
    'glasshouse': dict(rules=[
        R(h=(25, 58), s=(.5, 1), v=(.78, 1), cls=GLOW, scope='orn'),
        R(h=(68, 135), s=(.52, 1), v=(.22, .82), sway=125, scope='orn'),
        R(s=(0, .16), v=(.84, 1), sway=70, sheen=60, scope='orn'),
        R(h=(120, 175), s=(.18, .6), v=(.3, .78), sheen=90),
        GOLD]),
    'gothic_eclipse': dict(rules=[
        R(h=(258, 305), s=(.5, 1), v=(.45, 1), cls=GLOW),
        R(s=(0, .2), v=(.86, 1), cls=GLOW, scope='orn'),
        R(h=(245, 295), s=(.18, .5), v=(.18, .5), sway=85, scope='orn'),
        SILVER]),
    'lofi_afterhours': dict(rules=[
        R(s=(0, .16), v=(.76, 1), cls=MIST, scope='orn'),
        R(v=(0, .14), sheen=120, scope='orn'),
        R(h=(55, 140), s=(.35, 1), v=(.2, .8), sway=120, scope='orn'),
        R(h=(22, 50), s=(.6, 1), v=(.76, 1), cls=GLOW),
        R(h=(15, 40), s=(.45, .9), v=(.45, .85), sheen=55)]),
    'sakura_daydream': dict(rules=[
        R(h=((328, 360), (0, 16)), s=(.14, .62), v=(.7, 1), sway=120, sheen=45, scope='orn'),
        GOLD]),
    'velvet_senpai': dict(rules=[
        R(h=(318, 360), s=(.28, .72), v=(.35, .86), sway=100, scope='orn'),
        R(s=(0, .1), v=(.92, 1), sheen=230, scope='orn'),
        R(s=(0, .15), v=(.85, 1), sheen=70)]),
    'static_hearts': dict(rules=[
        R(h=(288, 338), s=(.55, 1), v=(.58, 1), cls=NEON),
        R(h=(255, 290), s=(.38, 1), v=(.28, .72), cls=SCREEN, scope='sheet'),
        R(s=(0, .14), v=(.7, 1), sheen=40)]),
    'seaside_reverie': dict(rules=[
        R(h=(165, 205), s=(.3, 1), v=(.45, 1), cls=RIBBON),
        R(s=(.03, .22), v=(.88, 1), sheen=230, scope='orn'),
        R(s=(0, .16), v=(.75, 1), sheen=60)]),
    'cozy_breeze': dict(rules=[
        R(h=(58, 135), s=(.3, 1), v=(.22, .82), sway=130, scope='orn'),
        R(s=(0, .14), v=(.88, 1), sway=70, scope='orn'),
        R(h=(32, 58), s=(.35, .9), v=(.5, 1), sheen=55)]),
    'dreem': dict(rules=[
        R(h=(235, 295), s=(.04, .34), v=(.7, 1), cls=MIST, scope='orn'),
        R(h=(245, 305), s=(.3, .72), v=(.55, 1), sheen=230),
        R(h=(38, 62), s=(.2, .8), v=(.85, 1), cls=GLOW)]),
    'moonveil': dict(rules=[
        R(s=(0, .09), v=(.22, .66), cls=MIST, scope='orn'),
        R(s=(0, .16), v=(.86, 1), cls=GLOW, scope='orn'),
        R(s=(0, .14), v=(.7, 1), sheen=60)]),
    'contact_sheet': dict(rules=[
        R(h=(18, 42), s=(.6, 1), v=(.4, .88), cls=GLOW),
        R(v=(0, .22), sheen=150, scope='sheet'),
        R(h=(30, 55), s=(.2, .6), v=(.55, 1), sheen=60)]),
    'arcade_cabinet': dict(rules=[
        R(h=(298, 342), s=(.5, 1), v=(.55, 1), cls=NEON),
        R(h=(170, 205), s=(.5, 1), v=(.55, 1), cls=NEON),
        R(h=((350, 360), (0, 12)), s=(.6, 1), v=(.6, 1), sheen=130, scope='orn'),
        R(h=(200, 300), s=(.1, .5), v=(.7, 1), sheen=230, scope='orn')]),
    'paper_district': dict(rules=[
        R(h=(28, 60), s=(.5, 1), v=(.75, 1), cls=GLOW, scope='orn'),
        R(s=(0, .1), v=(.86, 1), sway=70, scope='skyline'),
        R(h=(195, 215), s=(.3, .8), v=(.5, .9), cls=RIBBON, scope='skyline'),
        R(h=(30, 55), s=(.3, .9), v=(.55, 1), sheen=45)],
        # Paper clouds and planes flutter from the side that joins the bar.
        sway=[((0, 640, 300, 900), 'right', 'any'), ((330, 640, 627, 900), 'left', 'any')]),
    'sample_room': dict(rules=[
        # A tailor's bench: threads and spool run, steel and brass glint,
        # paper patterns and frayed denim flutter, denim and velvet breathe.
        R(h=(10, 34), s=(.45, .9), v=(.32, .92), cls=RIBBON, scope='dock'),
        R(h=(205, 250), s=(.06, .45), v=(.07, .4), cls=MIST, scope='orn'),
        R(h=(0, 30), s=(.3, .75), v=(.06, .3), cls=MIST, scope='orn'),
        R(s=(0, .1), v=(.62, 1), sway=90, scope='orn'),
        R(h=(30, 55), s=(.1, .35), v=(.7, 1), sway=60, scope='orn'),
        R(h=(32, 56), s=(.4, .92), v=(.5, 1), sheen=120),
        R(s=(0, .12), v=(.75, 1), sheen=90)],
        dock=dict(
            sway=[((15, 190, 330, 330), 'right'), ((1870, 185, 2165, 335), 'left'),
                  ((630, 405, 1070, 500), 'top'), ((1730, 410, 1990, 520), 'top')],
            sheen=[(40, 225, 625, 505), (600, 205, 925, 270), (1465, 410, 1705, 485), (1910, 250, 2100, 470)]),
        compass=dict(
            sway=[((1620, 390, 2140, 590), 'top'), ((1730, 325, 1865, 425), 'right'), ((95, 440, 440, 610), 'top')],
            ribbon=[(1840, 205, 2035, 415), (1620, 390, 2140, 590)],
            sheen=[(65, 75, 560, 580), (1060, 85, 1110, 135), (1060, 545, 1110, 605)])),
    'night_service': dict(rules=[
        R(h=(22, 52), s=(.55, 1), v=(.78, 1), cls=FLAME, scope='orn'),
        R(h=(22, 52), s=(.5, 1), v=(.7, 1), cls=GLOW),
        R(s=(0, .14), v=(.62, 1), sheen=40)]),
    'kitty_hotline': dict(rules=[
        # Bows flutter, gem hearts glow, the opal and jelly-pink bodies shimmer.
        R(h=(318, 352), s=(.6, 1), v=(.55, .97), cls=GLOW, sheen=150, scope='sheet'),
        R(h=(322, 358), s=(.28, .6), v=(.6, .97), sway=140, scope='sheet'),
        R(h=((300, 360), (0, 30)), s=(.04, .24), v=(.86, 1), sheen=225, scope='orn'),
        R(h=(320, 355), s=(.3, .75), v=(.6, 1), sheen=110),
        R(h=(35, 55), s=(.3, .9), v=(.6, 1), sheen=70)],
        # Hand-placed areas on the dock and compass originals, in their own pixels.
        dock=dict(
            sway=[((985, 150, 1280, 330), 'bottom'), ((1870, 165, 2160, 330), 'bottom'),
                  ((1905, 270, 2110, 510), 'top'), ((150, 430, 425, 595), 'top'),
                  ((0, 235, 85, 505), 'top'), ((480, 478, 1000, 575), 'top'), ((1680, 468, 1965, 575), 'top')],
            glow=[(1085, 450, 1175, 540), (1925, 330, 2100, 505), (240, 375, 320, 440)],
            ribbon=[(420, 185, 990, 300), (1275, 185, 1905, 300), (420, 465, 1880, 520)]),
        compass=dict(
            sway=[((1830, 55, 2172, 705), 'top'), ((45, 15, 255, 215), 'bottom'), ((330, 15, 525, 215), 'bottom')],
            glow=[(1005, 15, 1115, 115), (1000, 465, 1105, 555), (275, 450, 345, 530), (1905, 585, 1985, 665)])),
    'chromaforge': dict(rules=[
        R(h=(180, 320), s=(.25, 1), v=(.6, 1), sheen=240),
        R(s=(0, .15), v=(.6, 1), sheen=85)]),
    'lumen_grove': dict(rules=[
        R(h=(140, 185), s=(.3, 1), v=(.6, 1), cls=GLOW),
        R(h=(45, 72), s=(.5, 1), v=(.75, 1), cls=GLOW, sheen=140),
        R(h=(115, 172), s=(.4, 1), v=(.18, .6), sway=120, scope='orn')]),
    'sunstone_relay': dict(rules=[
        R(h=(18, 46), s=(.6, 1), v=(.76, 1), cls=GLOW),
        R(h=(18, 50), s=(.4, 1), v=(.45, .9), sheen=60),
        R(h=(30, 52), s=(.1, .5), v=(.75, 1), sheen=90, scope='orn')]),
}


def read_png(path):
    data = open(path, 'rb').read()
    assert data[:8] == b'\x89PNG\r\n\x1a\n', path + ': not a PNG'
    pos, idat, palette, trns = 8, [], None, None
    while pos < len(data):
        length, kind = struct.unpack('>I4s', data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b'IHDR':
            width, height, depth, colour, _, _, interlace = struct.unpack('>IIBBBBB', body)
            assert depth == 8 and interlace == 0 and colour in (2, 3, 6), f'{path}: unsupported PNG ({depth}-bit, type {colour})'
        elif kind == b'PLTE': palette = body
        elif kind == b'tRNS': trns = body
        elif kind == b'IDAT': idat.append(body)
        pos += 12 + length
    bpp = {2: 3, 3: 1, 6: 4}[colour]
    raw = zlib.decompress(b''.join(idat))
    stride, rows, prior = width * bpp, [], bytearray(width * bpp)
    for y in range(height):
        f, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        if f == 1:
            for i in range(bpp, stride): line[i] = (line[i] + line[i - bpp]) & 255
        elif f == 2:
            for i in range(stride): line[i] = (line[i] + prior[i]) & 255
        elif f == 3:
            for i in range(stride): line[i] = (line[i] + ((line[i - bpp] if i >= bpp else 0) + prior[i]) // 2) & 255
        elif f == 4:
            for i in range(stride):
                a, b, c = (line[i - bpp] if i >= bpp else 0), prior[i], (prior[i - bpp] if i >= bpp else 0)
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line); prior = line
    if colour == 6:
        return width, height, bytearray(b''.join(rows))
    out = bytearray(width * height * 4)
    for y, line in enumerate(rows):
        for x in range(width):
            o = (y * width + x) * 4
            if colour == 2:
                out[o:o + 3] = line[x * 3:x * 3 + 3]; out[o + 3] = 255
            else:
                k = line[x]; out[o:o + 3] = palette[k * 3:k * 3 + 3]
                out[o + 3] = trns[k] if trns and k < len(trns) else 255
    return width, height, out


def write_png(path, width, height, rgba):
    rows = b''.join(b'\x00' + bytes(rgba[y * width * 4:(y + 1) * width * 4]) for y in range(height))
    chunk = lambda k, b: struct.pack('>I', len(b)) + k + b + struct.pack('>I', zlib.crc32(k + b) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)) +
                           chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b''))


def hsv(r, g, b):
    mx, mn = max(r, g, b), min(r, g, b)
    v, d = mx / 255, mx - mn
    s = d / mx if mx else 0
    if d == 0: return 0, s, v
    h = (60 * ((g - b) / d % 6) if mx == r else 60 * ((b - r) / d + 2) if mx == g else 60 * ((r - g) / d + 4))
    return h, s, v


def originals():
    """Compass and dock PNG names per theme, from the viewer's own table."""
    text = open(ORIGINALS_H, encoding='utf-8').read()
    found = {}
    for m in re.finditer(r'Art\{"(\w+)","([^"]*)",[^,]+,\{[^}]*\},"([^"]*)",\{[^}]*\},"([^"]*)"', text):
        found[m.group(1)] = (m.group(2), m.group(4))
    return found


def reach(box, root, x, y):
    bx, by = (x - box[0]) / (box[2] - box[0]), (y - box[1]) / (box[3] - box[1])
    return {'bottom': 1 - by, 'top': by, 'left': bx, 'right': 1 - bx}[root]


def classify(theme, path, kind, step=2):
    """kind: 'sheet', 'compass' or 'dock'. Returns the map at 1/step size."""
    spec = THEMES[theme]
    width, height, px = read_png(path)
    ow, oh = width // step, height // step
    out = bytearray(ow * oh * 4)
    inside = lambda box, x, y: box[0] <= x < box[2] and box[1] <= y < box[3]
    unit = width / 1254
    scaled = lambda box: tuple(c * unit for c in box)
    sway_boxes = [(scaled(b[0]),) + tuple(b[1:]) for b in spec.get('sway', [])] if kind == 'sheet' else []
    sheen_boxes = [scaled(b) for b in spec.get('sheen', [])] if kind == 'sheet' else []
    dry_boxes = [scaled(b) for b in spec.get('dry', [])] if kind == 'sheet' else []
    cw, ch = width / 4, height / 4
    counts = dict(visible=0, moving=0)
    for oy in range(oh):
        y = oy * step
        for ox in range(ow):
            x = ox * step
            o = (oy * ow + ox) * 4
            i = (y * width + x) * 4
            r, g, b, a = px[i:i + 4]
            # The viewer fades these sheets' grey haze out on load (llaelonativepremium.cpp).
            if kind == 'sheet' and theme in HAZY and 16 < a < 200 and max(r, g, b) - min(r, g, b) <= max(r, g, b) * .14:
                t = min(1, max(0, ((a - 16) * 255 / 239 - 110) / 80)); a = int(a * t * t * (3 - 2 * t))
            if kind == 'sheet':
                cell = int(y // ch) * 4 + int(x // cw)
                fx, fy = (x - (cell % 4) * cw) / cw, (y - (cell // 4) * ch) / ch
            else:
                cell, fx, fy = -1, x / width, y / height
            ornament = kind != 'sheet' or cell in ORNAMENT_CELLS
            # Steady reading areas: a button's text well, the compass's labels.
            calm = (cell in BUTTON_CELLS and .16 < fx < .84 and .28 < fy < .72) or (kind == 'compass' and .2 < fx < .8)
            if a < 96:
                # Empty space beside swaying things gets the sway too, so tips
                # can move out into it instead of being clipped to their outline.
                piece_boxes = spec.get(kind, {}).get('sway', []) if kind != 'sheet' else []
                far = max([reach(box, root, x, y) for box, root, *_ in sway_boxes + piece_boxes if inside(box, x, y)] or [0])
                out[o:o + 4] = bytes((0, 0, 0 if calm else int(255 * far ** 1.6), 255))
                continue
            counts['visible'] += 1
            h, s, v = hsv(r, g, b)
            cls = sheen = sway = 0
            for rule in spec['rules']:
                if rule['scope'] == 'orn' and not ornament: continue
                if rule['scope'] == 'sheet' and not (kind == 'sheet' and ornament): continue
                if rule['scope'] == 'dock' and kind != 'dock': continue
                if rule['scope'] == 'skyline' and (kind == 'sheet' or fy > .32): continue
                if not (rule['s'][0] <= s <= rule['s'][1] and rule['v'][0] <= v <= rule['v'][1]): continue
                if not any(lo <= h <= hi for lo, hi in rule['h']): continue
                if rule['cls'] and not cls: cls = rule['cls']
                sheen = max(sheen, rule['sheen'])
                sway = max(sway, rule['sway'])
            if any(inside(box, x, y) for box in dry_boxes): cls = 0
            if any(inside(box, x, y) for box in sheen_boxes) and v > .55 and s < .62:
                sheen = max(sheen, int(min(255, 90 + 200 * (v - .55) / .45)))
            for box, root, *any_colour in sway_boxes:
                if inside(box, x, y) and (any_colour == ['any'] or s < .30):
                    sway = max(sway, int(255 * reach(box, root, x, y) ** 1.6))
            # A dock end cap's joining half meets the dock body: keep the seam still.
            if (cell == 4 and fx > .7) or (cell == 5 and fx < .3):
                sway = 0
                if cls in AREA: cls = 0
            # Docks sway only at their decorated ends and centre crest.
            if kind == 'dock' and not (fx < .24 or fx > .76 or (.38 < fx < .62 and (fy < .32 or fy > .72))):
                sway = 0
            if calm:
                if cls in AREA: cls = 0
                sway = 0
                sheen = min(sheen, 60)
            # Hand-placed areas on the compass and dock originals win over the
            # general limits: they mark exactly the bows, charms and gems.
            piece = spec.get(kind, {}) if kind != 'sheet' else {}
            for box, root in piece.get('sway', []):
                if inside(box, x, y):
                    sway = max(sway, int(255 * reach(box, root, x, y) ** 1.3))
            if any(inside(box, x, y) for box in piece.get('glow', [])) and s > .4:
                cls = GLOW
            if any(inside(box, x, y) for box in piece.get('ribbon', [])) and s > .22 and not cls:
                cls = RIBBON
            if any(inside(box, x, y) for box in piece.get('sheen', [])) and v > .35:
                sheen = max(sheen, 170)
            if cls or sheen or sway: counts['moving'] += 1
            out[o:o + 4] = bytes((cls, sheen, sway, 255))
    return ow, oh, out, counts


def build(theme, check=False):
    os.makedirs(OUT, exist_ok=True)
    names = originals().get(theme)
    jobs = [('sheet', os.path.join(TEX, 'aurexa', 'native-premium-gui-v2', theme + '.png'), theme + '.png')]
    if names:
        jobs += [('compass', os.path.join(TEX, names[0]), theme + '-compass.png'),
                 ('dock', os.path.join(TEX, names[1]), theme + '-dock.png')]
    results = []
    for kind, path, name in jobs:
        if not os.path.isfile(path):
            print(f'  {theme} {kind}: no artwork at {path}'); continue
        w, h, rgba, counts = classify(theme, path, kind)
        write_png(os.path.join(OUT, name), w, h, rgba)
        share = 100 * counts['moving'] / max(1, counts['visible'])
        print(f'  {name:32s} {w}x{h}  {share:4.1f}% of the visible artwork moves')
        results.append((kind, path, w, h, rgba))
    if check:
        review(theme, results)
    return results


def review(theme, results):
    """The art in grey with the map's colours over it, for a quick look."""
    tints = {GLOW: (255, 200, 60), FLAME: (255, 110, 20), WELL: (40, 120, 255), NEON: (255, 40, 220),
             SCREEN: (120, 255, 120), RIBBON: (40, 220, 255), MIST: (215, 215, 215)}
    for kind, path, w, h, rgba in results:
        aw, ah, art = read_png(path)
        img = bytearray(w * h * 4)
        for y in range(h):
            for x in range(w):
                i, o = ((y * 2) * aw + x * 2) * 4, (y * w + x) * 4
                r, g, b, a = art[i:i + 4]
                grey = (r + g + b) // 3 * a // 255 // 2 + 14
                cls, sheen, sway = rgba[o], rgba[o + 1], rgba[o + 2]
                col = [grey] * 3
                if a > 96 and cls in tints: col = [(c + t) // 2 for c, t in zip(col, tints[cls])]
                if a > 96 and sheen: col[1] = min(255, col[1] + sheen // 3)
                if sway: col[2] = min(255, col[2] + sway // 2)
                img[o:o + 4] = bytes(col + [255])
        target = os.path.join(HERE, 'review', f'{theme}-{kind}.png')
        os.makedirs(os.path.dirname(target), exist_ok=True)
        write_png(target, w, h, img)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    for theme in (args or list(THEMES)):
        print(theme)
        build(theme, '--check' in sys.argv)
