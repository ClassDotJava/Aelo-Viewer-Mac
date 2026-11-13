"""Check badge assets and native name-side placement without linking the viewer."""
import ast
import os
import re
import struct
import unittest
import xml.etree.ElementTree as ET

from test_contact_ui_083 import NV, compile_run


class InlineBadges(unittest.TestCase):
    def test_inline_symbols_have_registered_transparent_assets(self):
        textures = NV / 'skins/default/textures'
        entries = {node.get('name'): node for node in ET.parse(textures / 'textures.xml').getroot()}
        for icon in ('Check', 'Star', 'Diamond', 'Heart'):
            entry = entries['AeloAccountBadge' + icon]
            png = (textures / entry.get('file_name')).read_bytes()
            self.assertEqual(png[:8], b'\x89PNG\r\n\x1a\n')
            self.assertEqual(struct.unpack('>IIBB', png[16:26]), (64, 64, 8, 6))

    def test_artwork_matches_the_website_preview(self):
        textures = NV / 'skins/default/textures'
        web = NV.parents[2] / 'Decoration-Shop/badge-art'
        source = (NV / 'rpsocial.cpp').read_text(encoding='utf-8')
        block = re.search(r'badgeArtwork\s*=\s*\{(.*?)\}', source, re.S)
        keys = re.findall(r'"([a-z-]+)"', block.group(1))
        backend = ast.parse((web.parent / 'rp_social.py').read_text(encoding='utf-8'))
        catalogue = next(ast.literal_eval(node.value) for node in backend.body
                         if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and
                            t.id == 'ARTWORK' for t in node.targets))
        self.assertEqual(set(keys), set(catalogue))
        entries = {node.get('name'): node.get('file_name') for node in ET.parse(textures / 'textures.xml').getroot()}
        self.assertEqual(len(set(keys)), 22)
        for key in keys:
            png = (textures / entries['AeloBadgeArt_' + key]).read_bytes()
            self.assertEqual(png, (web / (key + '.png')).read_bytes())
            self.assertEqual(struct.unpack('>IIBB', png[16:26]), (128, 128, 8, 6))

    @unittest.skipUnless(os.name == 'nt', 'MSVC source harness')
    def test_badge_is_beside_short_names_and_stays_inside_long_name_slot(self):
        source = (NV / 'rpsocial.cpp').read_text(encoding='utf-8')
        begin = source.index('void RPSocial::drawNameBadge(')
        end = source.index('LLColor4 RPSocial::badgeInk(', begin)
        compile_run(r'''
#include <algorithm>
#include <cassert>

using S32 = int;
using F32 = float;
using std::min;
S32 llmin(S32 a, S32 b) { return min(a,b); }
struct LLRect
{
    S32 mLeft,mRight,mTop,mBottom;
    S32 getWidth() const { return mRight-mLeft; }
    S32 getCenterY() const { return (mTop+mBottom)/2; }
};
struct LLColor4
{
    F32 alpha=1.f;
    static const LLColor4 white;
};
LLColor4 operator%(const LLColor4&,F32 alpha) { return {alpha}; }
const LLColor4 LLColor4::white{};
struct Image
{
    S32 x=0,y=0,w=0,h=0,draws=0;
    void draw(S32 left,S32 bottom,S32 width,S32 height,const LLColor4&)
    {
        x=left; y=bottom; w=width; h=height; ++draws;
    }
} rendered;
namespace RPSocial
{
enum class BadgeMark { None,Check };
constexpr S32 BADGE_GAP=4;
struct BadgeAppearance
{
    BadgeMark mark;
    S32 pixels;
    explicit operator bool() const { return mark!=BadgeMark::None; }
    S32 space() const { return *this ? pixels+BADGE_GAP : 0; }
};
Image* badgeImage(BadgeMark) { return &rendered; }
void drawNameBadge(BadgeAppearance,const LLRect&,S32,F32);
}
''' + source[begin:end] + r'''
int main()
{
    using namespace RPSocial;
    const LLRect name{20,200,24,4};
    const BadgeAppearance chat{BadgeMark::Check,18};
    const BadgeAppearance profile{BadgeMark::Check,32};
    drawNameBadge({BadgeMark::None,0},name,65,1.f);
    drawNameBadge(chat,name,0,1.f);
    assert(rendered.draws==0);
    drawNameBadge(chat,name,65,1.f);
    assert(rendered.x==89 && rendered.y==5 && rendered.w==18 && rendered.h==18);
    drawNameBadge(profile,name,310,1.f);
    assert(rendered.x+rendered.w==name.mRight+profile.space() && rendered.draws==2);
}
''')


if __name__ == '__main__':
    unittest.main()
