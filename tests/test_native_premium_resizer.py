"""Run the production C++ resizer on actual artwork; never build the viewer."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
NV=ROOT/'source/indra/newview'
PROJECT=ROOT/'design/native-premium-2026'


def compile_helper(folder,source=None):
    exe=folder/('resizer.exe' if os.name=='nt' else 'resizer')
    source=source or ROOT/'tests/native_premium_resizer.cpp'
    env=os.environ.copy()
    if os.name=='nt':
        base=Path(env.get('ProgramFiles(x86)','C:/Program Files (x86)'))
        where=base/'Microsoft Visual Studio/Installer/vswhere.exe'
        install=subprocess.check_output([str(where),'-latest','-products','*','-requires',
            'Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath'],text=True).strip()
        vc=sorted((Path(install)/'VC/Tools/MSVC').glob('*'))[-1]
        kits=base/'Windows Kits/10'
        sdk=sorted((kits/'Include').glob('10.*'))[-1].name
        env['INCLUDE']=';'.join(map(str,[vc/'include',*[kits/'Include'/sdk/p for p in ('ucrt','shared','um')]]))
        env['LIB']=';'.join(map(str,[vc/'lib/x64',kits/'Lib'/sdk/'ucrt/x64',kits/'Lib'/sdk/'um/x64']))
        command=[str(vc/'bin/Hostx64/x64/cl.exe'),'/nologo','/std:c++20','/O2','/EHsc','/W4','/WX',
            '/I'+str(NV),'/I'+str(ROOT/'source/indra/llui'),str(source),'/Fe:'+str(exe),'/Fo:'+str(folder/'resizer.obj')]
    else:
        compiler=shutil.which('g++') or shutil.which('clang++')
        if not compiler:raise unittest.SkipTest('C++ compiler required for the real pixel regression')
        command=[compiler,'-std=c++20','-O2','-Wall','-Wextra','-Werror','-I'+str(NV),'-I'+str(ROOT/'source/indra/llui'),str(source),'-o',str(exe)]
    result=subprocess.run(command,cwd=folder,env=env,text=True,capture_output=True)
    if result.returncode:raise AssertionError(result.stdout+result.stderr)
    return exe


class NativePremiumResizer(unittest.TestCase):
    def test_animated_interiors_survive_the_native_optical_resizer(self):
        rows=json.loads((ROOT/'design/nametag-interiors-2026/build-report.json').read_text())['artwork']
        with tempfile.TemporaryDirectory(prefix='aelo-scene-pixels-') as temp:
            folder=Path(temp);exe=compile_helper(folder);lines=[]
            for row in [rows[0],next(r for r in rows if r['id']=='crimson_court_nametag')]:
                with Image.open(NV/'skins/default/textures'/row['atlas']) as atlas:
                    raw=folder/(row['id']+'.rgba');raw.write_bytes(atlas.tobytes())
                for size in (1024,2048):
                    lines.append(json.dumps(row['id']+'_'+str(size))+' '+json.dumps(str(raw))+' 2048 1024 '+str(size)+' '+str(size//2))
            plan=folder/'sizes.txt';plan.write_text('\n'.join(lines)+'\n')
            result=subprocess.check_output([str(exe),str(plan)],text=True)
            for row in result.splitlines():
                ident,w,h,count,alpha=row.split();w,h,count,alpha=map(int,(w,h,count,alpha))
                self.assertIn(w,(1024,2048));self.assertEqual(h,w//2)
                self.assertEqual(count,w*h*4);self.assertEqual(alpha,w*h*255)

    def test_all_decoration_roles_survive_optical_lods(self):
        report=json.loads((ROOT/'design/decoration-art-2026/build-report.json').read_text())
        with tempfile.TemporaryDirectory(prefix='aelo-decoration-pixels-') as temp:
            folder=Path(temp);exe=compile_helper(folder);lines=[];expected={}
            for row in report['artwork']:
                with Image.open(NV/'skins/default/textures'/row['native']) as full:
                    image=full.convert('RGBA');path=folder/(row['id']+'.rgba');path.write_bytes(image.tobytes())
                    for limit in ([128,512,2048] if row['kind'] in ('border','nametag','card') else [2048]):
                        ratio=min(1.,limit/max(image.size));w=max(1,int(image.width*ratio+.5));h=max(1,int(image.height*ratio+.5));ident=row['id']+'_'+str(limit)
                        expected[ident]=(w,h);lines.append(f'"{ident}" "{path.as_posix()}" {image.width} {image.height} {w} {h}')
            manifest=folder/'cases.txt';manifest.write_text('\n'.join(lines)+'\n')
            result=subprocess.run([str(exe),str(manifest)],text=True,capture_output=True,check=True)
            seen=[]
            for line in result.stdout.splitlines():
                ident,w,h,count,alpha=line.split();w,h,count,alpha=map(int,(w,h,count,alpha));seen.append(ident)
                self.assertEqual((w,h),expected[ident]);self.assertEqual(count,w*h*4);self.assertGreater(alpha,0)
            self.assertEqual(set(seen),set(expected))
            (ROOT/'docs/decoration-art-2026/optical-pixels.json').write_text(json.dumps(dict(artworks=len(report['artwork']),actual_cpp_resamples=len(seen),status='pass'),indent=2)+'\n')

    def test_real_docks_survive_the_production_2048_pixel_resample(self):
        bindings=json.loads((PROJECT/'original-art-bindings.json').read_bytes())['themes']
        with tempfile.TemporaryDirectory(prefix='aelo-pixel-test-') as temp:
            folder=Path(temp);exe=compile_helper(folder);lines=[];expected={}
            for row in bindings:
                with Image.open(NV/'skins/default/textures'/row['dock']) as full:
                    image=full.convert('RGBA').crop(row['dock_crop'])
                    path=folder/(row['id']+'.rgba');path.write_bytes(image.tobytes())
                    scale=min(1.,2048/max(image.size))
                    w=max(1,int(image.width*scale+.5));h=max(1,int(image.height*scale+.5))
                    expected[row['id']]=(w,h)
                    lines.append(f'"{row["id"]}" "{path.as_posix()}" {image.width} {image.height} {w} {h}')
            for name,w,h in (('small_control',256,256),('too_large',2049,1),('empty',0,1)):
                path=folder/(name+'.rgba');path.write_bytes(bytes((40,80,120,255))*64)
                expected[name]=(w,h) if name=='small_control' else (0,0)
                lines.append(f'"{name}" "{path.as_posix()}" 8 8 {w} {h}')
            cases=folder/'cases.txt';cases.write_text('\n'.join(lines)+'\n',encoding='utf-8')
            result=subprocess.run([str(exe),str(cases)],text=True,capture_output=True,check=True)
            rows=[]
            for line in result.stdout.splitlines():
                name,w,h,count,alpha=line.split();w,h,count,alpha=map(int,(w,h,count,alpha))
                rows.append(dict(id=name,width=w,height=h,bytes=count,alpha_sum=alpha))
            (PROJECT/'native-resizer-regression.json').write_text(json.dumps(dict(
                method='actual production C++ pixel helper; MSVC /W4 /WX on Windows; no viewer build',cases=rows),indent=2)+'\n',encoding='utf-8')
            self.assertEqual({r['id'] for r in rows},set(expected))
            for row in rows:
                with self.subTest(artwork=row['id']):
                    w,h=expected[row['id']]
                    self.assertEqual((row['width'],row['height']),(w,h))
                    self.assertEqual(row['bytes'],w*h*4)
                    if w and h:self.assertGreater(row['alpha_sum'],0)


if __name__=='__main__':unittest.main()
