"""Exercise encoder packaging in temp folders, without preparing/building a viewer."""
import build_test_support
from pathlib import Path
import hashlib
import importlib.util
import io
import json
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'source/indra/newview'
spec = importlib.util.spec_from_file_location('replay_encoder', SOURCE / 'replay_encoder.py')
encoder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(encoder)


class ReplayEncoderTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.destination, self.cache = self.root / 'exporter', self.root / 'cache'

    def wheel(self, binary=b'MZfixture', expected=None, platform='windows-x86_64'):
        original = encoder.PINS[platform]
        output = io.BytesIO()
        with zipfile.ZipFile(output, 'w') as archive:
            archive.writestr('imageio_ffmpeg/binaries/' + original[2], binary)
            archive.writestr('imageio_ffmpeg-0.8.1.dist-info/licenses/LICENSE', b'fixture wrapper license')
            archive.writestr('../../outside', b'never extracted')
        data = output.getvalue()
        self.cache.mkdir(exist_ok=True)
        (self.cache / (platform + '.whl')).write_bytes(data)
        pin = (original[0], hashlib.sha256(data).hexdigest(), original[2],
               hashlib.sha256(binary if expected is None else expected).hexdigest(), original[4])
        return pin

    def test_verified_binary_and_licenses_ship_without_python_or_zip_extraction(self):
        pin = self.wheel()
        with patch.dict(encoder.PINS, {'windows-x86_64': pin}), patch.object(encoder, 'urlopen', side_effect=AssertionError('No network needed')):
            path = encoder.bundle(self.destination, self.cache, 'windows-x86_64')
        self.assertEqual(path.read_bytes(), b'MZfixture')
        self.assertFalse((self.root / 'outside').exists())
        self.assertTrue((self.destination / 'GPL-3.0.txt').is_file())
        self.assertIn('FFmpeg source', (self.destination / 'THIRD_PARTY_NOTICES.txt').read_text())
        self.assertEqual({p.suffix for p in self.destination.iterdir()}, {'.exe', '.json', '.txt'})

    def test_offline_repeat_reuses_verified_bundle_and_repairs_changed_executable(self):
        pin = self.wheel()
        with patch.dict(encoder.PINS, {'windows-x86_64': pin}):
            path = encoder.bundle(self.destination, self.cache, 'windows-x86_64')
            with patch.object(encoder, 'fetch', side_effect=AssertionError('Cached bundle must not download')):
                self.assertEqual(encoder.bundle(self.destination, self.cache, 'windows-x86_64'), path)
            path.write_bytes(b'damaged')
            encoder.bundle(self.destination, self.cache, 'windows-x86_64')
            self.assertEqual(path.read_bytes(), b'MZfixture')

    def test_valid_archive_with_wrong_executable_hash_is_rejected(self):
        pin = self.wheel(expected=b'correct encoder')
        with patch.dict(encoder.PINS, {'windows-x86_64': pin}):
            with self.assertRaisesRegex(RuntimeError, 'executable failed'):
                encoder.bundle(self.destination, self.cache, 'windows-x86_64')
        self.assertFalse((self.destination / 'ffmpeg.exe').exists())

    def test_mac_merges_and_checks_both_cpu_architectures(self):
        keys = ['macos-x86_64', 'macos-aarch64']
        pins = {key: self.wheel(binary=key.encode(), platform=key) for key in keys}
        calls = []
        def lipo(args, **kwargs):
            calls.append(args)
            if '-create' in args:
                Path(args[-1]).write_bytes(b'fat fixture binary')
        with patch.dict(encoder.PINS, pins), patch.object(encoder.subprocess, 'run', side_effect=lipo):
            path = encoder.bundle(self.destination, self.cache, 'macos-universal')
        self.assertEqual(path.name, 'ffmpeg')
        self.assertEqual(calls[1][-3:], ['-verify_arch', 'x86_64', 'arm64'])
        self.assertEqual(set(json.loads((self.destination / 'encoder.json').read_text())['inputs']), set(keys))

    def test_default_ui_and_package_routes_use_bundled_exporter(self):
        source = (SOURCE / 'llaeloreplay.cpp').read_text()
        resolver = source[source.index('fs::path exportEncoder()'):source.index('std::string currentPlace()')]
        self.assertLess(resolver.index('bundledEncoder()'), resolver.index('getString(encoderSetting)'))
        self.assertIn('setVisible(!automatic)', source)
        self.assertIn('job.encoder = exportEncoder()', source)
        xui = (SOURCE / 'skins/default/xui/en/floater_aelo_replay.xml').read_text(encoding='utf-8')
        self.assertNotIn('Choose FFmpeg executable', xui)
        self.assertIn('works offline', xui)
        for name in ['developer/build_aurexa.py', 'developer/build_macos.py']:
            self.assertIn('replay_encoder.py', (ROOT / name).read_text())
        self.assertIn("self.copy_replay_encoder('windows-x86_64', 'aelo-replay')", (SOURCE / 'viewer_manifest.py').read_text())


if __name__ == '__main__':
    unittest.main()
