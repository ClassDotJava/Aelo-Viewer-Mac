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

pre = """#version 330 core
#define GBUFFER_FLAG_SKIP_ATMOS 0.0
#define GBUFFER_FLAG_AUREXA_GEM 0.17
#define GBUFFER_FLAG_HAS_ATMOS 0.34
#define GBUFFER_FLAG_HAS_PBR 0.67
#define GBUFFER_FLAG_HAS_HDRI 1.0
#define GET_GBUFFER_FLAG(data,flag) (abs(data-flag)<0.1)
struct GBufferInfo { vec4 albedo; vec4 specular; vec3 normal; vec4 emissive; float gbufferFlag; float envIntensity; };
"""
base=r/'indra/newview/app_settings/shaders'
helper=(base/'class1/deferred/aurexaGemF.glsl').read_text()
# Compile actual integrated sources across map/alpha/shadow permutations.
count=0
for mode in range(4):
 for maps in range(4):
  for shadow in (False,True):
   defs=f'#define DIFFUSE_ALPHA_MODE {mode}\n#define HAS_EMISSIVE 1\n'
   if maps&1:defs+='#define HAS_NORMAL_MAP 1\n'
   if maps&2:defs+='#define HAS_SPECULAR_MAP 1\n'
   if shadow:defs+='#define HAS_SUN_SHADOW 1\n'
   shader(0x8B30,pre+defs+(base/'class3/deferred/materialF.glsl').read_text());count+=1
for flags in range(8):
 defs=''.join('#define '+n+' 1\n' for i,n in enumerate(['HAS_SSAO','HAS_SUN_SHADOW','HAS_EMISSIVE']) if flags&(1<<i))
 shader(0x8B30,pre+defs+(base/'class3/deferred/softenLightF.glsl').read_text());count+=1
print('Actual material/soften fragment compilation:',count,'variants')
# Link the actual shared helper as a separate fragment object, as the viewer does.
v=shader(0x8B31,pre+'void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.0-1.0,0,1);}')
f=shader(0x8B30,pre+'''
uniform vec3 testNormal;
uniform vec4 testSpec;
uniform float testVisibility;
uniform float testEmissive;
uniform float testFootprint;
uniform float testEnv;
vec3 aurexaGemLighting(vec3 n,vec3 pos,vec3 lightDir,vec3 incident,vec3 reflected,vec4 spec,float env,float visibility,float emissive,float footprint);
vec3 aurexaGemDebugColor(vec3 normalColor,vec3 contribution,vec3 specular);
out vec4 resultColor;
void main(){
 vec3 c=aurexaGemLighting(normalize(testNormal),vec3(0,0,-2),normalize(vec3(.4,0,1)),vec3(1),vec3(1),testSpec,testEnv,testVisibility,testEmissive,testFootprint);
 resultColor=vec4(aurexaGemDebugColor(vec3(0),c,testSpec.rgb)/4.0,1);
}
''')
h=shader(0x8B30,pre+helper);p=newprogram()
for o in [v,f,h]:attach(p,o)
link(p);ok=I();programiv(p,0x8B82,C.byref(ok));buf=C.create_string_buffer(8000);programlog(p,8000,None,buf);assert ok.value,buf.value.decode()
use=sig(g,'glUseProgram',None,[U]);loc=sig(g,'glGetUniformLocation',I,[U,C.c_char_p]);u1=sig(g,'glUniform1f',None,[I,F]);ui=sig(g,'glUniform1i',None,[I,I]);u3=sig(g,'glUniform3f',None,[I,F,F,F]);u4=sig(g,'glUniform4f',None,[I,F,F,F,F]);draw=sig(g,'glDrawArrays',None,[U,I,I]);read=sig(g,'glReadPixels',None,[I,I,I,I,U,U,P])
vao=U();sig(g,'glGenVertexArrays',None,[I,C.POINTER(U)])(1,C.byref(vao));sig(g,'glBindVertexArray',None,[U])(vao);use(p)
def uniform(name,values):
 location=loc(p,name.encode())
 if len(values)==1:u1(location,*values)
 elif len(values)==3:u3(location,*values)
 else:u4(location,*values)
