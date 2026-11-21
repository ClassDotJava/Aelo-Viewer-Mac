"""Package the Night Service theme and its Decoration Shop collection."""
import argparse
from dataclasses import dataclass
import hashlib
import io
import json
from math import cos, pi, sin
import zipfile

from PIL import Image, ImageDraw, ImageFont, ImageOps

from make_arcade_art import ROOT, SHOP, contain, cover, rgba, trim
from make_paper_and_sample import PRICES, PRODUCTS, TEXTURES, preview_icon


ID = 'night_service'
NAME = 'Night Service'
MASTER = ROOT / 'Night-Service-Masters'
INK = (17, 20, 24)
RAISED = (45, 49, 54)
EDGE = (139, 130, 114)
CREAM = (250, 239, 212)
AMBER = (255, 187, 60)
BLUE = (58, 111, 176)
STICKERS = ('Yellow Cab', 'Subway Token', 'Amber Signal', 'Street Sign', 'Deli Cup', 'Brownstone')
DECORATIONS = ('Last Train Banner', 'Subway Tile Border', 'Rain on the Block', 'Station Window Frame',
               'Street Sign Name Tag', 'Platform Chat', 'Station Lettering', 'Passing Lights')
HUD_SIZES = dict(dock=(1024,128),button=(128,128),hover=(128,128),selected=(128,128),
                 compass=(1024,256),drawer=(512,128),status=(128,128),window=(512,256))
FRAME_ASPECTS = dict(dock=(180,2400),button=(70,160),hover=(70,160),selected=(70,160),
                     drawer=(160,2000),status=(75,150),window=(35,440))


