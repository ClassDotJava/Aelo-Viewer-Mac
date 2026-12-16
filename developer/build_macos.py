#!/usr/bin/env python3
"""Build and package Aelo with the native macOS/Xcode toolchain."""
from __future__ import annotations
import argparse, hashlib, json, os, plistlib, re, shutil, sys, tempfile, venv
from pathlib import Path
import build_aurexa as common
ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR='build-darwin-universal'
APP_PATH=Path('newview/Release/Aelo Viewer.app')
STAMP='aurexa-macos-build.json'
ARCHITECTURES=('arm64','x86_64')

MIN_XCODE=(26,3)

def prepared_hashes(manifest):
    """Use the delivered overlay rather than the older 0.83 base snapshot."""
    return manifest['prepared_083_themes_sha256']

def source_snapshot(manifest):
    snapshot = {
        'viewer_commit': manifest.get('viewer_commit'),
        'variables_commit': manifest.get('variables_commit'),
        'files': prepared_hashes(manifest),
    }
    return hashlib.sha256(json.dumps(snapshot, sort_keys=True).encode('utf-8')).hexdigest()

def verify_source(source,manifest):
    from aelo_theme_update import digest
    # macOS /var and /tmp are system aliases. Canonicalize the chosen root
    # before rejecting links in the source paths beneath it.
    source=Path(source).resolve()
    for name,expected in prepared_hashes(manifest).items():
        if name.endswith('/aurexa_audio/soft-pop.wav'):continue
        path=source/name
        if any(p.is_symlink() for p in path.parents) or digest(path)!=expected:
            raise RuntimeError('Source differs from this kit: '+name+'. Build the updated viewer before packaging.')

def validate_kit(root=ROOT,manifest=None):
    """Portable, read-only check; never downloads, configures or builds."""
    from aelo_theme_update import digest
    root=Path(root).resolve()
    manifest=manifest if manifest is not None else json.loads((root/'source-lock.json').read_text(encoding='utf-8'))
    for name in ('developer/build_aurexa.py','developer/aelo_theme_update.py','developer/build_macos.py','developer/package_macos.py',
                 'developer/package_aurexa.py','.github/workflows/build-macos.yml'):
        if not (root/name).is_file() or (root/name).is_symlink():raise RuntimeError('Incomplete Mac kit: '+name)
    names=prepared_hashes(manifest)
    if len({name.casefold() for name in names})!=len(names):raise RuntimeError('Source contains colliding filenames on a default Mac filesystem.')
    for name,expected in names.items():
        path=root/'source'/name
        if any(p.is_symlink() for p in path.parents) or digest(path)!=expected:
            raise RuntimeError('Missing or changed source payload: '+name)
    # Preserve the exact bytes of the historical patches across Git checkouts.
    known={v for k,v in manifest.items() if k.endswith('patch_sha256') and isinstance(v,str)}
    builder=(root/'developer/build_aurexa.py').read_text(encoding='utf-8')
    patches=set(re.findall(r"['\"]([^'\"\n]+\.patch)['\"]",builder))
    for name in sorted(patches):
        path=root/name
        if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() not in known:
            raise RuntimeError('Missing or changed build patch: '+name)
    print('Mac kit validated:',len(names),'source files and',len(patches),'build patches.',flush=True)
    return names

def select_xcode(environment, requested=None, applications=Path('/Applications')):
    explicit=requested or environment.get('DEVELOPER_DIR')
    candidates=[Path(explicit).expanduser()] if explicit else sorted(applications.glob('Xcode*.app'))
    accepted=[]
    for candidate in candidates:
        developer=candidate/'Contents/Developer' if candidate.suffix=='.app' else candidate
        executable=developer/'usr/bin/xcodebuild'
        if not executable.is_file():continue
        env=dict(environment,DEVELOPER_DIR=str(developer))
        try:version=common.run([executable,'-version'],env=env,capture=True)
        except RuntimeError:continue
        match=re.search(r'Xcode\s+(\d+)\.(\d+)',version)
        if match and tuple(map(int,match.groups()))>=MIN_XCODE:
            accepted.append((tuple(map(int,match.groups())),str(developer)))
    if not accepted:raise RuntimeError('No supported full Xcode found. Install Xcode 26.3 or newer, open it once, then pass --xcode /Applications/Xcode.app. Check for an obsolete DEVELOPER_DIR override.')
    environment['DEVELOPER_DIR']=min(accepted)[1]
    print('Selected Xcode:',environment['DEVELOPER_DIR'],flush=True)
    return environment['DEVELOPER_DIR']

