"""Compile/link actual viewer GLSL variants on headless Mesa; no live SL claim."""
from pathlib import Path
import ctypes as C,os,subprocess
os.environ['EGL_PLATFORM']='surfaceless';os.environ['LIBGL_ALWAYS_SOFTWARE']='1'
import sys
r=Path(sys.argv[1]).resolve();sh=r/'indra/newview/app_settings/shaders/class1'
e=C.CDLL('libEGL.so.1');g=C.CDLL('libGL.so.1')
def sig(lib,name,restype,args):
 f=getattr(lib,name);f.restype=restype;f.argtypes=args;return f
P=C.c_void_p;I=C.c_int;U=C.c_uint;F=C.c_float
get=sig(e,'eglGetDisplay',P,[P]);display=get(None)
assert sig(e,'eglInitialize',U,[P,C.POINTER(I),C.POINTER(I)])(display,None,None)
assert sig(e,'eglBindAPI',U,[U])(0x30A2)
attrs=(I*13)(0x3033,1,0x3040,8,0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3038)
config=P();n=I();assert sig(e,'eglChooseConfig',U,[P,C.POINTER(I),C.POINTER(P),I,C.POINTER(I)])(display,attrs,C.byref(config),1,C.byref(n)) and n.value
ctx=sig(e,'eglCreateContext',P,[P,P,P,C.POINTER(I)])(display,config,None,(I*7)(0x3098,4,0x30FB,1,0x30FD,1,0x3038));assert ctx
surf=sig(e,'eglCreatePbufferSurface',P,[P,P,C.POINTER(I)])(display,config,(I*5)(0x3057,32,0x3056,32,0x3038));assert surf
assert sig(e,'eglMakeCurrent',U,[P,P,P,P])(display,surf,surf,ctx)
getstr=sig(g,'glGetString',C.c_char_p,[U]);print('OpenGL test context:',getstr(0x1F02).decode())
create=sig(g,'glCreateShader',U,[U]);source=sig(g,'glShaderSource',None,[U,I,C.POINTER(C.c_char_p),C.POINTER(I)]);compile_=sig(g,'glCompileShader',None,[U]);shaderiv=sig(g,'glGetShaderiv',None,[U,U,C.POINTER(I)]);shaderlog=sig(g,'glGetShaderInfoLog',None,[U,I,C.POINTER(I),P]);newprogram=sig(g,'glCreateProgram',U,[]);attach=sig(g,'glAttachShader',None,[U,U]);link=sig(g,'glLinkProgram',None,[U]);programiv=sig(g,'glGetProgramiv',None,[U,U,C.POINTER(I)]);programlog=sig(g,'glGetProgramInfoLog',None,[U,I,C.POINTER(I),P])
def shader(kind,src):
 obj=create(kind);b=src.encode();source(obj,1,(C.c_char_p*1)(b),None);compile_(obj);ok=I();shaderiv(obj,0x8B81,C.byref(ok));buf=C.create_string_buffer(8000);shaderlog(obj,8000,None,buf);assert ok.value,buf.value.decode();return obj

def program(path):
 pre='#version 330 core\n#define GBUFFER_FLAG_HAS_PBR 0.67\n#define GET_GBUFFER_FLAG(data, flag) (abs(data-flag)<0.1)\n'
 v=shader(0x8B31,pre+(sh/'interface/glowcombineV.glsl').read_text())
 f=shader(0x8B30,pre+path.read_text());p=newprogram();attach(p,v);attach(p,f);link(p)
 ok=I();programiv(p,0x8B82,C.byref(ok));buf=C.create_string_buffer(8000);programlog(p,8000,None,buf)
 assert ok.value,buf.value.decode();return p
extract=program(sh/'interface/aurexaSparkleExtractF.glsl');combine=program(sh/'interface/glowcombineF.glsl')
use=sig(g,'glUseProgram',None,[U]);loc=sig(g,'glGetUniformLocation',I,[U,C.c_char_p]);u1=sig(g,'glUniform1f',None,[I,F]);ui=sig(g,'glUniform1i',None,[I,I])
gen=sig(g,'glGenVertexArrays',None,[I,C.POINTER(U)]);bind=sig(g,'glBindVertexArray',None,[U]);genbuf=sig(g,'glGenBuffers',None,[I,C.POINTER(U)]);bindbuf=sig(g,'glBindBuffer',None,[U,U]);bufdata=sig(g,'glBufferData',None,[U,C.c_ssize_t,P,U]);attrib=sig(g,'glGetAttribLocation',I,[U,C.c_char_p]);ena=sig(g,'glEnableVertexAttribArray',None,[U]);ptr=sig(g,'glVertexAttribPointer',None,[U,I,U,U,I,P]);draw=sig(g,'glDrawArrays',None,[U,I,I]);read=sig(g,'glReadPixels',None,[I,I,I,I,U,U,P]);viewport=sig(g,'glViewport',None,[I,I,I,I])
gentex=sig(g,'glGenTextures',None,[I,C.POINTER(U)]);bindtex=sig(g,'glBindTexture',None,[U,U]);active=sig(g,'glActiveTexture',None,[U]);teximage=sig(g,'glTexImage2D',None,[U,I,I,I,I,I,U,U,P]);texparam=sig(g,'glTexParameteri',None,[U,U,I])
vao=U();gen(1,C.byref(vao));bind(vao);vbo=U();genbuf(1,C.byref(vbo));bindbuf(0x8892,vbo);vertices=(F*9)(-1,-1,0,3,-1,0,-1,3,0);bufdata(0x8892,C.sizeof(vertices),vertices,0x88E4)
textures=[]
for i in range(5):
 t=U();gentex(1,C.byref(t));textures.append(t.value)
 active(0x84C0+i);bindtex(0x0DE1,t.value);texparam(0x0DE1,0x2801,0x2600);texparam(0x0DE1,0x2800,0x2600);texparam(0x0DE1,0x2802,0x812F);texparam(0x0DE1,0x2803,0x812F)
