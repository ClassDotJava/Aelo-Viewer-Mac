"""Validate native Mac binaries, sign a staged app and create a drag-install DMG."""
from __future__ import annotations
import json, plistlib, re, shutil, tempfile
from datetime import datetime,timezone
from pathlib import Path
from package_aurexa import validate_skin_payload,export_source,file_sha256,leave_out_downloaded_art
MACHO_MAGIC={b'\xfe\xed\xfa\xce',b'\xce\xfa\xed\xfe',b'\xfe\xed\xfa\xcf',b'\xcf\xfa\xed\xfe',b'\xca\xfe\xba\xbe',b'\xbe\xba\xfe\xca',b'\xca\xfe\xba\xbf',b'\xbf\xba\xfe\xca'}
MACOS_VERSION = r'\d+(?:\.\d+){0,2}'
VLC_PLUGINS_DIR = Path('Contents/Resources/SLPlugin.app/Contents/Frameworks/plugins')
# The pinned VLC package provides these x86 optimizations alongside portable converters.
VLC_INTEL_ACCELERATORS = {
    'libi420_rgb_mmx_plugin.dylib',
    'libi420_rgb_sse2_plugin.dylib',
    'libi420_yuy2_mmx_plugin.dylib',
    'libi420_yuy2_sse2_plugin.dylib',
    'libi422_yuy2_mmx_plugin.dylib',
    'libi422_yuy2_sse2_plugin.dylib',
}

def macho_files(app):
    result=[]
    for path in app.rglob('*'):
        if path.is_symlink():
            if not path.resolve().is_relative_to(app.resolve()) or not path.exists():
                raise RuntimeError('Broken or external symlink in Mac app: '+str(path.relative_to(app)))
        elif path.is_file():
            with path.open('rb') as f:magic=f.read(4)
            if magic in MACHO_MAGIC:result.append(path)
    return sorted(result,key=lambda p:(-len(p.parts),str(p)))

def os_version(value):return (tuple(int(x) for x in str(value).split('.'))+(0,0,0))[:3]

def validate_bundle(app,source,run,environment):
    contents=app/'Contents';resources=contents/'Resources'
    try:
        with (contents/'Info.plist').open('rb') as stream:info=plistlib.load(stream)
    except (OSError,ValueError) as exc:raise RuntimeError('Missing or invalid Mac Info.plist.') from exc
    identity={'CFBundleIdentifier':'com.aurexa.viewer','CFBundleExecutable':'Aelo Viewer',
              'CFBundleName':'Aelo Viewer','CFBundleIconFile':'aurexa_icon.icns','NSMainNibFile':'AurexaViewer.nib'}
    for key,value in identity.items():
        if info.get(key)!=value:raise RuntimeError('Wrong Mac app identity: '+key)
    native=['MacOS/Aelo Viewer','Resources/SLPlugin.app/Contents/MacOS/SLPlugin',
            'MacOS/aelo-replay/ffmpeg',
            'Resources/SLPlugin.app/Contents/Frameworks/Chromium Embedded Framework.framework/Chromium Embedded Framework',
            'Frameworks/libopenal.dylib','Frameworks/libalut.dylib','Frameworks/libllwebrtc.dylib']
    for relative in native+['Resources/aurexa_icon.icns','Resources/AurexaViewer.nib',
                           'MacOS/aelo-replay/encoder.json','MacOS/aelo-replay/GPL-3.0.txt','MacOS/aelo-replay/THIRD_PARTY_NOTICES.txt',
                           'Resources/app_settings/aurexa_audio/soft-pop.wav','Resources/app_settings/aurexa_audio/aurexa-dawn.wav']:
        if not (contents/relative).exists():raise RuntimeError('Mac app is incomplete: '+relative)
    validate_skin_payload(resources,source)
    if (resources/'aurexa_icon.icns').read_bytes()!=(source/'indra/newview/res/aurexa_icon.icns').read_bytes():raise RuntimeError('Mac icon differs from source.')
    files=macho_files(app)
    for relative in native:
        path=contents/relative
        if path.resolve() not in {p.resolve() for p in files}:raise RuntimeError('Not a native Mach-O binary: '+relative)
    if not (contents/'MacOS/Aelo Viewer').stat().st_mode & 0o111:raise RuntimeError('Main Mac application is not executable.')
    declared_minimum = info.get('LSMinimumSystemVersion', '')
    if not isinstance(declared_minimum, str) or (
        declared_minimum and not re.fullmatch(MACOS_VERSION, declared_minimum)
    ):
        raise RuntimeError(f'Invalid LSMinimumSystemVersion in Mac Info.plist: {declared_minimum!r}')
    minimum = declared_minimum
    for path in files:
        relative = path.relative_to(app)
        intel_accelerator = relative.parent == VLC_PLUGINS_DIR and relative.name in VLC_INTEL_ACCELERATORS
        required_archs = ['x86_64'] if intel_accelerator else ['arm64', 'x86_64']
        try:
            run(['lipo', path, '-verify_arch', *required_archs], env=environment)
        except RuntimeError as exc:
            required = ' + '.join(required_archs)
            raise RuntimeError(f'Native component failed architecture check ({required} required): {relative}') from exc
        try:builds=run(['xcrun','vtool','-show-build',path],env=environment,capture=True)
        except RuntimeError:builds=''
        versions=re.findall(rf'\bminos[ \t]+({MACOS_VERSION})[ \t]*$',builds,re.MULTILINE)
        # Treat parentheses in CEF helper filenames literally, rather than as archive members.
        if not versions:
            loads=run(['otool','-m','-l',path],env=environment,capture=True)
            versions=re.findall(rf'LC_VERSION_MIN_MACOSX\s+cmdsize\s+\d+\s+version[ \t]+({MACOS_VERSION})[ \t]*$',loads,re.MULTILINE)
        if not versions:raise RuntimeError('Cannot determine minimum macOS for '+str(path.relative_to(app)))
        for version in versions:
            if not minimum or os_version(version)>os_version(minimum):minimum=version
        dependencies=run(['otool','-m','-L',path],env=environment,capture=True)
        for line in dependencies.splitlines():
            if not line.startswith(('\t',' ')):continue
            dependency=line.strip().split(' (',1)[0]
            if dependency.startswith('/') and not dependency.startswith(('/System/Library/','/usr/lib/','/Library/Apple/System/Library/')):
                raise RuntimeError('Mac app links outside its bundle: '+dependency)
    if '.' not in minimum:
        minimum += '.0'
    return dict(architectures=['arm64','x86_64'],minimum_macos=minimum,native_components=len(files),
                bundle_identifier=info['CFBundleIdentifier'],viewer_version=info.get('CFBundleVersion','unknown'))

