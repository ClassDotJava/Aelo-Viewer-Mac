"""Author the Kitty Hotline theme ZIP and matching decoration artwork from its original master."""
import argparse
import hashlib
import io
import json
from math import cos, pi, sin
from pathlib import Path
import zipfile

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent
MASTER = ROOT / 'Kitty-Hotline-Masters' / 'hero.png'
RESOURCE = ROOT.parents[1] / 'source/indra/newview/skins/default/textures/aurexa/kitty_hotline'
ID = 'kitty_hotline'
NAME = 'Kitty Hotline'
BASE = (34, 11, 25)
RAISED = (66, 22, 48)
EDGE = (212, 113, 161)
INK = (255, 239, 247)
ACCENT = (255, 112, 175)


def png(image):
    out = io.BytesIO()
    image.save(out, 'PNG', optimize=True)
    return out.getvalue()


def fit(image, size, center=(.5, .5)):
    return ImageOps.fit(image, size, Image.Resampling.LANCZOS, centering=center).convert('RGBA')


def paint(size, radius, high, low):
    w, h = size
    out = Image.new('RGBA', size)
    draw = ImageDraw.Draw(out)
    for y in range(h):
        t = y / max(1, h - 1)
        ink = tuple(round(a * (1-t) + b*t) for a,b in zip(high, low))
        draw.line((0,y,w-1,y), fill=ink)
    mask = Image.new('L', size)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1), radius, fill=255)
    out.putalpha(mask)
    return out


def paw(draw, x, y, size, color):
    draw.ellipse((x-size*.31,y-size*.10,x+size*.31,y+size*.42), fill=color)
    for dx, dy in [(-.39,-.18),(-.14,-.36),(.14,-.36),(.39,-.18)]:
        a, b = x+dx*size, y+dy*size
        draw.ellipse((a-size*.11,b-size*.14,a+size*.11,b+size*.14), fill=color)


def heart(draw, x, y, size, color):
    r = size*.25
    for a in (x-r*.82,x+r*.82):
        draw.ellipse((a-r,y-r*1.4,a+r,y+r*.7), fill=color)
    draw.polygon(((x-r*1.75,y),(x+r*1.75,y),(x,y+size*.46)),fill=color)


def glint(draw, x, y, size, color):
    draw.polygon([(x-size,y),(x-size*.18,y-size*.20),(x,y-size),
                  (x+size*.18,y-size*.20),(x+size,y),(x+size*.17,y+size*.19),
                  (x,y+size),(x-size*.18,y+size*.19)], fill=color)


