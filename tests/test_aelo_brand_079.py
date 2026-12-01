import build_test_support
from pathlib import Path
import unittest,re,xml.etree.ElementTree as ET
r=Path(__file__).resolve().parents[1]
class Branding(unittest.TestCase):
 def test_build_and_package_identity(self):
  for f in ['developer/build_aurexa.py','developer/build_macos.py','developer/package_aurexa.py']:
   self.assertIn('Aelo Viewer',(r/f).read_text())
  manifest=(r/'source/indra/newview/viewer_manifest.py').read_text()
  self.assertIn('return "AeloViewer" if self.is_aurexa()',manifest)
  self.assertIn('("Aelo Viewer", "Aurexa Viewer")',manifest)
  nsi=(r/'source/indra/newview/installers/windows/aurexa_installer.nsi').read_text()
  self.assertIn('Name "Aelo Viewer"',nsi);self.assertIn('AeloViewer.exe',nsi)
  self.assertIn('Software\\AurexaViewer',nsi)
  self.assertIn('settings_aurexa_alpha.xml',nsi)
 def test_preserve_accounts_settings_and_protocol(self):
  shop=(r/'source/indra/newview/llaurexashop.cpp').read_text()
  server=(r/'Decoration-Shop/server.py').read_text()
  self.assertIn('"aurexa"',shop);self.assertIn("'aurexa'",server)
  mac=(r/'source/indra/llfilesystem/lldir_mac.cpp').read_text()
  self.assertIn('mExecutableFilename == "Aelo Viewer"',mac)
  self.assertIn('? "AurexaViewer"',mac)
 def test_visible_xml_brand(self):
  for p in (r/'source/indra/newview/skins').rglob('*.xml'):
   tree=ET.parse(p)
   for node in tree.iter():
    for key in ['label','title','tool_tip']:
     self.assertFalse(re.search(r'\bAurexa\b',node.get(key,'')),str(p))
if __name__=='__main__':unittest.main()
