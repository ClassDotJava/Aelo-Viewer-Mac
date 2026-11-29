"""Focused policies and real-SDK syntax checks; never builds/links the viewer.

Run unittest normally for policies, or pass --sdk for three syntax-only units.
"""
from pathlib import Path
import ast, ctypes, os, subprocess, sys, tempfile, unittest

ROOT=Path(__file__).resolve().parents[1]
NV=ROOT/'source/indra/newview'
UI=ROOT/'source/indra/llui'


def visual_studio():
    where=Path(os.environ.get('ProgramFiles(x86)','C:/Program Files (x86)'))/'Microsoft Visual Studio/Installer/vswhere.exe'
    found=subprocess.check_output([str(where),'-latest','-version','[17.0,18.0)','-products','*','-requires',
        'Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath'],text=True).strip()
    if not found:raise RuntimeError('MSVC tools not found')
    return Path(found)/'VC/Auxiliary/Build/vcvars64.bat'


def compile_run(code, standard='c++17'):
    if os.name != 'nt':
        raise unittest.SkipTest('This standalone fixture requires Windows MSVC tools.')
    with tempfile.TemporaryDirectory() as folder:
        p=Path(folder);(p/'test.cpp').write_text(code,encoding='utf-8')
        command=f'cl /nologo /std:{standard} /EHsc /W4 /WX /utf-8 /I"{NV}" /I"{UI}" "{p/"test.cpp"}" /Fe:"{p/"test.exe"}" /Fo:"{p/"test.obj"}"'
        batch=p/'compile.cmd';batch.write_text(f'@echo off\ncall "{visual_studio()}" >nul\n{command}\n',encoding='utf-8')
        result=subprocess.run(['cmd.exe','/d','/c',str(batch)],text=True,capture_output=True)
        if result.returncode:raise AssertionError(result.stdout+result.stderr)
        subprocess.run([str(p/'test.exe')],check=True)


