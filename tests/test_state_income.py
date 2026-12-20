"""Checks state-income.json. python3 -m unittest tests/test_state_income.py"""
import json, pathlib, re, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
YEARS = json.loads((ROOT / 'state-income.json').read_text())['years']


def brackets_ok(t, rows):
    t.assertGreaterEqual(len(rows), 3)
    last = 0
    for i, (top, rate) in enumerate(rows):
        t.assertTrue(0 < rate < 0.2, rate)
        if i == len(rows) - 1:
            t.assertIsNone(top, 'the last row has no top')
        else:
            t.assertIs(type(top), int)
            t.assertGreater(top, last)
            last = top
    rates = [r for _, r in rows]
    t.assertEqual(rates, sorted(rates), 'rates rise')


class StateIncome(unittest.TestCase):
    def test_each_year_is_complete(self):
        for y, g in YEARS.items():
            with self.subTest(year=y):
                self.assertRegex(y, r'^20\d\d$')
                self.assertEqual(set(g), {'source', 'lastVerified', 'CA', 'NY'})
                self.assertRegex(g['lastVerified'], r'^\d{4}-\d\d-\d\d$')
                self.assertTrue(0 < len(g['source']) < 400 and not re.search('[<>]', g['source']))
                self.assertEqual(set(g['CA']), {'stdYear', 'source', 'mfj', 'single', 'std', 'surcharge'})
                self.assertEqual(set(g['NY']), {'source', 'mfj', 'single', 'std', 'pensionExclusion', 'exclusionAge'})
                for st in ('CA', 'NY'):
                    for fs in ('mfj', 'single'):
                        brackets_ok(self, g[st][fs])
                        self.assertTrue(0 < g[st]['std'][fs] < 50000)
                self.assertTrue(int(y) - 1 <= g['CA']['stdYear'] <= int(y))
                self.assertEqual(g['CA']['surcharge'], {'over': 1000000, 'rate': 0.01})

    def test_no_bracket_jumps_more_than_10_percent(self):
        for y, g in YEARS.items():
            last = YEARS.get(str(int(y) - 1))
            for st in ('CA', 'NY') if last else ():
                for fs in ('mfj', 'single'):
                    for (a, _), (b, _) in zip(last[st][fs], g[st][fs]):
                        if a and b:
                            with self.subTest(year=y, state=st, status=fs, top=b):
                                self.assertTrue(-.001 <= b / a - 1 <= .10, f'{a} to {b}. Confirm it against the source')


if __name__ == '__main__':
    unittest.main()
