"""Focused registry reproduction using actual registerWidget code and minimal types.
Requires a patched upstream checkout and g++; this is not a full viewer launch.
"""
from pathlib import Path
import re,subprocess,sys,tempfile,resource
root=Path(sys.argv[1]);resource.setrlimit(resource.RLIMIT_CORE,(0,0))
factory=(root/'indra/llui/lluictrlfactory.cpp').read_text()
start=factory.index('void LLUICtrlFactory::registerWidget(');brace=factory.index('{',start);depth=1;end=brace+1
while depth:
 depth+=(factory[end]=='{')-(factory[end]=='}');end+=1
function=factory[start:end]
profile=(root/'indra/newview/llpanelprofile.cpp').read_text()
section=profile[profile.index('class LLAurexaProfileImage final'):profile.index('static LLDefaultChildRegistry::Register<LLAurexaProfileImage>')]
params=re.search(r'struct Params\s*:\s*public LLInitParam::Block<Params,\s*LLProfileImageCtrl::Params>\s*\{\s*\};',section)
assert params,'Custom registered profile image must own a parameter-block type'
base=r'''
#include <map>
#include <string>
#include <typeindex>
#include <iostream>
struct LLWidgetNameRegistry {
 std::map<std::type_index,std::string> names;
 static LLWidgetNameRegistry& instance(){static LLWidgetNameRegistry r;return r;}
 std::string* getValue(std::type_index key){auto it=names.find(key);return it==names.end()?nullptr:&it->second;}
 LLWidgetNameRegistry& defaultRegistrar(){return *this;}
 void add(std::type_index key,const std::string& name){names.emplace(key,name);}
};
struct LLUICtrlFactory {static void registerWidget(std::type_index,std::type_index,const std::string&);};
namespace LLInitParam {template<class Derived,class Base> struct Block : Base {};}
struct LLProfileImageCtrl {struct Params {};};
'''
main=r'''
int main(){
 LLUICtrlFactory::registerWidget(typeid(LLProfileImageCtrl),typeid(LLProfileImageCtrl::Params),"profile_image");
 LLUICtrlFactory::registerWidget(typeid(LLAurexaProfileImage),typeid(LLAurexaProfileImage::Params),"aurexa_profile_image");
 return LLWidgetNameRegistry::instance().names.size()==2?0:2;
}
'''
with tempfile.TemporaryDirectory() as td:
 for fixed in (False,True):
  path=Path(td)/('fixed' if fixed else 'before');cpp=path.with_suffix('.cpp')
  cpp.write_text(base+function+'\nstruct LLAurexaProfileImage : LLProfileImageCtrl {\n'+(params.group() if fixed else '')+'\n};\n'+main)
  subprocess.run(['g++','-std=c++20','-O0',str(cpp),'-o',str(path)],check=True)
  r=subprocess.run([str(path)],capture_output=True,text=True)
  if fixed:assert r.returncode==0,r.stderr
  else:assert r.returncode<0 and 'Duplicate entry for T::Params' in r.stderr,(r.returncode,r.stderr)
print('PASS: inherited Params reproduces the registry crash; distinct Params registers both widgets.')
