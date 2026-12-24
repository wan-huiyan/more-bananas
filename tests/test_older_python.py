"""install.sh runs the monitor with whatever `python3` it finds. On a Mac with only Apple's command
line tools that is Python 3.9, so every app file must still be readable by it. Python 3.12 accepts
f-strings that 3.9 rejects, so a newer interpreter alone cannot catch this: CI also runs on 3.9."""
import os
from pathlib import Path
import subprocess
import sys
import unittest

APP = Path(__file__).resolve().parents[1] / 'skills/more-bananas/app'
FILES = sorted(str(p) for p in APP.glob('*.py'))
COMPILE = ('import sys\n'
           'for f in sys.argv[1:]:\n'
           '    compile(open(f, encoding="utf-8").read(), f, "exec")\n')


class OlderPythonTests(unittest.TestCase):
    def check(self, interpreter):
        self.assertGreater(len(FILES), 3, 'no app files found, so nothing was checked')
        done = subprocess.run([interpreter, '-I', '-c', COMPILE, *FILES], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])

    def test_this_python_reads_every_app_file(self):
        self.check(sys.executable)

    @unittest.skipUnless(sys.platform == 'darwin' and os.path.exists('/usr/bin/python3'), 'no Apple python3 here')
    def test_the_python_apple_ships_reads_every_app_file(self):
        self.check('/usr/bin/python3')


if __name__ == '__main__':
    unittest.main()
