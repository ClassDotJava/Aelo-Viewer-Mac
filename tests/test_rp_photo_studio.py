"""Native Studio resource and isolated policy tests. Never builds a viewer."""
from pathlib import Path
import re, unittest, xml.etree.ElementTree as ET
from test_contact_ui_083 import compile_run

ROOT=Path(__file__).resolve().parents[1]
NV=ROOT/'source/indra/newview'; MODULE=NV/'rpphotostudio'; XUI=NV/'skins/default/xui/en'

class PhotoStudio(unittest.TestCase):
 def test_native_presenter_calls_match_pinned_sdk_types(self):
  sdk=ROOT/'build-work-26.5.0.42122621216/viewer/indra'
  if not sdk.exists():self.skipTest('Pinned SDK not present')
  source=(MODULE/'rpphotostudio.cpp').read_text(encoding='utf-8')
  # Use the real string wrapper, factory reference signature, inventory getter
  # and enum. Only their tiny adapters are stubbed; this never builds the viewer.
  strings=(sdk/'llcommon/llstring.h').read_text(encoding='utf-8')
  string_type=re.search(r'class LLStringExplicit : public std::string\s*\{.*?\n\};',strings,re.S).group()
  factory=(sdk/'llui/lluictrlfactory.h').read_text(encoding='utf-8')
  signature=re.search(r'static T\* create\(typename T::Params& params, LLView\* parent = NULL\)',factory).group()
  inventory=(sdk/'newview/llviewerinventory.h').read_text(encoding='utf-8')
  getter=re.search(r'virtual LLSettingsType::type_e getSettingsType\(\) const;',inventory).group().replace(';',' {return kind;}')
  settings=(sdk/'llinventory/llinventorysettings.h').read_text(encoding='utf-8')
  kinds=re.search(r'enum type_e\s*\{.*?\};',settings,re.S).group()
  panel=re.search(r'LLPanel::Params panelParams;\s*auto\* ui=LLUICtrlFactory::create<LLPanel>\(panelParams\);',source).group()
  tooltip=re.search(r'shutter->setToolTip\([^;]+;',source).group()
  heading=re.search(r'ui->getChild<LLTextBox>\("rp_drawer_heading"\)->setText\([^;]+;',source).group()
  subtype=re.search(r'const auto subtype=resolved->\w+\(\);const char\* id=[^;]+;',source).group()
  compile_run(r'''
#include <string>
#include <cassert>
#include <cstddef>
'''+string_type+r'''
struct LLView {std::string tip;void setToolTip(const LLStringExplicit& value){tip=value;}};
struct LLTextBox {std::string text;void setText(const LLStringExplicit& value){text=value;}};
class LLUICtrlFactory;
class LLPanel:public LLView {
public:struct Params{};
 template<class T>T* getChild(const char*){static T value;return &value;}
protected:explicit LLPanel(const Params&){};friend class LLUICtrlFactory;
};
class LLUICtrlFactory {public:template<typename T>
'''+signature+r''' {(void)parent;return new T(params);}};
struct LLSettingsType {'''+kinds+r'''};
struct LLViewerInventoryItem {
 virtual ~LLViewerInventoryItem()=default;
 LLSettingsType::type_e kind=LLSettingsType::ST_NONE;
'''+getter+r'''
};
void setHeading(LLPanel* ui,const std::string& page){'''+heading+r'''}
const char* classify(const LLViewerInventoryItem* resolved){'''+subtype+r'''return id;}
int main(){
'''+panel+r'''
 LLView button;auto* shutter=&button;
'''+tooltip+r'''
 assert(button.tip.find("Take photo")!=std::string::npos);
 for(const auto& page:{"library","windlight","graphics"}){
  setHeading(ui,page);const auto text=ui->getChild<LLTextBox>("rp_drawer_heading")->text;
  assert(text==(std::string(page)=="library"?"Poses & animations":std::string(page)=="windlight"?"Windlight / EEP":"Graphics"));
 }
 LLViewerInventoryItem item;
 assert(classify(&item)==nullptr);item.kind=LLSettingsType::ST_INVALID;assert(classify(&item)==nullptr);
 item.kind=LLSettingsType::ST_SKY;assert(std::string(classify(&item))=="rp_sky");
 item.kind=LLSettingsType::ST_WATER;assert(std::string(classify(&item))=="rp_water");
 item.kind=LLSettingsType::ST_DAYCYCLE;assert(std::string(classify(&item))=="rp_day");
 delete ui;
}
''')

 def test_shutter_shortcuts_do_not_fire_from_focused_controls(self):
  source=(NV/'llaelophotostudio.cpp').read_text(encoding='utf-8')
  start=source.index(' const bool phone=mStudio&&mStudio->active();')
  logic=source[start:source.index(' if(key==KEY_ESCAPE)',start)]
  compile_run(r'''
#include <cassert>
enum{KEY_RETURN=13,MASK_NONE=0};struct Studio{bool active(){return true;}};struct Focus{bool visible=true,text=false;bool isInVisibleChain(){return visible;}bool acceptsTextInput(){return text;}};
struct Window{Studio* mStudio=nullptr;Focus* focus=nullptr;int count=0;bool saved=false;void capture(bool save){++count;saved=save;}bool press(int key,int mask,bool worldFocus){
'''+logic+r'''
 return false;}};
int main(){Window window;Studio studio;Focus control;window.mStudio=&studio;window.focus=&control;
 assert(!window.press(KEY_RETURN,0,false)&&!window.press(' ',0,false)&&window.count==0);
 control.text=true;assert(!window.press(KEY_RETURN,0,false));window.focus=nullptr;
 assert(window.press(KEY_RETURN,0,true)&&window.press(' ',0,true)&&window.count==2&&!window.saved);
 assert(!window.press(KEY_RETURN,1,true));window.mStudio=nullptr;assert(!window.press(' ',0,true));
 assert(window.press(KEY_RETURN,0,true)&&window.saved);window.focus=&control;assert(!window.press(KEY_RETURN,0,false));
}
''')

 def test_transition_guards_and_stale_capture_generations(self):
  compile_run(r'''
#include "rpphotostudio/rpphotostudiostate.h"
#include <cassert>
#include <vector>
using namespace RPPhotoStudio;
int main(){
 StateMachine m;assert(m.state()==State::Closed&&!m.send(Event::Capture));
 assert(m.send(Event::Open));const auto opening=m.generation();assert(!m.send(Event::Open));assert(m.send(Event::Ready));
 assert(m.send(Event::Capture));const auto canceled=m.generation();assert(canceled!=opening);assert(!m.send(Event::Capture));
 assert(m.send(Event::Fail)&&!m.current(canceled));assert(m.send(Event::Capture));const auto saved=m.generation();
 assert(m.send(Event::Complete));assert(m.current(saved)&&m.state()==State::Reviewing);assert(m.send(Event::Edit));
 assert(!m.send(Event::Capture));assert(m.send(Event::Apply));assert(m.send(Event::Back));assert(m.send(Event::Exit));
 assert(!m.current(saved)&&!m.send(Event::Ready)&&!m.send(Event::Capture));assert(m.send(Event::Restored));
 assert(!m.send(Event::Restored)&&m.state()==State::Closed);assert(m.send(Event::Open)&&!m.current(saved));
 // Every active state permits exit, exactly once. Closed never schedules it.
 std::vector<StateMachine> states;StateMachine c;states.push_back(c);c.send(Event::Open);states.push_back(c);c.send(Event::Ready);states.push_back(c);c.send(Event::Capture);states.push_back(c);c.send(Event::Complete);states.push_back(c);c.send(Event::Edit);states.push_back(c);
 for(auto state:states){const bool active=state.state()!=State::Closed;assert(state.send(Event::Exit)==active);assert(!state.send(Event::Exit));if(active){assert(state.state()==State::Exiting);assert(state.send(Event::Restored));}}
}
''')

 def test_actual_native_layout_at_required_sizes_and_scales(self):
  compile_run(r'''
#include "rpphotostudio/rpphotolayout.h"
#include <cassert>
#include <vector>
#include <utility>
using namespace RPPhotoStudio;
bool overlap(Rect a,Rect b){return a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;}
void inside(Rect a,int w,int h){assert(a.x>=0&&a.y>=0&&a.w>0&&a.h>0&&a.x+a.w<=w&&a.y+a.h<=h);}
void distinct(const std::vector<Rect>& a){for(size_t i=0;i<a.size();++i)for(size_t j=i+1;j<a.size();++j)assert(!overlap(a[i],a[j]));}
void check(int w,int h){auto p=layout(w,h);
 for(auto r:{p.header,p.quick,p.bottom,p.drawer,p.review,p.status})inside(r,w,h);
 for(auto r:{p.brand,p.classic,p.exit,p.keep})inside(r,p.header.w,p.header.h);
 distinct({p.brand,p.classic,p.exit,p.keep});
 std::vector<Rect> v;
 for(auto r:p.actions){inside(r,p.quick.w,p.quick.h);v.push_back(r);}
 distinct(v);v.clear();
 for(auto r:p.lenses)v.push_back(r);
 for(auto r:p.modes)v.push_back(r);
 for(auto r:{p.shutter,p.gallery,p.timer,p.guides,p.aspect,p.quality})v.push_back(r);
 for(auto r:v)inside(r,p.bottom.w,p.bottom.h);
 distinct(v);
 inside(p.drawerTitle,p.drawer.w,p.drawer.h);inside(p.drawerClose,p.drawer.w,p.drawer.h);inside(p.tabs,p.drawer.w,p.drawer.h);
 v={p.reviewTitle,p.reviewSurface,p.filmstrip,p.folder};
 for(auto r:p.reviewActions)v.push_back(r);
 for(auto r:p.reviewOptions)v.push_back(r);
 for(auto r:v)inside(r,p.review.w,p.review.h);
 distinct(v);
 // The tool rail, deck, status pill and drawer never cover one another.
 distinct({p.header,p.quick,p.bottom,p.status,p.drawer});
 assert(p.rail==!p.compact&&p.shutter.w>=72&&p.gallery.w>=56);
}
int main(){for(auto size:{std::pair{1920,1080},std::pair{2560,1440},std::pair{3840,2160}})for(double scale:{.6,.8,1.,1.25,1.5})check(int(size.first/scale),int(size.second/scale));
 for(auto size:{std::pair{320,720},std::pair{390,844},std::pair{736,960},std::pair{900,720},std::pair{1024,768},std::pair{1280,720},std::pair{1366,768},std::pair{649,700}})check(size.first,size.second);}
''')

 def test_resource_names_settings_and_module_registration(self):
  source=(MODULE/'rpphotostudio.cpp').read_text(encoding='utf-8')
  roots=[ET.parse(XUI/name).getroot() for name in ('panel_rp_photo_studio.xml','floater_aelo_photo_studio.xml')]
  names=[n.get('name') for root in roots for n in root.iter() if n.get('name')]
  self.assertEqual(len(names),len(set(names)))
  refs=set(re.findall(r'(?:getChild|findChild)<[^>]+>\("([^"]+)"\)',source))
  # The shutter and gallery thumbnail are native buttons created in code.
  self.assertFalse(refs-set(names)-{'rp_shutter','rp_gallery'})
  cmake=(NV/'CMakeLists.txt').read_text(encoding='utf-8')
  for p in MODULE.iterdir():
   if p.suffix in ('.h','.cpp'): self.assertIn('rpphotostudio/'+p.name,cmake)
  settings=ET.parse(NV/'app_settings/settings.xml').getroot().find('map')
  keys={list(settings)[i].text for i in range(0,len(settings),2)}
  self.assertIn('RPPhotoStudioEnabled',keys)
  restore=(MODULE/'rpphotorestore.cpp').read_text(encoding='utf-8')
  graphic=source[source.index('constexpr const char* graphicKeys'):source.index('constexpr const char* contents')]
  for key in re.findall(r'"([^"]+)"',graphic):
   self.assertIn('"'+key+'"',restore)
   self.assertIn('rp_'+key,names)
  sdk=ROOT/'build-work-26.5.0.42122621216/viewer/indra/newview/skins/default/xui/en/floater_preferences_graphics_advanced.xml'
  if sdk.exists():
   expected={n.get('value') for n in ET.parse(sdk).getroot().find('.//combo_box[@name="ReflectionDetail"]')}
   actual={n.get('value') for n in roots[0].find('.//combo_box[@name="rp_RenderReflectionProbeDetail"]')}
   self.assertEqual(actual,expected)

 def test_pinned_sdk_includes_and_primitives(self):
  sdk=ROOT/'build-work-26.5.0.42122621216/viewer/indra'
  if not sdk.exists():self.skipTest('Pinned SDK not present')
  headers={p.name for base in (ROOT/'source/indra',sdk) for p in base.rglob('*.h')}
  render=(sdk/'llrender/llrender.h').read_text(encoding='utf-8')
  for path in [*MODULE.glob('*.cpp'),*MODULE.glob('*.h'),NV/'llaelophotostudio.cpp']:
   source=path.read_text(encoding='utf-8')
   for name in re.findall(r'#include "([^"]+)"',source):self.assertIn(Path(name).name,headers,(path,name))
   for mode in re.findall(r'gGL.begin\(LLRender::(\w+)\)',source):self.assertRegex(render,r'\b'+mode+r'\b')
  self.assertIn('RPPhotoStudio::Restore::recover();',(NV/'llstartup.cpp').read_text(encoding='utf-8'))

if __name__=='__main__':unittest.main()
