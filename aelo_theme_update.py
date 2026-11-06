"""Guarded native theme overlay on the existing 0.83 source baseline."""
import hashlib,os
from pathlib import Path

def digest(path):
    if path.is_symlink():return 'symlink'
    if not path.is_file():return None
    data=path.read_bytes()
    return hashlib.sha256(data if b'\0' in data else data.replace(b'\r\n',b'\n')).hexdigest()

def apply(source,root,manifest,prepare_base):
    source=Path(source);root=Path(root)
    target=manifest['prepared_083_themes_sha256']
    changes=manifest['theme_083_overlay']
    # Validate all delivered payload before touching the build checkout.
    for name in changes:
        if digest(root/'source'/name)!=target[name]:
            raise RuntimeError('Theme payload checksum mismatch: '+name)
    if all(name.endswith('/aurexa_audio/soft-pop.wav') or digest(source/name)==value for name,value in target.items()):
        print('Aelo 0.83 theme source already prepared.');return
    base=manifest['prepared_0830_sha256']
    unchanged={name:value for name,value in base.items() if name not in changes}
    if not all(name.endswith('/aurexa_audio/soft-pop.wav') or digest(source/name)==value for name,value in unchanged.items()):
        prepare_base(source)
    # Permit restart after interrupted copying, but reject every conflicting edit.
    previous=manifest.get('theme_083_previous_sha256',{})
    for name,old in changes.items():
        path=source/name
        allowed=(old,target[name],*previous.get(name,[]))
        if any(parent.is_symlink() for parent in path.parents) or digest(path) not in allowed:
            raise RuntimeError('Conflicting theme source: '+name+'. Keep build-work; no theme files overwritten.')
    for name,value in unchanged.items():
        if not name.endswith('/aurexa_audio/soft-pop.wav') and digest(source/name)!=value:
            raise RuntimeError('Unexpected 0.83 baseline file: '+name)
    for name in changes:
        path=source/name
        if digest(path)==target[name]:continue
        path.parent.mkdir(parents=True,exist_ok=True)
        # Exclusive temp creation avoids following pre-existing temporary links.
        import tempfile
        with tempfile.NamedTemporaryFile(dir=path.parent,prefix='.aelo-theme-',delete=False) as stream:
            temporary=Path(stream.name);stream.write((root/'source'/name).read_bytes())
        os.replace(temporary,path)
    if not all(name.endswith('/aurexa_audio/soft-pop.wav') or digest(source/name)==value for name,value in target.items()):
        raise RuntimeError('Theme source verification failed; keep build-work.')
    print('Aelo 0.83 Modern, Cozy Breeze and Dreem source prepared.')
