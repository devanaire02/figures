"""python3 -m unittest tests/test_states.py"""
import copy, datetime as dt, json, pathlib, sys, unittest, urllib.error
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'pipeline'))
import states as S

DAY = dt.date(2027, 11, 5)
FIGURES = {'years': {str(y): {'fedExemption': f, 'ilExemption': 4000000} for y, f in ((2026, 15000000), (2027, 15480000), (2028, 15900000))}}
BASE = json.loads((ROOT / 'states.json').read_text())
for c, known in (('NY', {'2026': 7350000, '2027': 7590000}), ('CT', {'2026': 15000000, '2027': 15480000}), ('DC', {'2026': 4988400, '2027': 5122000}), ('WA', {'2026': 3000000, '2027': 3000000})):
    BASE['states'][c]['estate']['byYear'] = known          # so these tests don't change as years are added
    BASE['states'][c]['estate'].pop('checked', None)


def ny(rows):
    return '<table><tr><th>For dates of death</th><th>the basic exclusion amount is</th></tr>' + ''.join(f'<tr><td>January 1, {y}, through December&nbsp;31, {y}</td><td>{a}</td></tr>' for y, a in rows) + '<tr><td>April 1, 2017, through December 31, 2018</td><td>$5,250,000</td></tr></table>'


CT_OK = '<p>For estates of decedents dying during 2027, the Connecticut estate tax exemption amount is $15.48 million. Therefore</p><td>12% of the excess over the federal basic exclusion&nbsp;amount.</td>'
WA_TABLE = [('$0 to $1,000,000', '10.0%', '10% of taxable amount'), ('$1,000,000 to $2,000,000', '14.0%', '$100,000 plus 14% of'), ('$2,000,000 to $3,000,000', '15.0%', '$240,000 plus 15% of'), ('$3,000,000 to $4,000,000', '16.0%', '$390,000 plus'), ('$4,000,000 to $6,000,000', '18.0%', '$550,000 plus'), ('$6,000,000 to $7,000,000', '19.0%', '$910,000 plus'), ('$7,000,000 to $9,000,000', '19.5%', '$1,100,000 plus'), ('$9,000,000 and up', '20.0%', '$1,490,000 plus')]


def wa(amount='3,000,000', top='20.0%'):
    row = lambda cells: '<tr>' + ''.join(f'<td>{c}</td>' for c in cells) + '</tr>'
    old = '<h3>For dates of death July 1, 2025 to June 30, 2026</h3><table>' + row(('$0 to $1,000,000', '10%', '10%')) + row(('$9,000,000 and up', '35%', '$1,930,000 plus')) + '</table>'
    return '<table>' + row(('2027 and after', amount, amount)) + row(('7/1/2026 to 12/31/2026', '3,000,000', '3,000,000')) + row(('1/1/2026 to 6/30/2026', '3,076,000', '3,076,000')) + '</table>' \
        + '<h3>For dates of death Jan. 1, 2014 to June 30, 2025 and July 1, 2026 and after</h3><table>' + ''.join(row(r if r[0] != '$9,000,000 and up' else (r[0], top, r[2])) for r in WA_TABLE) + '</table>' + old


def dc(y, amount):
    return f'<p>Estate Tax:</p><p>For estates of decedents who die on or after Jan. 1, {y}, and on or before Dec. 31, {y}, the exclusion (zero bracket) amount increases to $ ${amount}.00.</p>'


def pages(**change):
    p = {S.NY: ny([(2027, '$7,590,000'), (2026, '$7,350,000')]), S.CT: CT_OK, S.WA: wa(), S.DC % 2027: None, S.DC % 2026: dc(2027, '5,122,000')}
    p.update({{'NY': S.NY, 'CT': S.CT, 'WA': S.WA, 'DC': S.DC % 2027}[k]: v for k, v in change.items()})

    def fetch(url):
        if isinstance(p.get(url), Exception):
            raise p[url]
        if p.get(url) is None:
            raise urllib.error.HTTPError(url, 404, 'Not Found', {}, None)
        return p[url]
    return fetch


