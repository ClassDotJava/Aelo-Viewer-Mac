"""Read-only source diagnosis. Writes only AELO_SOURCE_REPORT.txt beside this script."""
import argparse,hashlib,json
from pathlib import Path
SKIP='indra/newview/app_settings/aurexa_audio/soft-pop.wav'
def digest(path):
 if path.is_symlink():return 'SYMLINK (not followed)'
 if not path.is_file():return 'MISSING'
 try:
  data=path.read_bytes()
  return hashlib.sha256(data if b'\0' in data else data.replace(b'\r\n',b'\n')).hexdigest()
 except OSError as e:return 'UNREADABLE: '+str(e)
def compare(source,baselines):
 actual={name:digest(source/name) for b in baselines.values() for name in b if name!=SKIP}
 return sorted([(label,[(name,expected,actual[name]) for name,expected in b.items() if name!=SKIP and expected!=actual[name]]) for label,b in baselines.items()],key=lambda x:len(x[1]))
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parent);parser.add_argument('--work-dir',type=Path);args=parser.parse_args();root=args.root.resolve()
 baselines=json.loads(Path(__file__).with_name('aelo_diagnostic_baselines.json').read_text(encoding='utf-8'))
 lines=['AELO SOURCE DIAGNOSTIC — no source files changed','Kit folder: '+str(root)]
 manifest=root/'source-lock.json'
 if manifest.is_file():
  try:
   m=json.loads(manifest.read_text(encoding='utf-8-sig'));lines+=['Kit version: '+str(m.get('aurexa_version','unknown')),'Has 0.82 manifest: '+str('prepared_0820_sha256' in m)]
  except (ValueError,OSError) as e:lines+=['Manifest error: '+str(e)]
 else:lines+=['No source-lock.json here. Put the checker beside build_aurexa.py in the existing kit.']
 builder=root/'build_aurexa.py';lines+=['Builder hash: '+digest(builder)]
 if builder.is_file():
  try:lines+=['Builder contains 0.82 upgrade: '+str('prepared_0820_sha256' in builder.read_text(encoding='utf-8-sig'))]
  except (OSError,UnicodeError):pass
 candidates=[args.work_dir/'viewer'] if args.work_dir else [root/'build-work/viewer',root/'build-work-macos/viewer']
 found=False
 for source in candidates:
  if not source.is_dir():continue
  found=True;lines+=['','CHECKOUT: '+str(source)]
  comparisons=compare(source,baselines)
  lines+=['Baseline comparison:']+[label+': '+str(len(diff))+' mismatches' for label,diff in comparisons]
  # Show all mismatches for the closest baseline, never source contents or credentials.
  label,diff=comparisons[0];lines+=['','Closest baseline: '+label]
  if not diff:lines+=['EXACT MATCH. The generic build error needs the preceding build output to locate the failed step.']
  for name,expected,actual in diff:lines += [name,'  expected: '+expected,'  actual:   '+actual]
  lines+=['','Update-target file status:']
  for name in baselines['Aelo 0.82']:
   if name in ('indra/newview/llaeloflycam.cpp','indra/newview/llaurexashop.cpp','indra/newview/llvoavatar.cpp'):
    lines += [name+': '+digest(source/name)]
 if not found:lines+=['No default build checkout found. Pass --work-dir with your custom build folder, or place the checker in the existing source kit.']
 report=Path(__file__).with_name('AELO_SOURCE_REPORT.txt');report.write_text('\n'.join(lines)+'\n',encoding='utf-8')
 print('Report saved: '+str(report));print('Send AELO_SOURCE_REPORT.txt in the chat. No source files were changed.');return 0
if __name__=='__main__':raise SystemExit(main())
