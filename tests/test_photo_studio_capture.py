"""Photo Studio instant shutter, auto-save and gallery. Source checks only; never builds a viewer."""
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

from test_contact_ui_083 import compile_run

ROOT = Path(__file__).resolve().parents[1]
NV = ROOT / 'source/indra/newview'
MODULE = NV / 'rpphotostudio'
XUI = NV / 'skins/default/xui/en'


class PhotoStudioCapture(unittest.TestCase):
    def test_capture_plan_naming_and_preview_canvases(self):
        compile_run(r'''
#include "rpphotostudio/rpphotocapturepolicy.h"
#include <cassert>
#include <cmath>
using namespace RPPhotoCapturePolicy;
int main(){
 for(int w:{320,1280,1920,2560,3840})for(int h:{240,720,1080,1440,2160})for(double a:{1.,.8,.75,1.5,16./9.,2.4}){
  const auto b=crop(10,20,w,h,a);
  assert(b.w>0&&b.h>0&&b.x>=10&&b.y>=20&&b.x+b.w<=10+w&&b.y+b.h<=20+h&&(b.w==w||b.h==h));
  assert(std::abs(double(b.w)/b.h-a)<=a/b.h+1./b.h+1e-9);
 }
 // Screen size is instant; smaller presets downscale the finished frame.
 auto p=plan(Quality::Screen,16./9.,1920,1080,0,0,false);assert(p.instant&&p.width==1920&&p.height==1080);
 p=plan(Quality::Screen,1.,1920,1080,0,0,false);assert(p.instant&&p.width==1080&&p.height==1080);
 p=plan(Quality::HD,16./9.,2560,1440,0,0,false);assert(p.instant&&p.width==1920&&p.height==1080);
 // Larger than the screen renders at size, up to the snapshot renderer's limit.
 p=plan(Quality::UHD,16./9.,1920,1080,0,0,false);assert(!p.instant&&p.width==3840&&p.height==2160);
 p=plan(Quality::UHD8K,16./9.,1920,1080,0,0,false);assert(!p.instant&&p.width==7680&&p.height==4320);
 p=plan(Quality::Custom,1.,1920,1080,9000,9000,false);assert(!p.instant&&p.width==7680&&p.height==7680);
 // Transparent photos always render and keep the bounded matte size.
 p=plan(Quality::Screen,16./9.,1920,1080,0,0,true);assert(!p.instant&&p.width==1920&&p.height==1080);
 p=plan(Quality::UHD8K,16./9.,1920,1080,0,0,true);assert(!p.instant&&p.width<=4096&&p.height<=4096&&p.width%4==0&&p.height%4==0);
 assert(!plan(Quality::Screen,1.,0,1080,0,0,false).valid()&&!plan(Quality::Custom,1.,100,100,0,0,false).valid());
 assert(quality("4k")==Quality::UHD&&quality("unknown")==Quality::Screen);
 assert(jobLimit(1920,1080)==kMaxJobs&&jobLimit(7680,4320)==1);
 assert(extension("jpg",false)=="jpg"&&extension("jpg",true)=="png"&&extension("png",false)=="png");
 assert(fileName(2026,11,23,21,5,7,1,"png")=="Aelo_2026-11-23_21-05-07.png");
 assert(fileName(2026,11,23,21,5,7,3,"jpg")=="Aelo_2026-11-23_21-05-07_3.jpg");
 for(int w=1;w<=7680;w+=97)for(int h=1;h<=7680;h+=113)for(int m:{192,1024,2048}){
  const auto f=fit(w,h,m);
  assert(f.valid()&&f.width<=m&&f.height<=m&&f.width<=f.texture_width&&f.height<=f.texture_height);
  assert((f.texture_width&(f.texture_width-1))==0&&(f.texture_height&(f.texture_height-1))==0&&f.texture_width<=4096);
  const auto u=used(f);const auto c=cover(u,f.aspect,1.);
  assert(c.left>=u.left&&c.right<=u.right&&c.bottom>=u.bottom&&c.top<=u.top&&c.right>c.left&&c.top>c.bottom);
 }
 assert(!fit(0,10,100).valid()&&!fit(20000,10,100).valid());
 assert(shortPath("C:/short",40)=="C:/short");
 assert(ratio("square",2.)==1.&&ratio("screen",2.)==2.&&ratio("screen",0.)>1.7);
}
''')

    def test_instant_shutter_reads_the_finished_world_frame_before_hud_and_ui(self):
        display = (NV / 'llviewerdisplay.cpp').read_text(encoding='utf-8')
        start = display.index('void render_ui(F32 zoom_factor, int subfield)')
        body = display[start:display.index('void swap()', start)]
        finalize = body.index('gPipeline.renderFinalize();')
        hook = body.index('RPPhotoCapture::frame();')
        self.assertLess(finalize, hook)
        self.assertLess(hook, body.index('render_hud_elements();'))
        self.assertLess(hook, body.index('render_ui_2d();'))
        self.assertIn('if (!gSnapshot)', body[finalize:hook])
        capture = (MODULE / 'rpphotocapture.cpp').read_text(encoding='utf-8')
        frame = capture[capture.index('void frame()'):capture.index('Poll poll(')]
        # Asynchronous: read into a pixel buffer with a fence; never map or wait in the render hook.
        self.assertIn('glReadPixels(left, bottom, box.w, box.h, GL_RGB, GL_UNSIGNED_BYTE, nullptr);', frame)
        self.assertIn('glFenceSync(', frame)
        for blocking in ('glMapBufferRange', 'glClientWaitSync', 'glFinish'):
            self.assertNotIn(blocking, frame)
        poll = capture[capture.index('Poll poll('):capture.index('void cancel()')]
        self.assertIn('glClientWaitSync(s.fence, GL_SYNC_FLUSH_COMMANDS_BIT, 0)', poll)
        # Scaling, previews and file writing happen in develop(), which runs on a worker.
        studio = (MODULE / 'rpphotostudio.cpp').read_text(encoding='utf-8')
        self.assertIn('main->postTo(worker,[job](){return RPPhotoCapture::develop(job);}', studio)

    def test_phone_shutter_saves_without_dialogs_and_never_overwrites(self):
        host = (NV / 'llaelophotostudio.cpp').read_text(encoding='utf-8')
        capture = host[host.index('void LLFloaterAeloPhotoStudio::capture(bool save){'):host.index('void LLFloaterAeloPhotoStudio::savePhoto(')]
        self.assertIn('if(save){auto& picker', capture)
        keys = host[host.index('bool LLFloaterAeloPhotoStudio::handleKeyHere('):]
        self.assertIn('capture(!phone)', keys)
        studio = (MODULE / 'rpphotostudio.cpp').read_text(encoding='utf-8')
        self.assertIn('if(!mHeld)mHost.capture(false)', studio)
        shoot = studio[studio.index('bool RPPhotoStudio::Controller::shoot('):studio.index('void RPPhotoStudio::Controller::developed(')]
        self.assertNotIn('getSaveFile', shoot)
        capture_source = (MODULE / 'rpphotocapture.cpp').read_text(encoding='utf-8')
        write = capture_source[capture_source.index('bool writeFile('):capture_source.index('bool arm(')]
        self.assertIn('fs::exists(target, code)', write)
        self.assertLess(write.index('fs::exists(target, code)'), write.index('fs::rename(temporary, target, code)'))

    def test_settings_bindings_and_gallery_resources(self):
        settings = ET.parse(NV / 'app_settings/settings.xml').getroot().find('map')
        values = {}
        items = list(settings)
        for i in range(0, len(items), 2):
            entry = items[i + 1]
            children = list(entry)
            value = children[children.index(next(c for c in children if c.text == 'Value')) + 1]
            values[items[i].text] = value.text or ''
        expected = {'RPPhotoStudioAutoSave': '1', 'RPPhotoStudioFolder': '', 'RPPhotoStudioFormat': 'png',
                    'RPPhotoStudioQuality': 'screen', 'RPPhotoStudioAspect': 'screen', 'RPPhotoStudioReviewAfterShot': '0'}
        for key, value in expected.items():
            self.assertEqual(values.get(key), value, key)
        for key in ('QuietSnapshotsToDisk', 'UISndSnapshot'):
            self.assertIn(key, values)
        panel = ET.parse(XUI / 'panel_rp_photo_studio.xml').getroot()
        for node in panel.iter():
            if node.get('control_name'):
                self.assertIn(node.get('control_name'), values)
        names = {n.get('name') for n in panel.iter()}
        for name in ('rp_gallery_anchor', 'rp_shutter_anchor', 'rp_aspect', 'rp_quality', 'rp_status_pill',
                     'rp_filmstrip_anchor', 'rp_open_folder', 'rp_change_folder', 'rp_autosave', 'rp_format'):
            self.assertIn(name, names)
        quality = {n.get('value') for n in panel.find('.//combo_box[@name="rp_quality"]')}
        self.assertEqual(quality, {'screen', 'hd', '2k', '4k', '8k', 'custom'})
        aspects = {n.get('value') for n in panel.find('.//combo_box[@name="rp_aspect"]')}
        classic = {n.get('value') for n in ET.parse(XUI / 'floater_aelo_photo_studio.xml').getroot().find('.//combo_box[@name="aspect"]')}
        self.assertLessEqual(aspects, classic)
        studio = (MODULE / 'rpphotostudio.cpp').read_text(encoding='utf-8')
        tools = re.search(r'toolIds\[RPPhotoStudio::kTools\]=\{([^}]+)\}', studio).group(1)
        for tool in re.findall(r'"([^"]+)"', tools):
            self.assertIn(tool, names)


if __name__ == '__main__':
    unittest.main()
