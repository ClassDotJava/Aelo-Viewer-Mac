"""Check example pack assets and native layout bounds without building Aelo."""
from pathlib import Path
import json
import struct
import unittest

from test_roleplay_stickers_083 import policy


ROOT = Path(__file__).resolve().parents[1]
PACKS = ROOT / "design/premium-hud-packs"


class HudPacks(unittest.TestCase):
    def test_examples_provide_bounded_art_and_different_layouts(self):
        if not PACKS.is_dir():
            self.skipTest("Example packs are distributed separately from the viewer source")
        layouts = set()
        for folder in sorted(path.parent for path in PACKS.glob("*/theme.json")):
            theme = json.loads((folder / "theme.json").read_text(encoding="utf-8"))
            with self.subTest(pack=folder.name):
                self.assertEqual(theme["id"], folder.name)
                layout = theme["layout"]
                layouts.add((layout["align"], layout.get("split", 0), layout.get("arc", 0)))
                pixels = 0
                for path in theme["artwork"].values():
                    content = (folder / path).read_bytes()
                    self.assertEqual(content[:16], b"\x89PNG\r\n\x1a\n\0\0\0\x0dIHDR")
                    width, height = struct.unpack(">II", content[16:24])
                    self.assertTrue(0 < width <= 2048 and 0 < height <= 2048)
                    self.assertLessEqual(len(content), 4 * 1024 * 1024)
                    pixels += (1 << (width - 1).bit_length()) * (1 << (height - 1).bit_length())
                self.assertLessEqual(pixels, 4 * 1024 * 1024)
        self.assertGreaterEqual(len(layouts), 3)

    def test_split_arc_and_offset_reserve_real_button_bounds(self):
        policy(r'''
#include "llrphudlayout.h"
#include <cassert>
int main()
{
    using namespace RPHudLayout;
    const std::array<int, 10> sizes{24,64,36,42,31,50,24,44,54,60};
    for (int width : {240, 320, 640, 960, 1280, 1920, 2560, 3840})
    for (int alignment : {-1,0,1})
    for (int arc : {0,21,24})
    for (int split : {0,34,46})
    for (int inset : {8,24,36})
    {
        const int gap = 11;
        const int overflow = 40;
        const auto row = fitActions(width, sizes, int(sizes.size()), overflow, gap, split, inset);
        const auto hud = arrangeRow(width, 540, row, 60, alignment, inset, arc, gap);
        assert(hud.screen.contains(hud.actions));
        assert(hud.actions.left >= inset && hud.actions.right <= width - inset);
        assert(!hud.chiclets.overlaps(hud.actions));
        assert(!hud.walk.overlaps(hud.actions));
        int x = hud.actions.left;
        for (int i=0; i<row.visible; ++i)
        {
            if (i == splitAfter) x += split;
            const int y = hud.actions.bottom + lift(i, row.visible + 1, arc);
            assert(hud.actions.contains({x,y,x+sizes[i],y+sizes[i]}));
            x += sizes[i] + hud.actionGap;
        }
        assert(x + overflow == hud.actions.right);
        assert(hud.actions.contains({x,hud.actions.bottom,x+overflow,hud.actions.bottom+overflow}));
    }
}
''')


if __name__ == "__main__":
    unittest.main()
