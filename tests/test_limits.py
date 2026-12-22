"""Checks limits.json (Limits & Levers). python3 -m unittest tests/test_limits.py"""
import datetime, json, pathlib, re, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
YEARS = json.loads((ROOT / 'limits.json').read_text())['years']
RATES = {'phase', 'cola', 'floor'}          # decimals, not dollars
ASCENDING = {'br', 'th', 'B', 'D'}           # bracket starts, Medicare tiers and their surcharges rise
FEDERAL_RATES = {                            # set in law, the same every year until the law changes
    'ordinary': [0.10, 0.12, 0.22, 0.24, 0.32, 0.35, 0.37],
    'qualified': [0, 0.15, 0.20],
    'niit': 0.038,
    'reitDeduction': 0.20,
}


def shape(v):
    if isinstance(v, dict):
        return {k: shape(x) for k, x in v.items() if k not in ('source', 'lastVerified')}
    if isinstance(v, list):
        return ['n'] * len(v)
    return 's' if isinstance(v, str) else 'n'


def numbers(v, path=''):
    if isinstance(v, dict):
        for k, x in v.items():
            yield from numbers(x, f'{path}.{k}' if path else k)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            yield from numbers(x, f'{path}[{i}]')
    elif not isinstance(v, str):
        yield path, v


class Limits(unittest.TestCase):
    def test_every_year_has_the_same_fields(self):
        """A page ignores a year whose fields don't match, so every year must look like the others."""
        latest = shape(YEARS[max(YEARS)])
        for y, v in YEARS.items():
            with self.subTest(year=y):
                self.assertRegex(y, r'^20\d\d$')
                self.assertEqual(shape(v), latest)

    def test_amounts(self):
        for y, v in YEARS.items():
            for path, x in numbers(v):
                with self.subTest(year=y, figure=path):
                    if x is None:
                        continue                 # not yet published; the page shows a dash
                    self.assertIn(type(x), (int, float))
                    self.assertGreaterEqual(x, 0)
                    if path.split('.')[-1] in RATES or path.startswith('rates.'):
                        self.assertLess(x, 1)
                    else:
                        self.assertLess(x, 1e8)

    def test_federal_rates(self):
        for y, v in YEARS.items():
            with self.subTest(year=y):
                rates = dict(v['rates'])
                src = rates.pop('src')
                checked = rates.pop('lastVerified')
                self.assertEqual(rates, FEDERAL_RATES)
                self.assertTrue(src.strip() and len(src) < 600 and not re.search('[<>]', src))
                self.assertRegex(checked, r'^\d{4}-\d\d-\d\d$')
                self.assertLessEqual(datetime.date.fromisoformat(checked), datetime.date.today())

    def test_order_and_dates(self):
        for y, v in YEARS.items():
            with self.subTest(year=y):
                self.assertTrue(0 < len(v['source']) < 600 and not re.search('[<>]', v['source']))
                self.assertRegex(v['lastVerified'], r'^\d{4}-\d\d-\d\d$')
                self.assertEqual(v['med']['magiYear'], int(y) - 2)
                for d in v['docs'].values():
                    self.assertRegex(d, r'^\d{4}-\d{1,3}$')
                for fs in ('MFJ', 'S'):
                    for key, arr in (('br', v[fs]['br']), ('th', v['med']['th'][fs])):
                        self.assertEqual(arr, sorted(arr), f'{fs} {key}')
                for key in ('B', 'D'):
                    self.assertEqual(v['med'][key], sorted(v['med'][key]), key)


def report():
    """Lists every figure that moved more than 10% from the year before, to confirm against its source."""
    ys = sorted(YEARS)
    for a, b in zip(ys, ys[1:]):
        last = dict(numbers(YEARS[a]))
        for path, x in numbers(YEARS[b]):
            w = last.get(path)
            if x is not None and w not in (None, 0) and abs(x / w - 1) > .10:
                print(f'{b} {path}: {w} to {x} ({x / w - 1:+.0%})')


if __name__ == '__main__':
    report()
    unittest.main()
