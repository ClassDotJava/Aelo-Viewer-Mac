"""Exercise the origin geometry without starting the viewer."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

from test_contact_ui_083 import compile_run, NV, UI


def run_geometry(source):
    if os.name == 'nt':
        compile_run(source)
        return
    with tempfile.TemporaryDirectory() as folder:
        test = Path(folder) / 'motion'
        cpp = test.with_suffix('.cpp')
        cpp.write_text(source, encoding='utf-8')
        subprocess.run(['c++', '-std=c++17', '-Wall', '-Wextra', '-Werror', str(cpp), '-o', str(test)], check=True)
        subprocess.run([str(test)], check=True)


class OriginMotion(unittest.TestCase):
    def test_inventory_item_menus_select_only_opacity_motion(self):
        xui = NV / 'skins/default/xui/en'
        for name in ('menu_inventory.xml', 'menu_gallery_inventory.xml'):
            with self.subTest(name=name):
                menu = ET.parse(xui / name).getroot()
                self.assertEqual(menu.get('opacity_only_popup'), 'true')
        source = (UI / 'llaelomotionrender.h').read_text(encoding='utf-8')
        opened = source.split('inline void open(', 1)[1].split('inline void close(', 1)[0]
        self.assertIn('surface.recipe.style = Style::Fade;', opened)
        self.assertIn('surface.recipe.overshoot = 0.f;', opened)
        geometry = (UI / 'llaelooriginmotion.h').read_text(encoding='utf-8')
        self.assertIn('if (style == Style::Fade)', geometry)

    def test_system_motion_preference_and_viewer_reduced_motion(self):
        source = (UI / 'llaelooriginmotion.h').read_text(encoding='utf-8')
        settings = 'struct Settings' + source.split('struct Settings', 1)[1].split('inline float ease(', 1)[0]
        preferences = 'inline int level()' + source.split('inline int level()', 1)[1].split('inline bool available()', 1)[0]
        preferences += 'inline bool userReducedMotion()' + source.split('inline bool userReducedMotion()', 1)[1].split('return recipe;', 1)[0] + 'return recipe;\n}'
        defaults = (UI / 'llaeloshopdesigntokens.h').read_text(encoding='utf-8').replace('#pragma once', '')
        run_geometry(defaults + r'''
#include <algorithm>
#include <cassert>
#include <string_view>
using S32 = int;
using F32 = float;
bool reduceInterfaceMotion = false;
bool followSystemMotion = true;
template<class T> struct LLUICachedControl {
    std::string_view key;
    T value;
    LLUICachedControl(const char* name, T fallback) : key(name), value(fallback) {}
    operator T() const {
        if (key == "AurexaReducedMotion") return static_cast<T>(reduceInterfaceMotion);
        if (key == "AeloWindowMotionFollowSystem") return static_cast<T>(followSystemMotion);
        return value;
    }
};
enum class Style { Scale, Fade, Genie };
''' + settings + '''
const Settings* (*themeSettings)() = nullptr;
bool adaptive = false;
''' + preferences + r'''
int main() {
    assert(configuredSettings(false).style == Style::Scale);
    assert(configuredSettings(true).style == Style::Fade);
    followSystemMotion = false;
    assert(configuredSettings(true).style == Style::Scale);
    reduceInterfaceMotion = true;
    assert(configuredSettings(true).style == Style::Fade);
    assert(configuredSettings(false).style == Style::Fade);
}
''')

    def test_replay_uses_a_native_preview_larger_than_its_launcher(self):
        xui = NV / 'skins/default/xui/en'
        studio = ET.parse(xui / 'floater_aurexa_theme.xml')
        button = studio.find(".//button[@name='window_motion_replay']")
        checkbox = studio.find(".//check_box[@name='window_motion_follow_system']")
        self.assertEqual(checkbox.attrib['control_name'], 'AeloWindowMotionFollowSystem')
        preview = ET.parse(xui / 'floater_aelo_window_motion_preview.xml').getroot()
        self.assertEqual(preview.tag, 'floater')
        self.assertGreater(int(preview.attrib['width']), 3 * int(button.attrib['width']))
        self.assertGreater(int(preview.attrib['height']), 6 * int(button.attrib['height']))
        theme = (NV / 'llaurexatheme.cpp').read_text(encoding='utf-8')
        self.assertIn('LLFloaterReg::showInstance(motionPreviewName', theme)
        self.assertIn('LLFloater::onClickClose(preview)', theme)

    def test_bounds_and_reversal_at_supported_resolutions_and_scales(self):
        source = (UI / 'llaelooriginmotion.h').read_text(encoding='utf-8')
        geometry = 'struct Settings' + source.split('struct Settings', 1)[1].split('inline Anchor currentWidget;', 1)[0]
        defaults = (UI / 'llaeloshopdesigntokens.h').read_text(encoding='utf-8').replace('#pragma once', '')
        run_geometry(defaults + r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <initializer_list>
struct LLRect {
    int mLeft=0, mTop=0, mRight=0, mBottom=0;
    int getWidth() const { return mRight-mLeft; }
    int getHeight() const { return mTop-mBottom; }
    bool isEmpty() const { return getWidth()<=0 || getHeight()<=0; }
};
namespace AeloOriginMotion { enum class Style { Scale, Fade, Genie };
''' + geometry + r'''
}
int main(){
    using namespace AeloOriginMotion;
    const auto normal = settings(false), reduced = settings(true);
    const auto near = [](float a,float b){return std::abs(a-b)<.001f;};
    assert(normal.open == .3f && normal.close == .2f);
    assert(reduced.open == .08f && reduced.overshoot == 0.f);
    for(int resolution : {1080,1440,2160}) for(float scale : {.6f,1.f,1.5f}){
        const LLRect target{resolution/4,resolution*3/4,resolution/2,resolution/3};
        const LLRect anchor{37,44,37+int(35.f*scale),44-int(23.f*scale)};
        const auto start = pose(target,anchor,0.f,normal.style);
        assert(near(start.scaleX*target.mLeft+start.x,float(anchor.mLeft)));
        assert(near(start.scaleY*target.mTop+start.y,float(anchor.mTop)));
        assert(near(start.scaleX*target.mRight+start.x,float(anchor.mRight)));
        assert(near(start.scaleY*target.mBottom+start.y,float(anchor.mBottom)));
        const auto end = pose(target,anchor,1.f,normal.style);
        assert(end.scaleX == 1.f && end.scaleY == 1.f && end.alpha == 1.f);
        assert(end.x == 0.f && end.y == 0.f);
        const float opened = progress(0.f,1.f,.38f,normal);
        const float reversed = progress(opened,0.f,0.f,normal);
        assert(opened == reversed);
        const float closed = progress(reversed,0.f,1.f,normal);
        assert(closed == 0.f);
        const auto fade = pose(target,anchor,progress(0.f,1.f,.5f,reduced),reduced.style);
        assert(fade.scaleX == 1.f && fade.scaleY == 1.f && fade.x == 0.f && fade.y == 0.f);
        assert(fade.alpha == .5f);
        auto moving = anchor;
        moving.mLeft += 14; moving.mRight += 14;
        const auto oldSource = pose(target,anchor,.5f,normal.style);
        const auto newSource = pose(target,moving,.5f,normal.style);
        assert(near(newSource.x - oldSource.x,7.f));
        const auto fallback = pose(target,{},0.f,normal.style);
        assert(near(fallback.scaleX,.94f) && near(fallback.scaleY,.94f));
        const auto midpoint = pose(target,anchor,.45f,Style::Genie);
        assert(midpoint.pinch > .4f && midpoint.rowWidth(0.f) < .6f);
        assert(midpoint.rowWidth(1.f) == 1.f);
        assert(pose(target,anchor,1.f,Style::Genie).pinch == 0.f);
        assert(pose(target,anchor,0.f,Style::Genie).pinch == 0.f);
        const float center = (float(target.mLeft) + float(target.mRight)) * .5f;
        for(float row : {0.f,.25f,.5f,.75f,1.f})
            for(float x : {float(target.mLeft),center,float(target.mRight)})
                assert(near(x,midpoint.xFrom(midpoint.xAt(x,center,row),center,row)));
    }
}
''')

    def test_common_routes_share_origin(self):
        floater = (UI / 'llfloater.cpp').read_text(encoding='utf-8')
        registry = (UI / 'llfloaterreg.cpp').read_text(encoding='utf-8')
        orbit = (NV / 'llrptopbar.cpp').read_text(encoding='utf-8')
        self.assertIn('AeloOriginMotion::progress', floater)
        self.assertIn('AeloOriginMotion::progress', orbit)
        self.assertIn('case CloseAction::Minimize: setMinimized(true); break;', floater)
        self.assertIn('window->startCloseMotion(LLFloater::CloseAction::Hosted)', registry)
        self.assertIn('mapFloaterPointer(viewp, local_x, local_y)', (UI / 'llview.cpp').read_text(encoding='utf-8'))
        self.assertIn('AeloMotionRender::surface(*viewp', (UI / 'llview.cpp').read_text(encoding='utf-8'))
        self.assertIn('AeloMotionRender::tabs', (UI / 'lltabcontainer.cpp').read_text(encoding='utf-8'))
        for source in ('llmenugl.cpp', 'llcombobox.cpp', 'lltooltip.cpp'):
            implementation = (UI / source).read_text(encoding='utf-8')
            self.assertIn('AeloMotionRender::open', implementation)
            self.assertIn('AeloMotionRender::close', implementation)

    def test_edit_studio_routes_wheel_away_from_hidden_controls_and_editable_fields(self):
        viewer = (NV / 'llviewerwindow.cpp').read_text(encoding='utf-8')
        capture = viewer.split('LLMouseHandler* activeMouseCapture()', 1)[1].split('void capturedPointer', 1)[0]
        self.assertIn('!view->isAvailable()', capture)
        self.assertIn('setMouseCapture(nullptr)', capture)
        wheel = viewer.split('void LLViewerWindow::handleScrollWheel(S32 clicks)', 1)[1].split('void LLViewerWindow::handleScrollHWheel', 1)[0]
        self.assertIn('activeMouseCapture()', wheel)
        build = (NV / 'llaelobuildtools.h').read_text(encoding='utf-8')
        scroll = build.split('bool handleScrollWheel(', 1)[1].split('void draw()', 1)[0]
        self.assertIn('viewport.pointInRect(x, y)', scroll)
        self.assertIn('page.panel->getName() == "Contents"', scroll)
        self.assertLess(scroll.index('bar->handleScrollWheel'), scroll.rindex('LLFloaterTools::handleScrollWheel'))

    def test_edit_studio_deselection_clears_the_fields_and_preserves_the_viewport(self):
        source = (NV / 'llaeloformlayout.h').read_text(encoding='utf-8')
        wrapper = 'class PropertyScroll' + source.split('class PropertyScroll', 1)[1].split('inline LLScrollContainer* makeScrollable', 1)[0]
        run_geometry(r'''
#include <cassert>
#include <vector>
class LLView;
template<class T> struct LLHandle {
    T* view;
    T* get() const { return view; }
};
class LLView {
public:
    bool mEnabled = true;
    virtual void setEnabled(bool enabled) { mEnabled = enabled; }
};
class LLUICtrl : public LLView {
public:
    bool focused = true;
    bool cleared = false;
    LLHandle<LLView> getHandle() { return {this}; }
    void setFocus(bool value) { focused = value; }
    virtual void clear() { cleared = true; }
};
class LLPanel {
public:
    std::vector<LLUICtrl*> controls;
    const auto& getCtrlList() const { return controls; }
};
class LLScrollContainer : public LLUICtrl {
public:
    struct Params {};
    explicit LLScrollContainer(const Params&) {}
};
''' + wrapper + r'''
int main() {
    LLUICtrl texture, permission, sectionHeading;
    LLPanel panel{{&texture, &permission}};
    PropertyScroll viewport(LLScrollContainer::Params{});
    viewport.bindControls(panel);
    panel.controls.push_back(&sectionHeading);
    viewport.setEnabled(false);
    viewport.clear();
    assert(viewport.mEnabled);
    assert(!texture.mEnabled && !texture.focused && texture.cleared);
    assert(!permission.mEnabled && sectionHeading.mEnabled && !sectionHeading.cleared);
    texture.setEnabled(true);
    assert(texture.mEnabled && viewport.mEnabled && !permission.mEnabled);
}
''')
