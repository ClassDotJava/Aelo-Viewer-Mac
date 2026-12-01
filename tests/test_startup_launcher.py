"""Launcher generation checks; does not execute Windows cmd on Linux."""
import build_test_support
import importlib.util,unittest
from pathlib import Path,PureWindowsPath
ROOT=Path(__file__).resolve().parents[1]
sp=importlib.util.spec_from_file_location('build',ROOT/'developer/build_aurexa.py');b=importlib.util.module_from_spec(sp);sp.loader.exec_module(b)
class LauncherTests(unittest.TestCase):
 def test_waits_and_captures_exit_before_other_commands(self):
  p=PureWindowsPath('C:/My Viewer/build-work/viewer');exe=p/'build-vc170-64/newview/Release/secondlife-bin.exe';text=b.windows_launcher(p,exe)
  self.assertIn(f'start "" /wait "{exe}"',text)
  self.assertIn('2>&1\nset "aurexa_exit=%errorlevel%"\n',text)
  self.assertIn('if not "%aurexa_exit%"=="0" (',text)
  self.assertIn('pause\n)\nexit /b %aurexa_exit%',text)
 def test_missing_paths_pause_and_fail(self):
  p=PureWindowsPath('D:/Viewer');text=b.windows_launcher(p,p/'viewer.exe')
  self.assertIn('if errorlevel 1 (',text);self.assertIn('if not exist "D:\\Viewer\\viewer.exe" (',text)
  self.assertEqual(text.count('pause\n  exit /b 1'),2)
 def test_percent_in_path_is_literal_in_batch(self):
  p=PureWindowsPath('C:/100% Viewer');text=b.windows_launcher(p,p/'viewer.exe')
  self.assertIn('100%% Viewer',text);self.assertIn('%~dp0aurexa-launch-output.txt',text)
 def test_repair_uses_one_project(self):
  text=(ROOT/'REPAIR_AUREXA_BUILD.cmd').read_text()
  self.assertIn('developer/build_aurexa.py --clean-rebuild --jobs 1',text)
if __name__=='__main__':unittest.main()
