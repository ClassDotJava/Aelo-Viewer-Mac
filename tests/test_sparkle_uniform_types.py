"""Compile the real sparkle uniform calls with narrowing treated as an error."""
from pathlib import Path
import re,subprocess,sys,tempfile
repo=Path(sys.argv[1]).resolve()
lines=[line for line in (repo/'indra/newview/pipeline.cpp').read_text().splitlines() if 'uniform1f(' in line and any(name in line for name in ('"aurexaThreshold"','"aurexaSparkleStrength"','"aurexaSparkleRadius"','"aurexaDiamondFire"'))]
assert len(lines)==4
preamble='''#include "llaurexacameramotion.h"
using GLfloat=float;
struct LLStaticHashedString {explicit LLStaticHashedString(const char*){}};
struct Shader {void uniform1f(const LLStaticHashedString&,GLfloat){}};
int main(){Shader shader,gGlowCombineProgram;bool sparkle=true;
auto threshold=[](){return .8f;};auto intensity=[](){return .4f;};auto size=[](){return 6.f;};auto fire=[](){return .35f;};
'''
body='\n'.join(lines)
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/'uniforms.cpp'
 command=['g++','-std=c++17','-Wconversion','-Werror=float-conversion','-fsyntax-only','-I'+str(repo/'indra/newview'),str(p)]
 p.write_text(preamble+body+'\n}\n')
 fixed=subprocess.run(command,capture_output=True,text=True)
 assert fixed.returncode==0,fixed.stderr
 # A negative control proves this check detects the released 0.33 defect.
 old=re.sub(r'static_cast<GLfloat>\((AurexaCameraMotion::bounded\([^\n]*?\))\)',r'\1',body)
 assert old!=body
 p.write_text(preamble+old+'\n}\n')
 broken=subprocess.run(command,capture_output=True,text=True)
 assert broken.returncode!=0 and 'float-conversion' in broken.stderr,broken.stderr
print('PASS all four production uniform calls under strict narrowing diagnostics; original uncast calls correctly rejected')
