"""Compose the Paper District and Sample Room master art into shop assets."""
from dataclasses import dataclass
import hashlib
import io
import json
from math import cos, pi, sin
from pathlib import Path
import zipfile

from PIL import Image, ImageDraw, ImageFont, ImageOps

from make_arcade_art import ROOT, SHOP, contain, cover, rgba, trim


@dataclass(frozen=True)
class Theme:
    id: str
    name: str
    colors: tuple
    wallpaper: str
    sheet: str
    captions: tuple
    stickers: tuple

    @property
    def paper(self):
        return self.id == 'paper_district'


PAPER = Theme('paper_district', 'Paper District', (
    (19, 36, 88), (38, 67, 149), (207, 187, 149), (255, 246, 224), (250, 114, 77)),
    'paper-city', 'paper-objects',
    ('Pop-up Skyline', 'Die-cut Photo Border', 'City After Fold', 'Folded Corners',
     'District Address', 'Paper Dispatch', 'Cobalt Ink', 'Vermilion Fold'),
    ('Paper Plane', 'Pocket Skyline', 'Transit Ticket', 'Creased Stars', 'Townhouse', 'Corner Shop'))
SAMPLE = Theme('sample_room', 'Sample Room', (
    (30, 28, 30), (58, 52, 51), (167, 130, 102), (253, 241, 213), (239, 185, 117)),
    'atelier', 'atelier-objects',
    ('Cutting Table', 'Raw Denim Border', 'After the Last Stitch', 'Selvedge Frame',
     'Embroidered Label', 'Fitting Notes', 'Thread Ink', 'Running Stitch'),
    ('Swing Tag', 'Denim Swatch', 'Russet Spool', 'Peel-up Label', 'Measuring Tape', 'Tailor Chalk'))
MASTERS = ROOT / 'Paper-and-Sample-Masters'
TEXTURES = ROOT.parents[1] / 'source/indra/newview/skins/default/textures/aurexa'
PRODUCTS = ('banner', 'border', 'card', 'frame', 'nametag', 'chat', 'font_effect', 'text_effect')
PRICES = (150, 125, 200, 125, 125, 250, 100, 250)


def blend(a, b, amount):
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def sprites(theme):
    sheet = rgba(MASTERS / f'{theme.sheet}.png')
    w, h = sheet.width // 3, sheet.height // 2
    return [trim(sheet.crop((x*w, y*h, (x+1)*w, (y+1)*h)), 64)
            for y in range(2) for x in range(3)]


def put(image, sprite, area):
    x, y, w, h = area
    image.alpha_composite(contain(sprite, (w, h)), (x, y))