def preflight(environment,work):
    if sys.platform!='darwin':
        raise RuntimeError('This build requires macOS and full Xcode. From Windows use the included GitHub Actions workflow. See docs/BUILDING.md.')
    if sys.version_info<(3,11):raise RuntimeError('Install Python 3.11 or newer.')
    for name in ('git','xcodebuild','xcrun','ditto','codesign','hdiutil','lipo','otool'):
        if not shutil.which(name,path=environment.get('PATH','')):raise RuntimeError('Missing Mac tool: '+name+'. Install full Xcode and select its Developer directory.')
    version=common.run(['xcodebuild','-version'],env=environment,capture=True)
    match=re.search(r'Xcode\s+(\d+)\.(\d+)',version)
    if not match or tuple(map(int,match.groups()))<(26,3):raise RuntimeError('The pinned viewer uses Xcode 26.3 or newer. Command Line Tools alone are insufficient.')
    sdk=common.run(['xcrun','--sdk','macosx','--show-sdk-path'],env=environment,capture=True)
    common.run(['xcrun','--find','clang'],env=environment,capture=True)
    work.mkdir(parents=True,exist_ok=True)
    free=shutil.disk_usage(work).free
    if free<20*1024**3:raise RuntimeError('Less than 20 GB free; choose a larger --work-dir. 40 GB free is recommended.')
    if free<40*1024**3:print('40 GB free is recommended. Available:',round(free/1024**3,1),'GB.',flush=True)
    return version+'\n'+sdk

def environment_for_build(environment,variables,envdir,jobs):
    result=dict(environment)
    for key in ('AUTOBUILD_VSVER','AUTOBUILD_WIN_CMAKE_GEN','AUTOBUILD_WIN_VSPLATFORM','AUTOBUILD_PLATFORM_OVERRIDE'):
        result.pop(key,None)
    result.update(AUTOBUILD_VARIABLES_FILE=str(variables/'variables'),AUTOBUILD_ADDRSIZE='64',
                  AUTOBUILD_PLATFORM='darwin64',AUTOBUILD_CPU_COUNT=str(jobs),VIRTUAL_ENV=str(envdir))
    result['PATH']=str(envdir/'bin')+os.pathsep+result.get('PATH','')
    return result

def configure_flags(python,compiler_cache=None,rust_renderer=False):
    flags=['-DVIEWER_CHANNEL:STRING=Aelo Viewer','-DINSTALL_PROPRIETARY:BOOL=OFF',
            '-DAELO_RUST_RENDERER:BOOL='+('ON' if rust_renderer else 'OFF'),
            '-DUSE_KDU:BOOL=OFF','-DUSE_OPENAL:BOOL=ON','-DUSE_DISCORD:BOOL=OFF',
            '-DBUGSPLAT_DB:STRING=','-DLL_TESTS:BOOL=OFF','-DPACKAGE:BOOL=OFF',
            '-DUSE_VELOPACK:BOOL=OFF','-DUNATTENDED:BOOL=ON','-DCMAKE_OSX_ARCHITECTURES:STRING=arm64;x86_64',*common.python_cmake_flags(python)]
    flags.append('-DCMAKE_XCODE_ATTRIBUTE_COMPILATION_CACHE_ENABLE_CACHING:STRING='+('YES' if compiler_cache else 'NO'))
    flags.append('-DCMAKE_XCODE_ATTRIBUTE_COMPILATION_CACHE_ENABLE_DIAGNOSTIC_REMARKS:STRING='+('YES' if compiler_cache else 'NO'))
    # Keep warnings fatal except for missing override annotations in viewer headers.
    flags.append('-DCMAKE_CXX_FLAGS:STRING=' +
                 (os.environ.get('CXXFLAGS', '') + ' -Wno-error=inconsistent-missing-override').strip())
    if compiler_cache:flags.append('-DCMAKE_XCODE_ATTRIBUTE_COMPILATION_CACHE_CAS_PATH:PATH='+Path(compiler_cache).as_posix())
    return flags