def chrome(size, role='button', transparent=False):
    w,h=size
    thin=role=='chat'
    r=min(26 if role in ('compass','dock','window') else 16,h//3,w//6)
    if thin: r=7
    high={'hover': (128,39,79), 'selected': (151,37,83), 'compass': (75,29,58)}.get(role,(77,29,59))
    if transparent:
        image=Image.new('RGBA',size)
    else:
        image=paint(size,r,high,BASE)
    d=ImageDraw.Draw(image)
    stroke=2 if thin else 3
    d.rounded_rectangle((stroke,stroke,w-1-stroke,h-1-stroke), r, outline=(219,124,177), width=stroke)
    d.rounded_rectangle((stroke+3,stroke+3,w-4-stroke,h-4-stroke),max(1,r-3),
                        outline=(103,49,81,220),width=1)
    if not thin:
        length=min(w//3,28)
        for left, right in ((r,r+length),(w-r-length,w-r)):
            d.line((left,3,right,3),fill=(255,222,231),width=2)
        if h>=54:
            for x in (r+4,w-r-5):
                d.rounded_rectangle((x-3,h-15,x+3,h-10), 2, fill=(180,89,137))
    if role=='compass':
        d.rounded_rectangle((14,14,w-15,h-15),22,outline=(132,77,109),width=3)
        for side in (1,-1):
            for i in range(3):
                x=(32+16*i) if side==1 else w-33-16*i
                paw(d,x,32+i*9,13,(247,140,192,230))
        d.rounded_rectangle((w*.40,h-8,w*.60,h-5),2,fill=(242,197,220))
    if role=='dock' and w>250:
        for x in (w*.44,w*.56):
            d.rounded_rectangle((x-14,h-9,x+14,h-5),2,fill=(235,182,206))
    return image


def motion():
    image=Image.new('RGBA',(512,512))
    for i in range(16):
        phase=i*2*pi/16
        tile=Image.new('RGBA',(128,128))
        d=ImageDraw.Draw(tile)
        size=50+7*sin(phase)
        paw(d,65,69+4*sin(phase),size,(255,125,185,234))
        paw(d,64,65+4*sin(phase),size*.87,(255,220,237,255))
        glint(d,25,28,6+3*cos(phase),(255,247,244,230))
        glint(d,101,43,8-3*cos(phase),(255,187,215,220))
        image.alpha_composite(tile,(128*(i%4),128*(i//4)))
    return image


def key_frames():
    """Render the complete key, including chrome, the glass reflection and heart LED."""
    # Draw at twice the atlas cell resolution for clean edges at small UI sizes.
    scale = 2
    canvas = (128 * scale,) * 2
    rgba = lambda color, opacity=255: (*color, opacity)
    def coords(points):
        return [(round(x * scale), round(y * scale)) for x, y in points]

    def rect(*bounds):
        return tuple(round(value * scale) for value in bounds)

    shell = Image.new('L', canvas)
    silhouette = ImageDraw.Draw(shell)
    silhouette.rounded_rectangle(rect(5, 24, 123, 121), radius=26 * scale, fill=255)
    silhouette.polygon(coords([(10, 47), (13, 15), (20, 8), (26, 9), (49, 27),
                               (79, 27), (102, 9), (108, 8), (115, 15), (118, 47)]), fill=255)
    shell = shell.filter(ImageFilter.GaussianBlur(1.3 * scale)).point(lambda a: 255 if a > 127 else 0)
    levels = [shell]
    for distance in (3, 7):
        levels.append(shell.filter(ImageFilter.MinFilter(2 * distance * scale + 1)))
    window = Image.new('L', canvas)
    ImageDraw.Draw(window).rounded_rectangle(rect(18, 32, 110, 105), radius=20 * scale, fill=255)

    def gradient(stops, mask):
        image = Image.new('RGBA', canvas)
        draw = ImageDraw.Draw(image)
        for (first, a), (last, b) in zip(stops, stops[1:]):
            for y in range(first * scale, last * scale + 1):
                weight = (y / scale - first) / (last - first)
                color = tuple(round(x + (z - x) * weight) for x, z in zip(a, b))
                draw.line((0, y, canvas[0]-1, y), fill=color)
        image.putalpha(mask)
        return image

    chrome_shell = gradient([(0, (255, 224, 241)), (29, (207, 149, 176)), (52, (255, 242, 249)),
                             (82, (130, 69, 104)), (107, (247, 196, 217)), (127, (83, 35, 64))], levels[0])
    gasket = Image.new('RGBA', canvas, (53, 13, 37))
    gasket.putalpha(levels[1])
    bases = []
    for backlit in (False, True):
        shell_face = gradient([(0, (255, 126, 178)), (38, (177, 45, 113)), (83, (77, 13, 61)),
                               (112, (235, 77, 148) if backlit else (158, 42, 104)), (127, (99, 21, 64))], levels[2])
        glass_face = gradient([(0, (120, 35, 83)), (34, (138, 48, 103) if backlit else (91, 37, 76)),
                               (65, (84, 21, 69) if backlit else (57, 20, 52)), (97, (47, 10, 36)),
                               (127, (26, 7, 21))], window)
        base = chrome_shell.copy()
        for layer in (gasket, shell_face, glass_face):
            base.alpha_composite(layer)
        draw = ImageDraw.Draw(base)
        draw.rounded_rectangle(rect(17, 31, 111, 105), radius=21 * scale,
                               outline=(255, 156, 205) if backlit else (218, 106, 165), width=2 * scale)
        for x in (34, 94):
            draw.rounded_rectangle(rect(x-9, 109, x+9, 113), radius=2 * scale, fill=(111, 45, 82))
            draw.line(coords([(x-6, 110), (x+6, 110)]), fill=(225, 177, 202), width=scale)
        bases.append(base)

    for backlit, base in enumerate(bases):
        for frame in range(32):
            p = frame / 32
            blink = .24 + .76 * (.5 - .5 * cos(p * 2 * pi)) ** 1.6
            sheet = Image.new('RGBA', canvas)
            wash = Image.new('L', canvas)
            wash_draw = ImageDraw.Draw(wash)
            # The reflection crosses the whole face, rolling off before it wraps.
            sweep = -32 + 192 * p
            for step in range(-26, 27):
                strength = (.5 + .5 * cos(pi * step / 27)) ** 2
                x = sweep + step / 2
                wash_draw.line(coords([(x + 22, 0), (x - 34, 128)]),
                               fill=round(156 * strength), width=scale)
            reflection = Image.new('RGBA', canvas, (255, 206, 245))
            reflection.putalpha(ImageChops.multiply(wash, levels[2]))
            sheet.alpha_composite(reflection)
            draw = ImageDraw.Draw(sheet)
            color = rgba((255, 130, 192), round(96 + 132 * blink))
            draw.polygon(coords([(18, 30), (20, 16), (33, 27)]), fill=color)
            draw.polygon(coords([(110, 30), (108, 16), (95, 27)]), fill=color)
            for x, y, shift in ((27, 43, .2), (102, 89, .66)):
                shine = (.5 + .5 * cos((p + shift) * 2 * pi)) ** 4
                if shine > .04:
                    glint(draw, x * scale, y * scale, (2 + 5 * shine) * scale,
                          rgba((255, 235, 246), round(230 * shine)))
            halo = Image.new('RGBA', canvas)
            ImageDraw.Draw(halo).ellipse(rect(51, 96, 77, 121), fill=rgba((255, 36, 131), round(92 * blink)))
            sheet.alpha_composite(halo.filter(ImageFilter.GaussianBlur(4 * scale)))
            draw = ImageDraw.Draw(sheet)
            heart(draw, 64 * scale, 107 * scale, (12 + 3 * blink) * scale,
                  rgba((255, 115 if backlit else 84, 174), round(160 + 95 * blink)))
            heart(draw, 63 * scale, 106 * scale, (7 + 2 * blink) * scale,
                  rgba((255, 237, 247), round(55 + 170 * blink)))
            cell = base.copy()
            cell.alpha_composite(sheet)
            yield cell.resize((128, 128), Image.Resampling.LANCZOS)


def dock_art(hero):
    frames = list(key_frames())
    atlas = Image.new('RGBA', (1024, 1024))
    for index, frame in enumerate(frames):
        atlas.paste(frame, (index % 8 * 128, index // 8 * 128))
    RESOURCE.mkdir(parents=True, exist_ok=True)
    (RESOURCE/'dock-keys.png').write_bytes(png(atlas))

    # Show the same frames the viewer samples, with representative tool icons.
    background = fit(hero, (720, 250), (.66, .57))
    board = Image.blend(background, Image.new('RGBA', background.size, (33, 9, 24)), .48)
    backplate = chrome((500, 94), 'dock')
    icons = [
        [[(13,19),(13,37),(22,37),(29,44),(29,37),(48,37),(48,19),(13,19)]],
        [[(28,17),(34,17),(37,20),(37,32),(34,35),(28,35),(25,32),(25,20),(28,17)],
         [(21,30),(21,34),(25,40),(37,40),(41,34),(41,30)],[(31,40),(31,47)]],
        [[(14,24),(26,24),(29,28),(48,28),(48,44),(14,44),(14,24)]],
        [[(15,25),(21,25),(25,20),(37,20),(41,25),(47,25),(47,43),(15,43),(15,25)],
         [(36,34),(33,38),(28,38),(25,34),(28,30),(33,30),(36,34)]],
        [[(25,17),(20,19),(17,24),(17,29),(20,34),(25,36),(31,35),(36,30),(36,24),(32,19),(25,17)],
         [(34,33),(45,44)]],
        [[(17,21),(27,17),(37,21),(46,17),(46,40),(37,44),(27,40),(17,44),(17,21)],
         [(27,17),(27,40)],[(37,21),(37,44)]],
    ]
    previews = []
    for tick in range(32):
        image = board.copy()
        image.alpha_composite(backplate, (110, 112))
        for index, glyph in enumerate(icons):
            x, y = 133 + index * 76, 119
            frame = (tick + 3 * index) % 32 + (32 if index == 2 else 0)
            image.alpha_composite(frames[frame].resize((74, 74), Image.Resampling.LANCZOS), (x, y))
            draw = ImageDraw.Draw(image)
            for stroke in glyph:
                draw.line([(x+round(px*74/62), y+round(py*74/62)) for px,py in stroke],
                          fill=INK, width=2, joint='curve')
        previews.append(image.convert('RGB'))
    previews[0].save(ROOT/'Kitty-Hotline-Dock.gif', save_all=True, append_images=previews[1:], duration=60, loop=0)


def build_theme(hero):
    specs=dict(dock=((384,96),[26,25,26,25],(180,2400)),
               button=((128,72),[12,12,12,12],(65,2400)),
               hover=((128,72),[12,12,12,12],(65,2400)),
               selected=((128,72),[12,12,12,12],(65,2400)),
               drawer=((320,236),[28,28,28,28],(50,2400)),
               status=((128,96),[22,21,22,21],(60,2400)),
               window=((512,320),[36,32,36,32],(25,2400)),
               chat=((192,80),[10,10,10,10],(30,2400)))
    assets={role:chrome(size,role) for role,(size,_,_) in specs.items()}
    assets.update(compass=chrome((1024,192),'compass'),wallpaper=fit(hero,(1536,864)),motion_art=motion())
    manifest=dict(schema=1,id=ID,name=NAME,
        palette=dict(surface=BASE,raised=RAISED,text=INK,edge=EDGE,accent=ACCENT),
        layout=dict(align='center',compass_align='center',gap=7,inset=16,radius=17,
            button_shape='round',dock_shape='capsule',arc=5,split=0),
        compass=dict(width=121,track='dots',curved=True,
            roof=[18,9,4,3,3,3,3,3,4,9,18],floor=[83,94,98,98,99,100,99,98,98,94,83]),
        motion=dict(style='glint',period=7),
        artwork={role:role+'.png' for role in assets},
        quality=dict(source_dpi=192,icon_slot=[24,24],chat_inset=10,
            frames={role:dict(margins=margins,tier=2,min_aspect=ratios[0],max_aspect=ratios[1])
                    for role,(_,margins,ratios) in specs.items()},
            decorations=dict(compass=dict(anchor='top',size=[512,96],tier=2),
                wallpaper=dict(anchor='center',size=[768,432],tier=2),
                motion_art=dict(anchor='bottom_right',size=[64,64],tier=2))))
    pack=ROOT / (NAME.replace(' ','-')+'.zip')
    with zipfile.ZipFile(pack,'w',zipfile.ZIP_DEFLATED) as out:
        out.writestr(f'{ID}/theme.json',json.dumps(manifest,indent=2)+'\n')
        for role,image in assets.items():
            out.writestr(f'{ID}/{role}.png',png(image))
    RESOURCE.mkdir(parents=True,exist_ok=True)
    (RESOURCE/'login.png').write_bytes(png(assets['wallpaper']))
    (RESOURCE/'motion-art.png').write_bytes(png(assets['motion_art']))
    return manifest, assets


def decorations(hero):
    # Deliver stock decoration atlas format and standalone GIFs. The theme ZIP
    # stays independent and contains only runtime HUD artwork.
    products = [
        ('banner','Missed Call',150,(512,128),'image'),
        ('border','Jelly Hinge',125,(256,256),'outline'),
        ('card','Pink Line',200,(256,384),'image'),
        ('frame','Chrome Shell',125,(224,320),'outline'),
        ('nametag','Caller ID',125,(512,128),'name'),
        ('chat','Inbox',250,(384,80),'plate'),
        ('font_effect','Berry Ink',100,(256,96),'plate'),
        ('text_effect','Glitter Signal',150,(256,96),'plate'),
        ('sticker','Miss Kitty',150,(128,128),'kitten'),
        ('sticker','Cherry Charm',150,(128,128),'heart'),
        ('sticker','Pink Signal',150,(128,128),'paw'),
        ('sticker','Star Page',150,(128,128),'star'),
        ('sticker','Flip Phone',150,(128,128),'phone'),
        ('sticker','Love Note',150,(128,128),'note'),
    ]
    records=[]
    posters, blobs = {}, {}
    with zipfile.ZipFile(ROOT/'Kitty-Hotline-Decorations.zip','w',zipfile.ZIP_DEFLATED) as out:
        for kind,title,price,size,style in products:
            key = 'sticker_' + title.lower().replace(' ','_') if kind == 'sticker' else kind
            ident=f'{ID}_{key}'
            w,h=size
            image=Image.new('RGBA',size)
            if style in ('image','name'):
                if style == 'name':
                    crop=hero.crop((hero.width*.48,hero.height*.44,hero.width*.83,hero.height*.82))
                    image=chrome(size,'button')
                    thumb=fit(crop,(w//4,h-16),(.53,.5))
                    thumb.putalpha(paint(thumb.size,15,(255,255,255),(255,255,255)).getchannel('A'))
                    image.alpha_composite(thumb,(w-thumb.width-8,8))
                else:
                    image=fit(hero,size,(.75,.46))
                    image=Image.blend(image,Image.new('RGBA',size,(35,6,24)),.23)
                    image.putalpha(paint(size,min(25,h//4),(255,255,255),(255,255,255)).getchannel('A'))
            if style in ('image','outline'):
                image.alpha_composite(chrome(size,'window',transparent=True))
            if style=='plate':
                image=chrome(size,'chat' if kind=='chat' else 'button')
                d=ImageDraw.Draw(image)
                if kind=='font_effect':
                    heart(d,20,h/2,21,(243,87,143))
                elif kind=='text_effect':
                    for px in (18,36,w-22):
                        glint(d,px,h/2,7,(251,170,214))
            tiles=[]
            for i in range(12):
                phase=i*2*pi/12
                tile=image.copy()
                draw=ImageDraw.Draw(tile)
                if style=='kitten':
                    crop=hero.crop((hero.width*.49,hero.height*.46,hero.width*.77,hero.height*.76))
                    icon=fit(crop,(90,90),(.51,.48))
                    mask=Image.new('L',(90,90))
                    ImageDraw.Draw(mask).ellipse((0,0,89,89),fill=255)
                    icon.putalpha(mask)
                    tile.alpha_composite(icon,(19,14+round(5*sin(phase))))
                elif style=='heart':
                    heart(draw,64,65+6*sin(phase),85+6*cos(phase),(240,68,123,253))
                    heart(draw,60,62+6*sin(phase),59,(255,145,183,254))
                elif style=='paw':
                    paw(draw,64,65+6*sin(phase),85+6*cos(phase),(251,90,158,255))
                    paw(draw,64,62+6*sin(phase),68,(255,202,225,255))
                elif style=='star':
                    glint(draw,62,63,31+5*sin(phase),(249,188,219))
                    glint(draw,62,63,21+4*sin(phase),(255,239,246))
                elif style=='phone':
                    y0=20+4*sin(phase)
                    draw.rounded_rectangle((33,y0,93,y0+81),16,fill=(209,62,120),outline=(255,220,238),width=3)
                    draw.rounded_rectangle((40,y0+8,86,y0+36),9,fill=(255,163,205))
                    draw.rounded_rectangle((42,y0+39,85,y0+45),2,fill=(228,207,218))
                    heart(draw,64,y0+62,27,(255,218,231))
                elif style=='note':
                    lift=5*sin(phase)
                    draw.rounded_rectangle((20,37+lift,107,90+lift),10,fill=(255,204,228),outline=(242,117,171),width=3)
                    draw.line(((22,43+lift),(64,72+lift),(105,43+lift)),fill=(179,49,109),width=3)
                    heart(draw,64,69+lift,28,(231,67,129))
                x=(w*.72+.09*w*cos(phase)) if kind!='sticker' else 95+6*sin(phase)
                y=(11 if h>120 else 8) if kind!='sticker' else 31
                glint(draw,x,y,3+3*(.5+.5*sin(phase)),(255,237,244,243))
                tiles.append(tile)
            atlas=Image.new('RGBA',(w*4,h*4))
            for n,tile in enumerate(tiles + tiles[:1] * 4):
                atlas.paste(tile,(n%4*w,n//4*h))
            blob=png(atlas)
            digest=hashlib.sha256(blob).hexdigest()
            path=f'atlases/{digest}.png'
            if path not in out.namelist():
                out.writestr(path,blob)
            gif=io.BytesIO()
            # Use disposal=2 and an explicit transparent entry on each frame.
            indexed=[]
            for tile in tiles:
                rgb=tile.convert('RGB').quantize(colors=255,method=Image.Quantize.MEDIANCUT)
                rgb.paste(255,mask=tile.getchannel('A').point(lambda a: 255 if a<98 else 0))
                indexed.append(rgb)
            indexed[0].save(gif,format='GIF',save_all=True,append_images=indexed[1:],
                            duration=100,loop=0,disposal=2,transparency=255,optimize=False)
            out.writestr(f'gifs/{ident}.gif',gif.getvalue())
            posters[ident]=png(tiles[0])
            blobs[digest]=blob
            out.writestr(f'previews/{ident}.png',posters[ident])
            records.append(dict(id=ident,name=f'{NAME} {title}',kind=kind,price=price,
                premium=True,collection=ID,theme=ID,asset=digest,file=path,frames=12,
                fps=10,description=f'Animated {title} artwork from the {NAME} collection.'))
        banner=next(item for item in records if item['kind']=='banner')
        bundle=dict(banner,id=f'{ID}_bundle',kind='bundle',name=f'{NAME} Decoration Collection',
                    price=950,description='Eight animated decorations and six profile stickers.',
                    components={item['id'].removeprefix(ID+'_'):item['id'] for item in records})
        records.append(bundle)
        posters[bundle['id']]=posters[banner['id']]
        out.writestr('catalog.json',json.dumps(records,indent=2)+'\n')
    return records,posters,blobs


def install_shop(records,posters,blobs):
    # Both folders are used as deployment roots. Preserve every other listing.
    shop=ROOT.parents[1]/'Decoration-Shop'
    for target in (shop,shop/'Decoration-Shop'):
        catalog=target/'catalog.json'
        items=json.loads(catalog.read_text(encoding='utf-8'))
        items=[item for item in items if item.get('collection')!=ID]+records
        catalog.write_text(json.dumps(items,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        for digest,blob in blobs.items():
            (target/'previews'/'collection-assets'/f'{digest}.png').write_bytes(blob)
        for key,poster in posters.items():
            (target/'previews'/f'{key}.png').write_bytes(poster)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dock-only', action='store_true')
    parser.add_argument('--install-shop', action='store_true')
    options = parser.parse_args()
    with Image.open(MASTER) as source:
        hero=source.convert('RGB')
    dock_art(hero)
    if options.dock_only:
        return
    manifest,assets=build_theme(hero)
    records,posters,blobs=decorations(hero)
    if options.install_shop:
        install_shop(records,posters,blobs)
    import sys
    sys.path.insert(0,str(ROOT.parents[1]/'Decoration-Shop'))
    from hud_packs import preview
    art={manifest['artwork'][role]:image for role,image in assets.items()}
    (ROOT/'Kitty-Hotline-Preview.png').write_bytes(preview(manifest,art))


if __name__=='__main__':
    main()
