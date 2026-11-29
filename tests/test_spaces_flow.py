"""Portable native policies and local trace honesty; never builds the viewer."""
from pathlib import Path
import importlib.util
import re
import sys
import tempfile
import unittest
from test_roleplay_stickers_083 import policy

ROOT=Path(__file__).resolve().parents[1]


def module(name):
    spec=importlib.util.spec_from_file_location('aelo_flow_'+name,ROOT/'tools/spaces-flow'/f'{name}.py')
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


class SpacesFlow(unittest.TestCase):
    def test_common_budget_aging_upload_limits_and_crowd_hysteresis(self):
        policy(r'''
#include "rpflow/llrpflowpolicy.h"
#include <cassert>
#include <limits>
using namespace RPFlowPolicy;
int main(){
 FrameBudget b;
 b.begin(Preset::Off,1.,60,30.,3.,false,false);
 assert(b.admit(Task::Mesh,Priority::Ordinary,100.,0,1.));assert(b.spentMs==0.);
 b.begin(Preset::Smooth,1.,60,10.,3.,false,false);
 assert(b.admit(Task::TextureUpload,Priority::Self,.1,1024,1.));
 b.charge(Task::TextureUpload,.2,1024);
 assert(!b.admit(Task::TextureUpload,Priority::Ordinary,.1,1024,1.));
 b.charge(Task::Mesh,8.);assert(!b.admit(Task::Inventory,Priority::Ordinary,.1,0,1.));
 assert(b.admit(Task::Protocol,Priority::Mandatory,10.,0,1.));
 // Inventory must advance even when earlier texture work exhausts the frame.
 b.begin(Preset::Smooth,3.2,60,50.,3.,false,false);
 assert(b.admit(Task::Inventory,Priority::Ordinary,.1,0,3.2));
 assert(!b.admit(Task::Mesh,Priority::Ordinary,.1,0,3.2));
 FrameBudget big;big.begin(Preset::Smooth,1.,60,50.,3.,false,false);
 assert(!big.admit(Task::TextureUpload,Priority::Ordinary,.1,32u*1024u*1024u,1.));
 big.begin(Preset::Smooth,3.1,60,50.,3.,false,false);
 assert(big.admit(Task::TextureUpload,Priority::Ordinary,.1,32u*1024u*1024u,3.1));
 big.charge(Task::TextureUpload,9.,32u*1024u*1024u);
 assert(!big.admit(Task::TextureUpload,Priority::Ordinary,.1,16,3.1));
 assert(priority({true,true,true,true})==Priority::Self);
 assert(priority({false,true,true,true})==Priority::Focus);
 assert(fetchPriority(-1.f,Priority::Self)==-1.f);
 Crowd c;assert(c.update(0.,true,false)==0);assert(c.update(1.,true,false)==0);
 assert(c.update(2.1,true,false)==1);assert(c.update(3.,false,false)==1);
 assert(c.update(4.9,true,false)==1);assert(c.update(7.1,true,false)==2);
 assert(c.period(64)==64);assert(c.update(7.2,true,true)==0);
 c.update(10.,true,false);assert(c.update(12.1,true,false)==1);
 c.update(13.,false,false);assert(c.update(18.1,false,false)==0);
 b.begin(Preset::Balanced,std::numeric_limits<double>::quiet_NaN(),60,0.,3.,false,false);assert(b.failed);
 Ring<3> ring;for(int i=0;i<5;++i){Sample s;s.wallMs=i+1.;ring.push(s);}
 assert(ring.count==3&&ring.lost==2&&ring.at(0).wallMs==3.&&ring.at(2).wallMs==5.);
}
''',standard='c++20')

    def test_space_layouts_do_not_drift_clip_or_overlap_at_ui_scales(self):
        policy(r'''
#include "rpspaces/llrpspacespolicy.h"
#include <cassert>
using namespace RPSpacesPolicy;
int main(){
 for(int pixels:{1920,2560,3840})for(int percent:{60,80,100,125,150}){
  const int width=pixels*100/percent,height=pixels*9/16*100/percent;
  Bounds area{76,76,width-76,height-112};
  std::array<Placement,3> places{{{{0.,0.,.3,.48},240,140,{}},{{.34,0.,.3,.48},240,140,{}},{{.68,0.,.3,.48},240,140,{}}}};
  assert(solve(places,area));auto saved=places;
  for(int i=0;i<100;++i){assert(solve(places,area));for(std::size_t n=0;n<places.size();++n)assert(places[n].rect==saved[n].rect);}
  for(const auto& p:places)assert(area.contains(p.rect));assert(collisionFree(places));
  const auto grid=overview(area.width(),area.height(),12);
  for(int i=0;i<grid.perPage;++i)assert(area.contains(card(area,grid,i)));
 }
 assert(!valid({0.,0.,2.,.5}));assert(!valid({0.,0.,.5,-.1}));
 const auto moved=normalize({3000,3000,3500,3500},{0,0,1920,1080});assert(valid(moved));
 std::array<Placement,1> tooBig{{{{0.,0.,1.,1.},2000,1200,{}}}};
 assert(!solve(tooBig,{0,0,1280,720}));
 std::array<Placement,2> moving{{{{0.,0.,.4,.6},240,140,{}},{{0.,0.,.4,.6},240,140,{}}}};
 const std::array<Bounds,1> pin{{{0,400,500,900}}};
 assert(solvePinned(moving,pin,{0,0,1600,900}));assert(collisionFree(moving));
 for(const auto& p:moving)assert(!p.rect.overlaps(pin[0]));
 const std::array<Bounds,2> conflictingPins{{{0,0,500,500},{100,100,600,600}}};
 assert(!solvePinned(moving,conflictingPins,{0,0,1600,900}));
}
''',standard='c++20')

    def test_schema_roundtrip_private_export_and_malformed_imports(self):
        header=(ROOT/'source/indra/newview/rpspaces/llrpspacesstate.h').read_text(encoding='utf-8')
        body=(ROOT/'source/indra/newview/rpspaces/llrpspacesstate.cpp').read_text(encoding='utf-8')
        fixture=(ROOT/'tests/support/spaces_llsd_fixture.h').as_posix()
        code='#include "'+fixture+'"\n#include "rpspaces/llrpspacespolicy.h"\n#include <cassert>\n'
        code+=header[re.search(r'namespace RPSpaces\s*\{',header).start():]+body[re.search(r'namespace RPSpaces\s*\{',body).start():]
        code+=r'''
int main(){
 using namespace RPSpaces;Document d=defaults();
 Instance i;i.id="window-1";i.registry="im_session";i.title="PRIVATE_TARGET";i.key=LLSD::uuid("PRIVATE_UUID");
 i.sharedState["tab"]="Recent Items";d.instances.push_back(i);
 Member m;m.instance=i.id;m.normal={.1,.1,.4,.5};m.state["tab"]="Recent Items";
 m.state["folder"]=LLSD::uuid("PRIVATE_FOLDER");m.state["conversation"]=LLSD::uuid("PRIVATE_CONVERSATION");m.state["selection"]=LLSD::uuid("PRIVATE_SELECTION");
 d.spaces.front().windows.push_back(m);
 for(int n=0;n<100;++n){Document loaded;std::string error;assert(parse(serialize(d),loaded,error));d=loaded;}
 assert(d.instances.front().key.isUUID());assert(d.spaces.front().windows.front().normal.left==.1);
 auto portable=serialize(d,true,d.selected);
 for(const auto* value:{"PRIVATE_TARGET","PRIVATE_UUID","PRIVATE_FOLDER","PRIVATE_SELECTION","PRIVATE_CONVERSATION"})assert(!contains(portable,value));
 portable["spaces"][0]["windows"][0]["key"]=LLSD::uuid("INJECTED_UUID");
 Document imported;std::string error;assert(parse(portable,imported,error,true));assert(!contains(serialize(imported,true),"INJECTED_UUID"));
 assert(imported.instances[0].key.isUndefined());assert(imported.spaces[0].windows[0].state["folder"].isUndefined());
 assert(imported.spaces[0].windows[0].state["tab"].asString()=="Recent Items");
 auto malformed=serialize(d);malformed["spaces"][0]["windows"][0]["minimized"]="false";assert(!parse(malformed,imported,error));
 malformed=serialize(d);malformed["spaces"][0]["windows"][0]["scale"]="1";assert(!parse(malformed,imported,error));
 malformed=serialize(d);malformed["instances"][0]["state"]["arbitrary_url"]="https://example.invalid";assert(!parse(malformed,imported,error));
 malformed=serialize(d);malformed["spaces"][0]["windows"][0]["rect"][0]=-1.;assert(!parse(malformed,imported,error));
 malformed=serialize(d);malformed["instances"].append(malformed["instances"][0]);assert(!parse(malformed,imported,error));
}
'''
        policy(code,standard='c++20')

    def test_xml_depth_and_camera_path_bounds_and_wrap(self):
        policy(r'''
#include "rpspaces/llrpspacesxml.h"
#include "rpflow/llrpflowpath.h"
#include <cassert>
#include <string>
#include <limits>
int main(){
 using RPSpacesPolicy::xmlEnvelope;
 assert(xmlEnvelope("<?xml version=\"1.0\"?><llsd><map><key>x</key><string>&lt;x&gt;</string></map></llsd>"));
 assert(!xmlEnvelope("<!DOCTYPE llsd [<!ENTITY x SYSTEM \"file:///bad\">]><llsd/>"));
 assert(!xmlEnvelope("<llsd><array>"));
 std::string deep;for(int n=0;n<17;++n)deep+="<array>";for(int n=0;n<17;++n)deep+="</array>";assert(!xmlEnvelope(deep));
 assert(!xmlEnvelope(std::string(1024*1024+1,'x')));
 RPFlowPath::Path path;path.count=2;path.points[0].time=0.;path.points[1].time=2.;
 path.points[0].yaw=3.;path.points[1].yaw=-3.;path.points[1].position[0]=10.;
 assert(RPFlowPath::valid(path.points[0]));std::size_t cursor=0;
 const auto middle=RPFlowPath::sample(path,1.,cursor);assert(std::abs(middle.position[0]-5.)<1.e-9);assert(middle.yaw>3.);
 RPFlowPath::sample(path,2.,cursor);assert(cursor==1);RPFlowPath::sample(path,0.,cursor);assert(cursor==0);
 path.points[0].fov=std::numeric_limits<double>::quiet_NaN();assert(!RPFlowPath::valid(path.points[0]));
}
''',standard='c++20')

    def test_shared_executor_keeps_live_drafts_and_minimized_geometry(self):
        source=(ROOT/'source/indra/newview/rpmodemanager/llrpmodemanager.cpp').read_text(encoding='utf-8')
        body=source[source.index('void RPModeManager::Snapshot::applyWindows'):source.index('void RPModeManager::Snapshot::restoreUI')]
        policy(r'''
#include <vector>
#include <string>
#include <cassert>
struct LLRect {int x=0,y=0,w=500,h=400;bool operator==(const LLRect&)const=default;};
struct Parent {void sendChildToFront(void*){}};
struct Floater {
 LLRect rect,expanded;bool minimized=false,visible=true,docked=false,hidden=false;
 std::string draft="unsaved text";int closed=0;Parent parent;
 LLRect aeloLayoutRect(){return minimized?expanded:rect;}LLRect aeloSampledScreenRect(){return rect;}bool isDockable(){return true;}bool isDocked(){return docked;}void setDocked(bool v,bool){docked=v;}
 bool isMinimized(){return minimized;}void setMinimized(bool v){if(v&&!minimized){expanded=rect;rect={0,0,100,24};}if(!v&&minimized)rect=expanded;minimized=v;}
 void setShape(LLRect v){rect=v;}void aeloSetLayoutRect(LLRect v){if(minimized)expanded=v;else rect=v;}
 bool getVisible(){return visible;}bool aeloWorkspaceHidden(){return hidden;}void setVisible(bool v){visible=v;hidden=false;}
 void aeloHideToLauncher(){visible=false;hidden=true;}Parent* getParent(){return &parent;}void aeloAnimateFrom(LLRect){}
};
struct Handle {Floater* value;Floater* get()const{return value;}};
struct View {void adjustToFitScreen(Floater*,bool){}} view,*gFloaterView=&view;
namespace RPModeManager {struct Snapshot {struct Window {Handle handle;LLRect rect;bool visible,minimized,docked;};static void applyWindows(const std::vector<Window>& windows,bool animate);};}
'''+body+r'''
int main(){
 Floater f;const LLRect a{20,30,600,430},b{90,60,500,380};
 using W=RPModeManager::Snapshot::Window;
 for(int i=0;i<100;++i){
  RPModeManager::Snapshot::applyWindows(std::vector<W>{{{&f},a,true,true,true}},true);
  assert(f.minimized&&f.expanded==a&&f.docked);
  RPModeManager::Snapshot::applyWindows(std::vector<W>{{{&f},b,true,false,false}},true);
  assert(!f.minimized&&f.rect==b&&!f.docked);
  RPModeManager::Snapshot::applyWindows(std::vector<W>{{{&f},b,false,false,false}},true);
  assert(f.hidden&&f.draft=="unsaved text"&&f.closed==0);
 }
}
''',standard='c++20')

    def test_native_resources_flags_and_registered_widgets(self):
        import re,xml.etree.ElementTree as ET
        nv=ROOT/'source/indra/newview';xui=nv/'skins/default/xui/en'
        resources={p.name:ET.parse(p).getroot() for p in xui.glob('floater_aelo_space*.xml')}
        resources.update({p.name:ET.parse(p).getroot() for p in xui.glob('floater_aelo_flow*.xml')})
        names={n.attrib['name'] for root in resources.values() for n in root.iter() if 'name' in n.attrib}
        for cpp in [* (nv/'rpspaces').glob('*.cpp'),* (nv/'rpflow').glob('*ui.cpp')]:
            text=cpp.read_text(encoding='utf-8')
            for name in re.findall(r'getChild<[^>]+>\("([^"\n]+)"\)',text):
                self.assertIn(name,names,(cpp.name,name))
        setting_map=ET.parse(nv/'app_settings/settings.xml').getroot().find('map')
        settings=dict(zip([k.text for k in list(setting_map)[::2]],list(setting_map)[1::2]))
        for key in ('RPSpacesEnabled','RPFlowEnabled','RPSpacesHotCorner'):
            values=dict(zip([k.text for k in list(settings[key])[::2]],list(settings[key])[1::2]))
            self.assertEqual(values['Value'].text,'0',key)
        dispatch=(nv/'llviewerwindow.cpp').read_text(encoding='utf-8')
        key=dispatch[dispatch.index('bool LLViewerWindow::handleKey(KEY'):dispatch.index('bool LLViewerWindow::handleUnicodeChar')]
        self.assertLess(key.index('triggerGesture(key, mask)'),key.index('RPSpaces::keyDown'))
        self.assertIn('VK_RMENU',key)

    def test_trace_parser_retains_missing_values_and_real_spikes(self):
        collect=module('collect')
        with tempfile.TemporaryDirectory() as folder:
            trace=Path(folder)/'trace.csv'
            trace.write_text('# aelo-flow-1\nframe,wall_ms,flow_ms,gpu_ms,ui_ms\n0,16,.1,-1,.3\n1,55,.2,12,1\n2,101,.4,14,5\n3,nan,.1,1,1\n')
            result=collect.read_trace(trace)
        self.assertEqual(result['frames']['p95'],101)
        self.assertEqual(result['spikes']['50']['count'],2)
        self.assertEqual(result['tasks']['gpu_ms']['samples'],2)
        self.assertEqual(result['invalid_samples'],1)
        self.assertIsNone(result['usable_ms'])

    def test_unmeasured_or_negative_paired_runs_do_not_pass(self):
        collect=module('collect');analyzer=module('analyze')
        self.assertFalse(analyzer.analyze([])['results'])
        runs=[]
        for n in range(5):
            for profile,spike in [('off',.1),('smooth',.2)]:
                runs.append(dict(schema='aelo-flow-result-1',hardware='fixture',scene='fixture',cache='warm',pair=str(n),profile=profile,
                    frames=dict(p99=100),overhead=dict(p95=.1),tasks=dict(ui_ms=dict(worst=1.)),usable_ms=None,
                    spikes={'50':dict(rate=spike)}))
        result=analyzer.analyze(runs)['results'][0]
        self.assertGreater(result['severe_spike_rate_delta'],0)
        self.assertFalse(result['accepted']);self.assertFalse(result['load_to_usable_gate'])

    def test_broad_gate_rejects_missing_scenes_profiles_and_hardware(self):
        gate=module('gate')
        self.assertFalse(gate.evaluate([])['accepted'])
        # Synthetic data exercises gate logic only; it is never a performance artifact.
        runs=[]
        for hardware in ('fixture-a','fixture-b','fixture-c'):
            for scene in gate.SCENES:
                for cache in gate.CACHES:
                    for pair in range(5):
                        for profile in ('off',*gate.PROFILES):
                            runs.append(dict(schema='aelo-flow-result-1',hardware=hardware,
                                scene=scene,cache=cache,pair=str(pair),profile=profile,
                                frames=dict(p99=100),overhead=dict(p95=.1),
                                tasks=dict(ui_ms=dict(worst=1.)),usable_ms=1000,
                                spikes={'50':dict(rate=.2 if profile=='off' else .1)}))
        self.assertTrue(gate.evaluate(runs)['accepted'])
        incomplete=[run for run in runs if run['scene']!='rapid-turns']
        self.assertFalse(gate.evaluate(incomplete)['accepted'])
        self.assertTrue(gate.evaluate(incomplete)['missing_groups'])
        self.assertFalse(gate.evaluate([r for r in runs if r['hardware']!='fixture-c'])['accepted'])
        self.assertFalse(gate.evaluate([r for r in runs if r['profile']!='smooth'])['accepted'])


if __name__=='__main__':unittest.main()