class ContactUI(unittest.TestCase):
    def test_equipped_nametag_skips_native_plate_even_while_art_loads(self):
        source=(NV/'llhudnametag.cpp').read_text(encoding='utf-8')
        start=source.index('    const bool name_avatar=')
        # Only plate selection is under test. The later Materialize progress
        # ring has independent GL dependencies and is not part of this fixture.
        render=source[start:source.index('        const auto loading = AeloMaterialize::tagProgress',start)]+'    }\n'
        shop=(NV/'llaurexashop.cpp').read_text(encoding='utf-8')
        start=shop.index('bool AurexaShop::nameTagEquipped(')
        equipped=shop[start:shop.index('bool AurexaShop::drawNameTag(',start)]
        compile_run(r'''
#include <algorithm>
#include <cassert>
#include <string>
#include <vector>
using F32=float;
bool decorations=true,hasTag=true,artReady=true;
struct LLUUID { bool null=false; bool isNull() const{return null;} };
struct Item { std::string asString() const{return hasTag?"shop_nametag":"";} };
struct Profile { Item operator[](const char*) const{return {};} };
Profile profileItems(const LLUUID&){return {};}
namespace AurexaShop {
bool nameTagsEnabled(){return decorations;}
bool nameTagEquipped(const LLUUID&);
}
''' + equipped + r'''
std::vector<std::string> calls;
struct LLColor4 { LLColor4 operator%(F32) const{return {};} };
bool modern=false;
namespace AeloAppearance {struct Tokens {LLColor4 surface;} tokens;}
void plate(int,F32,LLColor4){calls.push_back("plate");}
namespace AurexaChat { LLColor4 floatingInk(LLColor4 c){return c;} }
struct Accent { LLColor4 get() const{return {};} } accent;
struct Image {
 std::string label;
 void draw3D(int,int,int,int,LLColor4){calls.push_back(label);}
} badgeImage{"badge"},accentImage{"accent"};
struct Avatar {
 bool avatar=true;
 bool isAvatar() const{return avatar;}
 LLUUID getID() const{return {};}
} avatar;
struct Layout { F32 name_height=40.f,name_width=200.f; } layout;
Avatar* mSourceObject=&avatar;
Image* badge=&badgeImage;Image* accent_line=&accentImage;
int render_position=0,x_pixel_vec=0,y_pixel_vec=0;
F32 fade=1.f,badge_opacity=.86f;LLColor4 tint;
F32 llclamp(F32 x,F32 a,F32 b){return std::clamp(x,a,b);}
F32 llmin(F32 a,F32 b){return std::min(a,b);}
auto rect=[](F32,F32,F32){return 0;};
namespace AurexaShop {
bool drawNameTag(const LLUUID&,int,int,int,int,F32){calls.push_back("shop");return hasTag&&artReady;}
}
void render(){calls.clear();
''' + render + r'''
}
int main(){
 for(bool mode:{false,true}){modern=mode;decorations=true;hasTag=true;artReady=true;avatar.avatar=true;mSourceObject=&avatar;layout.name_height=40.f;
 render();assert((calls==std::vector<std::string>{"shop"}));
 artReady=false;render();assert((calls==std::vector<std::string>{"shop"}));
 const auto plain=modern?std::vector<std::string>{"plate","shop"}:std::vector<std::string>{"badge","accent","shop"};
 hasTag=false;render();assert(calls==plain);
 hasTag=true;decorations=false;render();assert(calls==plain);
 const auto object=modern?std::vector<std::string>{"plate"}:std::vector<std::string>{"badge","accent"};
 decorations=true;avatar.avatar=false;render();assert(calls==object);
 mSourceObject=nullptr;render();assert(calls==object);
 mSourceObject=&avatar;avatar.avatar=true;layout.name_height=0.f;render();assert(calls.empty());
 assert(!AurexaShop::nameTagEquipped(LLUUID{true}));
 }
}
''')

    def test_dense_sampling_weights_visibility_and_response(self):
        compile_run(r'''
#include "llaurexashoecontact.h"
#include <cassert>
#include <limits>
#include <set>
int main(){using namespace AurexaShoeContact;
 for(int n:{3,7,4096,240000,262144,1000000}){
  const int count=std::min(n,2048);std::set<int> picked;bool left=false,right=false;
  for(int s=0;s<count;++s){const int i=sampleVertex(n,s,count);
   assert(i>=0&&i<n);assert(i==sampleVertex(n,s,count));picked.insert(i);
   left|=(i%2==0);right|=(i%2!=0);
  }
  assert(int(picked.size())==count);assert(left&&right);
 }
 assert(sampleVertex(0,0,1)==-1);assert(sampleVertex(5,5,5)==-1);
 assert(sampleVertex(5,0,6)==-1);
 float good[4]={.5f,1.5f,0.f,0.f};assert(validSkinWeights(good,2));
 float empty[4]={0.f,1.f,0.f,0.f};assert(!validSkinWeights(empty,2));
 float bad[4]={.5f,2.5f,0.f,0.f};assert(!validSkinWeights(bad,2));
 good[0]=std::numeric_limits<float>::quiet_NaN();assert(!validSkinWeights(good,2));
 assert(visibleFace(0.f,true,true,0.f)); // rendered opaque PBR shoe, legacy alpha zero
 assert(!visibleFace(1.f,true,false,0.f)); // hidden resolved PBR face
 assert(!visibleFace(0.f,false,false,1.f));assert(visibleFace(1.f,false,false,0.f));
 float hover=0.f;for(int i=0;i<40;++i)hover=advance(hover,.2f-hover,0.f,.5f,.4f);
 assert(hover>.19f&&hover<=.2f);
 assert(advance(0.f,100.f,0.f,.45f,.1f)<=.45f);
 assert(advance(0.f,-100.f,0.f,.45f,.1f)>=-.3f);
}
''')

    def test_rigged_contact_keeps_sparse_soles_and_distinguishes_crossed_feet(self):
        compile_run(r'''
#include "llaurexashoecontact.h"
#include <cassert>
#include <limits>
int main(){using namespace AurexaShoeContact;
 const int palette[]={jointFoot("mPelvis"),jointFoot("L_FOOT"),jointFoot("mToeRight")};
 assert(palette[0]==-1 && palette[1]==0 && palette[2]==1);
 assert(jointFoot("R_LOWER_LEG")==1 && jointFoot("mAnkleLeft")==0);
 const float fittedLeft[]={1.7f,.3f,0.f,0.f};
 const float bentoRight[]={2.8f,1.2f,0.f,0.f};
 const float mixed[]={.55f,2.45f,0.f,0.f};
 assert(validSkinWeights(fittedLeft,3) && weightedFoot(fittedLeft,palette)==0);
 assert(validSkinWeights(bentoRight,3) && weightedFoot(bentoRight,palette)==1);
 assert(weightedFoot(mixed,palette)==-1);
 assert(sampleFoot(.02f,.01f,-.2f,-.2f,0)==0);
 assert(sampleFoot(.01f,.02f,-.2f,-.2f,1)==1);
 assert(sampleFoot(.01f,.25f,-.2f,-.2f,1)==0);
 assert(sampleFoot(.02f,.01f,.9f,-.2f,0)==1);
 assert(sampleFoot(.01f,.02f,-.2f,-.2f)==0);
 float sole=std::numeric_limits<float>::infinity();
 std::vector<float> denseFeet(2000,-.05f),boot{-0.22f,-0.19f,-0.18f},stray{-0.8f,-0.7f};
 assert(lowerSole(denseFeet,sole) && sole==-.05f);
 assert(lowerSole(boot,sole) && sole==-.22f);
 assert(!lowerSole(denseFeet,sole) && !lowerSole(stray,sole) && sole==-.22f);
}
''')

    def test_theme_swap_and_material_identity(self):
        module=ast.parse((ROOT/'tests/test_resources_080.py').read_text())
        pre=next(ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='pre' for t in n.targets))
        header=(UI/'llaurexaglass.h').read_text()
        # premiumStyle() and the native surface helpers need the whole renderer;
        # this test only covers theme selection, so it supplies its own.
        logic=header[header.index('inline AeloPremiumScenes::Style premiumScene()'):header.index('inline bool enabled(')]
        compile_run(pre+r'''
#include <string_view>
namespace AeloAppearance { struct Tokens { bool dark=true; } tokens; bool enabled(){return false;} }
namespace AeloIncludedThemes {
enum class Style { None, NightDrive, Porcelain };
Style style(std::string_view id){return id=="night_drive"?Style::NightDrive:id=="porcelain"?Style::Porcelain:Style::None;}
}
namespace AeloPremiumScenes {
enum class Style { None, DeepCurrent, VelvetHour };
Style style(std::string_view id){return id=="deep_current"?Style::DeepCurrent:id=="velvet_hour"?Style::VelvetHour:Style::None;}
}
namespace AurexaPremium { bool light(const std::string&){return true;} }
namespace AeloNativePremium { inline bool migrated(const std::string&){return false;} }
inline std::string previewTheme;
inline std::string premiumStyle(){
 static LLUICachedControl<std::string> value("AurexaActivePremiumTheme", "");
 const std::string key=previewTheme.empty() ? std::string(value) : previewTheme;
 if(AeloPremiumScenes::style(key)!=AeloPremiumScenes::Style::None)return key;
 for(const auto* name:{"crimson_court","gothic_eclipse","lofi_afterhours","sakura_daydream","velvet_senpai","static_hearts","seaside_reverie","mecha_pulse","cozy_breeze","dreem","moonveil","contact_sheet","glasshouse"}) { if(key==name)return key; }
 return "";
}
'''+logic+r'''
int main(){
 booleans["AurexaDashboardTheme"]=true;assert(outlineDock());
 assert(themedImage("Surface")=="AurexaDashboardSurface");
 booleans["AurexaWhiteMatte"]=true;assert(outlineDock());
 assert(themedImage("Surface")=="AurexaWhiteMatteSurface");
 booleans["AurexaDashboardTheme"]=false;assert(modern());assert(outlineDock());
 assert(themedImage("Surface")=="AurexaModernSurface");
 assert(themedImage("Control")=="AurexaModernControl");
 booleans["AurexaGlassTheme"]=true;assert(!outlineDock());
 booleans["AurexaGlassTheme"]=false;
 booleans["AurexaDashboardTheme"]=true;strings["AurexaActivePremiumTheme"]="dreem";
 assert(!outlineDock());assert(!modern());
 strings["AurexaActivePremiumTheme"]="deep_current";assert(!outlineDock());
 assert(themedImage("Backdrop")=="AurexaPremium_deep_current_Backdrop_0");
 strings["AurexaActivePremiumTheme"]="velvet_hour";assert(!outlineDock());
 assert(loginImage("Backdrop")=="AurexaLogin70_velvet_hour_Backdrop");
 strings["AurexaActivePremiumTheme"]="";strings["AurexaDecorativeTheme"]="porcelain";
 assert(!outlineDock());
}
''')


