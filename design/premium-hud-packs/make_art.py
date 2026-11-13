"""Draw the original transparent trim textures for the three Orbit examples."""
import math
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parent
SCALE = 3
SIZES = {
    "dock": (320, 94), "button": (112, 96), "hover": (112, 96),
    "selected": (112, 96), "compass": (320, 100), "drawer": (290, 174), "status": (112, 96),
}


def art(theme, role, w, h):
    image = Image.new("RGBA", (w * SCALE, h * SCALE))
    pen = ImageDraw.Draw(image)
    boost = 1.0 if role == "selected" else .82 if role == "hover" else .64
    detail = role in ("dock", "compass", "drawer")

    def rgba(color, alpha):
        return (*color, int(min(255, alpha * boost)))

    def line(points, color, alpha=178, width=1):
        pen.line([(round(x * SCALE), round(y * SCALE)) for x, y in points],
                 fill=rgba(color, alpha), width=max(1, round(width * SCALE)), joint="curve")

    def polygon(points, color, alpha=178):
        pen.polygon([(round(x * SCALE), round(y * SCALE)) for x, y in points], fill=rgba(color, alpha))

    def dot(x, y, r, color, alpha=178):
        pen.ellipse(tuple(round(v * SCALE) for v in (x-r, y-r, x+r, y+r)), fill=rgba(color, alpha))

    def jewel(x, y, r, light, dark):
        polygon([(x-r,y), (x,y-r*1.4), (x+r,y), (x,y+r*1.4)], dark, 205)
        polygon([(x-r,y), (x,y-r*1.4), (x+1,y+.2)], light, 242)
        polygon([(x-1,y+.2), (x+r,y), (x,y+r*1.4)], light, 115)

    if theme == "chromaforge":
        steel, cyan, pearl = (142,155,193), (140,242,255), (240,249,255)
        for i in range(3):
            y = h * (.12 + i*.025)
            line([(w*.14, y+3), (w*.18,y), (w*.35,y), (w*.39,y+3),
                  (w*.61,y+3), (w*.65,y), (w*.82,y), (w*.86,y+3)], steel, 130-i*22)
        for flip in (False, True):
            x = lambda n: w-n if flip else n
            polygon([(x(w*.10),h*.24),(x(w*.15),h*.20),(x(w*.20),h*.20),
                     (x(w*.19),h*.24),(x(w*.14),h*.24)], pearl, 165)
            line([(x(w*.12),h*.43),(x(w*.11),h*.53),(x(w*.11),h*.62),(x(w*.17),h*.78),
                  (x(w*.21),h*.78)], steel, 177)
        if detail:
            for i in range(7):
                x = w*.17 + i*w*.11
                line([(x,h*.88),(x+w*.036,h*.88)], cyan, 175 if i in (0, 6) else 70, 1.4)
        else:
            line([(w*.39,h*.86),(w*.61,h*.86)], cyan, 155, 1.8)
    elif theme == "lumen_grove":
        pale, orchid, plum = (255,181,237), (197,149,255), (92,58,137)
        for flip in (False, True):
            x = lambda n: w-n if flip else n
            vine = [(x(w*(.11 + .16*t)), h*(.56 + .23*math.sin(t*1.4))) for t in (i/14 for i in range(15))]
            line(vine, orchid, 162, 1.35)
            for i in range(3):
                sx, sy = vine[2 + i * 4]
                polygon([(sx,sy),(x((w-sx if flip else sx)+w*.023),sy-h*.11),
                         (x((w-sx if flip else sx)+w*.035),sy-h*.084)], orchid, 128)
            jewel(x(w*.17), h*.30, w*.018 if detail else 4, pale, plum)
            dot(x(w*.21),h*.38,1.3,pale,194)
        jewel(w*.5, h*.10, 5.4 if detail else 3.3, pale, plum)
        for i in range(4):
            dot(w*(.35+i*.10),h*.87,1.25,orchid,146)
    else:
        copper, gold, red = (203,106,64), (255,197,123), (117,54,43)
        for flip in (False, True):
            x = lambda n: w-n if flip else n
            for i in range(3):
                d = i*.019
                line([(x(w*(.085+d)),h*.55),(x(w*(.12+d)),h*.31),
                      (x(w*(.17+d)),h*.22),(x(w*(.25+d)),h*.22)], copper, 195-i*32, 1.1)
            for i in range(3):
                sx, sy = x(w*(.16+i*.04)), h*.77
                polygon([(sx-2,sy+2),(sx+2,sy+2),(sx+5,sy-2),(sx+1,sy-2)], gold, 130+i*20)
        line([(w*.28,h*.87),(w*.47,h*.87),(w*.50,h*.82),
              (w*.53,h*.87),(w*.72,h*.87)], gold, 163, 1.2)
        if detail:
            for i in range(5):
                sx = w*(.33+i*.085)
                line([(sx,h*.12),(sx+w*.036,h*.12)], red, 186, 1.9)
        else:
            jewel(w*.5, h*.145, 4, gold, red)
    return image


def main():
    for theme in ("chromaforge", "lumen_grove", "sunstone_relay"):
        for role, (width, height) in SIZES.items():
            img = art(theme, role, width, height)
            img = img.resize((width * 2, height * 2), Image.Resampling.LANCZOS)
            img.save(ROOT / theme / (role + ".png"), optimize=True)


if __name__ == "__main__":
    main()
