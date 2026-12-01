import build_test_support
import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import build_macos as build
import package_macos as package
import PREPARE_MAC_REPOSITORY as prep
ROOT=Path(__file__).resolve().parents[1]
class UpdateTests(unittest.TestCase):
 def test_xcode_discovery(self):
  with tempfile.TemporaryDirectory() as d:
   apps=Path(d)
   for version in ('16.4','26.3','26.4'):
    p=apps/('Xcode_'+version+'.app')/'Contents/Developer/usr/bin/xcodebuild';p.parent.mkdir(parents=True);p.touch()
   def version(args,**kw):return 'Xcode '+str(args[0]).split('Xcode_')[1].split('.app')[0]
   with patch.object(build.common,'run',side_effect=version):
    env={};chosen=build.select_xcode(env,applications=apps)
    self.assertIn('26.3',chosen);self.assertEqual(env['DEVELOPER_DIR'],chosen)
    self.assertIn('26.4',build.select_xcode({},apps/'Xcode_26.4.app',apps))
    with self.assertRaisesRegex(RuntimeError,'No supported'):build.select_xcode({'DEVELOPER_DIR':str(apps/'Xcode_16.4.app')},applications=apps)
 def test_os_version_padding(self):
  self.assertEqual(package.os_version('14.0'),package.os_version('14.0.0'))
  self.assertGreater(package.os_version('14.1'),package.os_version('14.0.9'))
 def test_repository_exclusions(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)/'kit';root.mkdir();dest=Path(d)/'repo'
   names=['developer/build_macos.py','developer/package_macos.py','source-lock.json','.github/workflows/build-macos.yml','source/test.cpp','source/.git/config','source/.env','source/key.p12','build-work/viewer.exe','dist/test.dmg','Decoration-Shop/server.py','private.json','BUILD_MACOS.command']
   for name in names:
    p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('fixture')
   with patch.object(build,'validate_kit',return_value={'test.cpp':'fixture'}):prep.prepare(root,dest)
   for name in names[:5]:self.assertTrue((dest/name).is_file(),name)
   for name in names[5:12]:self.assertFalse((dest/name).exists(),name)
   with self.assertRaisesRegex(RuntimeError,'already exists'):prep.prepare(root,dest)
   with self.assertRaisesRegex(RuntimeError,'outside'):prep.prepare(root,root/'repo')
 def test_old_stamp_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   stamp=Path(d)/'viewer'/build.BUILD_DIR/'aurexa-macos-build.json';stamp.parent.mkdir(parents=True);stamp.write_text(json.dumps({'complete':True,'kit_version':'0.64'}))
   with patch.object(build,'preflight',return_value='test'),patch.object(build,'select_xcode'),patch.object(build.shutil,'which',return_value='/git'):
    with self.assertRaisesRegex(RuntimeError,'No completed Mac build'):build.main(['--package-only','--work-dir',d])
 def test_shop_preview_hierarchy(self):
  xml=ET.parse(ROOT/'source/indra/newview/skins/default/xui/en/floater_aurexa_shop.xml').getroot()
  for i in range(8):
   panel=xml.find('.//*[@name="aurexa_art_preview_'+str(i)+'"]');self.assertIsNotNone(panel)
   self.assertEqual(panel.get('background_opaque'),'true')
   for prefix in ('art_','portrait_','sample_','sample_surface_','preview_status_'):self.assertIsNotNone(panel.find('.//*[@name="'+prefix+str(i)+'"]'))
   self.assertEqual(panel.find('.//*[@name="art_'+str(i)+'"]').get('color'),'1 1 1 1')
if __name__=='__main__':unittest.main()
