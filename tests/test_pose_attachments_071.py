"""Compile the actual avatar idle-update ordering against attachment/render stubs."""
from pathlib import Path
import subprocess,tempfile,unittest
R=Path(__file__).resolve().parents[1]
class Attachments(unittest.TestCase):
 def test_final_pose_reaches_attachment_update(self):
  s=(R/'source/indra/newview/llvoavatar.cpp').read_text();start=s.index('    idleUpdateVoiceVisualizer(voice_enabled, hud_name_pos);');end=s.index('    idleUpdateNameTag(hud_name_pos);',start)+len('    idleUpdateNameTag(hud_name_pos);');body=s[start:end]
  pre='''#include <cassert>
struct Avatar;namespace AurexaPose {bool isTarget(const Avatar&);bool afterUpdate(Avatar&);}
struct Root {int local=10,world=10;void updateWorldMatrixChildren(){world=local;}};
struct Avatar {Root root;Root* mRoot=&root;bool target=false,applied=true,mNeedsImpostorUpdate=false,mNeedsSkin=false;int attachment=0,updates=0,atNameTag=0;
void idleUpdateVoiceVisualizer(bool,int){} void idleUpdateAppearanceAnimation(){root.local=11;}void idleUpdateLipSync(bool){root.local=12;}void idleUpdateLoadingEffect(){}void idleUpdateBelowWater(){}void idleUpdateWindEffect(){}void updateHeadOffset(){}
void idleUpdateMisc(bool detailed){++updates;if(detailed)attachment=root.world;}void idleUpdateNameTag(int){atNameTag=attachment;}
void tick(bool detailed_update){bool voice_enabled=true;int hud_name_pos=0;
'''
  post='''}};
namespace AurexaPose {bool isTarget(const Avatar&a){return a.target;}bool afterUpdate(Avatar&a){if(!a.target||!a.applied)return false;a.root.local=42;return true;}}
int main(){
 for(bool detail:{false,true}){Avatar a;a.target=true;a.tick(detail);assert(a.attachment==42&&a.atNameTag==42&&a.updates==1&&a.mNeedsSkin&&a.mNeedsImpostorUpdate);}
 Avatar normal;normal.tick(true);assert(normal.attachment==10&&normal.updates==1&&!normal.mNeedsSkin);
 Avatar stopped;stopped.target=true;stopped.applied=false;stopped.tick(true);assert(stopped.updates==1&&stopped.attachment==10);
 Avatar other;other.tick(false);assert(other.updates==1&&other.attachment==0);
}
'''
  pre='#include <initializer_list>\n'+pre
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'test.cpp').write_text(pre+body+post)
   subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',str(p/'test.cpp'),'-o',str(p/'test')],check=True);subprocess.run([str(p/'test')],check=True)
 def test_pose_bypasses_attachment_visibility_and_damping(self):
  s=(R/'source/indra/newview/llvoavatar.cpp').read_text();s=s[s.index('void LLVOAvatar::idleUpdateMisc('):];s=s[:s.index('\nvoid LLVOAvatar::',5)]
  self.assertIn('isVisible() || mNeedsAnimUpdate || posing',s);self.assertIn('if (attachment_selected || posing)',s);self.assertIn('gPipeline.updateMoveNormalAsync(attached_object->mDrawable)',s)
 def test_windows_loader_native_string_and_point_types(self):
  s=(R/'source/indra/llwindow/llaurexasplashwin32.h').read_text()
  self.assertNotIn('utf8str_to_utf16str',s);self.assertIn('const std::wstring path=ll_convert<std::wstring>(mConfig.logo)',s);self.assertIn('mStatus=ll_convert<std::wstring>(text)',s);self.assertIn('POINT pos{',s);self.assertNotIn('const POINT pos{',s)
if __name__=='__main__':unittest.main()