import math
half=(.4/math.sqrt(1.16),0,1+1/math.sqrt(1.16));half=tuple(x/math.sqrt(sum(v*v for v in half)) for x in half)
def sample(parameters=(1,.5,.4,.012),normal=half,spec=(1,1,1,1),visibility=1,emissive=0,footprint=0,env=0,debug=0):
 for n,val in [('aurexaGemParameters',parameters),('testNormal',normal),('testSpec',spec),('testVisibility',(visibility,)),('testEmissive',(emissive,)),('testFootprint',(footprint,)),('testEnv',(env,))]:uniform(n,val)
 ui(loc(p,b'aurexaGemDebug'),debug);draw(4,0,3);out=(F*4)();read(16,16,1,1,0x1908,0x1406,out);return tuple(out)[:3]
on=sample();assert max(on)>.1,on
assert max(sample(parameters=(0,0,.4,.012),env=1))<.005
assert max(sample(visibility=0))<.005
assert max(sample(emissive=1))<.005
assert max(sample(spec=(0,0,0,1)))<.005
assert max(sample(spec=(1,1,1,0)))<.005
assert max(sample(normal=(0,0,1)))<.005
assert max(sample(footprint=.2))<max(on)*.1
assert sample()==on, 'static inputs must not twinkle with time'
white=sample(parameters=(1,0,0,.012));assert max(white)-min(white)<.005
assert max(on)-min(on)>.03, on
assert max(sample(parameters=(4,2,1,.012),env=1))<=.505
assert sample(spec=(1,.1,.01,1),env=1,visibility=0)[0]>sample(spec=(1,.1,.01,1),env=1,visibility=0)[1]
assert sample(debug=1)[1]>.24
# Packed tag is distinct after the framebuffer's 8-bit quantization.
q=round(.17*255)/255
assert all(abs(q-f)>.1 for f in [0,.34,.67,1])
print('Lighting render tests passed: off, visibility, fullbright, black/rough spec, view change, static stability, distance fade, color, energy cap and tag isolation.')

# Run after test_gem_shader.py in the same namespace/context.
f=shader(0x8B30,pre+'''
uniform vec4 testSpec;
uniform float testEmissive;
uniform float testEnv;
void aurexaLegacyReflection(inout vec3 color,vec3 beforeEnv,vec3 reflection,vec4 spec,float env,float emissive);
out vec4 resultColor;
void main(){
 vec3 c=vec3(.05,.10,.15);
 aurexaLegacyReflection(c,vec3(.10,.20,.30),vec3(1,.5,.25),testSpec,testEnv,testEmissive);
 resultColor=vec4(c,1);
}
''')
p=newprogram()
for o in [v,f,h]:attach(p,o)
link(p);ok=I();programiv(p,0x8B82,C.byref(ok));buf=C.create_string_buffer(8000);programlog(p,8000,None,buf);assert ok.value,buf.value.decode()
use(p)
def response(strength=1,spec=(1,1,1,1),env=1,emissive=0):
 for name,values in [('aurexaLegacyReflectionStrength',(strength,)),('testSpec',spec),('testEnv',(env,)),('testEmissive',(emissive,))]:uniform(name,values)
 draw(4,0,3);out=(F*4)();read(16,16,1,1,0x1908,0x1406,out);return tuple(out)[:3]
def near(a,b):return all(abs(x-y)<.006 for x,y in zip(a,b))
standard=response(strength=0)
assert near(standard,(.05,.1,.15)),standard
assert near(response(),(1,.5,.25))
assert near(response(strength=.5),(.525,.3,.2))
for kwargs in [dict(env=0),dict(env=.01),dict(spec=(1,1,1,.1)),dict(spec=(0,0,0,1)),dict(emissive=1)]:
 assert near(response(**kwargs),standard),kwargs
assert near(response(emissive=.5),(.525,.3,.2))
assert near(response(strength=5),response())
assert near(response(strength=-1),standard)
assert response()==response(), 'No random or animated glitter'
print('Legacy reflection render checks passed: standard/off, direct environment mix, strength interpolation, rough/black/low-environment/fullbright exclusion, partial emissive and bounded blend.')