def sign_bundle(app,source,run,environment,identity=None):
    entitlements=source/'indra/newview/slplugin.entitlements'
    if not entitlements.is_file():raise RuntimeError('Viewer/CEF signing entitlements are missing.')
    base=['codesign','--force','--sign',identity or '-']
    if identity:base+=['--timestamp','--options','runtime']
    for path in macho_files(app):
        flags=['--entitlements',entitlements] if path.parent.name=='MacOS' else []
        run([*base,*flags,path],env=environment)
    nested=[p for p in app.rglob('*') if p.is_dir() and not p.is_symlink() and p.suffix in ('.app','.framework','.xpc')]
    for path in sorted(nested,key=lambda p:(-len(p.parts),str(p)))+[app]:
        flags=['--entitlements',entitlements] if path.suffix in ('.app','.xpc') else []
        run([*base,*flags,path],env=environment)
    run(['codesign','--verify','--deep','--strict','--verbose=2',app],env=environment)

def relocate_app_settings(app):
    # CMake copies development assets beside the executable. The Mac viewer
    # reads app_settings from Resources, where the manifest already puts them.
    misplaced = app / 'Contents/MacOS/app_settings'
    settings = app / 'Contents/Resources/app_settings'
    if not misplaced.is_dir():
        return
    for asset in misplaced.rglob('*'):
        if asset.is_file():
            destination = settings / asset.relative_to(misplaced)
            if not destination.exists():
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(asset, destination)
    shutil.rmtree(misplaced)

def relocate_replay_notices(app):
    # codesign refuses plain files inside Contents/MacOS ("code object is not
    # signed at all"). Only ffmpeg must sit beside the viewer; its licence and
    # notice files belong in Resources.
    folder = app / 'Contents/MacOS/aelo-replay'
    notices = app / 'Contents/Resources/aelo-replay'
    if not folder.is_dir():
        return
    binaries = {path.resolve() for path in macho_files(app)}
    for item in sorted(folder.iterdir()):
        if item.is_file() and not item.is_symlink() and item.resolve() not in binaries:
            notices.mkdir(parents=True, exist_ok=True)
            shutil.move(str(item), str(notices / item.name))

