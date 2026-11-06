"""Render actual 0.74 C++ controls and atlas clips; illustrative labels, not viewer screenshots.
Dependencies: C++17 compiler, Pillow and CairoSVG. Does not modify original atlas PNGs.
"""
from generate_premium_073 import *
STYLES.update({
 'gothic_eclipse':('Gothic Eclipse','Sculpted silver • amethyst • crescent dock'),
 'crimson_court':('Crimson Court','Ruby velvet • rose metalwork • royal diadem'),
 'lofi_afterhours':('Lofi Afterhours','Warm walnut • vinyl keys • paper controls'),
 'sakura_daydream':('Sakura Daydream','Blush lacquer • rose gold • flowering branches'),
 'velvet_senpai':('Velvet Senpai','Lilac satin • pearl ribbons • rose quartz'),
 'static_hearts':('Static Hearts','Torn tape • ink • silver studs • lime stitching'),
 'seaside_reverie':('Seaside Reverie','Pearl shells • sea glass • flowing waves'),
 'mecha_pulse':('Mecha Pulse','Titanium armor • cyan energy • cockpit controls')})
OUT=R/'Atelier-Previews'
def main():
 OUT.mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory() as tmp:
  exe=build(tmp);cards=[]
  for style in STYLES:
   frames=[]
   for i in range(8):
    im=render(exe,style,'scene',i*.5);bg=Image.new('RGBA',im.size,'#0b1018');bg.alpha_composite(im);frames.append(label(bg.convert('RGB'),style))
   frames[0].save(OUT/f'{style}.png');frames[0].save(OUT/f'{style}.gif',save_all=True,append_images=frames[1:],duration=500,loop=0);cards.append(frames[0])
   # UI thumbnails use rendered components, not resized entire-window screenshots.
   thumb=Image.new('RGB',(512,160),frames[0].getpixel((20,90)));d=ImageDraw.Draw(thumb);ink='#20232d' if style in ['macos','sakura_daydream','seaside_reverie'] else '#f8f4fc'
   d.text((18,10),STYLES[style][0],font=font(19,True),fill=ink)
   thumb.paste(frames[0].crop((214,105,585,145)),(12,44));thumb.paste(frames[0].crop((118,320,528,394)),(12,84))
   if style!='macos':
    thumb.save(R/'Decoration-Shop/previews'/f'{style}_theme.png')
    for i in range(12):thumb.save(T/'aurexa/premium'/style/f'theme_{i}.png')
   thumb.resize((488,148),Image.Resampling.LANCZOS).save(T/'aurexa/login70'/f'{style}_Studio.png')
   if style=='macos':
    for suffix in ['', '_selected']:
     target=T/entries['AurexaThemeCard_macos'+suffix].get('file_name');size=Image.open(target).size;thumb.resize(size,Image.Resampling.LANCZOS).save(target)
   print('Rendered',style,flush=True)
  sheet=Image.new('RGB',(1944,1340),'#0b1018');d=ImageDraw.Draw(sheet);d.text((18,12),'AELO 0.74 / ILLUSTRATED THEME COMPONENTS',font=font(23,True),fill='white');d.text((18,44),'Production drawing-code previews with illustrative labels — not in-world screenshots',font=font(14),fill='#b4c4dc')
  for i,im in enumerate(cards):sheet.paste(im,(8+(i%3)*644,80+(i//3)*418))
  sheet.save(OUT/'Aurexa_074_Overview.png')
  html='<!doctype html><meta charset="utf-8"><title>Aelo 0.74 themes</title><style>body{background:#0b1018;color:#edf1f7;font:16px system-ui;max-width:1340px;margin:32px auto;padding:0 16px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:24px}img{width:100%}p{color:#b4c0d0}</style><h1>Aelo illustrated themes</h1><p>Rendered from the production C++ controls and their actual artwork. Sample labels and icons are illustrative. These are component previews, not running-viewer screenshots.</p><main>'
  for style,v in STYLES.items():html+=f'<article><h2>{v[0]}</h2><picture><source media="(prefers-reduced-motion: reduce)" srcset="{style}.png"><img src="{style}.gif" alt="{v[1]}"></picture><p>{v[1]}</p></article>'
  (OUT/'index.html').write_text(html+'</main>')
if __name__=='__main__':main()