def compiler_cache_identity(environment):
    """Toolchain/dependency namespace; the native compiler validates each input."""
    developer=select_xcode(environment)
    version=common.run(['xcodebuild','-version'],env=environment,capture=True)
    sdk=common.run(['xcrun','--sdk','macosx','--show-sdk-path'],env=environment,capture=True)
    data=dict(schema=1,developer=developer,version=version,sdk=sdk,
              viewer=common.MANIFEST['viewer_commit'],variables=common.MANIFEST['variables_commit'])
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()

def build_fingerprint(source,toolchain):
    digest=hashlib.sha256(('aurexa-macos-v1\n'+toolchain+common.ui_build_fingerprint(source)).encode())
    for path in sorted((source/'indra/newview').glob('*.h')):
        digest.update(path.name.encode()+b'\0'+path.read_bytes().replace(b'\r\n',b'\n'))
    return digest.hexdigest()

def slice_identity(environment):
    return dict(kit_version=common.MANIFEST['aurexa_version'],source_snapshot=source_snapshot(common.MANIFEST),
                commit=environment.get('GITHUB_SHA',''),build_id=environment.get('AUTOBUILD_BUILD_ID',''))

def check_slice(app,arch,environment):
    executable=app/'Contents/MacOS/Aelo Viewer'
    actual=common.run(['lipo','-archs',executable],env=environment,capture=True).split()
    if actual!=[arch]:
        raise RuntimeError(f'Expected a single {arch} viewer executable, got {actual}')

def finish_app(source,environment,python,app):
    common.run([python,source/'indra/newview/replay_encoder.py','--platform','macos-universal',
                '--cache',source/BUILD_DIR/'packages/aelo-replay-cache','--destination',app/'Contents/MacOS/aelo-replay'],source,environment)
    from package_macos import validate_bundle
    return validate_bundle(app,source,common.run,environment)

def mark_complete(stamp,fingerprint,report):
    stamp.write_text(json.dumps({'complete':True,'fingerprint':fingerprint,'bundle':report,
        'kit_version':common.MANIFEST['aurexa_version'],'source_snapshot':source_snapshot(common.MANIFEST)},indent=2)+'\n',encoding='utf-8')

def merge_slices(source,environment,root):
    """Assemble the two CI outputs before signing. Never mark a thin app complete."""
    from package_macos import macho_files
    build=source/BUILD_DIR
    destination=build/APP_PATH
    if destination.exists() or destination.is_symlink():
        raise RuntimeError('Merging needs a fresh package workspace. Existing app left unchanged.')
    verify_source(source,common.MANIFEST)
    expected=slice_identity(environment)
    apps={}
    native={}
    identities=[]
    for arch in ARCHITECTURES:
        folder=root/arch
        app=folder/APP_PATH
        metadata=json.loads((folder/STAMP).read_text(encoding='utf-8'))
        if (metadata.get('stage')!='slice' or metadata.get('complete') is not False or metadata.get('arch')!=arch
                or not metadata.get('fingerprint') or any(metadata.get(k)!=v for k,v in expected.items())):
            raise RuntimeError(f'Wrong architecture, build or source for the {arch} slice.')
        if app.is_symlink() or not app.resolve().is_relative_to(folder.resolve()):
            raise RuntimeError(f'Invalid app path in {arch} slice.')
        native[arch]={p.relative_to(app) for p in macho_files(app)}
        check_slice(app,arch,environment)
        with (app/'Contents/Info.plist').open('rb') as stream:
            info=plistlib.load(stream)
        identities.append((metadata['fingerprint'],info.get('CFBundleIdentifier'),info.get('CFBundleVersion')))
        apps[arch]=app
    if identities[0]!=identities[1]:
        raise RuntimeError('Mac slices differ in toolchain, headers or app version.')
    if native['arm64']!=native['x86_64']:
        mismatch=sorted(native['arm64']^native['x86_64'])
        raise RuntimeError(f'Mac slices have different native components: {mismatch[0]}')

    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=build,prefix='aelo-universal-') as temporary:
        merged=Path(temporary)/destination.name
        common.run(['ditto',apps['x86_64'],merged],env=environment)
        for relative in sorted(native['x86_64']):
            intel=apps['x86_64']/relative
            arm=apps['arm64']/relative
            # Prebuilt dependencies normally already contain both architectures.
            # Leave them (and Intel-specific VLC helpers) for full validation.
            archs=common.run(['lipo','-archs',intel],env=environment,capture=True).split()
            if 'arm64' in archs:continue
            if 'arm64' not in common.run(['lipo','-archs',arm],env=environment,capture=True).split():continue
            output=merged/relative
            common.run(['lipo','-create',intel,arm,'-output',output],env=environment)
            output.chmod(intel.stat().st_mode & 0o777)
        report=finish_app(source,environment,sys.executable,merged)
        merged.rename(destination)
    mark_complete(build/STAMP,identities[0][0],report)
    return destination

