"""Exercise guarded staging, interruption recovery and conflicts with real files."""
import unittest,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import aelo_theme_update as update
class OverlayTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.source=self.root/'checkout';self.source.mkdir();payload=self.root/'source';payload.mkdir()
  (self.source/'old.h').write_text('old\n');(self.source/'unchanged.h').write_text('kept\n')
  (payload/'old.h').write_text('new\n');(payload/'new.h').write_text('added\n')
  self.manifest={'prepared_0830_sha256':{n:update.digest(self.source/n) for n in ['old.h','unchanged.h']},'theme_083_overlay':{'old.h':update.digest(self.source/'old.h'),'new.h':None}}
  self.manifest['prepared_083_themes_sha256']={**self.manifest['prepared_0830_sha256'],**{n:update.digest(payload/n) for n in ['old.h','new.h']}}
 def tearDown(self):self.temp.cleanup()
 def apply(self):update.apply(self.source,self.root,self.manifest,lambda _:self.fail('Unexpected base preparation'))
 def test_apply_and_repeat(self):
  self.apply();self.apply();self.assertEqual((self.source/'old.h').read_text(),'new\n');self.assertEqual((self.source/'unchanged.h').read_text(),'kept\n')
 def test_conflict_preflight_preserves_every_file(self):
  (self.source/'new.h').write_text('user edit')
  with self.assertRaises(RuntimeError):self.apply()
  self.assertEqual((self.source/'old.h').read_text(),'old\n')
 def test_tampered_payload_rejected_before_write(self):
  (self.root/'source/old.h').write_text('tampered')
  with self.assertRaises(RuntimeError):self.apply()
  self.assertFalse((self.source/'new.h').exists())
 def test_interrupted_copy_recovers(self):
  (self.source/'old.h').write_text('new\n');self.apply();self.assertEqual((self.source/'new.h').read_text(),'added\n')
 def test_previous_shipped_theme_can_upgrade(self):
  (self.source/'old.h').write_text('previous theme\n')
  self.manifest['theme_083_previous_sha256']={'old.h':[update.digest(self.source/'old.h')]}
  self.apply();self.assertEqual((self.source/'old.h').read_text(),'new\n')
 def test_previous_theme_does_not_authorize_local_edits(self):
  (self.source/'old.h').write_text('previous theme\n')
  self.manifest['theme_083_previous_sha256']={'old.h':[update.digest(self.source/'old.h')]}
  (self.source/'old.h').write_text('local customization\n')
  with self.assertRaises(RuntimeError):self.apply()
  self.assertEqual((self.source/'old.h').read_text(),'local customization\n')
if __name__=='__main__':unittest.main()
