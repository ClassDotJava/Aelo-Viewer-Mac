"""Exercise the actual C++ material-motion math; never build the viewer."""
from pathlib import Path
import json
import subprocess
import tempfile
import unittest
from test_native_premium_resizer import compile_helper, PROJECT


class NativePremiumMotion(unittest.TestCase):
    def test_all_materials_move_visibly_with_safe_continuous_loops(self):
        with tempfile.TemporaryDirectory(prefix='aelo-motion-test-') as temp:
            exe=compile_helper(Path(temp))
            result=subprocess.run([str(exe),'--motion'],check=True,text=True,capture_output=True)
        rows=[]
        for line in result.stdout.splitlines():
            id,travel,light,uv,seam,peak=line.split()
            rows.append(dict(id=id,vertex_travel=float(travel),light_range=float(light),
                uv_travel=float(uv),loop_seam_error=float(seam),peak_displacement=float(peak)))
        (PROJECT/'native-motion-regression.json').write_text(json.dumps(dict(
            method='actual C++ motion profiles, 153 positions and 49 phases per theme; no viewer build',
            themes=rows),indent=2)+'\n',encoding='utf-8')
        roster=json.loads((PROJECT/'roster.json').read_bytes())['themes']
        self.assertEqual({r['id'] for r in rows},{r['id'] for r in roster})
        light_materials={'mecha_pulse','chromaforge','sunstone_relay','static_hearts','arcade_cabinet','night_service'}
        for row in rows:
            with self.subTest(theme=row['id']):
                self.assertLess(row['loop_seam_error'],.0001)
                self.assertLessEqual(row['peak_displacement'],4.)
                self.assertGreater(row['light_range'],.1)
                if row['id'] not in light_materials:self.assertGreater(row['vertex_travel'],1.)


if __name__=='__main__':unittest.main()
