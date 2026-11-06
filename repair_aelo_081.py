"""Repair only the misplaced Spotify line in Aelo 0.81. Stop builds first."""
from pathlib import Path
import argparse,hashlib,json,re,shutil,sys
LINE='        if (!aelo_music.empty()) addNameTagLine(aelo_music,name_tag_color,LLFontGL::NORMAL,LLFontGL::getFontSansSerifSmall());\n'
PREFIX='        static LLUICachedControl<bool> show_rez_status("NameTagDebugAVRezState", false);\n'
BAD=PREFIX+LINE+'\n        if (show_rez_status)'
GOOD=PREFIX+'        if (show_rez_status)'
NAME='indra/newview/llvoavatar.cpp'
def sha(data):return hashlib.sha256(data.replace(b'\r\n',b'\n')).hexdigest()
def fix_source(data):
 text=data.decode('utf-8').replace('\r\n','\n')
 if text.count(BAD)==1:
  text=text.replace(BAD,GOOD,1)
  if sum('aelo_music' in l for l in text.splitlines())!=2:raise ValueError('Unexpected Spotify references; no files changed.')
  return text.replace('\n','\r\n').encode() if b'\r\n' in data else text.encode()
 if GOOD in text and sum('aelo_music' in l for l in text.splitlines())==2:return data
 raise ValueError('This is not the expected Aelo 0.81 avatar source. No files changed.')
def repair(root,extra=None):
 manifest_path=root/'source-lock.json';patch_path=root/'upgrade-from-alpha-0.80.patch';source=root/'source'/NAME
 if not all(p.is_file() for p in (manifest_path,patch_path,source)):raise ValueError('Extract these repair files inside your Aurexa_Viewer_Native_Alpha_0_1 folder, beside BUILD_AELO.cmd.')
 manifest=json.loads(manifest_path.read_text());hashes=manifest.get('prepared_0810_sha256',{})
 old_source=source.read_bytes();old_patch=patch_path.read_bytes()
 if sha(old_source)!=hashes.get(NAME) or hashlib.sha256(old_patch).hexdigest()!=manifest.get('upgrade_0810_patch_sha256'):raise ValueError('Source or patch has conflicting edits. Keep build-work and share this message; nothing was overwritten.')
 fixed_source=fix_source(old_source)
 text=old_patch.decode();hunks=list(re.finditer(r'^@@[^\n]*\n(?:(?!@@|diff --git).*(?:\n|$))*',text,re.M))
 bad=[m for m in hunks if 'mLastRezzedStatus = rez_status;' in m.group() and '+'+LINE in m.group()]
 if fixed_source!=old_source:
  if len(bad)!=1:raise ValueError('Expected patch repair was not found. No files changed.')
  text=text[:bad[0].start()]+text[bad[0].end():]
 elif bad:raise ValueError('Source and patch differ. No files changed.')
 fixed_patch=text.encode();changes={source:fixed_source,patch_path:fixed_patch}
 hashes[NAME]=sha(fixed_source);manifest['upgrade_0810_patch_sha256']=hashlib.sha256(fixed_patch).hexdigest()
 changes[manifest_path]=(json.dumps(manifest,indent=2)+'\n').encode()
 viewers=[root/'build-work/viewer',root/'build-work-macos/viewer']
 if extra:viewers.append(extra)
 for viewer in viewers:
  p=viewer/NAME
  if p.is_file():changes[p]=fix_source(p.read_bytes())
 # Validate every candidate before writing; keep a backup of each changed file.
 count=0
 for p,data in changes.items():
  if p.read_bytes()==data:continue
  backup=p.with_name(p.name+'.before-aelo-081-fix')
  if not backup.exists():shutil.copy2(p,backup)
  temp=p.with_name(p.name+'.aelo-repair-tmp');temp.write_bytes(data);temp.replace(p);count+=1
 return count
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parent);parser.add_argument('--viewer-path',type=Path);args=parser.parse_args()
 try:
  n=repair(args.root.resolve(),args.viewer_path)
  print('Aelo 0.81 compile repair complete.' if n else 'Repair is already applied.')
  print('Run BUILD_AELO.cmd again. Keep build-work; no clean build is required for this fix.')
 except (ValueError,OSError,KeyError) as ex:print('REPAIR STOPPED:',ex);sys.exit(1)
