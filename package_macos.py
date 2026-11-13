"""Validate native Mac binaries, sign a staged app and create a drag-install DMG."""
from __future__ import annotations
import json, plistlib, re, shutil, tempfile
from datetime import datetime,timezone
from pathlib import Path
from package_aurexa import validate_skin_payload,export_source,file_sha256
MACHO_MAGIC={b'\xfe\xed\xfa\xce',b'\xce\xfa\xed\xfe',b'\xfe\xed\xfa\xcf',b'\xcf\xfa\xed\xfe',b'\xca\xfe\xba\xbe',b'\xbe\xba\xfe\xca',b'\xca\xfe\xba\xbf',b'\xbf\xba\xfe\xca'}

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
            'Resources/SLPlugin.app/Contents/Frameworks/Chromium Embedded Framework.framework/Chromium Embedded Framework',
            'Frameworks/libopenal.dylib','Frameworks/libalut.dylib','Frameworks/libllwebrtc.dylib']
    for relative in native+['Resources/aurexa_icon.icns','Resources/AurexaViewer.nib',
                           'Resources/app_settings/aurexa_audio/soft-pop.wav','Resources/app_settings/aurexa_audio/aurexa-dawn.wav']:
        if not (contents/relative).exists():raise RuntimeError('Mac app is incomplete: '+relative)
    validate_skin_payload(resources,source)
    if (resources/'aurexa_icon.icns').read_bytes()!=(source/'indra/newview/res/aurexa_icon.icns').read_bytes():raise RuntimeError('Mac icon differs from source.')
    files=macho_files(app)
    for relative in native:
        path=contents/relative
        if path.resolve() not in {p.resolve() for p in files}:raise RuntimeError('Not a native Mach-O binary: '+relative)
    if not (contents/'MacOS/Aelo Viewer').stat().st_mode & 0o111:raise RuntimeError('Main Mac application is not executable.')
    minimum=info.get('LSMinimumSystemVersion','')
    if not re.fullmatch(r'\d+\.\d+(?:\.\d+)?',minimum):raise RuntimeError('Missing SDK-derived minimum macOS version.')
    for path in files:
        try:run(['lipo','-verify_arch','arm64','x86_64',path],env=environment)
        except RuntimeError as exc:raise RuntimeError('Native component is not universal (arm64 + x86_64): '+str(path.relative_to(app))) from exc
        try:builds=run(['xcrun','vtool','-show-build',path],env=environment,capture=True)
        except RuntimeError:builds=''
        versions=re.findall(r'\bminos\s+(\d+\.\d+(?:\.\d+)?)',builds)
        if not versions:
            loads=run(['otool','-l',path],env=environment,capture=True)
            versions=re.findall(r'LC_VERSION_MIN_MACOSX\s+cmdsize\s+\d+\s+version\s+(\d+\.\d+(?:\.\d+)?)',loads)
        if not versions:raise RuntimeError('Cannot determine minimum macOS for '+str(path.relative_to(app)))
        for version in versions:
            if os_version(version)>os_version(minimum):minimum=version
        dependencies=run(['otool','-L',path],env=environment,capture=True)
        for line in dependencies.splitlines():
            if not line.startswith(('\t',' ')):continue
            dependency=line.strip().split(' (',1)[0]
            if dependency.startswith('/') and not dependency.startswith(('/System/Library/','/usr/lib/','/Library/Apple/System/Library/')):
                raise RuntimeError('Mac app links outside its bundle: '+dependency)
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
        plist=staged/'Contents/Info.plist'
        with plist.open('rb') as stream:info=plistlib.load(stream)
        info['LSMinimumSystemVersion']=report['minimum_macos']
        with plist.open('wb') as stream:plistlib.dump(info,stream)
        sign_bundle(staged,source,run,environment,identity)
        (image_root/'Applications').symlink_to('/Applications')
        (image_root/'INSTALL.txt').write_text('Drag Aelo Viewer.app to Applications, eject this disk, then open Aelo Viewer.\nMinimum macOS: '+report['minimum_macos']+'\n')
        dmg=pending/(tag+'.dmg')
        run(['hdiutil','create','-volname','Aelo Viewer','-srcfolder',image_root,'-format','UDZO',dmg],env=environment)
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
