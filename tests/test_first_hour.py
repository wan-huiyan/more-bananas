"""During the first hour there is too little to report. The page must say so instead of not existing."""
import ast
from pathlib import Path
import tempfile
import unittest

import test_storage_history as history

SOURCE = Path(__file__).resolve().parents[1] / 'skills/more-bananas/app/memlog.py'
ROW = '2024-01-01 12:00,12,1,1,1,1\n'


class FirstHourTests(unittest.TestCase):
    def data(self, readings):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'mem.csv').write_text(ROW * readings)
            return history.MissingRateReportTests().page_data(folder)

    def test_59_readings_are_too_few_and_60_are_enough(self):
        self.assertIsNone(self.data(59))
        self.assertIsNotNone(self.data(60))

    def test_the_waiting_page_counts_and_refreshes(self):
        module = ast.parse(SOURCE.read_text())
        function = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == 'waiting_page')
        space = {}
        exec(compile(ast.Module(body=[function], type_ignores=[]), str(SOURCE), 'exec'), space)
        page = space['waiting_page'](23)
        self.assertIn('23 of 60 readings', page)
        self.assertIn('about 37 minutes', page)
        self.assertIn('http-equiv="refresh"', page)
        self.assertIn('about 1 minute of', space['waiting_page'](59))

    def test_missing_data_is_handled_before_it_is_used(self):
        text = SOURCE.read_text()
        self.assertNotIn('globals().update(page_data(HOME))', text)
        self.assertLess(text.index('if _data is None:'), text.index('globals().update(_data)'))


if __name__ == '__main__':
    unittest.main()