class Monthly(unittest.TestCase):
    def run_it(self, figures=FIGURES, **change):
        doc = copy.deepcopy(BASE)
        return (doc, *S.check(doc['states'], figures, DAY, pages(**change)))

    def test_new_years_are_added_where_thats_safe(self):
        doc, changes, review, ok = self.run_it(NY=ny([(2028, '$7,800,000'), (2027, '$7,590,000'), (2026, '$7,350,000')]))
        self.assertEqual(doc['states']['NY']['estate']['byYear']['2028'], 7800000)
        self.assertEqual(doc['states']['CT']['estate']['byYear']['2028'], 15900000)
        self.assertEqual(len(changes), 2)
        self.assertEqual(review, [])                       # Washington's amount is fixed by law, so it carries into 2028
        self.assertEqual(ok, ['NY', 'CT', 'WA', 'DC'])
        self.assertEqual(S.validate(doc), [])

    def test_checked_dates_move_only_for_what_was_confirmed(self):
        doc, *_ = self.run_it(NY=urllib.error.URLError('blocked'))
        self.assertNotIn('checked', doc['states']['NY']['estate'])
        self.assertEqual(doc['states']['CT']['estate']['checked'], '2027-11-05')
        self.assertEqual(doc['states']['CT']['checked'], BASE['states']['CT']['checked'])
        self.assertNotIn('checked', doc['states']['IL']['estate'])

    def test_a_changed_or_odd_amount_waits_for_a_person(self):
        for rows in ([(2027, '$7,950,000')], [(2028, '$9,900,000'), (2027, '$7,590,000')], [(2028, '$5,000,000')]):
            doc, changes, review, ok = self.run_it(NY=ny(rows))
            self.assertEqual(doc['states']['NY']['estate']['byYear'], {'2026': 7350000, '2027': 7590000})
            self.assertTrue(review[0].startswith('New York'))
            self.assertNotIn('NY', ok)

    def test_connecticut_stops_if_the_law_no_longer_ties_it(self):
        for page in ('<p>The tax is 12% of the excess over $10 million.</p>', CT_OK.replace('15.48', '14')):
            doc, changes, review, ok = self.run_it(CT=page)
            self.assertEqual(doc['states']['CT']['estate']['byYear'], {'2026': 15000000, '2027': 15480000})
            self.assertTrue(review[0].startswith('Connecticut'))

    def test_washington_and_dc_are_never_changed(self):
        three = {'years': {k: v for k, v in FIGURES['years'].items() if k != '2028'}}
        doc, changes, review, ok = self.run_it(three, WA=wa('3,100,000', '22.0%'), DC=dc(2028, '5,260,000'))
        self.assertEqual(changes, [])
        self.assertEqual(len(review), 3)                   # 2027, the rate table, and D.C.'s new year
        self.assertIn('Washington, 2027: the source says $3,100,000', review[0])
        self.assertIn('rate table', review[1])
        self.assertIn('2028: the source says $5,260,000 and the file has no figure', review[2])
        for c in ('WA', 'DC'):
            self.assertEqual(doc['states'][c]['estate']['byYear'], BASE['states'][c]['estate']['byYear'])

    def test_unreadable_pages_change_nothing(self):
        junk = '<html><body>Please verify you are human</body></html>'
        doc, changes, review, ok = self.run_it(NY=junk, CT=junk, WA=junk, DC=junk)
        self.assertEqual((doc, changes, ok, len(review)), (BASE, [], [], 4))

    def test_illinois_must_agree_with_the_yearly_file(self):
        figures = copy.deepcopy(FIGURES); figures['years']['2027']['ilExemption'] = 6000000
        self.assertTrue(any(r.startswith('Illinois, 2027') for r in self.run_it(figures)[2]))


class File(unittest.TestCase):
    def test_the_published_file_is_sound(self):
        self.assertEqual(S.validate(json.loads((ROOT / 'states.json').read_text())), [])

    def test_bad_files_are_caught(self):
        for hurt in (lambda s: s['NY']['estate']['byYear'].update({'2027': 75900000000}), lambda s: s['IL']['estate'].update(table=[[0, 0, 400]]), lambda s: s.pop('OH'),
                     lambda s: s['CA']['income'].update(top=99), lambda s: s['PA'].pop('inherit'), lambda s: s['WA'].update(checked='yesterday')):
            doc = copy.deepcopy(BASE); hurt(doc['states'])
            self.assertTrue(S.validate(doc))


class Review(unittest.TestCase):
    def test_says_whats_waiting(self):
        log = {'review': ['Washington, 2027: the source says $3,100,000'], 'changes': [{'date': '2026-12-20', 'what': 'New York: 2028 added'}, {'date': '2026-02-01', 'what': 'old news'}]}
        doc = copy.deepcopy(BASE); doc['states']['ME']['estate']['byYear'] = {'2026': 7160000, '2027': None}
        t = S.review_text(doc, log, dt.date(2027, 1, 5))
        for want in ('January 2027', '- [ ] Washington, 2027', '- [ ] Maine, 2027: no exemption on file', 'New York: 2028 added', 'Income tax for people who move', 'Pennsylvania'):
            self.assertIn(want, t)
        self.assertNotIn('old news', t)
        self.assertNotIn('Income tax for people', S.review_text(doc, log, dt.date(2027, 4, 5)))


if __name__ == '__main__':
    unittest.main()
