"""Native header harness + assets/gallery/contrast regressions (not a viewer build)."""
import unittest, tempfile, shutil, subprocess, os, sys, json, xml.etree.ElementTree as E
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from generate_premium_073 import STUB
R=Path(__file__).resolve().parents[1];UI=R/'source/indra/llui';T=R/'source/indra/newview/skins/default/textures'
KEYS=('cozy_breeze','dreem')
def build(folder):
 if os.name != 'nt':raise unittest.SkipTest('This standalone drawing fixture requires Windows MSVC tools.')
 p=Path(folder);(p/'stub.h').write_text(STUB)
 for name in ('llui.h','lluiimage.h','llrender2dutils.h'):(p/name).write_text('#include "stub.h"\n')
 for name in ('llaelocoastal.h','llaelomoonveil.h','llaurexarpstyle.h','llaurexamacos.h','llaurexapremium.h','llaurexaatelier.h'):shutil.copyfile(UI/name,p/name)
 (p/'test.cpp').write_text(r"""
#include "llaurexapremium.h"
#include <sstream>
#include <cassert>
int main(int argc,char**argv){
 assert(argc==4||argc==5);std::string s=argv[1];float t=std::stof(argv[2]);bool motion=std::string(argv[3])=="motion";
 assert(AurexaAtelier::supported(s));assert(AurexaPremium::light(s)==(s!="moonveil"&&s!="roleplay_survival"));
 if(argc==5){AeloCoastal::login(s,LLRect(0,420,640,0),t,motion,1.f);return 0;}
 using namespace AurexaPremium;
 panel(s,LLRect(12,404,628,12),1.f);frame(s,LLRect(12,404,628,12),t,motion,1.f,false,false);
 panel(s,LLRect(28,318,188,90),1.f,true);panel(s,LLRect(202,318,612,90),1.f,true);
 for(int i=0;i<3;++i){LLRect b(42,278-i*51,174,240-i*51);buttonSurface(s,b,1.f,i==0,false,0.f);buttonAccent(s,b,t,motion,1.f);}
 for(int i=0;i<3;++i){LLRect b(222+i*122,300,334+i*122,270);buttonSurface(s,b,1.f,i==1,false,0.f);buttonAccent(s,b,t,motion,1.f);}
 bubble(s,LLRect(224,245,582,193),t,true,motion,.65f);bubble(s,LLRect(252,181,592,131),t,false,motion,.65f);
 AurexaAtelier::draw(s,"Cradle",LLRect(120,84,526,18),1.f);
 for(int i=0;i<7;++i){LLRect b(136+i*54,72,182+i*54,26);buttonSurface(s,b,1.f,i==2,false,0.f,true);dockAccent(s,b,t,motion,i==2,1.f);}

}
""")
 exe=p/'test.exe'
 if shutil.which('g++'):subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(p),str(p/'test.cpp'),'-o',str(exe)],check=True,capture_output=True)
 else:
  vswhere=Path(os.environ.get('ProgramFiles(x86)','C:/Program Files (x86)'))/'Microsoft Visual Studio/Installer/vswhere.exe'
  vs=subprocess.check_output([str(vswhere),'-latest','-products','*','-requires','Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath'],text=True).strip()
  if not vs:raise RuntimeError('No C++ compiler available')
  vc=Path(vs)/'VC/Auxiliary/Build/vcvars64.bat'
  command=f'"{vc}" >nul && cl /nologo /std:c++17 /EHsc /W4 /WX /I"{p}" "{p / "test.cpp"}" /Fe:"{exe}" /Fo:"{p / "test.obj"}"'
  batch=p/'compile.cmd';batch.write_text('@echo off\ncall '+command+'\n')
  result=subprocess.run(['cmd.exe','/d','/c',str(batch)],capture_output=True,text=True)
  if result.returncode:raise RuntimeError(result.stdout+result.stderr)
 return exe