def plate(theme, size, variant='normal', thin=False):
    surface, raised, edge, cream, accent = theme.colors
    w, h = size
    image = Image.new('RGBA', size)
    draw = ImageDraw.Draw(image)
    pad = max(3, round(min(size) * .03))
    fill = {'normal': surface, 'hover': blend(raised, cream, .08), 'selected': blend(raised, accent, .24)}[variant]
    if thin:
        fill = None
    if theme.paper:
        cut = max(8, int(min(size)*.13))
        points = [(pad,pad), (w-pad-cut,pad), (w-pad,pad+cut), (w-pad,h-pad), (pad+cut,h-pad), (pad,h-pad-cut)]
        draw.polygon(points, fill=fill)
        draw.line(points+[points[0]], fill=edge, width=pad, joint='curve')
        draw.polygon([(w-pad-cut,pad), (w-pad-cut,pad+cut), (w-pad,pad+cut)], fill=accent)
        draw.polygon([(pad,h-pad-cut), (pad+cut,h-pad-cut), (pad+cut,h-pad)], fill=raised)
        for i in (2, 4):
            draw.line((pad+cut, h-pad-i, w-pad-3, h-pad-i), fill=blend(edge, raised, i/8), width=1)
        if not thin:
            draw.polygon(((pad,pad+6),(pad+4,pad+4),(pad+4,h-pad-cut),
                          (pad,h-pad-cut)),fill=raised)
    else:
        draw.rounded_rectangle((pad, pad, w-pad, h-pad), radius=pad*3, fill=fill, outline=edge, width=pad)
        row = pad*2+1
        for x in range(row+2, w-row-5, 10):
            for y in (row, h-row):
                draw.line((x,y,x+5,y), fill=blend(edge,cream,.46), width=max(1,pad//2))
        for y in range(row+6, h-row-5, 10):
            for x in (row, w-row):
                draw.line((x,y,x,y+5), fill=blend(edge,cream,.3), width=max(1,pad//2))
    return image


def texture(theme, panel, art):
    # Preserve the dark control center. Limited-opacity fibers or paper grain
    # remain visible at small sizes and do not burn text into the UI.
    w, h = panel.size
    if theme.paper:
        crop = art.crop((60, 35, art.width // 2, art.height // 2))
    else:
        crop = art.crop((0, 0, art.width // 3, art.height))
    grain = cover(crop, (w-4, h-4)).convert('RGBA')
    clip = panel.getchannel('A').crop((2, 2, w-2, h-2))
    grain.putalpha(clip.point(lambda n: n // 7))
    panel.alpha_composite(grain, (2, 2))
    return panel


def pack_art(theme, hero, objects):
    assets = {}
    for name, size in (('dock',(1024,128)), ('button',(128,128)), ('hover',(128,128)),
                       ('selected',(128,128)), ('drawer',(512,128)), ('status',(128,128)),
                       ('window',(512,256)), ('compass',(1024,256))):
        state = name if name in ('hover', 'selected') else 'normal'
        assets[name] = texture(theme, plate(theme,size,state), hero)
    if theme.paper:
        put(assets['dock'], objects[5], (24,18,70,83))
        put(assets['drawer'], objects[2], (430,23,59,67))
        put(assets['compass'], objects[1], (72,63,140,120))
        put(assets['compass'], objects[5], (810,68,123,110))
        put(assets['status'], objects[3], (79,76,38,38))
    else:
        put(assets['dock'], objects[1], (24,22,79,78))
        put(assets['drawer'], objects[0], (437,19,51,65))
        tape = ImageDraw.Draw(assets['compass'])
        tape.rectangle((43,196,981,222), fill=(209,165,101))
        for x in range(51,982,18):
            tape.line((x,196,x,220 if (x-51)%90==0 else 209), fill=(46,35,27), width=3)
        put(assets['compass'], objects[4], (68,52,118,111))
        put(assets['compass'], objects[2], (865,49,95,116))
        put(assets['status'], objects[5], (85,85,28,28))
    assets['wallpaper'] = cover(hero, (1536,864)).convert('RGB').quantize(colors=256, dither=Image.Dither.FLOYDSTEINBERG)
    assets['motion_art'] = motion_art(theme, objects)
    return assets


def motion_art(theme, objects):
    side = 128
    atlas = Image.new('RGBA', (side * 4, side * 4))
    for i in range(16):
        phase = i * 2 * pi / 16
        tile = Image.new('RGBA', (side, side))
        if theme.paper:
            plane = contain(objects[0], (side, side), 16)
            plane = plane.rotate(13*sin(phase), Image.Resampling.BICUBIC)
            tile.alpha_composite(plane, (round(6*sin(phase)), round(4*cos(phase))))
        else:
            # Curl the woven label around its stitched top edge, with a shadow
            # that opens as the fabric lifts.
            label = contain(objects[3], (side, side), 17)
            lift = .5-.5*cos(phase)
            height = round(side*(1-.26*lift))
            label = label.resize((side, height), Image.Resampling.LANCZOS)
            shadow = Image.new('RGBA', label.size, (13, 10, 10))
            shadow.putalpha(label.getchannel('A').point(lambda n: round(n*.42*lift)))
            tile.alpha_composite(shadow, (2, round(7*lift)))
            tile.alpha_composite(label.rotate(-8*sin(phase), Image.Resampling.BICUBIC), (0, 0))
        atlas.paste(tile, (i%4*side, i//4*side))
    return atlas


def write_pack(theme, assets):
    surface, raised, edge, text, accent = theme.colors
    manifest = dict(schema=1, id=theme.id, name=theme.name,
        palette=dict(surface=surface, raised=raised, edge=edge, text=text, accent=accent),
        layout=dict(align='center' if theme.paper else 'right', gap=8 if theme.paper else 6,
                    inset=16 if theme.paper else 24, split=20 if theme.paper else 0,
                    compass_align='center', button_shape='ticket' if theme.paper else 'bevel',
                    dock_shape='ticket' if theme.paper else 'bevel', radius=8 if theme.paper else 6),
        compass=dict(width=114 if theme.paper else 124, track='steps' if theme.paper else 'straight',
                     roof=[20,12,12,5,5,5,5,5,12,12,20] if theme.paper else [14,4,4,4,4,4,4,4,4,4,14],
                     floor=[84,92,92,100,100,100,100,100,92,92,84] if theme.paper else [87,96,96,96,96,96,96,96,96,96,87]),
        motion=dict(style='glint' if theme.paper else 'ripple', period=8 if theme.paper else 6),
        artwork={role: f'{role}.png' for role in assets})
    directory = ROOT / theme.id
    directory.mkdir(exist_ok=True)
    (directory / 'theme.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
    for key, art in assets.items():
        art.save(directory / f'{key}.png', optimize=True)
    with zipfile.ZipFile(ROOT / f'{theme.name.replace(" ", "-")}.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for filename in ('theme.json', *manifest['artwork'].values()):
            archive.write(directory / filename, f'{theme.id}/{filename}')
    login = TEXTURES / theme.id
    login.mkdir(exist_ok=True)
    # Preserve the 16:9 layout before the paid pack can authenticate.
    assets['wallpaper'].save(login / 'login.png', optimize=True)
    assets['motion_art'].save(login / 'motion-art.png', optimize=True)


def layered_art(theme, hero, objects):
    scenic = cover(hero, (512,128), (.75,.53))
    banner = plate(theme, scenic.size)
    mask = banner.getchannel('A').point(lambda n: n * .80)
    banner.paste(scenic, (0,0), mask)
    name = plate(theme, (512,128))
    put(name, objects[1 if theme.paper else 0], (385,18,109,93))
    chat = plate(theme, (512,128), thin=True)
    put(chat, objects[2 if theme.paper else 3], (468,92,32,23))
    card = cover(hero,(256,512),(.74,.5))
    card = Image.blend(card, Image.new('RGBA',card.size,(*theme.colors[0],255)), .52)
    border = plate(theme,(256,256),thin=True)
    if not theme.paper:
        # Keep the actual denim threads and fraying on the rails of the portrait.
        swatch = objects[1].resize(border.size, Image.Resampling.LANCZOS)
        clear = Image.new('L',border.size,255)
        ImageDraw.Draw(clear).rounded_rectangle((18,18,237,237),radius=9,fill=0)
        border = Image.composite(swatch,border,clear)
    # Cut the portrait opening explicitly, including any anti-aliased fibers.
    ImageDraw.Draw(border).rectangle((20,20,235,235),fill=(0,0,0,0))
    # A card frame occupies only its perimeter even when stretched over a tall profile.
    frame = Image.new('RGBA',(256,256))
    rail = plate(theme,(256,256),thin=True)
    outline = Image.new('L',rail.size,255)
    ImageDraw.Draw(outline).rectangle((13,13,242,242),fill=0)
    frame.paste(rail,(0,0),outline)
    icons = []
    font = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 92)
    for label in ('Aa','Ag'):
        icon = plate(theme,(256,256))
        ImageDraw.Draw(icon).text((128,125),label,font=font,anchor='mm',fill=theme.colors[3])
        icons.append(icon)
    return dict(zip(PRODUCTS,(banner,border,card,frame,name,chat,*icons)))


def frames(theme, plate_art, moving=None):
    w, h = plate_art.size
    for i in range(12):
        phase = i*2*pi/12
        result = plate_art.copy()
        if moving is not None:
            # Small pose and position changes leave room at the atlas tile edges.
            angle = (8 if theme.paper else 4)*sin(phase)
            item_art = contain(moving, (128,128), 14).rotate(angle, Image.Resampling.BICUBIC)
            result.alpha_composite(item_art, (round(4*sin(phase)), round(4*cos(phase))))
        else:
            draw = ImageDraw.Draw(result)
            pos = round(w*(.26+.48*(.5-.5*cos(phase))))
            color = theme.colors[4]
            if theme.paper:
                y = min(7, h//16)
                draw.polygon(((pos-5,y),(pos,y-3),(pos+5,y),(pos,y+3)),fill=color)
            else:
                y = 8 if h>=128 else 5
                for dx in (-12,0,12):
                    draw.line((pos+dx-3,y,pos+dx+3,y-2),fill=color,width=2)
        yield result


def artwork_record(theme, product, image, moving=None):
    size = image.size
    atlas = Image.new('RGBA',(size[0]*4,size[1]*4))
    previews = SHOP / 'previews'
    blobs = previews / 'collection-assets'
    blobs.mkdir(parents=True,exist_ok=True)
    for index, tile in enumerate(frames(theme, image, moving)):
        atlas.paste(tile, (index%4*size[0],index//4*size[1]))
        if index == 0:
            tile.save(previews / f"{product['id']}.png", optimize=True)
    out = io.BytesIO()
    atlas.save(out,'PNG',optimize=True)
    payload = out.getvalue()
    if len(payload) > (1024*1024 if moving else 4*1024*1024):
        raise ValueError(f"Atlas too large for {product['id']}")
    digest = hashlib.sha256(payload).hexdigest()
    (blobs / f'{digest}.png').write_bytes(payload)
    return dict(product,asset=digest,frames=12,fps=4,premium=True,collection=theme.id,theme=theme.id)


def collection(theme, art, objects):
    def product(key, name, kind, price, image, description, moving=None, **extra):
        data = dict(id=f'{theme.id}_{key}',name=f'{theme.name} {name}',kind=kind,
                    price=price,description=description,**extra)
        return artwork_record(theme,data,image,moving)

    output = [product(kind,name,kind,price,art[kind],f'Animated {name} from the {theme.name} collection.')
              for kind,name,price in zip(PRODUCTS,theme.captions,PRICES)]
    components = {key:f'{theme.id}_{key}' for key in PRODUCTS}
    for name, sprite in zip(theme.stickers, objects):
        key = 'sticker_'+name.lower().replace(' ','_').replace('-','_')
        output.append(product(key,name,'sticker',150,Image.new('RGBA',(128,128)),
                              f'An animated {name.lower()} sticker for your profile.',sprite))
        components[key] = f'{theme.id}_{key}'
    output.append(product('bundle','Decoration Collection','bundle',950,art['banner'],
                          'Eight profile and chat decorations plus six animated profile stickers.',components=components))
    return output


def preview(theme, hero, assets, art, objects):
    board = Image.new('RGB',(1120,760),theme.colors[0]).convert('RGBA')
    artboard = cover(hero,(1120,400))
    board.alpha_composite(artboard, (0,0))
    board.alpha_composite(Image.new('RGBA', artboard.size, (*theme.colors[0],85)), (0,0))
    draw = ImageDraw.Draw(board)
    title = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',40)
    regular = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
    draw.text((30,26),theme.name,font=title,fill=theme.colors[3])
    put(board,assets['compass'],(410,55,375,93))
    put(board,assets['dock'],(290,297,540,90))
    for i in range(6):
        x = 399 + i*53
        put(board,assets['hover' if i==2 else 'button'],(x,324,47,47))
        preview_icon(draw,x+23,346,i,theme.colors[3])
    draw.text((597,99),'NW       N       NE',font=regular,fill=theme.colors[3],anchor='mm')
    bar = art['banner'].resize((640,160), Image.Resampling.LANCZOS)
    board.alpha_composite(bar,(28,419))
    put(board,art['border'],(695,424,150,150))
    put(board,art['frame'],(864,424,210,150))
    for index, sprite in enumerate(objects):
        put(board,sprite,(41+index*178,612,142,101))
    path = ROOT / f'{theme.name.replace(" ", "-")}-Preview.png'
    board.convert('RGB').save(path,optimize=True)


def preview_icon(draw, x, y, index, color):
    if index == 0:
        draw.rounded_rectangle((x-9,y-6,x+8,y+5),radius=4,outline=color,width=2)
        draw.line((x-5,y+4,x-6,y+8,x,y+5),fill=color,width=2)
    elif index == 1:
        draw.rounded_rectangle((x-3,y-9,x+3,y+3),radius=3,outline=color,width=2)
        draw.arc((x-7,y-4,x+7,y+7),0,180,fill=color,width=2)
        draw.line((x,y+7,x,y+10),fill=color,width=2)
    elif index == 2:
        draw.ellipse((x-4,y-4,x+4,y+4),outline=color,width=2)
        for angle in range(0,360,45):
            a=angle*pi/180
            draw.line((x+6*cos(a),y+6*sin(a),x+9*cos(a),y+9*sin(a)),fill=color,width=2)
    elif index == 3:
        draw.rectangle((x-9,y-4,x+9,y+6),outline=color,width=2)
        draw.line((x-9,y-4,x-9,y-7,x-3,y-7,x,y-4),fill=color,width=2)
    elif index == 4:
        draw.line((x-9,y-6,x-3,y-9,x+3,y-6,x+9,y-9,x+9,y+6,x+3,y+9,x-3,y+6,x-9,y+9,x-9,y-6),fill=color,width=2)
        for dx in (-3,3):
            draw.line((x+dx,y-7,x+dx,y+7),fill=color,width=2)
    else:
        for dx in (-6,0,6):
            draw.ellipse((x+dx-1,y-1,x+dx+1,y+1),fill=color)


def main():
    path = SHOP / 'catalog.json'
    products = json.loads(path.read_text(encoding='utf-8'))
    products = [row for row in products if row.get('collection') not in {PAPER.id, SAMPLE.id}]
    for theme in (PAPER, SAMPLE):
        hero = rgba(MASTERS / f'{theme.wallpaper}.png')
        parts = sprites(theme)
        assets = pack_art(theme,hero,parts)
        write_pack(theme,assets)
        art = layered_art(theme,hero,parts)
        products.extend(collection(theme,art,parts))
        preview(theme,hero,assets,art,parts)
    path.write_text(json.dumps(products,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    main()