def package_release(kit,source,work,app,run,environment,identity=None,notary_profile=None):
    if notary_profile and not (identity or '').startswith('Developer ID Application:'):
        raise RuntimeError('Notarization requires a Developer ID Application signing identity.')
    report=validate_bundle(app,source,run,environment)
    dist=kit/'dist';dist.mkdir(exist_ok=True)
    pending=Path(tempfile.mkdtemp(prefix='aurexa-macos-pending-',dir=work))
    version=re.sub(r'[^A-Za-z0-9._-]','_',str(report['viewer_version']))
    tag=f'AeloViewer_{version}_macOS_universal'
    with tempfile.TemporaryDirectory(prefix='aurexa-dmg-',dir=work) as temp:
        image_root=Path(temp);staged=image_root/'Aelo Viewer.app'
        run(['ditto',app,staged],env=environment)
        # VLC scans the plug-in directory without its optional cache. Keep the
        # cache out of Frameworks, where codesign expects signed code.
        (staged / VLC_PLUGINS_DIR / 'plugins.dat').unlink(missing_ok=True)
        relocate_app_settings(staged)
        relocate_replay_notices(staged)
        # Before signing: the bundle's seal must not list files that aren't there.
        leave_out_downloaded_art(staged/'Contents/Resources/skins/default/textures',source)
        plist=staged/'Contents/Info.plist'
        with plist.open('rb') as stream:info=plistlib.load(stream)
        info['LSMinimumSystemVersion']=report['minimum_macos']
        with plist.open('wb') as stream:plistlib.dump(info,stream)
        # Debug info stays out of the download: it isn't needed to run the viewer
        # and is most of the main program's size. Strip before signing.
        run(['strip','-S','-x',staged/'Contents/MacOS/Aelo Viewer'],env=environment)
        sign_bundle(staged,source,run,environment,identity)
        (image_root/'Applications').symlink_to('/Applications')
        (image_root/'INSTALL.txt').write_text('Drag Aelo Viewer.app to Applications, eject this disk, then open Aelo Viewer.\nMinimum macOS: '+report['minimum_macos']+'\n')
        # LZMA (ULMO) packs far smaller than zlib (UDZO); every supported macOS opens it.
        dmg=pending/(tag+'.dmg')
        run(['hdiutil','create','-volname','Aelo Viewer','-srcfolder',image_root,'-format','ULMO',dmg],env=environment)
        if not dmg.is_file() or dmg.stat().st_size==0:raise RuntimeError('Disk image creation produced no DMG.')
        run(['hdiutil','verify',dmg],env=environment)
        if identity:run(['codesign','--force','--sign',identity,'--timestamp',dmg],env=environment)
        if notary_profile:
            response=run(['xcrun','notarytool','submit',dmg,'--keychain-profile',notary_profile,'--wait','--output-format','json'],env=environment,capture=True)
            try:result=json.loads(response)
            except ValueError as exc:raise RuntimeError('Notarization returned invalid JSON; release not published.') from exc
            if result.get('status')!='Accepted':raise RuntimeError('Apple did not accept notarization. Submission ID: '+str(result.get('id','unknown')))
            run(['xcrun','stapler','staple',dmg],env=environment)
            run(['xcrun','stapler','validate',dmg],env=environment)
            report['notarization_id']=result.get('id')
    report.update(source_kit_version=json.loads((kit/'source-lock.json').read_text())['aurexa_version'],
                  signature='notarized Developer ID' if notary_profile else 'Developer ID; not notarized' if identity else 'ad-hoc testing build',
                  built_utc=datetime.now(timezone.utc).isoformat())
    (pending/'BUILD_REPORT.json').write_text(json.dumps(report,indent=2)+'\n')
    export_source(source,kit,pending/(tag+'_Source.zip'))
    (pending/'README.txt').write_text('Aelo Viewer for Intel and Apple Silicon.\n'+report['signature']+'\nMinimum macOS: '+report['minimum_macos']+'\n\n'+
        'This software is not provided or supported by Linden Lab, the makers of Second Life.\n\n'+
        ('This is not notarized for public distribution. Use Developer ID signing and --notary-profile for a notarized release.\n' if not notary_profile else '')+
        'Test login, voice, media, inventory, AO and themes on both CPU architectures before wider distribution.\nMatching source and checksums are included.\n')
    entries=[p for p in sorted(pending.iterdir()) if p.is_file()]
    (pending/'SHA256SUMS.txt').write_text(''.join(file_sha256(p)+'  '+p.name+'\n' for p in entries))
    release=dist/(tag+'_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    shutil.move(str(pending),release)
    return release