def sample(exe,key,t,motion):return subprocess.check_output([str(exe),key,str(t),'motion' if motion else 'still'],text=True)
def preview(records,path):
 im=Image.new('RGBA',(640,420),(224,229,233,255));d=ImageDraw.Draw(im)
 textures={e.get('name'):e.get('file_name') for e in E.parse(T/'textures.xml').getroot()}
 for line in records.splitlines():
  f=line.split();k=f[0];rgba=[float(x) for x in f[1:5]];color=tuple(round(max(0,min(1,v))*255) for v in rgba[:3])
  if k=='I':
   l,t,r,b=map(float,f[5:9]);u,vt,ur,vb=map(float,f[10:14])
   with Image.open(T/textures[f[9]]) as source:
    spr=source.convert('RGBA');w,h=spr.size
    spr=spr.crop((round(u*w),round((1-vt)*h),round(ur*w),round((1-vb)*h)))
    spr=spr.resize((max(1,round(r-l)),max(1,round(t-b))),Image.Resampling.LANCZOS)
    spr.putalpha(spr.getchannel('A').point(lambda v:round(v*max(0,min(1,rgba[3])))))
    im.alpha_composite(spr,(round(l),round(420-t)))
   continue
  coords=[float(x) for x in f[5:]]
  layer=Image.new('RGBA',im.size);d=ImageDraw.Draw(layer);color=color+(round(max(0,min(1,rgba[3]))*255),)
  # Render recorded native geometry; label/glyph samples are added separately.
  if k=='P':d.polygon([(coords[i],420-coords[i+1]) for i in (0,2,4)],fill=color)
  elif k=='L':d.line([(coords[0],420-coords[1]),(coords[2],420-coords[3])],fill=color,width=1)
  elif k in ('R','B'):d.rectangle((coords[0],420-coords[1],coords[2],420-coords[3]),fill=color if k=='R' else None,outline=color)
  im=Image.alpha_composite(im,layer)
 d=ImageDraw.Draw(im)
 key=path.stem.replace('_native','');ink=(39,65,53) if key=='cozy_breeze' else (82,49,85)
 def font(n):
  for name in ('C:/Windows/Fonts/segoeui.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
   if Path(name).exists():return ImageFont.truetype(name,n)
  return ImageFont.load_default(size=n)
 def text(x,y,value,n=12):d.text((x,y),value,font=font(n),fill=ink)
 text(33,32,'Cozy Breeze' if key=='cozy_breeze' else 'Dreem',21)
 text(34,62,'Ivory enamel / brass / sea glass' if key=='cozy_breeze' else 'White clouds / blush glass / pearl constellations',11)
 text(42,114,'WORKSPACE',10)
 for i,v in enumerate(('Conversations','Inventory','Aelo Studio')):text(54,151+i*51,v,11)
 for i,v in enumerate(('Nearby','Friends','Groups')):text(235+i*122,129,v,11)
 text(241,181,'Keno',11);text(241,202,'A calm place to make things.',12)
 text(268,245,'Aelo',11);text(268,266,'A completely different atmosphere.',11)
 for i in range(7):
  x=149+i*54;y=361
  if i==0:
   d.rounded_rectangle((x,y,x+18,y+13),radius=3,outline=ink,width=1);d.line((x+4,y+13,x+2,y+17,x+9,y+13),fill=ink)
  elif i==1:d.rectangle((x,y+3,x+18,y+16),outline=ink);d.line((x,y+3,x,y,x+7,y,x+10,y+3),fill=ink)
  elif i==2:d.ellipse((x+6,y,x+12,y+6),outline=ink);d.arc((x+1,y+7,x+17,y+24),180,360,fill=ink)
  elif i==3:d.polygon([(x+9,y),(x+18,y+9),(x+9,y+18),(x,y+9)],outline=ink)
  elif i==4:
   for a,b in ((0,5),(8,10),(16,2)):d.line((x+a,y,x+a,y+17),fill=ink);d.rectangle((x+a-1,y+b,x+a+1,y+b+3),fill=ink)
  elif i==5:d.ellipse((x,y,x+14,y+14),outline=ink);d.line((x+12,y+12,x+19,y+19),fill=ink)
  else:d.rectangle((x,y+2,x+18,y+16),outline=ink);d.ellipse((x+5,y+5,x+13,y+13),outline=ink)
 im.save(path)
class CoastalTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.tmp=tempfile.TemporaryDirectory();cls.exe=build(cls.tmp.name)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def test_motion_freezes_and_native_shapes_differ(self):
  output=R/'Premium-Previews';output.mkdir(exist_ok=True)
  signatures=[]
  for key in KEYS:
   a=sample(self.exe,key,0,False);b=sample(self.exe,key,10,False);self.assertEqual(a,b)
   self.assertNotEqual(sample(self.exe,key,1,True),sample(self.exe,key,4,True))
   self.assertLess(len(a.splitlines()),3500)
   signatures.append(tuple(' '.join(x.split()[5:]) for x in a.splitlines()))
   preview(a,output/(key+'_native.png'))
  self.assertNotEqual(*signatures)
 def test_texture_references_and_opaque_reading_surfaces(self):
  entries=E.parse(T/'textures.xml').getroot();names=[e.get('name') for e in entries if any(k in e.get('name','') for k in KEYS) or e.get('name','').startswith('AeloModern')]
  self.assertEqual(len(names),len(set(names)))
  for e in entries:
   if any(k in e.get('name','') for k in KEYS) or e.get('name','').startswith('AeloModern'):
    self.assertTrue((T/e.get('file_name')).is_file(),e.attrib)
  def lum(rgb):return sum((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4)*w for v,w in zip(rgb,(.2126,.7152,.0722)))
  for key in KEYS:
   for part in ('Surface','Card','Control'):
    with Image.open(T/f'aurexa/coastal/{key}/{part}.png') as im:
     rgba=im.getpixel((64,64));self.assertEqual(rgba[3],255)
     self.assertGreater((lum([v/255 for v in rgba[:3]])+.05)/(lum((.1,.1,.16))+.05),7)
 def test_login_motion_freezes(self):
  for key in KEYS:
   def draw(t,motion):return subprocess.check_output([str(self.exe),key,str(t),'motion' if motion else 'still','login'],text=True)
   self.assertEqual(draw(0,False),draw(10,False))
   self.assertNotEqual(draw(1,True),draw(4,True))
 def test_studio_children_fit_and_are_unique(self):
  root=E.parse(R/'source/indra/newview/skins/default/xui/en/floater_aurexa_theme.xml').getroot();gallery=root.find("panel[@name='premium_gallery']")
  names=[e.get('name') for e in gallery];self.assertEqual(len(names),len(set(names)))
  for e in gallery:
   self.assertLessEqual(int(e.get('left','0'))+int(e.get('width','0')),int(gallery.get('width')))
   self.assertLessEqual(int(e.get('top','0'))+int(e.get('height','0')),int(gallery.get('height')))
  self.assertEqual(sum(e.tag=='button' and e.get('name','').startswith('premium_') and e.get('name')!='premium_shop' for e in gallery.iter()),11)
 def test_ornamental_frames_leave_reading_center_transparent(self):
  masks=[]
  for key in KEYS:
   base=T/f'aurexa/coastal/{key}'
   records=[x.split() for x in sample(self.exe,key,0,False).splitlines() if x.startswith('I ')]
   entries={e.get('name'):e.get('file_name') for e in E.parse(T/'textures.xml').getroot()}
   frame_records=[f for f in records if f[9]==f'AeloCoastal_{key}_Frame']
   self.assertTrue(frame_records)
   u=min(float(f[10]) for f in frame_records);ur=max(float(f[12]) for f in frame_records)
   vb=min(float(f[13]) for f in frame_records);vt=max(float(f[11]) for f in frame_records)
   with Image.open(T/entries[f'AeloCoastal_{key}_Frame']) as atlas:
    w,h=atlas.size
    center=(round((u+(ur-u)*.3)*w),round((1-vt+(vt-vb)*.3)*h),round((u+(ur-u)*.7)*w),round((1-vt+(vt-vb)*.7)*h))
    # Quantized generated alpha may retain <1% noise. The native renderer also
    # omits these center patches entirely; verify the emitted reading area below.
    self.assertLessEqual(atlas.getchannel('A').crop(center).getextrema()[1],2)
    for patch in frame_records[:16]:
     pl,pt,pr,pb=map(float,patch[5:9])
     self.assertFalse(max(pl,60)<min(pr,580) and max(pb,60)<min(pt,360))
    f=next(f for f in records if f[9]==f'AeloCoastal_{key}_Tile')
    l,top,r,b=map(float,f[10:14]);tile=atlas.crop((round(l*w),round((1-top)*h),round(r*w),round((1-b)*h)))
    self.assertGreater(tile.getpixel((tile.width//2,tile.height//2))[3],250)
    masks.append(tile.getchannel('A').resize((128,128)).tobytes())
  self.assertNotEqual(*masks)
if __name__=='__main__':unittest.main()
