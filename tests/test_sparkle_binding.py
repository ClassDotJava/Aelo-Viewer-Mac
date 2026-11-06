"""Check native sampler registration, not just standalone GLSL compilation."""
from pathlib import Path
import re,sys
r=Path(sys.argv[1]);shader=(r/'indra/newview/app_settings/shaders/class1/interface/glowcombineF.glsl').read_text();manager=(r/'indra/llrender/llshadermgr.cpp').read_text();pipeline=(r/'indra/newview/pipeline.cpp').read_text()
registered=set(re.findall(r'mReservedUniforms.push_back\("([^"]+)"\)',manager))
def valid(s):return set(re.findall(r'uniform sampler2D (\w+);',s)) <= registered
assert valid(shader),'Unregistered sampler silently misses the viewer texture-channel mapping'
assert not valid(shader.replace('diffuseMap','aurexaSparkleMap')),'Negative control failed'
assert 'bindTexture(LLShaderMgr::DIFFUSE_MAP, sparkle ? &mAurexaSparkleMap' in pipeline
assert 'bindTexture("aurexaSparkleMap"' not in pipeline
print('PASS native sampler registration/binding contract; old unregistered name rejected')
