"""Current-source packaging checks. No viewer build or Apple tools are run."""
import build_test_support
import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import build_macos as build

class CurrentMacSourceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.old=hashlib.sha256(b'old\n').hexdigest();self.new=hashlib.sha256(b'new\n').hexdigest()
        self.manifest={'aurexa_version':'0.83','prepared_0830_sha256':{'test.cpp':self.old},
                       'prepared_083_themes_sha256':{'test.cpp':self.new}}
    def test_latest_overlay_is_required_for_packaging(self):
        source=self.root/'source';source.mkdir();p=source/'test.cpp'
        p.write_bytes(b'new\r\n');build.verify_source(source,self.manifest)
        p.write_bytes(b'old\n')
        with self.assertRaisesRegex(RuntimeError,'test.cpp'):build.verify_source(source,self.manifest)
    def test_same_version_new_source_changes_build_stamp(self):
        before=build.source_snapshot(self.manifest)
        self.manifest['prepared_083_themes_sha256']['test.cpp']=self.old
        self.assertNotEqual(before,build.source_snapshot(self.manifest))
    def test_pre_overlay_build_stamp_cannot_be_repackaged(self):
        stamp=self.root/'viewer'/build.BUILD_DIR/'aurexa-macos-build.json'
        stamp.parent.mkdir(parents=True);stamp.write_text(json.dumps({'complete':True,'kit_version':'0.83'}),encoding='utf-8')
        with patch.object(build,'validate_kit'),patch.object(build,'preflight',return_value='test'),patch.object(build,'select_xcode'),patch.object(build.shutil,'which',return_value='/git'):
            with self.assertRaisesRegex(RuntimeError,'No completed Mac build'):build.main(['--package-only','--work-dir',str(self.root)])
    def test_matching_current_build_can_be_packaged(self):
        import package_macos
        source=self.root/'viewer';source.mkdir();(source/'test.cpp').write_bytes(b'new\n')
        stamp=source/build.BUILD_DIR/'aurexa-macos-build.json';stamp.parent.mkdir()
        stamp.write_text(json.dumps({'complete':True,'kit_version':'0.83',
            'source_snapshot':build.source_snapshot(self.manifest)}),encoding='utf-8')
        with patch.object(build.common,'MANIFEST',self.manifest),patch.object(build,'validate_kit'),patch.object(build,'preflight',return_value='test'),patch.object(build,'select_xcode'),patch.object(build.shutil,'which',return_value='/git'),patch.object(package_macos,'package_release',return_value='fixture') as package:
            build.main(['--package-only','--work-dir',str(self.root)])
            package.assert_called_once()
    def fixture_kit(self):
        for name in ('developer/build_aurexa.py','developer/aelo_theme_update.py','developer/build_macos.py','developer/package_macos.py',
                     'developer/package_aurexa.py','BUILD_MACOS.command','.github/workflows/build-macos.yml'):
            p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('# fixture\n',encoding='utf-8')
        p=self.root/'source/test.cpp';p.parent.mkdir();p.write_bytes(b'new\n')
    def test_missing_payload_and_corrupt_patch_stop_validation(self):
        self.fixture_kit();build.validate_kit(self.root,self.manifest)
        (self.root/'source/test.cpp').unlink()
        with self.assertRaisesRegex(RuntimeError,'payload'):build.validate_kit(self.root,self.manifest)
        (self.root/'source/test.cpp').write_bytes(b'new\n')
        (self.root/'developer/build_aurexa.py').write_text("patch='missing.patch'\n",encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError,'build patch'):build.validate_kit(self.root,self.manifest)
    def test_case_collisions_stop_before_mac_checkout(self):
        self.fixture_kit();self.manifest['prepared_083_themes_sha256']['TEST.cpp']=self.new
        with self.assertRaisesRegex(RuntimeError,'colliding'):build.validate_kit(self.root,self.manifest)
    def test_system_directory_alias_is_resolved_before_validation(self):
        self.fixture_kit()
        # Model /var -> /private/var even on Windows without link privileges.
        alias=self.root.parent/('system-alias-'+self.root.name)
        resolve=Path.resolve;is_symlink=Path.is_symlink
        def resolve_alias(path,*args,**kwargs):
            if path.is_relative_to(alias):path=self.root/path.relative_to(alias)
            return resolve(path,*args,**kwargs)
        def alias_is_symlink(path):return path==alias or is_symlink(path)
        with patch.object(Path,'resolve',resolve_alias),patch.object(Path,'is_symlink',alias_is_symlink):
            build.verify_source(alias/'source',self.manifest)
            build.validate_kit(alias,self.manifest)
    def test_links_inside_source_are_still_rejected(self):
        self.fixture_kit();nested=(self.root/'source/nested').resolve();nested.mkdir()
        (nested/'test.cpp').write_bytes(b'new\n')
        self.manifest['prepared_083_themes_sha256']={'nested/test.cpp':self.new}
        is_symlink=Path.is_symlink
        def internal_link(path):return path==nested or is_symlink(path)
        with patch.object(Path,'is_symlink',internal_link):
            with self.assertRaisesRegex(RuntimeError,'Source differs'):build.verify_source(self.root/'source',self.manifest)
            with self.assertRaisesRegex(RuntimeError,'source payload'):build.validate_kit(self.root,self.manifest)
    def test_current_kit_and_workflow(self):
        root=Path(__file__).resolve().parents[1];build.validate_kit(root)
        workflow=(root/'.github/workflows/build-macos.yml').read_text(encoding='utf-8')
        self.assertIn('macos-15-intel',workflow);self.assertIn('--validate-kit',workflow)
        self.assertIn('if: always()',workflow);self.assertIn('configure-only',workflow)
    def test_git_preserves_suffixed_image_bytes(self):
        root=Path(__file__).resolve().parents[1]
        source=self.root/'source';source.mkdir()
        (source/'.gitattributes').write_bytes((root/'source/.gitattributes').read_bytes())
        image=source/'test.png.partial';data=b'\x89PNG\r\n\x1a\n\0binary\r\n'
        image.write_bytes(data)
        subprocess.run(['git','init','-q',self.root],check=True)
        subprocess.run(['git','-c','core.autocrlf=false','-c','core.safecrlf=false','add','source'],cwd=self.root,check=True)
        staged=subprocess.check_output(['git','show',':source/test.png.partial'],cwd=self.root)
        self.assertEqual(staged,data)

    def test_git_preserves_cursor_bytes(self):
        root = Path(__file__).resolve().parents[1]
        source = self.root / 'source'
        source.mkdir()
        (source / '.gitattributes').write_bytes((root / 'source/.gitattributes').read_bytes())
        cursor_path = 'source/test.cur'
        cursor_bytes = b'\x00\x00\x02\x00\r\n\x04\xff'
        (self.root / cursor_path).write_bytes(cursor_bytes)

        subprocess.run(['git', 'init', '-q'], cwd=self.root, check=True)
        subprocess.run(['git', '-c', 'core.safecrlf=false', 'add', 'source'],
                       cwd=self.root, check=True)
        staged = subprocess.check_output(['git', 'show', ':' + cursor_path], cwd=self.root)
        self.assertEqual(staged, cursor_bytes)

if __name__=='__main__':unittest.main()
