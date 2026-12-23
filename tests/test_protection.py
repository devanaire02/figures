"""Checks creditor-protection.json. python3 -m unittest tests/test_protection.py"""
import datetime, json, pathlib, re, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / 'creditor-protection.json').read_text())
LISTS = {'cap': DATA['cap'], **DATA['states']}
day = datetime.date.fromisoformat


def on(periods, date):
    hits = [p for p in periods if day(p['from']) <= day(date) <= day(p['until'])]
    assert len(hits) == 1, f'{len(hits)} periods cover {date}'
    return hits[0]


class Protection(unittest.TestCase):
    def test_shape(self):
        self.assertEqual(set(DATA), {'about', 'updated', 'cap', 'states'})
        self.assertRegex(DATA['updated'], r'^\d{4}-\d\d-\d\d$')
        for name, periods in LISTS.items():
            self.assertTrue(periods, name)
            for p in periods:
                with self.subTest(list=name, start=p.get('from')):
                    self.assertEqual(set(p), {'amount', 'from', 'until', 'source', 'lastVerified'})
                    self.assertIs(type(p['amount']), int)
                    for k in ('from', 'until', 'lastVerified'):
                        self.assertRegex(p[k], r'^\d{4}-\d\d-\d\d$')
                    self.assertTrue(0 < len(p['source']) < 300 and not re.search('[<>]', p['source']))

    def test_periods_run_on_without_gap_or_overlap(self):
        for name, periods in LISTS.items():
            for p in periods:
                with self.subTest(list=name, start=p['from']):
                    self.assertLess(day(p['from']), day(p['until']))
            for a, b in zip(periods, periods[1:]):
                with self.subTest(list=name, start=b['from']):
                    self.assertEqual(day(b['from']), day(a['until']) + datetime.timedelta(1))

    def test_amounts_never_fall(self):
        for name, periods in LISTS.items():
            with self.subTest(list=name):
                amounts = [p['amount'] for p in periods]
                self.assertEqual(amounts, sorted(amounts))

    def test_known_federal_caps(self):
        self.assertEqual(DATA['cap'][0]['from'], '2013-04-01')
        self.assertEqual(on(DATA['cap'], '2015-06-01')['amount'], 1245475)
        self.assertEqual(on(DATA['cap'], '2017-06-01')['amount'], 1283025)
        self.assertEqual(on(DATA['cap'], '2020-06-01')['amount'], 1362800)
        self.assertEqual(on(DATA['cap'], '2023-06-01')['amount'], 1512350)
        now = on(DATA['cap'], '2026-12-22')
        self.assertEqual((now['amount'], now['until']), (1711975, '2028-03-31'))

    def test_known_maine_limits(self):
        maine = DATA['states']['ME']
        self.assertEqual(maine[0]['from'], '2017-11-01')
        self.assertEqual(on(maine, '2021-10-17')['amount'], 1000000)
        self.assertEqual(on(maine, '2021-10-18')['amount'], 1054550)
        self.assertEqual(on(maine, '2024-10-23')['amount'], 1054550)
        now = on(maine, '2026-12-22')
        self.assertEqual((now['amount'], now['from'], now['until']), (1242600, '2024-10-24', '2027-03-31'))

    def test_known_minnesota_limit(self):
        now = on(DATA['states']['MN'], '2026-12-22')
        self.assertEqual((now['amount'], now['from'], now['until']), (84000, '2026-07-01', '2028-06-30'))


if __name__ == '__main__':
    unittest.main()
