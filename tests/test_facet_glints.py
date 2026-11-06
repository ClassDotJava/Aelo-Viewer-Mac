"""Run actual GLSL on Mesa. No claim of a full viewer or jewelry render."""
from pathlib import Path
exec((Path(__file__).with_name('test_legacy_reflections.py')).read_text())
u2=sig(g,'glUniform2f',None,[I,F,F])
f=shader(0x8B30,pre+'''
uniform vec3 testNormal;
uniform vec3 testPosition;
uniform vec3 testIncident;
uniform vec4 testSpec;
uniform float testVisibility;
uniform float testEmissive;
uniform float testFootprint;
void aurexaLegacyFacetGlints(inout vec3 color,vec3 n,vec3 pos,vec3 l,vec3 incident,vec4 spec,float visibility,float emissive,float footprint);
out vec4 resultColor;
void main(){vec3 c=vec3(.1);aurexaLegacyFacetGlints(c,testNormal,testPosition,vec3(0,0,1),testIncident,testSpec,testVisibility,testEmissive,testFootprint);resultColor=vec4(c/8.0,1);}
''')
p=newprogram()
for o in [v,f,h]:attach(p,o)
link(p);ok=I();programiv(p,0x8B82,C.byref(ok));buf=C.create_string_buffer(8000);programlog(p,8000,None,buf);assert ok.value,buf.value.decode();use(p)
def glint(strength=1,width=.04,angle=0,position=(0,0,-2),spec=(1,.2,.05,1),visibility=1,emissive=0,footprint=0,incident=(1,1,1),blend=1,debug=0):
 normal=(math.sin(angle),0,math.cos(angle))
 for name,vals in [('testNormal',normal),('testPosition',position),('testIncident',incident),('testSpec',spec),('testVisibility',(visibility,)),('testEmissive',(emissive,)),('testFootprint',(footprint,)),('aurexaLegacyReflectionStrength',(blend,))]:uniform(name,vals)
 u2(loc(p,b'aurexaLegacyFacetParameters'),strength,width);ui(loc(p,b'aurexaLegacyReflectionDebug'),debug)
 draw(4,0,3);out=(F*4)();read(16,16,1,1,0x1908,0x1406,out);return tuple(x*8 for x in out[:3])
def close(a,b):return all(abs(x-y)<.04 for x,y in zip(a,b))
base=(.1,.1,.1)
peak=glint();assert close(peak,(4.1,.9,.3)),peak
for kw in [dict(strength=0),dict(blend=0),dict(spec=(1,1,1,1)),dict(spec=(0,0,0,1)),dict(spec=(1,.2,.05,.5)),dict(emissive=1),dict(visibility=0),dict(incident=(0,0,0)),dict(angle=.2),dict(position=(1,0,-2)),dict(angle=math.pi)]:
 assert close(glint(**kw),base),kw
assert glint()==peak, 'Static geometry must be time-stable'
assert close(glint(debug=4),(4,.8,.2))
for debug in (1,2,3):assert close(glint(debug=debug),base)
assert glint(footprint=.1)[0]<peak[0]*.1
assert close(glint(strength=4,incident=(100,100,100)),peak), 'Bound and hue must survive strong light'
assert close(glint(blend=.5),(2.1,.5,.2))
narrow=[glint(angle=a*.002,width=.02)[0] for a in range(-50,51)]
wide=[glint(angle=a*.002,width=.08)[0] for a in range(-50,51)]
assert sum(v>.3 for v in narrow)<sum(v>.3 for v in wide)
assert max(narrow)>4 and min(narrow)<.15
print('Facet glints: angular flashes, specular hue, width, static stability, shadow/fullbright/white/rough/off exclusion, footprint fade, diagnostics and HDR bound passed.')