# Actual helper test: environment blending must not discard colored direct specular.
f=shader(0x8B30,pre+'''
uniform vec4 testSpec;
uniform float testEmissive;
uniform float testEnv;
void aurexaLegacyHighlights(inout vec3 color,vec3 directSpecular,vec4 spec,float env,float emissive);
out vec4 resultColor;
void main(){vec3 c=vec3(.1);aurexaLegacyHighlights(c,vec3(.2,.05,.01),testSpec,testEnv,testEmissive);resultColor=vec4(c,1);}
''')
p=newprogram()
for o in [v,f,h]:attach(p,o)
link(p);ok=I();programiv(p,0x8B82,C.byref(ok));buf=C.create_string_buffer(8000);programlog(p,8000,None,buf);assert ok.value,buf.value.decode()
use(p)
assert near(response(),(.3,.15,.11))
assert near(response(strength=0),(.1,.1,.1))
assert near(response(emissive=1),(.1,.1,.1))
assert near(response(env=0),(.1,.1,.1))
assert near(response(strength=.5),(.2,.125,.105))
assert near(response(spec=(0,0,0,1)),(.1,.1,.1))
assert response(spec=(1,1,1,.4))[0]>.1, 'Moderate gloss must no longer be silently excluded'
ui(loc(p,b'aurexaLegacyReflectionDebug'),1);assert near(response(),(0,1,.25))
ui(loc(p,b'aurexaLegacyReflectionDebug'),2);assert near(response(),(1,1,1))
ui(loc(p,b'aurexaLegacyReflectionDebug'),3);assert near(response(),(.2,.05,.01))
assert near(response(strength=0),(.1,.1,.1)), 'Off must bypass diagnostics'
print('Colored directional specular restoration and diagnostic rendering passed.')

# 0.57: environment intensity must not gate high-gloss directional recovery.
ui(loc(p,b'aurexaLegacyReflectionDebug'),0)
uniform('aurexaLegacySpecularRecovery',(1,))
for environment in (0,1/255):
 assert near(response(env=environment),(.3,.15,.11))
 ui(loc(p,b'aurexaLegacyReflectionDebug'),1)
 assert near(response(env=environment),(0,1,.25))
 ui(loc(p,b'aurexaLegacyReflectionDebug'),3)
 assert near(response(env=environment),(.2,.05,.01))
 ui(loc(p,b'aurexaLegacyReflectionDebug'),0)
for kwargs in [dict(strength=0),dict(emissive=1),dict(spec=(0,0,0,1)),dict(spec=(1,1,1,.1))]:
 assert near(response(env=0,**kwargs),(.1,.1,.1)),kwargs
uniform('aurexaLegacySpecularRecovery',(0,));assert near(response(env=0),(.1,.1,.1))
for gain in (3,10):
 uniform('aurexaLegacySpecularRecovery',(gain,));assert near(response(env=0),(.7,.25,.13))
print('Low environment 0 and 1/255: recovery, eligibility diagnostics, exclusions and gain limits passed.')

# Compile actual getNormal without HAS_NORMAL_MAP and feed a controlled light
# to the real helper. This isolates mesh normals, not a whole SL scene.
material=(base/'class3/deferred/materialF.glsl').read_text()
start=material.index('vec3 getNormal(');end=material.index('\n}',start)+2
normal_function=material[start:end]
f=shader(0x8B30,pre+'uniform vec3 vary_normal;\n'+normal_function+'''
void aurexaLegacyHighlights(inout vec3 color,vec3 directSpecular,vec4 spec,float env,float emissive);
out vec4 resultColor;
void main(){float gloss=1.0;vec3 n=getNormal(gloss);vec3 c=vec3(0);
 vec3 light=vec3(.2,.05,.01)*pow(max(dot(n,vec3(0,0,1)),0.0),64.0);
 aurexaLegacyHighlights(c,light,vec4(1),0.0,0.0);resultColor=vec4(c,1);}
''')
p=newprogram()
for o in [v,f,h]:attach(p,o)
link(p);ok=I();programiv(p,0x8B82,C.byref(ok));buf=C.create_string_buffer(8000);programlog(p,8000,None,buf);assert ok.value,buf.value.decode()
use(p);uniform('aurexaLegacySpecularRecovery',(1,));uniform('vary_normal',(0,0,1));assert near(response(),(.2,.05,.01))
uniform('vary_normal',(1,0,0));assert near(response(),(0,0,0))
print('Actual mesh-normal fallback compiled and rendered: view/facet dependent highlights without a normal texture.')
