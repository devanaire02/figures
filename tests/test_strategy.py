"""Checks strategy-limits.json. python3 -m unittest tests/test_strategy.py"""
import json, pathlib, re, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
YEARS = json.loads((ROOT / 'strategy-limits.json').read_text())['years']
QSBS = {'cap': (10000000, 40000000), 'capOld': (10000000, 10000000), 'assets': (50000000, 200000000), 'assetsOld': (50000000, 50000000)}


class Strategy(unittest.TestCase):
    def test_each_year_is_complete(self):
        for y, g in YEARS.items():
            with self.subTest(year=y):
                self.assertRegex(y, r'^20\d\d$')
                self.assertEqual(set(g), {'source', 'lastVerified', 'qsbs', 'oz'})
                self.assertEqual(set(g['qsbs']), set(QSBS))
                for k, (low, high) in QSBS.items():
                    self.assertIs(type(g['qsbs'][k]), int, k)
                    self.assertTrue(low <= g['qsbs'][k] <= high, f'{k}: {g["qsbs"][k]}')
                self.assertEqual(set(g['oz']), {'step5', 'step5Rural'})
                self.assertTrue(0 <= g['oz']['step5'] <= g['oz']['step5Rural'] <= 1)
                self.assertTrue(0 < len(g['source']) < 300 and not re.search('[<>]', g['source']))
                self.assertRegex(g['lastVerified'], r'^\d{4}-\d\d-\d\d$')

    def test_no_year_jumps_more_than_10_percent(self):
        for y, g in YEARS.items():
            last = YEARS.get(str(int(y) - 1))
            for k in ('cap', 'assets') if last else ():
                with self.subTest(year=y, figure=k):
                    self.assertTrue(-.001 <= g['qsbs'][k] / last['qsbs'][k] - 1 <= .10, f'{last["qsbs"][k]} to {g["qsbs"][k]}. Confirm it against the source')


if __name__ == '__main__':
    unittest.main()
