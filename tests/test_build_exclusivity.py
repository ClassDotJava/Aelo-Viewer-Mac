"""Build leases and orphan diagnostics; never compiles or launches a viewer."""
import build_test_support
import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build_aurexa as build


class BuildExclusivityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)

    def child(self, body):
        return subprocess.run([sys.executable, '-c',
            'import sys, os; from pathlib import Path; '
            'sys.path.insert(0, sys.argv[1]); import build_aurexa as build; '
            'folder=Path(sys.argv[2]);\n' + body,
            str(ROOT / 'developer'), str(self.folder)], capture_output=True, text=True, timeout=15)

    def test_overlapping_process_rejected_and_normal_exit_releases_lease(self):
        with build.exclusive_build_folder(self.folder):
            result = self.child('with build.exclusive_build_folder(folder):\n print("unexpected lease")')
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Another Aelo build is already using', result.stderr)
            self.assertNotIn('unexpected lease', result.stdout)
        result = self.child('with build.exclusive_build_folder(folder):\n print("lease acquired")')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('lease acquired', result.stdout)

    def test_stale_file_and_exception_do_not_block_next_build(self):
        (self.folder / '.aelo-build.lock').write_text('99999999\n')
        with self.assertRaisesRegex(ValueError, 'interrupted fixture'):
            with build.exclusive_build_folder(self.folder):
                raise ValueError('interrupted fixture')
        with build.exclusive_build_folder(self.folder):
            self.assertTrue((self.folder / '.aelo-build.lock').exists())

    def test_process_crash_releases_kernel_lease(self):
        result = self.child('with build.exclusive_build_folder(folder):\n os._exit(7)')
        self.assertEqual(result.returncode, 7, result.stderr)
        with build.exclusive_build_folder(self.folder):
            pass

    def test_overlap_does_not_rotate_or_truncate_active_log(self):
        log = self.folder / 'aelo-latest-build.log'
        log.write_text('active compiler diagnostics\n')
        with build.exclusive_build_folder(self.folder, '.aelo-launcher.lock'):
            with patch.object(build, 'main') as main, contextlib.redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(build.run_build(self.folder), 1)
            main.assert_not_called()
        self.assertIn('Another Aelo build', errors.getvalue())
        self.assertEqual(log.read_text(), 'active compiler diagnostics\n')
        self.assertFalse((self.folder / 'build-logs').exists())

    def test_work_folder_lease_also_excludes_another_launcher(self):
        work = self.folder / 'shared-checkout'
        with build.exclusive_build_folder(work), patch.object(build, 'build_viewer') as prepare:
            with patch.object(sys, 'argv', ['developer/build_aurexa.py', '--prepare-only', '--work-dir', str(work)]):
                with patch.object(build.shutil, 'which', return_value='git'):
                    with self.assertRaisesRegex(RuntimeError, 'Another Aelo build'):
                        build.main()
            prepare.assert_not_called()

    def test_launcher_can_use_its_own_folder_as_custom_work_directory(self):
        # Launcher/log and checkout leases need distinct names when paths match.
        with build.exclusive_build_folder(self.folder, '.aelo-launcher.lock'):
            with patch.object(build, 'build_viewer') as prepare:
                with patch.object(sys, 'argv', ['developer/build_aurexa.py', '--prepare-only', '--work-dir', str(self.folder)]):
                    with patch.object(build.shutil, 'which', return_value='git'):
                        build.main()
                self.assertEqual(prepare.call_args.args[1], self.folder.resolve())

    def pdb(self):
        source = self.folder / 'viewer'
        pdb = source / 'build-vc170-64/newview/secondlife-bin.dir/Release/vc143.pdb'
        pdb.parent.mkdir(parents=True)
        pdb.write_bytes(b'preserved compiler symbols')
        return source, pdb

    def test_compiler_owner_stops_before_checkout_and_preserves_cache(self):
        source, pdb = self.pdb()
        with patch.object(build, 'windows_file_users', return_value=[{
                'pid': 1234, 'app': 'Microsoft C-C++ Compiler Driver',
                'executable': r'C:\Visual Studio\cl.exe'}]) as owners:
            with patch.object(build, 'checkout') as checkout:
                with self.assertRaisesRegex(RuntimeError, r'PID 1234.*viewer PDB'):
                    build.build_viewer(None, self.folder, None)
                checkout.assert_not_called()
        self.assertEqual(owners.call_args.args[0], [pdb])
        self.assertEqual(pdb.read_bytes(), b'preserved compiler symbols')

    def test_idle_pdb_server_is_allowed_and_inaccessible_compiler_identified(self):
        source, _ = self.pdb()
        with patch.object(build, 'windows_file_users', return_value=[{
                'pid': 1, 'app': 'Microsoft Program Database',
                'executable': r'C:\Visual Studio\mspdbsrv.exe'}]):
            build.check_compiler_pdb_available(source)
        with patch.object(build, 'windows_file_users', return_value=[{
                'pid': 2, 'app': 'Microsoft C-C++ Compiler Driver', 'executable': ''}]):
            with self.assertRaisesRegex(RuntimeError, 'PID 2'):
                build.check_compiler_pdb_available(source)

    @unittest.skipUnless(os.name == 'nt', 'Windows Restart Manager API')
    def test_real_restart_manager_query_accepts_unlocked_pdb(self):
        source, pdb = self.pdb()
        self.assertIsInstance(build.windows_file_users([pdb]), list)
        # Exercise the populated structure and 64-bit process-handle path too.
        with pdb.open('rb'):
            owners = build.windows_file_users([pdb])
            owner = next(user for user in owners if user['pid'] == os.getpid())
            self.assertEqual(Path(owner['executable']).resolve(), Path(sys.executable).resolve())
        build.check_compiler_pdb_available(source)

    def test_build_failure_remains_logged_and_lease_released(self):
        with patch.object(build, 'main', side_effect=RuntimeError('fixture PDB failure')):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(build.run_build(self.folder), 1)
        self.assertIn('fixture PDB failure', (self.folder / 'aelo-latest-build.log').read_text())
        with build.exclusive_build_folder(self.folder, '.aelo-launcher.lock'):
            pass

    def test_compiler_environment_uses_explicit_pdb_serialization(self):
        import inspect
        source = inspect.getsource(build.build_viewer)
        self.assertIn("environment.get('_CL_', '') + ' /MP1 /FS'", source)
        self.assertLess(source.index('check_compiler_pdb_available(source)'), source.index('checkout('))


if __name__ == '__main__':
    unittest.main()
