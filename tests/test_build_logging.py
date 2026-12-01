import build_test_support
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import build_aurexa as build


class BuildLoggingTest(unittest.TestCase):
    def test_child_error_and_python_output_are_preserved(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            with build.build_log(folder) as log:
                print('fixture build start')
                with self.assertRaisesRegex(RuntimeError, 'Command failed'):
                    build.run([sys.executable,'-c',"import sys; print('fatal fixture compiler error',flush=True); sys.exit(7)"])
            self.assertIn('fatal fixture compiler error',log.read_text())
            self.assertIn('fixture build start',log.read_text())
            with build.build_log(folder):print('second attempt')
            backups=list((Path(folder)/'build-logs').glob('*.log'))
            self.assertEqual(len(backups),1)
            self.assertIn('fatal fixture compiler error',backups[0].read_text())


if __name__=='__main__':unittest.main()
