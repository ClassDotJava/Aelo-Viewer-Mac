"""Exercise packaging logic and compile the real NSIS template with test payloads.

Usage: python tests/test_installer.py /path/to/full/viewer/source [makensis]
Test EXEs are temporary fixtures, never distributable viewer installers.
"""
import build_test_support
from pathlib import Path
import ast, importlib.util, json, os, shutil, subprocess, sys, tempfile, unittest, zipfile
from unittest.mock import patch
import xml.etree.ElementTree as ET

KIT = Path(__file__).resolve().parents[1]
REPO = Path(sys.argv[1]).resolve()
NSIS = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
sys.argv = sys.argv[:1]

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

package = load('package_aurexa', KIT/'developer/package_aurexa.py')
manifest = load('viewer_manifest', REPO/'indra/newview/viewer_manifest.py')

class InstallerTests(unittest.TestCase):
    def test_all_skin_textures_are_staged_and_installed(self):
        # Execute the actual skins block from construct() with the real
        # LLManifest copier, independently of unavailable Windows binaries.
        tree=ast.parse((REPO/'indra/newview/viewer_manifest.py').read_text())
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='ViewerManifest')
        method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='construct')
        blocks=[n for n in ast.walk(method) if isinstance(n,ast.With) and any(
            isinstance(i.context_expr,ast.Call) and any(k.arg=='src_dst' and isinstance(k.value,ast.Constant)
                and k.value.value=='skins' for k in i.context_expr.keywords) for i in n.items)]
        self.assertEqual(len(blocks),1)
        with tempfile.TemporaryDirectory(prefix='aurexa skin staging ') as td:
            stage=Path(td);newview=REPO/'indra/newview'
            args=dict(source=str(newview),artwork=str(newview),build=str(newview),dest=str(stage),
                      channel='Aelo Viewer',arch='x86_64',version=['2026','10','0','262952317'],actions=['copy','package'])
            m=manifest.Windows_x86_64_Manifest(args);m.actions=['copy','package']
            exec(compile(ast.Module(body=blocks,type_ignores=[]),'skin-staging','exec'),{'self':m,'os':os})
            # Third-party 360-viewer JS is supplied during the native build;
            # this source-only check covers packaged UI assets and layouts.
            self.assertTrue(all(item.pattern == '*/*/*/*.js' for item in m.missing))
            source_textures=newview/'skins/default/textures'
            dest_textures=stage/'skins/default/textures'
            paths=[p for p in source_textures.rglob('*') if p.is_file()]
            for p in paths:self.assertEqual((dest_textures/p.relative_to(source_textures)).read_bytes(),p.read_bytes())
            # Every local image named in the shipped texture map must exist.
            for tex in ET.parse(dest_textures/'textures.xml').getroot():
                name=tex.get('file_name','')
                if name.startswith('aurexa/'):
                    self.assertTrue((dest_textures/name).is_file(),name)
            with m.prefix(src_dst='fonts'):
                m.path('UnifrakturCook-Bold.ttf')
                m.path('UnifrakturCook-OFL.txt')
                m.path('DejaVuSerif.ttf')
                m.path('DejaVuSerif-LICENSE.txt')
            # Execute the normal app_settings XML glob too: both independent
            # theme defaults must be present in the installed viewer.
            with m.prefix(src_dst='app_settings'):
                m.path('*.xml')
                m.path('aurexa_unpacker.lsl')
                m.path('shaders')
            for shader in ('aurexaSparkleExtractF.glsl','glowcombineF.glsl'):
                relative=Path('app_settings/shaders/class1/interface')/shader
                self.assertEqual((stage/relative).read_bytes(),(newview/relative).read_bytes())
            for style in ('sims','macos','lofi'):
                relative=Path('app_settings')/('toolbars-aurexa-'+style+'.xml')
                self.assertEqual((stage/relative).read_bytes(),(newview/relative).read_bytes())
            package.validate_skin_payload(stage,REPO)
            for relative in ('skins/default/textures/aurexa/dock/glyph_inventory.png',
                             'skins/default/textures/aurexa/login/AurexaLogo.png',
                             'skins/default/xui/en/floater_aurexa_help.xml',
                             'skins/default/xui/en/panel_login.xml','fonts/UnifrakturCook-Bold.ttf'):
                with self.subTest(relative=relative):
                    damaged=stage/relative;original=damaged.read_bytes()
                    # Same-length damage must fail too, not just missing files.
                    damaged.write_bytes(bytes([original[0]^1])+original[1:])
                    with self.assertRaisesRegex(RuntimeError,'differs from source'):
                        package.validate_skin_payload(stage,REPO)
                    damaged.write_bytes(original)
            guide=Path('skins/default/xui/en/floater_aurexa_help.xml')
            self.assertEqual((stage/guide).read_bytes(),(newview/guide).read_bytes())
            commands=m.nsi_file_commands(True)
            for name in ('aurexa/login/AurexaLogo.png','aurexa/login/Glow.png','aurexa/dock/aurexa_ao.png'):
                self.assertIn(str(Path('skins/default/textures')/name),commands)
            destinations=[dst for src,dst in m.file_list]
            self.assertEqual(len(destinations),len(set(destinations)))
            # Also compile the resulting real skin payload, not just a dummy file.
            if NSIS:
                m.nsis_package_finish()
                subprocess.run([str(NSIS),'/WX' if os.name=='nt' else '-WX','/V2' if os.name=='nt' else '-V2',
                                str(stage/'aurexa_setup.nsi')],cwd=stage,check=True)

    def test_manifest_and_nsis(self):
        with tempfile.TemporaryDirectory(prefix='aurexa nsis test ') as td:
            stage = Path(td)
            newview = REPO/'indra/newview'
            args = dict(source=str(newview), artwork=str(newview), build=str(newview),
                        dest=str(stage), channel='Aelo Viewer', arch='x86_64',
                        version=['2026','10','0','262952317'], actions=['copy','package'])
            m = manifest.Windows_x86_64_Manifest(args)
            m.actions = ['copy','package']
            for name in ('AeloViewer.exe','test folder/payload.txt'):
                path = stage/name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'test-only fixture\n')
                m.file_list.append([str(path),str(path)])
            self.assertEqual(m.final_exe(), 'AeloViewer.exe')
            self.assertEqual(m.app_name(), 'Aelo Viewer')
            m.nsis_package_finish()
            text = (stage/'aurexa_setup.nsi').read_text()
            self.assertNotIn('%%', text)
            self.assertIn('CRCCheck force',text)
            checks=m.aurexa_verify_commands()
            self.assertIn('FileOpen $0 \"$INSTDIR/test folder/payload.txt\" r',checks.replace('\\','/'))
            self.assertIn('StrCmp $1 \"18\" 0 install_failed',checks)
            self.assertLess(text.index('Checking installed Aelo files'),text.index('CreateShortcut'))
            self.assertIn('VIProductVersion "2026.10.4012.21885"', text)
            self.assertIn('AeloViewer_2026_10_0_262952317_x86_64_Setup.exe', text)
            self.assertIn('File "test folder/payload.txt"', text.replace('\\','/'))
            deletes = m.nsi_file_commands(False)
            self.assertLess(deletes.index('IfErrors uninstall_failed'), deletes.index('RMDir'))
            self.assertNotIn('RMDir /r', text)
            self.assertNotIn('HKLM', text)
            self.assertNotIn('File "aurexa_setup.nsi"',text)
            self.assertEqual((stage/'aurexa.ico').read_bytes(),(newview/'res/aurexa_icon.ico').read_bytes())
            # Verify the normal upstream executable identity remains unchanged.
            other = manifest.Windows_x86_64_Manifest(dict(args,channel='Second Life Release'))
            self.assertEqual(other.final_exe(),'SecondLifeViewer.exe')
            if NSIS:
                subprocess.run([str(NSIS), '/WX' if os.name=='nt' else '-WX', '/V2' if os.name=='nt' else '-V2', str(stage/'aurexa_setup.nsi')], cwd=stage,check=True)
                self.assertGreater((stage/m.package_file).stat().st_size,1024)
            else:
                print('NSIS compilation skipped: no compiler supplied')

    def test_missing_login_art_blocks_packaging(self):
        with tempfile.TemporaryDirectory() as td:
            stage=Path(td);textures=stage/'skins/default/textures';textures.mkdir(parents=True)
            (textures/'textures.xml').write_text('<textures/>')
            with self.assertRaisesRegex(RuntimeError,'AurexaLogo.png'):
                package.validate_skin_payload(stage)

    def test_source_export(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);source=root/'source';source.mkdir();kit=root/'kit';kit.mkdir()
            subprocess.run(['git','init','-q',source],check=True)
            (source/'tracked.cpp').write_text('source')
            subprocess.run(['git','add','tracked.cpp'],cwd=source,check=True)
            (source/'secret.txt').write_text('never distribute')
            (source/'new.cpp').write_text('overlay source')
            (kit/'source').mkdir();(kit/'source/new.cpp').write_text('overlay source')
            for name in ('developer/build_aurexa.py','developer/package_aurexa.py','source-lock.json','aurexa-native.patch',
                         'BUILD_AUREXA.cmd','BUILD_INSTALLER.cmd','DISTRIBUTE_AUREXA_0_25.txt','LOGIN_ASSETS_FIX_0_26.txt','BEGINNER_HELP_0_27.txt','INSTALLER_UI_FIX_0_28.txt','UI_SPACING_FIX_0_29.txt','LIFE_AND_DESKTOP_0_30.txt','RADIAL_TOOLS_0_32.txt','CAMERA_AND_SPARKLES_0_33.txt','upgrade-from-alpha-0.24.patch'):
                destination_file = kit / name
                destination_file.parent.mkdir(parents=True, exist_ok=True)
                destination_file.write_text('fixture')
            (kit/'source-lock.json').write_text(json.dumps({'prepared_083_themes_sha256':{'new.cpp':'fixture'}}),encoding='utf-8')
            (kit/'source/new.cpp.before-backup').write_text('do not export')
            tests=kit/'tests';tests.mkdir();(tests/'test_macos_setup_083.py').write_text('# fixture')
            (kit/'CAMERA_PHOTO_AND_BULK_MESH_0_83.md').write_text('Camera and mesh guide',encoding='utf-8')
            shop=kit/'Decoration-Shop';shop.mkdir();(shop/'previews').mkdir()
            portal=('server.py','marketplace.py','staff_access.py','marketplace.html','marketplace.css','marketplace.js','appearance.css','appearance.js','owner-studio.css','owner-studio.js','vendor.lsl')
            for name in portal:(shop/name).write_text('# fixture',encoding='utf-8')
            (shop/'previews/custom_preview.png').write_bytes(b'preview')
            (shop/'.env').write_text('private secret',encoding='utf-8')
            dest=root/'source.zip';package.export_source(source,kit,dest)
            with zipfile.ZipFile(dest) as z:
                self.assertEqual(z.read('viewer/new.cpp'),b'overlay source')
                self.assertEqual(z.read('build-kit/source/new.cpp'),b'overlay source')
                self.assertNotIn('build-kit/upgrade-from-alpha-0.24.patch',z.namelist())
                self.assertNotIn('viewer/secret.txt',z.namelist())
                self.assertNotIn('build-kit/source/new.cpp.before-backup',z.namelist())
                self.assertIn('build-kit/tests/test_macos_setup_083.py',z.namelist())
                self.assertNotIn('build-kit/CAMERA_PHOTO_AND_BULK_MESH_0_83.md',z.namelist())
                for name in portal:self.assertNotIn('build-kit/Decoration-Shop/'+name,z.namelist())
                self.assertNotIn('build-kit/Decoration-Shop/previews/custom_preview.png',z.namelist())
                self.assertNotIn('build-kit/Decoration-Shop/.env',z.namelist())
                self.assertEqual(len(z.namelist()),len(set(z.namelist())))
                self.assertNotIn('build-kit/CAMERA_AND_SPARKLES_0_33.txt',z.namelist())
            (source/'new.cpp').unlink()
            with self.assertRaisesRegex(RuntimeError,'missing'):list(package.source_files(source,kit))

    def test_packaging_failure_and_success(self):
        # This method isolates the packaging transaction with tiny EXE fixtures.
        # Real asset corruption and staging are tested above.
        validate=package.validate_skin_payload
        guard=patch.object(package,'validate_skin_payload',side_effect=lambda stage,source:validate(stage))
        guard.start();self.addCleanup(guard.stop)
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);kit=root/'kit';kit.mkdir();source=root/'viewer';build=source/'build-vc170-64/newview';build.mkdir(parents=True)
            cache=build.parent/'CMakeCache.txt';cache.write_text('VIEWER_CHANNEL:STRING=Wrong\n')
            calls=[]
            def run(args,cwd,env):calls.append((args,cwd))
            with self.assertRaisesRegex(RuntimeError,'non-Aelo'):
                package.build_installer(kit,source,root,'python',{},run,'makensis')
            self.assertEqual(calls,[])
            cache.write_text('VIEWER_CHANNEL:STRING=Aelo Viewer\nUSE_OPENAL:BOOL=ON\n')
            with self.assertRaisesRegex(RuntimeError,'payload is missing'):
                package.build_installer(kit,source,root,'python',{},run,'makensis')
            self.assertFalse((kit/'dist').exists())
            self.assertEqual(calls[0][1],build)
            self.assertIn('--openal=ON',calls[0][0])
            def failed_compile(args,cwd,env):
                if args[0]=='makensis':raise RuntimeError('compile failed')
                stage=Path(next(x[7:] for x in args if isinstance(x,str) and x.startswith('--dest=')))
                for name in ('AeloViewer.exe','aurexa.ico','aurexa_setup.nsi','app_settings/settings.xml',
                             'app_settings/aurexa_audio/soft-pop.wav','skins/default/textures/textures.xml','licenses.txt'):
                    p=stage/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('fixture')
                (stage/'skins/default/textures/textures.xml').write_text('<textures/>')
                for name in ('aurexa/login/AurexaLogo.png','aurexa/login/Glow.png','aurexa/dock/aurexa_ao.png'):
                    p=stage/'skins/default/textures'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('fixture')
            with self.assertRaisesRegex(RuntimeError,'compile failed'):
                package.build_installer(kit,source,root,'python',{},failed_compile,'makensis')
            self.assertFalse((kit/'dist').exists())
            subprocess.run(['git','init','-q',source],check=True)
            (source/'source.cpp').write_text('matching source')
            subprocess.run(['git','add','source.cpp'],cwd=source,check=True)
            for name in ('developer/build_aurexa.py','developer/package_aurexa.py','source-lock.json','aurexa-native.patch',
                         'BUILD_AUREXA.cmd','BUILD_INSTALLER.cmd','DISTRIBUTE_AUREXA_0_25.txt','LOGIN_ASSETS_FIX_0_26.txt','BEGINNER_HELP_0_27.txt','INSTALLER_UI_FIX_0_28.txt','UI_SPACING_FIX_0_29.txt','LIFE_AND_DESKTOP_0_30.txt','RADIAL_TOOLS_0_32.txt','CAMERA_AND_SPARKLES_0_33.txt'):
                destination_file = kit / name
                destination_file.parent.mkdir(parents=True, exist_ok=True)
                destination_file.write_text('fixture')
            def successful_compile(args,cwd,env):
                if args[0]=='makensis':
                    (cwd/'AeloViewer_2026_10_0_262952317_x86_64_Setup.exe').write_bytes(b'MZ'+b'fixture'*1024)
                else:failed_compile(args,cwd,env)
            (kit/'source-lock.json').write_text(json.dumps({'prepared_083_themes_sha256':{}}),encoding='utf-8')
            release=package.build_installer(kit,source,root,'python',{},successful_compile,'makensis')
            for line in (release/'SHA256SUMS.txt').read_text().splitlines():
                digest,name=line.split('  ')
                self.assertEqual(digest,package.file_sha256(release/name))
            with zipfile.ZipFile(next(release.glob('*_Source.zip'))) as z:
                self.assertEqual(z.read('viewer/source.cpp'),b'matching source')
                self.assertFalse(any('CMakeCache.txt' in n for n in z.namelist()))

if __name__=='__main__':unittest.main()
