"""'I have my answer': the final page is saved and checked before anything is removed.

Every run uses a throwaway HOME and a PATH that holds only a fake launchctl, a fake id and a few plain tools, so the
real background job can never be reached.
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import test_recommendation_fallback as reports

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills/more-bananas'
sys.path.insert(0, str(SKILL / 'app'))
import buddy

FAKE_LAUNCHCTL = """#!/bin/bash
echo "$*" >> "$FAKE_LOG"
case "$1" in
  print) [ "$2" = "gui/99999" ] && exit 0; [ -f "$FAKE_LOADED" ] && exit 0; exit 113 ;;
  bootout) [ -n "${FAKE_STUCK:-}" ] && exit 5; rm -f "$FAKE_LOADED"; exit 0 ;;
esac
exit 64
"""

# Stands in for the installed collector: it rebuilds the page from the one in page.src.
FAKE_MEMLOG = """import os, sys
here = os.path.dirname(os.path.abspath(__file__))
mode = os.environ.get('FAKE_MEMLOG', 'ok')
if mode == 'fail':
    sys.exit('collector broke')
if mode != 'silent':
    page = open(os.path.join(here, 'page.src'), encoding='utf-8').read()
    for name, other in (('memory-report.html', 'memory-report-work.html'), ('memory-report-work.html', 'memory-report.html')):
        text = page.replace('OTHER', os.path.join(here, other).replace(' ', '%20'))
        if mode == 'cut':
            text = text[:len(text) // 2]
        open(os.path.join(here, name), 'w', encoding='utf-8').write(text)
"""

PAGE = ('<!doctype html><html><head><title>Too Small a Mac</title><script>setInterval(function(){location.reload()},5000)'
        '</script></head><body><a href="file://OTHER">other hours</a><script>var keep=1</script></body></html>')


class FinishTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name) / 'with spaces'
        self.home, self.bin, self.skill = base / 'the home', base / 'fake bin', base / 'the skill'
        self.data, self.desktop = self.home / 'memlog', self.home / 'Desktop'
        self.plist = self.home / 'Library/LaunchAgents/com.memlog.monitor.plist'
        self.app = self.home / 'Applications/Memory Monitor.app'
        for folder in (self.bin, self.data, self.desktop, self.plist.parent, self.app / 'Contents'):
            folder.mkdir(parents=True)
        shutil.copytree(SKILL, self.skill, ignore=shutil.ignore_patterns('__pycache__'))
        for tool in ('rm', 'date', 'sleep', 'dirname'):
            (self.bin / tool).symlink_to(shutil.which(tool))
        (self.bin / 'python3').symlink_to(sys.executable)
        self.script(self.bin / 'launchctl', FAKE_LAUNCHCTL)
        self.script(self.bin / 'id', '#!/bin/bash\necho 99999\n')
        self.loaded, self.log = base / 'loaded', base / 'launchctl.log'
        self.loaded.write_text('')
        self.plist.write_text('plist')
        (self.data / 'memory-report.html').write_text('old page')
        (self.desktop / 'memory-report.html').symlink_to(self.data / 'memory-report.html')
        (self.data / 'memlog.py').write_text(FAKE_MEMLOG)
        (self.data / 'page.src').write_text(PAGE)
        self.readings(120)
        self.env = {'HOME': str(self.home), 'PATH': str(self.bin), 'FAKE_LOG': str(self.log),
                    'FAKE_LOADED': str(self.loaded), 'PYTHONDONTWRITEBYTECODE': '1'}
        self.assertEqual(shutil.which('launchctl', path=self.env['PATH']), str(self.bin / 'launchctl'))

    def script(self, path, text):
        path.write_text(text)
        path.chmod(0o755)

    def readings(self, count):
        (self.data / 'mem.csv').write_text('2026-01-01 09:00,8,1,1,1,1\n' * count)

    def run_script(self, name, *args, **env):
        return subprocess.run(['/bin/bash', str(self.skill / name), *args], env=dict(self.env, **env),
                              capture_output=True, text=True, timeout=60)

    def saved(self, folder=None):
        return sorted(p.name for p in (folder or self.desktop).glob('memory-answer-*'))

    def assert_nothing_removed(self, result):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertTrue(self.loaded.exists(), 'job was stopped')
        self.assertTrue(self.plist.exists())
        self.assertTrue(self.app.exists())
        self.assertTrue((self.desktop / 'memory-report.html').is_symlink())

    def test_saves_a_standalone_page_then_removes_the_monitor(self):
        result = self.run_script('finish.sh')
        self.assertEqual(result.returncode, 0, result.stderr)
        main, work = sorted(self.saved(), key=len)
        for name, other in ((main, work), (work, main)):
            text = (self.desktop / name).read_text()
            self.assertNotIn('location.reload', text)
            self.assertNotIn('file://', text)
            self.assertIn(f'href="{other}"', text)
            self.assertIn('var keep=1', text)
            self.assertIn('(saved ', text)
        self.assertIn('bootout gui/99999/com.memlog.monitor', self.log.read_text())
        self.assertFalse(self.loaded.exists())
        self.assertFalse(self.plist.exists())
        self.assertFalse(self.app.exists())
        self.assertFalse((self.desktop / 'memory-report.html').is_symlink())
        self.assertTrue((self.data / 'mem.csv').exists(), 'readings must be kept')

    def test_a_failed_cut_or_missing_rebuild_removes_nothing(self):
        for mode in ('fail', 'cut', 'silent'):
            with self.subTest(mode=mode):
                os.utime(self.data / 'memory-report.html', (1, 1))
                self.assert_nothing_removed(self.run_script('finish.sh', FAKE_MEMLOG=mode))
                self.assertEqual(self.saved(), [])

    def test_a_page_that_would_still_point_at_this_mac_removes_nothing(self):
        (self.data / 'page.src').write_text(PAGE.replace('</body>', "<img src='file:///tmp/x.png'></body>"))
        self.assert_nothing_removed(self.run_script('finish.sh'))
        self.assertEqual(self.saved(), [])

    def test_too_few_or_no_readings_removes_nothing(self):
        for count in (0, 59):
            with self.subTest(count=count):
                self.readings(count)
                result = self.run_script('finish.sh')
                self.assert_nothing_removed(result)
                self.assertIn(f'Only {count} readings', result.stderr)
        (self.data / 'mem.csv').unlink()
        self.assert_nothing_removed(self.run_script('finish.sh'))

    def test_a_job_that_will_not_stop_is_an_error_and_keeps_every_file(self):
        for name in ('finish.sh', 'uninstall.sh'):
            with self.subTest(script=name):
                result = self.run_script(name, FAKE_STUCK='1')
                self.assert_nothing_removed(result)
                self.assertIn('still running', result.stderr)
                self.assertNotIn('Memory Monitor stopped', result.stdout)

    def test_without_launchctl_nothing_happens(self):
        (self.bin / 'launchctl').unlink()
        for name in ('finish.sh', 'uninstall.sh'):
            with self.subTest(script=name):
                self.assert_nothing_removed(self.run_script(name))

    def test_a_second_run_keeps_the_first_saved_page(self):
        self.assertEqual(self.run_script('finish.sh').returncode, 0)
        first = {name: (self.desktop / name).read_text() for name in self.saved()}
        again = self.run_script('finish.sh')
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(len(self.saved()), 4)
        for name, text in first.items():
            self.assertEqual((self.desktop / name).read_text(), text)

    def test_the_page_can_be_saved_somewhere_else(self):
        elsewhere = self.home / 'My Reports'
        elsewhere.mkdir()
        self.assertEqual(self.run_script('finish.sh', str(elsewhere)).returncode, 0)
        self.assertEqual(len(self.saved(elsewhere)), 2)
        self.assertEqual(self.saved(), [])

    def test_a_folder_that_does_not_exist_removes_nothing(self):
        self.assert_nothing_removed(self.run_script('finish.sh', str(self.home / 'nope')))

    def test_a_real_report_is_saved_without_its_reload(self):
        page = buddy.theme(reports.report_for_workload(17, 15, 14), 'calm', [], 'mem')
        self.assertIn('location.reload()', page)
        self.assertEqual(page.count('href="file://"'), 1)   # the switch to the other hours; the helper gives no path
        (self.data / 'page.src').write_text(page.replace('href="file://"', 'href="file://OTHER"'))
        result = self.run_script('finish.sh')
        self.assertEqual(result.returncode, 0, result.stderr)
        text = (self.desktop / min(self.saved(), key=len)).read_text()
        self.assertNotIn('location.reload', text)
        self.assertNotIn('refreshed every minute', text)
        self.assertIn('48 GB memory, 15-core CPU', text)
        self.assertEqual(text.count('<script'), page.count('<script') - 1)


if __name__ == '__main__':
    unittest.main()
