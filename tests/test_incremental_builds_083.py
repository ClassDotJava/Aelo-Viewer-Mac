"""Portable incremental-build tests. All compiler/package operations are mocked."""
import ast
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import textwrap
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build_aurexa as common
import build_macos as mac
import package_macos


class IncrementalMacTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / 'viewer'
        self.stamp = self.source / mac.BUILD_DIR / 'aurexa-macos-build.json'
        self.calls = []
        self.fail_build = False
        self.validator = patch.object(package_macos, 'validate_bundle', return_value={'fixture': True})
        self.validator.start()
        self.addCleanup(self.validator.stop)

    def tool(self, command, *args, **kwargs):
        self.calls.append(Path(command[0]).name)
        stamp = json.loads(self.stamp.read_text())
        self.assertFalse(stamp['complete'])
        if Path(command[0]).name == 'autobuild':
            self.assertEqual(stamp['stage'], 'compiling')
            if self.fail_build:
                raise RuntimeError('fixture compile failure')

    def compile(self, fingerprint='first', **kwargs):
        with patch.object(common, 'run', side_effect=self.tool):
            return mac.build_native(self.source, {}, self.root / 'env', fingerprint, **kwargs)

    def test_failed_compile_resumes_without_clean_but_is_not_packageable(self):
        self.fail_build = True
        with self.assertRaisesRegex(RuntimeError, 'fixture compile failure'):
            self.compile(incremental=True)
        self.assertEqual(self.calls, ['cmake', 'autobuild'])
        self.assertFalse(json.loads(self.stamp.read_text())['complete'])
        with patch.object(mac, 'validate_kit'), patch.object(mac, 'preflight', return_value='fixture'), \
             patch.object(mac, 'select_xcode'), patch.object(mac.shutil, 'which', return_value='git'), \
             patch.object(package_macos, 'package_release') as package:
            with self.assertRaisesRegex(RuntimeError, 'No completed Mac build'):
                mac.main(['--package-only', '--work-dir', str(self.root)])
            package.assert_not_called()
        self.fail_build = False
        self.calls.clear()
        self.compile(incremental=True)
        self.assertEqual(self.calls, ['autobuild', 'python'])
        self.assertTrue(json.loads(self.stamp.read_text())['complete'])

    def test_header_change_uses_dependency_graph_when_requested(self):
        self.compile()
        self.calls.clear()
        self.compile('changed-header', incremental=True)
        self.assertEqual(self.calls, ['autobuild', 'python'])
        self.assertEqual(json.loads(self.stamp.read_text())['fingerprint'], 'changed-header')

    def test_default_header_guard_and_explicit_repair_still_clean(self):
        self.compile()
        self.calls.clear()
        self.compile('changed-header')
        self.assertEqual(self.calls, ['cmake', 'autobuild', 'python'])
        self.calls.clear()
        self.compile('changed-header', force=True)
        self.assertEqual(self.calls, ['cmake', 'autobuild', 'python'])

    def test_interrupted_clean_is_retried_before_compilation(self):
        with patch.object(common, 'run', side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                mac.build_native(self.source, {}, self.root / 'env', 'first', incremental=True)
        self.assertEqual(json.loads(self.stamp.read_text())['stage'], 'cleaning')
        self.compile(incremental=True)
        self.assertEqual(self.calls, ['cmake', 'autobuild', 'python'])

    def test_cache_is_opt_in_and_preserves_universal_build(self):
        disabled = mac.configure_flags(Path('/python'))
        cache = self.root / 'compiler cache'
        enabled = mac.configure_flags(Path('/python'), cache)
        self.assertIn('-DCMAKE_XCODE_ATTRIBUTE_COMPILATION_CACHE_ENABLE_CACHING:STRING=NO', disabled)
        self.assertIn('-DCMAKE_XCODE_ATTRIBUTE_COMPILATION_CACHE_ENABLE_CACHING:STRING=YES', enabled)
        self.assertIn('-DCMAKE_XCODE_ATTRIBUTE_COMPILATION_CACHE_CAS_PATH:PATH=' + cache.as_posix(), enabled)
        self.assertIn('-DCMAKE_OSX_ARCHITECTURES:STRING=arm64;x86_64', enabled)
        self.assertFalse(any('PRECOMPILE' in flag or 'PCH' in flag for flag in enabled))

    def test_cache_identity_tracks_toolchain_and_dependencies(self):
        environment = {}
        def select(env):
            env['DEVELOPER_DIR'] = '/Applications/Xcode.app/Contents/Developer'
            return env['DEVELOPER_DIR']
        version = ['Xcode 26.3\nBuild version fixture']
        def tool(command, **kwargs):
            return version[0] if command[0] == 'xcodebuild' else '/sdk/macosx.sdk'
        with patch.object(mac, 'select_xcode', side_effect=select), patch.object(common, 'run', side_effect=tool):
            first = mac.compiler_cache_identity(environment)
            self.assertEqual(first, mac.compiler_cache_identity(environment))
            self.assertIn('DEVELOPER_DIR', environment)
            version[0] += '-updated'
            self.assertNotEqual(first, mac.compiler_cache_identity(environment))
            version[0] = 'Xcode 26.3\nBuild version fixture'
            with patch.dict(common.MANIFEST, {'variables_commit': 'new-dependencies'}):
                self.assertNotEqual(first, mac.compiler_cache_identity(environment))

    def test_conflicting_modes_rejected_before_build_tools(self):
        with contextlib.redirect_stderr(io.StringIO()), patch.object(common, 'run') as tool:
            with self.assertRaises(SystemExit) as error:
                mac.main(['--incremental', '--clean-rebuild'])
            self.assertEqual(error.exception.code, 2)
            tool.assert_not_called()


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.workflow = (ROOT / '.github/workflows/build-macos.yml').read_text()

    def block(self, name):
        following = self.workflow.split('      - name: ' + name + '\n', 1)[1]
        return following.split('\n      - ', 1)[0]

    def python_script(self, name):
        block = self.block(name)
        script = block.split("          python - <<'PY'\n", 1)[1].split('\n          PY', 1)[0]
        return textwrap.dedent(script)

    def test_cache_restore_and_save_share_an_isolated_namespace(self):
        restore = self.block('Restore Xcode compilation cache')
        save = self.block('Save Xcode compilation cache')
        def value(block, key):
            return next(line.strip().split(': ', 1)[1] for line in block.splitlines() if line.strip().startswith(key + ': '))
        self.assertEqual(value(restore, 'key'), value(save, 'key'))
        self.assertEqual(value(restore, 'path'), 'build-work-macos/compiler-cache')
        self.assertEqual(value(restore, 'path'), value(save, 'path'))
        self.assertIn('inputs.runner', value(restore, 'key'))
        self.assertIn('runner.arch', value(restore, 'key'))
        self.assertIn('compiler_cache_key.outputs.key', value(restore, 'key'))
        self.assertIn('always() && !cancelled()', save)
        self.assertIn('continue-on-error: true', restore)
        self.assertIn('continue-on-error: true', save)

    def test_inline_python_and_cache_size_guard(self):
        for name in ('Identify Xcode compiler cache', 'Check compiler cache size'):
            ast.parse(self.python_script(name))
        script = self.python_script('Check compiler cache size')
        with tempfile.TemporaryDirectory() as folder:
            previous = Path.cwd()
            os.chdir(folder)
            try:
                output = Path(folder) / 'outputs'
                cache = Path('build-work-macos/compiler-cache')
                cache.mkdir(parents=True)
                with patch.dict(os.environ, {'GITHUB_OUTPUT': str(output)}), contextlib.redirect_stdout(io.StringIO()):
                    exec(compile(script, '<workflow>', 'exec'), {})
                    self.assertIn('save=false', output.read_text())
                    output.write_text('')
                    (cache / 'compiled.fixture').write_bytes(b'compiled object')
                    exec(compile(script, '<workflow>', 'exec'), {})
                    self.assertIn('save=true', output.read_text())
            finally:
                os.chdir(previous)

    def test_windows_launchers_forward_options(self):
        self.assertIn('build_aurexa.py %*', (ROOT / 'BUILD_AUREXA.cmd').read_text())
        self.assertIn('build_aurexa.py --installer %*', (ROOT / 'BUILD_INSTALLER.cmd').read_text())
        self.assertIn('BUILD_AUREXA.cmd" --incremental %*', (ROOT / 'BUILD_AELO_INCREMENTAL.cmd').read_text())


if __name__ == '__main__':
    unittest.main()
