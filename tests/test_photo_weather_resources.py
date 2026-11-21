"""Validate shipped controls and entry points without starting the viewer."""
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NV = ROOT / 'source/indra/newview'
XUI = NV / 'skins/default/xui/en'
TOOLS = {'photo_session': 'llaelophotosession', 'weather': 'llaeloweather',
         'surface_placement': 'llaelosurfaceplacement'}


class PhotoWeatherResources(unittest.TestCase):
    def test_shipped_bindings_and_build_registration(self):
        registry = (NV / 'llviewerfloaterreg.cpp').read_text()
        cmake = (NV / 'CMakeLists.txt').read_text()
        for tool, source in TOOLS.items():
            resource = 'floater_aelo_' + tool + '.xml'
            root = ET.parse(XUI / resource).getroot()
            names = [node.get('name') for node in root if node.get('name')]
            self.assertEqual(len(names), len(set(names)), resource)
            cpp = (NV / (source + '.cpp')).read_text(encoding='utf-8')
            bindings = set(re.findall(r'getChild<[^>]+>\("([^"]+)"\)', cpp))
            self.assertFalse(bindings - set(names), (resource, bindings - set(names)))
            self.assertIn('"' + resource + '"', registry)
            self.assertIn(source + '.cpp', cmake)
            self.assertIn(source + '.h', cmake)

    def test_controls_fit_without_overlap(self):
        for tool in TOOLS:
            root = ET.parse(XUI / ('floater_aelo_' + tool + '.xml')).getroot()
            width, height = int(root.get('width')), int(root.get('height'))
            rectangles = []
            for node in root:
                x, y, w, h = [int(node.get(key)) for key in ('left', 'top', 'width', 'height')]
                self.assertGreaterEqual(x, 10, node.get('name'))
                self.assertGreaterEqual(y, 30, node.get('name'))
                self.assertLessEqual(x + w, width - 10, node.get('name'))
                self.assertLessEqual(y + h, height - 10, node.get('name'))
                for name, a, b, c, d in rectangles:
                    self.assertFalse(x < c and x + w > a and y < d and y + h > b,
                                     (tool, name, node.get('name')))
                rectangles.append((node.get('name'), x, y, x + w, y + h))

    def test_weather_settings_and_capture_consent(self):
        settings = ET.parse(NV / 'app_settings/settings.xml').getroot().find('map')
        entries = list(settings)
        values = {entries[i].text: entries[i + 1] for i in range(0, len(entries), 2)}
        for node in ET.parse(XUI / 'floater_aelo_weather.xml').getroot():
            if node.get('control_name'):
                self.assertIn(node.get('control_name'), values)
        enabled = list(values['AeloWeatherEnabled'])
        enabled = {enabled[i].text: enabled[i + 1].text for i in range(0, len(enabled), 2)}
        self.assertEqual(enabled['Value'], '0')
        self.assertEqual(enabled['Persist'], '0')
        session = ET.parse(XUI / 'floater_aelo_photo_session.xml').getroot()
        for name in ('follow_camera', 'follow_pose'):
            self.assertEqual(session.find("check_box[@name='" + name + "']").get('initial_value'), 'false')
        notice = ET.parse(XUI / 'notifications.xml').getroot().find("notification[@name='AeloPhotoSessionInvite']")
        self.assertIsNotNone(notice)
        self.assertIn('preview', ''.join(notice.itertext()).lower())


if __name__ == '__main__':
    unittest.main()
