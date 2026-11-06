"""Check the production tooltip against the pinned LLStringExplicit API."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
class ProfileTooltipCompile(unittest.TestCase):
    def test_both_profile_modes_compile_and_keep_their_text(self):
        text = (ROOT / 'source/indra/newview/llpanelprofile.cpp').read_text()
        line = next(line.strip() for line in text.splitlines() if 'aurexa_decorate' in line and 'setToolTip(' in line)
        code = '''#include "llstringexplicit_pinned.h"
#include <cassert>
struct LLButton {
 std::string tooltip;
 void setToolTip(const LLStringExplicit& value) { tooltip = value; }
};
template<class T> T* getChild(const char*) { static T child; return &child; }
void update(bool own_profile) {
''' + line + '''
}
int main() {
 update(true);
 assert(getChild<LLButton>("aurexa_decorate")->tooltip == "Decorate your profile");
 update(false);
 assert(getChild<LLButton>("aurexa_decorate")->tooltip == "Private favorite on this account; no notification is sent");
}
'''
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp);src = folder/'check.cpp';exe = folder/'check'
            flags = ['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror', '-I'+str(ROOT/'tests/fixtures')]
            src.write_text(code)
            subprocess.run(flags+[str(src), '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True)
            # A passing test must still detect the exact released defect.
            broken = code.replace('setToolTip(LLStringExplicit(own_profile', 'setToolTip(own_profile').replace('no notification is sent"));', 'no notification is sent");')
            self.assertNotEqual(code, broken)
            src.write_text(broken)
            result = subprocess.run(flags+['-fsyntax-only',str(src)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('LLStringExplicit', result.stderr)

    def test_no_direct_conditional_c_strings_in_text_or_tooltips(self):
        # Literal-only conditional expressions decay to const char*. APIs taking
        # LLStringExplicit require an explicit conversion even when literals fit.
        pattern = re.compile(r'(?:setToolTip|setText)\(\s*[^();\n]*\?\s*"[^"\n]*"\s*:\s*"[^"\n]*"\s*\)')
        bad=[]
        for path in (ROOT/'source').rglob('*'):
            if path.suffix not in ('.cpp','.h'):continue
            text=path.read_text()
            for match in pattern.finditer(text):bad.append(str(path.relative_to(ROOT))+':'+str(text.count('\n',0,match.start())+1))
        self.assertEqual(bad, [])

if __name__ == '__main__':
    unittest.main()