def build_native(source,environment,envdir,fingerprint,force=False,incremental=False,arch=None):
    build=source/BUILD_DIR;stamp=build/STAMP
    stamp.parent.mkdir(parents=True,exist_ok=True)
    clean=common.needs_ui_rebuild(stamp,fingerprint,force,incremental)
    stamp.write_text(json.dumps({'complete':False,'fingerprint':fingerprint,'stage':'cleaning' if clean else 'compiling'})+'\n',encoding='utf-8')
    if clean:common.run([envdir/'bin/cmake','--build',build,'--config','Release','--target','clean'],source,environment)
    else:print('Using incremental compilation; Xcode will rebuild changed files and their dependents.',flush=True)
    stamp.write_text(json.dumps({'complete':False,'fingerprint':fingerprint,'stage':'compiling'})+'\n',encoding='utf-8')
    command=[envdir/'bin/autobuild','build','--no-configure','-A','64','-c','ReleaseOS']
    if arch:
        # Upstream CMake forces a universal project. Forward these settings
        # through autobuild and cmake --build to Xcode for this invocation only.
        command+=['--','--','ARCHS='+arch,'ONLY_ACTIVE_ARCH=NO']
    common.run(command,source,environment)
    app=build/APP_PATH
    if arch:
        check_slice(app,arch,environment)
        metadata=dict(complete=False,stage='slice',arch=arch,fingerprint=fingerprint,**slice_identity(environment))
        stamp.write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
    else:
        mark_complete(stamp,fingerprint,finish_app(source,environment,envdir/'bin/python',app))
    return app

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work-dir',type=Path)
    p.add_argument('--jobs',type=int,default=2)
    p.add_argument('--rust-renderer',action='store_true',help='Include the experimental Rust geometry preview; requires Rust and both Mac targets')
    p.add_argument('--xcode',type=Path,help='Full Xcode app or Developer directory')
    p.add_argument('--arch',choices=ARCHITECTURES,help='Build one architecture for CI assembly with --compile-only')
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--package-only',action='store_true',help='Package an existing completed Mac build')
    modes.add_argument('--compile-only',action='store_true',help='Stop before signing and packaging')
    modes.add_argument('--merge-slices',type=Path,help='Combine matching arm64 and x86_64 outputs in a fresh packaging workspace')
    for mode in ('prepare-only','configure-only','check-only','validate-kit'):modes.add_argument('--'+mode,action='store_true')
    rebuild=p.add_mutually_exclusive_group()
    rebuild.add_argument('--clean-rebuild',action='store_true')
    rebuild.add_argument('--incremental',action='store_true',help='Reuse a known build and let Xcode track changed files and dependencies')
    p.add_argument('--compiler-cache-dir',type=Path,help='Enable Xcode 26 native compilation caching in this directory')
    p.add_argument('--sign-identity',help='Developer ID Application identity in your Mac keychain; omit for an ad-hoc test build')
    p.add_argument('--notary-profile',help='Existing notarytool keychain profile; requires Developer ID signing')
    args=p.parse_args(argv)
    if args.jobs<1:p.error('--jobs must be positive')
    if args.notary_profile and not (args.sign_identity or '').startswith('Developer ID Application:'):
        p.error('--notary-profile requires a Developer ID Application signing identity')
    if args.arch and not args.compile_only:p.error('--arch requires --compile-only')
    validate_kit()
    if args.validate_kit:return
    environment=dict(os.environ);work=(args.work_dir or common.default_work_dir('build-work-macos')).expanduser().resolve()
    if not args.prepare_only and sys.platform=='darwin':select_xcode(environment,args.xcode)
    if not shutil.which('git'):raise RuntimeError('Git is missing.')
    toolchain='' if args.prepare_only else preflight(environment,work)
    if args.check_only:print('Mac prerequisites passed.\n'+toolchain);return
    source=work/'viewer';variables=work/'build-variables'
    if args.merge_slices:
        print('Validated universal app:',merge_slices(source,environment,args.merge_slices.resolve()),flush=True)
        return
    if args.package_only:
        app=source/BUILD_DIR/APP_PATH
        stamp=source/BUILD_DIR/STAMP
        try:
            metadata=json.loads(stamp.read_text(encoding='utf-8'));complete=(metadata.get('complete') is True
                and metadata.get('kit_version')==common.MANIFEST['aurexa_version']
                and metadata.get('source_snapshot')==source_snapshot(common.MANIFEST))
        except (OSError,ValueError):complete=False
        if not complete:raise RuntimeError('No completed Mac build found for this kit. Run the full build first.')
        verify_source(source,common.MANIFEST)
        from package_macos import package_release
        print('MAC PACKAGE COMPLETE:',package_release(ROOT,source,work,app,common.run,environment,args.sign_identity,args.notary_profile))
        return
    common.checkout(common.MANIFEST['viewer_url'],common.MANIFEST['viewer_commit'],source)
    common.checkout(common.MANIFEST['variables_url'],common.MANIFEST['variables_commit'],variables)
    common.apply_viewer_patch(source)
    if args.prepare_only:print('Source prepared:',source);return
    envdir=work/'python-env';python=envdir/'bin/python3'
    if not python.exists():venv.EnvBuilder(with_pip=True).create(envdir)
    common.run([python,'-m','pip','install','autobuild==3.10.2','cmake==4.4.4','llsd==1.2.4'],env=environment)
    environment=environment_for_build(environment,variables,envdir,args.jobs)
    environment=common.rust_renderer_environment(environment,args.rust_renderer)
    common.run([python,'-c','import llsd, runpy, sys; runpy.run_path(sys.argv[1], run_name="aurexa_probe")',
                source/'indra/newview/viewer_manifest.py'],source,environment)
    cache=args.compiler_cache_dir.expanduser().resolve() if args.compiler_cache_dir else None
    if cache:cache.mkdir(parents=True,exist_ok=True)
    common.run([envdir/'bin/autobuild','configure','-A','64','-c','ReleaseOS','--',*configure_flags(python,cache,args.rust_renderer)],source,environment)
    if args.configure_only:print('Configured Xcode project in',source/BUILD_DIR);return
    app=build_native(source,environment,envdir,build_fingerprint(source,toolchain),args.clean_rebuild,args.incremental,args.arch)
    if args.compile_only:
        print('Built '+(args.arch or 'universal')+' app:',app,flush=True)
        return
    from package_macos import package_release
    release=package_release(ROOT,source,work,app,common.run,environment,args.sign_identity,args.notary_profile)
    print('MAC BUILD COMPLETE:',release)
    print('Test the DMG on Intel and Apple Silicon Macs before wider distribution.')

if __name__=='__main__':
    try:main()
    except (RuntimeError,OSError) as exc:
        print('\nMAC BUILD STOPPED:',exc,file=sys.stderr)
        print('Existing installed viewers have not been changed.',file=sys.stderr)
        sys.exit(1)
