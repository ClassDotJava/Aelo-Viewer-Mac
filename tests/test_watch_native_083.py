"""Compile the real Watch window against the installed SDK without building/linking."""
import sys, unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FLAGS=ROOT/'build-work/viewer/build-vc170-64/newview/secondlife-bin.dir/Release/secondlife-bin.tlog/CL.command.1.tlog'

class WatchNativeCallbacks(unittest.TestCase):
    @unittest.skipUnless(sys.platform=='win32' and FLAGS.is_file(), 'Requires an existing Windows viewer SDK checkout')
    def test_button_callbacks_compile_against_real_sdk(self):
        from test_contact_ui_083 import sdk_syntax
        sdk_syntax([ROOT/'source/indra/newview/llaelowatchtogether.cpp',
                    ROOT/'source/indra/newview/rpwatchtogether.cpp',
                    ROOT/'source/indra/newview/rpwatchnames.cpp'],
                   'watch-together-callback-sdk-syntax.log')

if __name__=='__main__':unittest.main()
