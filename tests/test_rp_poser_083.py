"""Focused tests for the projected pose handles and Snapshot Studio XUI."""
import os
import unittest
import xml.etree.ElementTree as ET

from test_contact_ui_083 import NV, compile_run


class ProjectedPoser(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "MSVC source harness")
    def test_rotation_ring_projects_and_drags_in_three_dimensions(self):
        compile_run(r'''
#include "rpposergizmo.h"
#include <cassert>

using namespace RPPoser;

int main()
{
    RotationRing ring;
    ring.build({{1.f, 0.f}, 0.f}, {{0.f, 1.f}, 0.f}, 50.f);
    float phase = 0.f;
    assert(ring.distanceTo({0.f, 50.f}, phase) < .01f);
    assert(std::abs(phase - RotationRing::turn / 4.f) < .01f);
    assert(ring.distanceTo({0.f, 0.f}, phase) > 2400.f);
    assert(std::abs(ring.dragRadians(0.f, {0.f, 10.f}) - .2f) < .001f);
    assert(std::abs(ring.dragRadians(0.f, {0.f, -10.f}) + .2f) < .001f);

    ring.build({{1.f, 0.f}, 0.f}, {{0.f, .5f}, .866f}, 50.f);
    assert(ring.distanceTo({0.f, 25.f}, phase) < .01f);
    assert(ring.depth[12] > .8f && ring.depth[36] < -.8f);

    ring.build({{1.f, 0.f}, 0.f}, {{0.f, 0.f}, 1.f}, 50.f);
    assert(ring.distanceTo({50.f, 0.f}, phase) < .01f);
    assert(std::abs(ring.dragRadians(phase, {-10.f, 0.f}) + .2f) < .001f);
    assert(ring.dragRadians(phase, {0.f, 10.f}) == 0.f);
}
''')

    def test_photo_pose_controls_fit_the_scrolling_panel(self):
        root = ET.parse(NV / "skins/default/xui/en/floater_aelo_photo_studio.xml")
        panel = root.find(".//panel[@name='posing_content']")
        names = {child.get("name") for child in panel}
        self.assertTrue({"pose_bone", "pose_rotate", "pose_move", "pose_x", "pose_y", "pose_z"} <= names)
        rects = []
        for child in panel:
            left, top, width, height = (int(child.get(key)) for key in ("left", "top", "width", "height"))
            right, bottom = left + width, top + height
            self.assertLessEqual(right, int(panel.get("width")))
            self.assertLessEqual(bottom, int(panel.get("height")))
            for x1, y1, x2, y2 in rects:
                self.assertTrue(right <= x1 or x2 <= left or bottom <= y1 or y2 <= top, child.get("name"))
            rects.append((left, top, right, bottom))


if __name__ == "__main__":
    unittest.main()
