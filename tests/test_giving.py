"""Checks trust-and-giving.json. python3 -m unittest tests/test_giving.py"""
import json, pathlib, re, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
YEARS = json.loads((ROOT / 'trust-and-giving.json').read_text())['years']
RANGE = {'gains15': (500, 20000), 'gains20': (5000, 100000), 'joint37': (300000, 5000000), 'qcd': (50000, 500000), 'qcdSplit': (20000, 300000)}


class Giving(unittest.TestCase):
    def test_each_year_is_complete(self):
        for y, g in YEARS.items():
            with self.subTest(year=y):
                self.assertRegex(y, r'^20\d\d$')
                self.assertEqual(set(g), {*RANGE, 'trust', 'source', 'lastVerified'})
                for k, (low, high) in RANGE.items():
                    self.assertIs(type(g[k]), int, k)
                    self.assertTrue(low <= g[k] <= high, f'{k}: {g[k]}')
                self.assertTrue(0 < len(g['source']) < 300 and not re.search('[<>]', g['source']))
                self.assertRegex(g['lastVerified'], r'^\d{4}-\d\d-\d\d$')

    def test_trust_brackets_add_up(self):
        """Each row's starting tax is the row before it, worked out. The IRS rounds to the dollar."""
        for y, g in YEARS.items():
            rows = g['trust']
            self.assertEqual(rows[0][:2], [0, 0])
            for (a, tax, rate), (b, base, _) in zip(rows, rows[1:]):
                with self.subTest(year=y, over=b):
                    self.assertGreater(b, a)
                    self.assertAlmostEqual(tax + (b - a) * rate / 100, base, delta=1)

    def test_no_year_jumps_more_than_10_percent(self):
        for y, g in YEARS.items():
            last = YEARS.get(str(int(y) - 1))
            for k in RANGE if last else ():
                with self.subTest(year=y, figure=k):
                    self.assertTrue(-.001 <= g[k] / last[k] - 1 <= .10, f'{last[k]} to {g[k]}. Confirm it against the source, and say so in the pull request')


if __name__ == '__main__':
    unittest.main()