def isolated(image, threshold):
    alpha = image.getchannel('A')
    image.putalpha(alpha.point(lambda n: max(0,min(255,(n-threshold)*255//(220-threshold)))))
    return trim(image, 8)


def cutouts():
    sheet = rgba(MASTER / 'objects.png')
    w, h = sheet.width // 3, sheet.height // 2
    return [isolated(sheet.crop((x*w,y*h,(x+1)*w,(y+1)*h)), 176)
            for y in range(2) for x in range(3)]


def enamel_geometry(size, variant):
    scale = min(size)
    radius = max(4, round(scale * .16))
    border = max(3, round(scale * (.075 if variant == 'window' else .09)))
    return radius, border


def enamel(size, steel, variant='button', thin=False):
    w, h = size
    radius, border = enamel_geometry(size, variant)
    outer = (2, 2, w-3, h-3)
    mask = Image.new('L', size)
    ImageDraw.Draw(mask).rounded_rectangle(outer, radius, fill=255)
    steel_face = ImageOps.colorize(ImageOps.autocontrast(cover(steel, size).convert('L')),
                                  '#37383a', '#b7ac98').convert('RGBA')
    image = Image.new('RGBA', size)
    image.paste(steel_face, (0, 0), mask)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(outer, radius, outline=(106, 107, 105), width=max(1,border//5))
    inset = (border, border, w-border-1, h-border-1)
    fill = {'button':RAISED, 'hover':(64,66,67), 'selected':(85,55,14),
            'compass':INK, 'window':INK, 'dock':(22,24,27), 'drawer':(35,39,45), 'status':(25,42,60)}[variant]
    draw.rounded_rectangle(inset, radius//2, fill=(0,0,0,0) if thin else fill,
                           outline=(242,183,73) if variant=='selected' else (15,17,19), width=max(1,border//4))
    if variant in ('compass','dock','drawer','window') and not thin:
        for x in (border+7,w-border-8):
            y = h//2 if variant != 'window' else border//2+2
            draw.ellipse((x-3,y-3,x+3,y+3),fill=(159,152,139),outline=(50,49,49))
            draw.line((x-2,y+1,x+2,y-1),fill=(36,35,37),width=1)
    if variant in ('hover','selected'):
        color = AMBER if variant=='selected' else CREAM
        draw.line((border+5,h-border-3,w-border-6,h-border-3),fill=color,width=max(2,border//3))
    return image


def signal_atlas(signal):
    atlas = Image.new('RGBA', (512,512))
    for index in range(16):
        phase = 2*pi*index/16
        tile = contain(signal,(128,128),12)
        bounds = tile.getbbox()
        center = (round(bounds[0] + (bounds[2]-bounds[0])*.62), (bounds[1]+bounds[3])//2)
        light = Image.new('RGBA',tile.size)
        for radius in range(12,1,-1):
            x,y = center
            ImageDraw.Draw(light).ellipse((x-radius,y-radius,x+radius,y+radius),
                                          fill=(*AMBER, round((14-radius)*14*(.55+.45*cos(phase)))))
        tile.alpha_composite(light)
        atlas.paste(tile, ((index%4)*128,(index//4)*128))
    return atlas


def train_atlas():
    train = isolated(rgba(MASTER / 'train.png'), 100)
    return contain(train,(1024,128),4)


def write_manifest_and_archive(directory):
    roles = (*HUD_SIZES, 'wallpaper', 'motion_art', 'scene_train')
    frames = {}
    for role, (minimum, maximum) in FRAME_ASPECTS.items():
        radius, border = enamel_geometry(HUD_SIZES[role], role)
        # Leave the whole corner, including the vent screws on the wide plates,
        # within a fixed slice. The inset accent stripe can span the middle.
        left_right = max(2 + radius, border + 11) + 1
        top_bottom = 2 + radius + 1
        frames[role] = dict(margins=[left_right, top_bottom, left_right, top_bottom],
                            tier=2, min_aspect=minimum, max_aspect=maximum)
    theme = dict(schema=1, id=ID, name=NAME,
                 palette=dict(surface=INK, raised=RAISED, edge=EDGE, text=CREAM, accent=AMBER),
                 layout=dict(align='center', compass_align='center', gap=9, inset=18, radius=8,
                             button_shape='bevel', dock_shape='capsule', arc=0, split=0),
                 compass=dict(width=122, track='straight', roof=[13,6,6,6,6,6,6,6,6,6,13],
                              floor=[85,96,96,96,96,96,96,96,96,96,85]),
                 motion=dict(style='glint', period=12),
                 artwork={role:f'{role}.png' for role in roles},
                 quality=dict(source_dpi=192, icon_slot=[24,24], chat_inset=10, frames=frames,
                              decorations=dict(compass=dict(anchor='top', size=[512,128], tier=2),
                                               wallpaper=dict(anchor='center', size=[768,432], tier=2),
                                               motion_art=dict(anchor='bottom_right', size=[64,64], tier=2),
                                               scene_train=dict(anchor='bottom', size=[512,64], tier=2))))
    for role, file in theme['artwork'].items():
        with Image.open(directory / file) as image:
            if role in HUD_SIZES and image.size != HUD_SIZES[role]:
                raise ValueError(f'{file} changed size. Revisit its frame geometry before packaging.')
    (directory/'theme.json').write_text(json.dumps(theme,indent=2)+'\n',encoding='utf-8')
    with zipfile.ZipFile(ROOT/'Night-Service.zip','w',zipfile.ZIP_DEFLATED) as package:
        for file in ('theme.json',*theme['artwork'].values()):
            package.write(directory/file,f'{ID}/{file}')


def write_theme(assets):
    directory = ROOT / ID
    directory.mkdir(exist_ok=True)
    for role, image in assets.items():
        image.save(directory/f'{role}.png',optimize=True)
    write_manifest_and_archive(directory)
    login = TEXTURES / ID
    login.mkdir(exist_ok=True)
    assets['wallpaper'].save(login/'login.png',optimize=True)
    assets['scene_train'].save(login/'train.png',optimize=True)


def street_scene(hero, train, size, progress):
    scene = cover(hero, size)
    w,h = size
    left = -.27 + 1.29*progress
    length = .43
    opacity = max(0,min(1,(left+length-.29)/.17))
    car_w, car_h = round(w*length), round(h*.094)
    sprite = train.resize((car_w,car_h),Image.Resampling.LANCZOS)
    sprite.putalpha(sprite.getchannel('A').point(lambda n: round(opacity*n)))
    shear = h*.215/w
    lifted = Image.new('RGBA',(car_w,car_h+round(shear*car_w)))
    lifted.alpha_composite(sprite,(0,lifted.height-car_h))
    lifted = lifted.transform(lifted.size,Image.Transform.AFFINE,(1,0,0,shear,1,0),Image.Resampling.BICUBIC)
    scene.alpha_composite(lifted,(round(left*w),round((.38-.215*left)*h)-lifted.height))
    return scene


def tile_border(size):
    w,h = size
    image = Image.new('RGBA',size)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((2,2,w-3,h-3),radius=9,fill=(197,177,149),outline=(87,74,60),width=2)
    draw.rectangle((13,13,w-14,h-14),fill=(0,0,0,0))
    for x in range(15,w-12,21):
        draw.line((x,4,x,12),fill=(121,107,91),width=1)
        draw.line((x,h-13,x,h-4),fill=(121,107,91),width=1)
    for y in range(15,h-12,21):
        draw.line((4,y,12,y),fill=(121,107,91),width=1)
        draw.line((w-13,y,w-4,y),fill=(121,107,91),width=1)
    return image


def decoration_art(hero, train, steel):
    street = street_scene(hero,train,(512,288),.64)
    banner = street.crop((0,31,512,159))
    card = cover(hero,(256,512),(.68,.5))
    card = Image.blend(card,Image.new('RGBA',card.size,(*INK,255)),.56)
    plate = enamel((512,128),steel,'drawer')
    draw = ImageDraw.Draw(plate)
    draw.rounded_rectangle((38,25,472,99),radius=8,fill=(35,44,37),outline=(222,155,53),width=3)
    draw.line((55,96,455,96),fill=AMBER,width=3)
    frame = enamel((256,256),steel,'window',True)
    ImageDraw.Draw(frame).rectangle((14,14,241,241),fill=(0,0,0,0))
    icons = []
    font = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',90)
    for text, color in (('Aa',CREAM),('Ag',AMBER)):
        icon = enamel((256,256),steel,'button')
        ImageDraw.Draw(icon).text((128,124),text,anchor='mm',font=font,fill=color)
        icons.append(icon)
    return dict(zip(PRODUCTS,(banner,tile_border((256,256)),card,frame,plate,
                             enamel((512,128),steel,'drawer',True),*icons)))


def product_frames(key, image, hero, train, sprite):
    for index in range(16):
        angle = index*2*pi/16
        if sprite is not None:
            tile = Image.new('RGBA',(128,128))
            moving = contain(sprite,tile.size,15)
            if key == 'sticker_subway_token':
                width = round(128*(.52+.48*abs(cos(angle))))
                moving = moving.resize((width,128),Image.Resampling.LANCZOS)
                tile.alpha_composite(moving,((128-width)//2,round(3*sin(angle))))
            else:
                tilt = 0 if key == 'sticker_yellow_cab' else 8*sin(angle)
                tile.alpha_composite(moving.rotate(tilt,Image.Resampling.BICUBIC),
                                     (round(9*sin(angle)),round(3*cos(angle))))
            yield tile
            continue
        frame = image.copy()
        if key in ('banner','bundle'):
            frame = street_scene(hero,train,(512,288),index/16).crop((0,31,512,159))
        draw = ImageDraw.Draw(frame)
        x = round(frame.width*(.18+.64*(.5-.5*cos(angle))))
        draw.line((x-6,8,x+6,8),fill=AMBER,width=2)
        yield frame


def write_collection(art, hero, train, sprites):
    previews = SHOP/'previews'
    blobs = previews/'collection-assets'
    blobs.mkdir(parents=True,exist_ok=True)

    def product(key, title, kind, price, image, sprite=None, **extra):
        ident = f'{ID}_{key}'
        w,h = image.size
        atlas = Image.new('RGBA',(w*4,h*4))
        for index, tile in enumerate(product_frames(key,image,hero,train,sprite)):
            atlas.paste(tile,((index%4)*w,(index//4)*h))
            if index == 0:
                tile.save(previews/f'{ident}.png',optimize=True)
        data = io.BytesIO()
        atlas.save(data,'PNG',optimize=True)
        payload = data.getvalue()
        if len(payload) > (1024*1024 if sprite is not None else 4*1024*1024):
            raise ValueError(f'{ident} exceeds the artwork budget')
        asset = hashlib.sha256(payload).hexdigest()
        (blobs/f'{asset}.png').write_bytes(payload)
        return dict(id=ident,name=f'{NAME} {title}',kind=kind,price=price,asset=asset,frames=16,fps=4,
                    description=f'{title} from the Night Service collection.',premium=True,collection=ID,theme=ID,**extra)

    items = [product(kind,title,kind,price,art[kind])
             for kind,title,price in zip(PRODUCTS,DECORATIONS,PRICES)]
    components = {kind:f'{ID}_{kind}' for kind in PRODUCTS}
    for title,sprite in zip(STICKERS,sprites):
        key = 'sticker_'+title.lower().replace(' ','_')
        item = product(key,title,'sticker',150,Image.new('RGBA',(128,128)),sprite)
        items.append(item)
        components[key] = item['id']
    items.append(product('bundle','Decoration Collection','bundle',950,art['banner'],components=components))
    catalog = SHOP/'catalog.json'
    existing = json.loads(catalog.read_text(encoding='utf-8'))
    updated = [item for item in existing if item.get('collection') != ID] + items
    catalog.write_text(json.dumps(updated,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def preview(hero, train, assets, art, sprites):
    board = Image.new('RGBA',(1120,754),(*INK,255))
    scene = street_scene(hero,train,(1120,630),.68)
    board.alpha_composite(scene,(0,-79))
    headline = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',35)
    label = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
    board.alpha_composite(assets['compass'].resize((398,82),Image.Resampling.LANCZOS),(354,23))
    board.alpha_composite(assets['window'].resize((257,231),Image.Resampling.LANCZOS),(26,152))
    draw = ImageDraw.Draw(board)
    draw.text((24,25),NAME.upper(),font=headline,fill=CREAM)
    draw.text((553,60),'W      NW      N      NE',font=label,fill=CREAM,anchor='mm')
    draw.polygon(((552,37),(546,31),(558,31)),fill=AMBER)
    draw.text((48,171),'Home',font=headline,fill=CREAM)
    for index, title in enumerate(('Inventory','Places','Camera')):
        y=231+40*index
        draw.ellipse((48,y+4,61,y+17),fill=(AMBER,BLUE,CREAM)[index])
        draw.text((76,y),title,font=label,fill=CREAM)
    board.alpha_composite(assets['dock'].resize((420,68),Image.Resampling.LANCZOS),(350,466))
    for index in range(6):
        x=380+index*62
        board.alpha_composite(assets['selected' if index==2 else 'button'].resize((48,48),Image.Resampling.LANCZOS),(x,476))
        preview_icon(draw,x+24,501,index,CREAM)
    board.alpha_composite(art['nametag'].resize((312,78),Image.Resampling.LANCZOS),(26,581))
    draw.text((182,620),'NIGHT SERVICE',font=label,fill=CREAM,anchor='mm')
    board.alpha_composite(art['border'].resize((116,116),Image.Resampling.LANCZOS),(357,561))
    for index,sprite in enumerate(sprites):
        board.alpha_composite(contain(sprite,(89,97),8),(500+index*99,570))
    board.convert('RGB').save(ROOT/'Night-Service-Preview.png',optimize=True)


def main():
    hero = rgba(MASTER/'street.png')
    steel = rgba(MASTER/'steel.png')
    sprites = cutouts()
    train = train_atlas()
    assets = {role:enamel(size,steel,role) for role,size in HUD_SIZES.items()}
    assets['wallpaper'] = cover(hero,(1536,864)).convert('RGB').quantize(colors=256,dither=Image.Dither.FLOYDSTEINBERG)
    assets['motion_art'] = signal_atlas(sprites[2])
    assets['scene_train'] = train
    write_theme(assets)
    decor = decoration_art(hero,train,steel)
    write_collection(decor,hero,train,sprites)
    preview(hero,train,assets,decor,sprites)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest-only', action='store_true', help='Repackage existing PNGs without regenerating artwork.')
    if parser.parse_args().manifest_only:
        write_manifest_and_archive(ROOT / ID)
    else:
        main()
