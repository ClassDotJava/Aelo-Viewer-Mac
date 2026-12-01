"""Portable orchestration tests; fake Apple tools do not prove Mac runtime support."""
import build_test_support
import json, os, plistlib, shutil, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import build_macos as build
import package_macos as package

class MacTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.app=self.root/'Aelo Viewer.app';self.source=self.root/'source'
        self.kit=self.root/'kit';self.kit.mkdir();(self.kit/'source-lock.json').write_text('{"aurexa_version":"0.31"}')
        self.calls=[]
        contents=self.app/'Contents'
        natives=['MacOS/Aelo Viewer','Resources/SLPlugin.app/Contents/MacOS/SLPlugin',
                 'MacOS/aelo-replay/ffmpeg',
                 'Resources/SLPlugin.app/Contents/Frameworks/Chromium Embedded Framework.framework/Chromium Embedded Framework',
                 'Frameworks/libopenal.dylib','Frameworks/libalut.dylib','Frameworks/libllwebrtc.dylib']
        for name in natives:
            p=contents/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'\xcf\xfa\xed\xfeTEST');p.chmod(0o755)
        for name in ('aurexa_icon.icns','AurexaViewer.nib','app_settings/aurexa_audio/soft-pop.wav','app_settings/aurexa_audio/aurexa-dawn.wav'):
            p=contents/'Resources'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'fixture')
        for name in ('encoder.json','GPL-3.0.txt','THIRD_PARTY_NOTICES.txt'):
            (contents/'MacOS/aelo-replay'/name).write_text('fixture')
        p=self.source/'indra/newview/res/aurexa_icon.icns';p.parent.mkdir(parents=True);p.write_bytes(b'fixture')
        (self.source/'indra/newview/slplugin.entitlements').write_text('fixture entitlements')
        self.info=dict(CFBundleIdentifier='com.aurexa.viewer',CFBundleExecutable='Aelo Viewer',CFBundleName='Aelo Viewer',CFBundleIconFile='aurexa_icon.icns',NSMainNibFile='AurexaViewer.nib',LSMinimumSystemVersion='12.0',CFBundleVersion='2026.10.0.31')
        self.write_info()
        if os.name=='nt':
            # Windows has no Unix execute bits. Model that one Mac fixture's
            # mode without weakening the production bundle validator.
            original_stat=Path.stat;executable=contents/'MacOS/Aelo Viewer'
            def unix_stat(path,*args,**kwargs):
                result=original_stat(path,*args,**kwargs)
                if path==executable:
                    fields=list(result);fields[0]|=0o111;return os.stat_result(fields)
                return result
            patched=patch.object(Path,'stat',unix_stat);patched.start();self.addCleanup(patched.stop)
            original_link=Path.symlink_to
            def fixture_link(path,target,*args,**kwargs):
                if str(target)=='/Applications':path.write_text('fixture Applications link');return
                return original_link(path,target,*args,**kwargs)
            patched=patch.object(Path,'symlink_to',fixture_link);patched.start();self.addCleanup(patched.stop)
    def write_info(self):
        (self.app/'Contents/Info.plist').write_bytes(plistlib.dumps(self.info))
    def cli(self,args,cwd=None,env=None,capture=False):
        args=[str(a) for a in args];self.calls.append(args)
        if args[:3]==['xcrun','vtool','-show-build']:return 'minos 13.3\nminos 14.0'
        if args[:3]==['otool','-m','-L']:return args[-1]+':\n\t/usr/lib/libSystem.B.dylib (compatibility version 1.0)'
        if args[0]=='ditto':shutil.copytree(args[1],args[2],symlinks=True)
        if args[:2]==['hdiutil','create']:Path(args[-1]).write_bytes(b'fixture disk image')
        if args[:3]==['xcrun','notarytool','submit']:return '{"status":"Accepted","id":"fixture"}'
        return ''
    def validate(self,runner=None):
        with patch.object(package,'validate_skin_payload'):
            return package.validate_bundle(self.app,self.source,runner or self.cli,{})
    def test_non_mac_preflight(self):
        with patch.object(build.sys,'platform','win32'),self.assertRaisesRegex(RuntimeError,'macOS'):
            build.preflight({},self.root)
    def test_environment_drops_windows_override(self):
        env=build.environment_for_build({'PATH':'old','AUTOBUILD_PLATFORM_OVERRIDE':'windows64','AUTOBUILD_VSVER':'170'},self.root,self.root/'venv',2)
        self.assertEqual(env['AUTOBUILD_PLATFORM'],'darwin64');self.assertNotIn('AUTOBUILD_PLATFORM_OVERRIDE',env);self.assertNotIn('AUTOBUILD_VSVER',env)
    def test_bundle_minimum_and_architecture(self):
        result=self.validate();self.assertEqual(result['minimum_macos'],'14.0');self.assertEqual(result['native_components'],7)
        lipo_calls = [call for call in self.calls if call[0] == 'lipo']
        self.assertEqual(len(lipo_calls), 7)
        self.assertEqual({call[1] for call in lipo_calls}, {str(path) for path in package.macho_files(self.app)})
        for call in lipo_calls:
            self.assertEqual(call[2:], ['-verify_arch', 'arm64', 'x86_64'])
    def test_major_only_plist_minimum_uses_highest_binary_minimum(self):
        self.info['LSMinimumSystemVersion']='11'
        self.write_info()
        self.assertEqual(self.validate()['minimum_macos'],'14.0')
    def test_missing_plist_minimum_uses_binary_metadata(self):
        del self.info['LSMinimumSystemVersion']
        self.write_info()
        def runner(args, **kwargs):
            if args[:3]==['xcrun','vtool','-show-build']:return 'minos 11\n'
            return self.cli(args, **kwargs)
        self.assertEqual(self.validate(runner)['minimum_macos'],'11.0')
    def test_missing_binary_minimum_is_rejected(self):
        del self.info['LSMinimumSystemVersion']
        self.write_info()
        def runner(args, **kwargs):
            if args[:3]==['xcrun','vtool','-show-build']:return 'sdk 26.2\n'
            return self.cli(args, **kwargs)
        with self.assertRaisesRegex(RuntimeError,'Cannot determine minimum macOS'):
            self.validate(runner)
    def test_missing_theme_rejected(self):
        with patch.object(package,'validate_skin_payload',side_effect=RuntimeError('missing theme')),self.assertRaisesRegex(RuntimeError,'missing theme'):
            package.validate_bundle(self.app,self.source,self.cli,{})
    def test_missing_component_and_wrong_identity(self):
        self.info['CFBundleIdentifier']='com.secondlife';self.write_info()
        with self.assertRaisesRegex(RuntimeError,'identity'):self.validate()
        self.info['CFBundleIdentifier']='com.aurexa.viewer';self.write_info()
        (self.app/'Contents/Frameworks/libopenal.dylib').unlink()
        with self.assertRaisesRegex(RuntimeError,'incomplete'):self.validate()
    def test_wrong_architecture(self):
        def runner(args,**kw):
            if args[0]=='lipo':raise RuntimeError('missing ARM')
            return self.cli(args,**kw)
        with self.assertRaisesRegex(RuntimeError,'arm64 \\+ x86_64 required'):self.validate(runner)
    def test_vlc_intel_acceleration_plugin_is_allowed_and_inspected(self):
        plugin = self.app / package.VLC_PLUGINS_DIR / 'libi420_rgb_mmx_plugin.dylib'
        plugin.parent.mkdir(parents=True)
        plugin.write_bytes(b'\xcf\xfa\xed\xfeTEST')
        def runner(args, **kwargs):
            if args[0] == 'lipo' and args[1] == plugin and 'arm64' in args:
                raise RuntimeError('missing ARM')
            return self.cli(args, **kwargs)
        self.assertEqual(self.validate(runner)['native_components'], 8)
        self.assertIn(['lipo', str(plugin), '-verify_arch', 'x86_64'], self.calls)
        self.assertIn(['otool', '-m', '-L', str(plugin)], self.calls)

        other_plugin = plugin.with_name('libi420_rgb_plugin.dylib')
        plugin.rename(other_plugin)
        def runner_without_portable_plugin(args, **kwargs):
            if args[0] == 'lipo' and args[1] == other_plugin and 'arm64' in args:
                raise RuntimeError('missing ARM')
            return self.cli(args, **kwargs)
        with self.assertRaisesRegex(RuntimeError, 'arm64 \\+ x86_64 required'):
            self.validate(runner_without_portable_plugin)
    def test_external_dependency_rejected(self):
        def runner(args,**kw):
            if args[:3]==['otool','-m','-L']:return 'binary:\n\t/opt/homebrew/lib/missing.dylib (version 1)'
            return self.cli(args,**kw)
        with self.assertRaisesRegex(RuntimeError,'outside'):self.validate(runner)
    def test_old_load_command_fallback(self):
        def runner(args,**kw):
            if args[:3]==['xcrun','vtool','-show-build']:raise RuntimeError('old format')
            if args[:3]==['otool','-m','-l']:return 'cmd LC_VERSION_MIN_MACOSX\ncmdsize 16\nversion 13.0\nsdk 14.0'
            return self.cli(args,**kw)
        self.assertEqual(self.validate(runner)['minimum_macos'],'13.0')
    def test_helper_with_parentheses_passes_both_otool_checks(self):
        helper = self.app / ('Contents/Resources/SLPlugin.app/Contents/Frameworks/'
                             'DullahanHelper (Alerts).app/Contents/MacOS/DullahanHelper (Alerts)')
        helper.parent.mkdir(parents=True)
        helper.write_bytes(b'\xcf\xfa\xed\xfeTEST')
        inspected = []
        def runner(args, **kwargs):
            if args[-1] == helper:
                if args[:3] == ['xcrun', 'vtool', '-show-build']:
                    return ''
                if args[0] == 'otool':
                    self.assertIn('-m', args)
                    inspected.append(args[2])
                    if args[2] == '-l':
                        return 'cmd LC_VERSION_MIN_MACOSX\ncmdsize 16\nversion 15.0\nsdk 26.2'
            return self.cli(args, **kwargs)
        self.assertEqual(self.validate(runner)['minimum_macos'], '15.0')
        self.assertEqual(inspected, ['-l', '-L'])
    def test_external_symlink_rejected(self):
        try:(self.app/'external').symlink_to(self.root,target_is_directory=True)
        except OSError as exc:
            if os.name=='nt' and exc.winerror==1314:self.skipTest('Windows symlink privilege unavailable; runs on the Mac workflow.')
            raise
        with self.assertRaisesRegex(RuntimeError,'external symlink'):package.macho_files(self.app)
    def test_signing_inside_out(self):
        package.sign_bundle(self.app,self.source,self.cli,{})
        signing=[c for c in self.calls if '--sign' in c]
        self.assertEqual(signing[-1][-1],str(self.app));self.assertTrue(all('--deep' not in c for c in signing))
        self.assertTrue(all(c[c.index('--sign')+1]=='-' for c in signing))
        self.assertIn('--verify',self.calls[-1])
    def test_failed_build_never_trusts_stamp(self):
        with patch.object(build.common,'run',side_effect=RuntimeError('compile failure')):
            with self.assertRaisesRegex(RuntimeError,'compile failure'):build.build_native(self.source,{},self.root/'venv','fingerprint')
        stamp=json.loads((self.source/build.BUILD_DIR/'aurexa-macos-build.json').read_text());self.assertFalse(stamp['complete'])
    def test_successful_build_stamp_and_incremental(self):
        with patch.object(build.common,'run') as runner,patch.object(package,'validate_bundle',return_value={'fixture':True}):
            build.build_native(self.source,{},self.root/'venv','fingerprint')
            self.assertEqual(runner.call_count,3);runner.reset_mock()
            build.build_native(self.source,{},self.root/'venv','fingerprint')
            self.assertEqual(runner.call_count,2)
    def test_package_and_checksums(self):
        def export(source,kit,target):target.write_bytes(b'fixture source archive')
        original=(self.app/'Contents/Info.plist').read_bytes()
        with patch.object(package,'validate_skin_payload'),patch.object(package,'export_source',side_effect=export):
            release=package.package_release(self.kit,self.source,self.root,self.app,self.cli,{})
        self.assertEqual((self.app/'Contents/Info.plist').read_bytes(),original)
        report=json.loads((release/'BUILD_REPORT.json').read_text());self.assertEqual(report['signature'],'ad-hoc testing build')
        for line in (release/'SHA256SUMS.txt').read_text().splitlines():
            digest,name=line.split('  ');self.assertEqual(digest,package.file_sha256(release/name))
    def test_package_omits_vlc_cache_before_signing(self):
        cache = self.app / package.VLC_PLUGINS_DIR / 'plugins.dat'
        cache.parent.mkdir(parents=True)
        cache.write_bytes(b'VLC plugin cache')
        plugin = cache.with_name('libi420_rgb_plugin.dylib')
        plugin.write_bytes(b'\xcf\xfa\xed\xfeTEST')

        def runner(args, **kwargs):
            if args[0] == 'ditto':
                self.staged_app = args[-1]
            elif args[0] == 'codesign' or args[:2] == ['hdiutil', 'create']:
                self.assertFalse((self.staged_app / cache.relative_to(self.app)).exists())
                self.assertTrue((self.staged_app / plugin.relative_to(self.app)).is_file())
            return self.cli(args, **kwargs)

        with patch.object(package, 'validate_skin_payload'), patch.object(
            package, 'export_source', side_effect=lambda source, kit, target: target.write_bytes(b'source')
        ):
            package.package_release(self.kit, self.source, self.root, self.app, runner, {})
        self.assertEqual(cache.read_bytes(), b'VLC plugin cache')
        self.assertTrue(any('--sign' in call and call[-1].endswith(plugin.name) for call in self.calls))

    def test_package_relocates_development_assets_before_signing(self):
        misplaced = Path('Contents/MacOS/app_settings')
        settings = Path('Contents/Resources/app_settings')
        assets = {
            'aurexa_audio/login_gothic_eclipse.wav': b'login sound',
            'aurexa_audio/soft-pop.wav': b'development copy',
            'aurexa_luts/cinematic.png': b'lookup table',
            'aurexa_unpacker.lsl': b'starter script',
            'aurexa_roleplay.json': b'{}',
        }
        for name, content in assets.items():
            asset = self.app / misplaced / name
            asset.parent.mkdir(parents=True, exist_ok=True)
            asset.write_bytes(content)
        staged = None

        def runner(args, **kwargs):
            nonlocal staged
            if args[0] == 'ditto':
                staged = args[-1]
            elif args[0] == 'codesign':
                self.assertFalse((staged / misplaced).exists())
                for name, content in assets.items():
                    expected = b'fixture' if name == 'aurexa_audio/soft-pop.wav' else content
                    self.assertEqual((staged / settings / name).read_bytes(), expected)
            return self.cli(args, **kwargs)

        with patch.object(package, 'validate_skin_payload'), patch.object(
            package, 'export_source', side_effect=lambda source, kit, target: target.write_bytes(b'source')
        ):
            package.package_release(self.kit, self.source, self.root, self.app, runner, {})
        for name, content in assets.items():
            self.assertEqual((self.app / misplaced / name).read_bytes(), content)

    def test_notary_rejection_does_not_publish(self):
        def runner(args,**kw):
            if args[:3]==['xcrun','notarytool','submit']:return '{"status":"Invalid","id":"rejected"}'
            return self.cli(args,**kw)
        with patch.object(package,'validate_skin_payload'),self.assertRaisesRegex(RuntimeError,'did not accept'):
            package.package_release(self.kit,self.source,self.root,self.app,runner,{},'Developer ID Application: Test (FAKE)','test-profile')
        self.assertEqual(list((self.kit/'dist').iterdir()),[])
        self.assertFalse(any(c[:2]==['xcrun','stapler'] for c in self.calls))
    def test_notary_acceptance_staples(self):
        with patch.object(package,'validate_skin_payload'),patch.object(package,'export_source',side_effect=lambda s,k,p:p.write_bytes(b'source')):
            release=package.package_release(self.kit,self.source,self.root,self.app,self.cli,{},'Developer ID Application: Test (FAKE)','test-profile')
        self.assertEqual(json.loads((release/'BUILD_REPORT.json').read_text())['signature'],'notarized Developer ID')
        self.assertTrue(any(c[:3]==['xcrun','stapler','validate'] for c in self.calls))

if __name__=='__main__':unittest.main()
