import unittest,xml.etree.ElementTree as E
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[1]/'source/indra'
T=R/'newview/skins/default/textures'
class LaunchStudio(unittest.TestCase):
 def test_login_surfaces_and_scene_resolution(self):
  entries={e.get('name'):e for e in E.parse(T/'textures.xml').getroot()}
  surfaces=[e for n,e in entries.items() if n.startswith('AurexaLogin70_') and n.endswith('_Surface')]
  self.assertEqual(len(surfaces),22)
  for e in surfaces:
   with Image.open(T/e.get('file_name')) as im:self.assertEqual(im.size,(128,128))
   self.assertEqual(e.get('scale.left'),'16');self.assertEqual(e.get('scale.right'),'112')
  for n,e in entries.items():
   if n.startswith('AurexaLogin70_') and n.endswith('_Backdrop'):
    with Image.open(T/e.get('file_name')) as im:self.assertGreaterEqual(im.width,1600)
 def test_studio_cards_have_registered_art_and_fit(self):
  entries={e.get('name'):e for e in E.parse(T/'textures.xml').getroot()}
  panel=E.parse(R/'newview/skins/default/xui/en/floater_aurexa_theme.xml').find('.//*[@name="premium_gallery"]')
  cards=[e for e in panel if e.tag=='button' and e.get('name')!='premium_shop'];self.assertEqual(len(cards),8)
  for e in cards:
   self.assertLessEqual(int(e.get('left'))+int(e.get('width')),552)
   self.assertLessEqual(int(e.get('top'))+int(e.get('height')),455)
   image=e.find('icon');self.assertIn(image.get('image_name'),entries)
 def test_original_logo_and_native_shutdown_contract(self):
  with Image.open(T/'aurexa/login/AurexaLogo.png') as im:self.assertEqual(im.mode,'RGBA');self.assertEqual(im.getextrema()[3][0],0)
  win=(R/'llwindow/llaurexasplashwin32.h').read_text();self.assertIn('mThread.join()',win);self.assertIn('mStop=true',win);self.assertIn('AC_SRC_ALPHA',win)
  mac=(R/'llwindow/llwindowmacosx-objc.mm').read_text();self.assertIn('setCompletionBlock',mac);self.assertIn('setReleasedWhenClosed:NO',mac)
 def test_unlocks_require_verified_account_and_equip(self):
  code=(R/'newview/llaurexashop.cpp').read_text()
  self.assertIn('generation!=studioGeneration',code)
  self.assertIn('LLUUID(account["avatar"].asString())!=gAgentID',code)
  self.assertIn('result["equipped"]["theme"].asString()!=style+"_theme"',code)
  start=code.index('void AurexaShop::acceptThemeAccount');end=code.index('bool AurexaShop::ownsTheme',start)
  self.assertNotIn('setBOOL("AurexaUsePremiumTheme",true)',code[start:end])
