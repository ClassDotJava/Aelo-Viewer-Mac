"""Compile exact Pose Studio setText calls against the pinned LLStringExplicit.
Reproduces the original conversion failure, then compiles/runs both label modes.
This is a focused API regression check, not a Windows/full viewer build.
"""
from pathlib import Path
import re,subprocess,tempfile,sys
r=Path(__file__).resolve().parents[1];source=Path(sys.argv[1]).resolve()
t=(source/'indra/newview/llfloateraurexapose.cpp').read_text()
calls=[line.strip() for line in t.splitlines() if re.search(r'getChild<LLTextBox>\("[^\"]+"\)->setText\(',line)]
assert len(calls)==4,calls
prefix='''#include "llstringexplicit_pinned.h"
#include <map>
#include <cassert>
struct LLStyle { struct Params {}; };
struct LLTextBox {
 std::string value;
 void setText(const LLStringExplicit& text,const LLStyle::Params& = LLStyle::Params()) {value=text;}
};
template<class T>T* getChild(const char* name){static std::map<std::string,T> controls;return &controls[name];}
namespace AurexaPose {struct Session{std::string selected="mPelvis",message="status";};Session& session(){static Session s;return s;}}
std::string boneLabel(const std::string& name){return name=="mPelvis"?"Hips":name;}
void update(bool move){std::string editing="editing";auto& s=AurexaPose::session();
'''
suffix='''
}
int main(){update(true);assert(getChild<LLTextBox>("units")->value=="Position offset in metres - small changes recommended");update(false);assert(getChild<LLTextBox>("units")->value=="Rotation in degrees - drag a ring or use the +/- buttons");assert(getChild<LLTextBox>("selected")->value=="Hips  /  mPelvis");AurexaPose::session().selected.clear();update(false);assert(getChild<LLTextBox>("selected")->value=="Select a joint");}
'''
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);good=prefix+'\n'.join(calls)+suffix
 old=good.replace('std::string(move ? "Position offset in metres - small changes recommended" : "Rotation in degrees - drag a ring or use the +/- buttons")','move ? "Position offset in metres - small changes recommended" : "Rotation in degrees - drag a ring or use the +/- buttons"')
 assert old!=good
 (p/'before.cpp').write_text(old);(p/'after.cpp').write_text(good)
 flags=['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(r/'tests/fixtures')]
 result=subprocess.run(flags+['-fsyntax-only',str(p/'before.cpp')],capture_output=True,text=True)
 assert result.returncode!=0 and 'LLStringExplicit' in result.stderr,result.stderr
 subprocess.run(flags+[str(p/'after.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
print('PASS: original const-char* conversion fails; all four repaired-source text calls compile, and Move/Rotate/empty-selection labels pass.')
