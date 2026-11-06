import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
class ControlPointer(unittest.TestCase):
    def test_control_handle_declarations_compile(self):
        text = (ROOT / 'source/indra/newview/llaurexaexperience.cpp').read_text()
        declarations = re.findall(r'auto\s*\*?\s+c\s*=\s*gSavedSettings\.getControl\(key\)', text)
        self.assertEqual(len(declarations), 3)
        self.assertTrue(all('auto*' not in d.replace(' ', '') for d in declarations))
        compiler = shutil.which('g++') or shutil.which('clang++')
        if not compiler:
            self.skipTest('A C++ compiler is needed for this focused compile check')
        code = '''#include <memory>
struct Control { int getValue() const { return 7; } void setValue(int) {} };
using LLControlVariablePtr = std::shared_ptr<Control>;
struct Settings { LLControlVariablePtr getControl(const char*) { return std::make_shared<Control>(); } } gSavedSettings;
int main() { const char* key = "test";
'''
        for declaration in declarations:
            code += 'if (' + declaration + ') { c->setValue(c->getValue()); }\n'
        code += '}\n'
        with tempfile.TemporaryDirectory() as temp:
            src = Path(temp)/'test.cpp';src.write_text(code)
            subprocess.run([compiler,'-std=c++17','-Wall','-Wextra','-Werror','-fsyntax-only',str(src)],check=True)
if __name__ == '__main__':
    unittest.main()