def texture(unit,data):
 active(0x84C0+unit);bindtex(0x0DE1,textures[unit]);array=(F*len(data))(*data);teximage(0x0DE1,0,0x8814,32,32,0,0x1908,0x1406,array)
def solid(c):return list(c)*1024
def start(p,samplers):
 use(p);viewport(0,0,32,32);position=attrib(p,b'position');ena(position);ptr(position,3,0x1406,0,0,None)
 for name,unit in samplers.items():ui(loc(p,name.encode()),unit)
def result():
 draw(4,0,3);out=(F*4096)();read(0,0,32,32,0x1908,0x1406,out);return list(out)
scene=solid((.1,.1,.1,0));center=4*(16*32+16);scene[center:center+3]=[1,1,1]
def seeds(material=(1,.05,0,0),flag=.67,depth=.5,only=True,flat=False):
 texture(0,solid((1,1,1,0)) if flat else scene);texture(1,solid(material));texture(2,solid((.5,.5,0,flag)));texture(3,solid((depth,0,0,0)))
 start(extract,{'diffuseRect':0,'specularRect':1,'normalMap':2,'depthMap':3});ui(loc(extract,b'aurexaMaterialsOnly'),int(only));u1(loc(extract,b'aurexaThreshold'),.8)
 return result()
seed=seeds();assert seed[center]>.7
assert max(seeds(material=(1,1,0,0)))<.001
assert max(seeds(depth=1))<.001
assert max(seeds(flat=True))<.001
assert seeds(material=(.5,.5,.5,.5),flag=0)[center]>.7
assert max(seeds(material=(0,0,0,0),flag=0))<.001
assert seeds(material=(0,0,0,0),flag=0,only=False)[center]>.7
texture(0,scene);texture(1,solid((0,0,0,0)));texture(4,seed)
start(combine,{'diffuseRect':0,'emissiveRect':1,'diffuseMap':4});u1(loc(combine,b'aurexaSparkleRadius'),6);u1(loc(combine,b'aurexaSparkleStrength'),0)
off=result();assert all(abs(a-b)<.005 for a,b in zip(off,scene))
u1(loc(combine,b'aurexaSparkleStrength'),.4);on=result()
assert on[center+4*3]>off[center+4*3]+.02
assert abs(on[4*(2*32+2)]-off[4*(2*32+2)])<.005
assert all(abs(on[i]-off[i])<.005 for i in range(3,4096,4))
print('PASS actual GLSL compile/link and rendering: shiny/PBR highlights, matte/sky/flat rejection, material-filter fallback, star rays, unchanged alpha, exact disabled bypass within framebuffer rounding')
# Compact diamond mode should preserve detail even when many glints overlap.
ui(loc(combine,b'aurexaDiamondGlints'),1);u1(loc(combine,b'aurexaDiamondFire'),1)
u1(loc(combine,b'aurexaSparkleRadius'),6);u1(loc(combine,b'aurexaSparkleStrength'),.4)
diamond=result()
assert abs(diamond[center+4*4]-off[center+4*4])<.005
assert all(diamond[i] <= off[i]+max(0,1-off[i])*.32+.005 for i in range(4096) if i%4!=3)
assert any(max(diamond[i:i+3])-min(diamond[i:i+3])>.01 for i in range(0,4096,4)), 'color fire missing'
texture(4,solid((1,1,1,0)));u1(loc(combine,b'aurexaSparkleStrength'),2)
dense=result()
assert all(dense[i] <= off[i]+max(0,1-off[i])*.32+.005 for i in range(4096) if i%4!=3)
assert all(abs(dense[i]-off[i])<.005 for i in range(3,4096,4))
u1(loc(combine,b'aurexaSparkleStrength'),0)
assert all(abs(a-b)<.005 for a,b in zip(result(),off))
print('PASS diamond mode: compact footprint, color separation, dense-highlight cap, alpha preservation and disabled identity')
ui(loc(combine,b'aurexaSparkleDebug'),1);u1(loc(combine,b'aurexaSparkleStrength'),0)
pattern=result();assert any(pattern[i]>.9 and pattern[i+2]>.9 for i in range(0,4096,4));assert any(pattern[i+1]>.9 and pattern[i+2]>.9 for i in range(0,4096,4))
ui(loc(combine,b'aurexaSparkleDebug'),2);ui(loc(combine,b'aurexaSparkleReady'),0)
failed=result();assert all(failed[i]>.99 and failed[i+1]<.01 and failed[i+2]<.01 for i in range(0,4096,4))
ui(loc(combine,b'aurexaSparkleReady'),1);mask=result();assert mask[center]<.01 and mask[center+1]>.9 and mask[center+2]>.9
ui(loc(combine,b'aurexaSparkleDebug'),0);assert all(abs(a-b)<.005 for a,b in zip(result(),off))
start(extract,{'diffuseRect':0,'specularRect':1,'normalMap':2,'depthMap':3});ui(loc(extract,b'aurexaSparkleDebug'),3)
raw=result();assert all(abs(raw[i]-scene[i])<.005 for i in range(center,center+3))
print('PASS diagnostic pattern, failure red, cyan mask, input scene and normal mode restoration')