def sdk_syntax(sources=None,log_name='contact-ui-sdk-syntax.log',checkout=None):
    """Check types without PCH, objects or linking. Baseline SDK headers emit
    warnings when parsed outside their normal PCH; production flags stay intact.
    """
    prepared=ROOT/(checkout or 'build-work/viewer')
    log=prepared/'build-vc170-64/newview/secondlife-bin.dir/Release/secondlife-bin.tlog/CL.command.1.tlog'
    flags=next(s for s in log.read_text(encoding='utf-16').splitlines() if s.startswith('/c '))
    parse=ctypes.windll.shell32.CommandLineToArgvW
    parse.argtypes=[ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_int)]
    parse.restype=ctypes.POINTER(ctypes.c_wchar_p)
    count=ctypes.c_int();ptr=parse('cl.exe '+flags,ctypes.byref(count))
    try:args=[ptr[i] for i in range(1,count.value)]
    finally:
        free=ctypes.windll.kernel32.LocalFree;free.argtypes=[ctypes.c_void_p];free(ptr)
    selected=[];i=0
    while i<len(args):
        a=args[i]
        if a in ('/I','/D','/external:I'):
            selected.extend([a,args[i+1]]);i+=2;continue
        if a.startswith(('/I','/D','/std:','/Zc:','/wd','/w1','/w2','/w3','/w4','/fp:','/arch:','/permissive')):selected.append(a)
        i+=1
    with tempfile.TemporaryDirectory() as folder:
        p=Path(folder);vc=visual_studio()
        if sources is None:sources=(NV/'llaurexashoes.cpp',NV/'llhudnametag.cpp',UI/'lltoolbar.cpp')
        for index,source in enumerate(sources):
            options=['/nologo','/Zs','/Y-','/EHsc','/W3','/WX-','/utf-8','/external:W0',
                     '/I'+str(source.parent),'/I'+str(prepared/source.relative_to(ROOT/'source').parent),'/I'+str(UI),'/I'+str(ROOT/'source/indra/llrender'),'/I'+str(NV),'/I'+str(prepared/'indra/newview'),*selected,str(source)]
            response=p/f'syntax-{index}.rsp'
            response.write_text(subprocess.list2cmdline(options),encoding='utf-8')
            batch=p/f'syntax-{index}.cmd'
            batch.write_text(f'@echo off\ncall "{vc}" >nul\ncl @"{response}"\n',encoding='utf-8')
            result=subprocess.run(['cmd.exe','/d','/c',str(batch)],cwd=ROOT,text=True,capture_output=True)
            with (ROOT/'build-work'/log_name).open('w' if index==0 else 'a',encoding='utf-8') as log:
                log.write(result.stdout+result.stderr)
            for line in result.stdout.splitlines():
                if ' error ' in line or str(source).lower() in line.lower():print(line,flush=True)
            if result.returncode:raise RuntimeError(result.stderr or 'Syntax check failed: '+source.name)
            print('PASS SDK syntax:',source.name,flush=True)


if __name__=='__main__':
    if '--sdk' in sys.argv:sdk_syntax()
    else:unittest.main()
