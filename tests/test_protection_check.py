"""python3 -m unittest tests/test_protection_check.py    (made-up pages, no network)"""
import contextlib, datetime as dt, email.message, http.client, io, json, pathlib, random, re, ssl, sys, tempfile, time, unittest, urllib.error
from unittest import mock
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'pipeline'))
import protection as P

DAY = dt.date(2027, 1, 5)
PAGE = 'https://example.gov/aa'
BODY = 'A retirement plan is exempt from attachment. An individual retirement account, up to $1,000, is exempt. ' * 8


def period(until):
    return {'amount': 1, 'from': '2020-01-01', 'until': until}


def figures(cap='2028-03-31', **states):
    return {'cap': [period('2016-03-31'), period(cap)], 'states': {k: [period('2018-06-30'), period(v)] for k, v in states.items()}}


def record(*quotes, name='Alpha', url=PAGE, beam='exempt from attachment'):
    return {'name': name, 'url': url, 'beam': beam, 'text': [[[q, None]] for q in quotes]}


def html(body):
    return f'<html><head><style>.a{{}}</style></head><body><p>{body}</p></body></html>'


def refuse(code):
    err = urllib.error.HTTPError(PAGE, code, 'no', {}, io.BytesIO())
    err.close()
    return err


def web(pages, asked=None):
    def fetch(url):
        if asked is not None:
            asked.append(url)
        p = pages.get(url, refuse(404))
        if isinstance(p, Exception):
            raise p
        return p
    return fetch


TEST_CASES = ('Somewhere, *A v. B*: whether it stands.',)                   # our own, so settling a real case breaks nothing
COUNT = r'(\d+) of (\d+) places were compared and every quote was found'


REAL_MORE, REAL_ACTS = P.MORE, P.ACTS          # people edit these, so only their shape is checked
TEST_ACTS = {'https://example.gov/acts/2020/a.htm': 2020, 'https://example.gov/Sessions/final/SB1.pdf': 2023}
TABLES = [mock.patch.object(P, 'MORE', {}), mock.patch.object(P, 'ACTS', TEST_ACTS)]


def setUpModule():
    for table in TABLES:
        table.start()


def tearDownModule():
    for table in TABLES:
        table.stop()


def names(states):
    return {c: r.get('name', c) for c, r in (states or {}).items()}


def run(states, pages=None, figs=None, day=DAY, asked=None, cases=TEST_CASES, codes=None):
    with mock.patch.object(P, 'CASES', cases), mock.patch.object(P, 'CODES', codes or names(states)):
        return P.section(figs or figures(), states, day, web(pages or {PAGE: html(BODY)}, asked))


def part(out, title):
    """The text under one "###" heading."""
    return out.split(f'### {title}\n', 1)[1].split('\n### ')[0].split('\nTo finish')[0] if f'### {title}\n' in out else ''


class Figures(unittest.TestCase):
    def test_a_limit_ending_within_100_days_or_past_is_listed(self):
        out = run({}, figs=figures('2027-04-15', ME='2027-03-31', MN='2026-12-31'))
        self.assertIn("Maine's limit runs through March 31, 2027. Add the next period from the court's new order.", out)
        self.assertIn('The federal bankruptcy cap runs through April 15, 2027.', out)        # 100 days exactly
        self.assertIn("Minnesota's limit ran through December 31, 2026, which has passed.", out)
        self.assertNotIn('2018', out)                                                        # only the last period counts
        self.assertNotIn('is waiting', out)

    def test_101_days_out_is_not_listed(self):
        out = run({}, figs=figures('2027-04-16'), cases=())
        self.assertNotIn('### Figures', out)
        self.assertIn('Nothing is waiting.', out)


class Words(unittest.TestCase):
    def test_a_missing_phrase_is_listed_with_the_state_and_a_link(self):
        out = run({'AA': record('A retirement plan is exempt from attachment', 'up to $2,000, is exempt')})
        self.assertIn('### Words to read again', out)
        self.assertIn('**Alpha**', out)
        self.assertIn('“up to $2,000, is exempt”', out)                                       # only an amount differs
        self.assertIn(f'({PAGE})', out)
        self.assertNotIn('“A retirement plan is exempt from attachment”', out)
        self.assertNotIn('individual retirement account', out)                                # never the page's own words
        self.assertNotIn('is waiting', out)

    def test_compares_as_the_websites_check_does(self):
        page = html('An <em>individual</em>&nbsp;retirement<br>ac-<!-- x -->count, up to $1,000, is “exempt” from attachment.')
        rec = record('individual retirement account, … [exempt] from attachment', beam='up to $1,000')
        out = run({'AA': rec}, {PAGE: page}, cases=())
        self.assertIn('Nothing is waiting.', out)
        self.assertNotIn('By hand', out)

    def test_wisconsins_section_numbers_between_paragraphs_arent_words(self):
        page = html('<span>The plan must meet one of these:</span></div><div><a class="reference" href="/document/statutes/815.18(3)(j)2.a.">815.18(3)(j)2.a.</a>'
                    '<span class="qsnum_subdivpara">a.</span> It complies with <a class="reference" href="/document/statutes/71.01">s. 71.01</a>.')
        out = run({'AA': record('The plan must meet one of these: a. It complies with s. 71.01', beam='It complies')}, {PAGE: page}, cases=())
        self.assertNotIn('### Words', out)
        self.assertNotIn('### By hand', out)

    def test_nothing_is_wrong(self):
        states = {'AA': record('A retirement plan is exempt')}
        self.assertIn('Nothing is waiting.', run(states, cases=()))
        out = run(states)                                                                    # the cases are always listed
        self.assertIn('Nothing else is waiting.', out)
        self.assertIn('Somewhere, *A v. B*', out)
        self.assertNotIn('### Words', out)
        self.assertNotIn('### Figures', out)
        self.assertNotIn('### By hand', out)
        self.assertTrue(out.startswith('## Creditor protection\n'))
        self.assertIn('To finish', out)

    def test_every_page_of_a_state_is_tried_and_read_once(self):
        two, three = 'https://example.gov/aa2', 'https://example.gov/aa3'
        pages = {PAGE: html(BODY), two: html(BODY + 'Support orders are not affected.'), three: html(BODY)}
        states = {'AA': record('Support orders are not affected'), 'BB': record('Support orders are not affected', name='Beta', url=PAGE + '#s2')}
        asked = []
        with mock.patch.object(P, 'MORE', {'AA': [two, three], 'BB': [two]}):
            out = run(states, pages, asked=asked, cases=())
        self.assertEqual(asked, [PAGE, two])                                                 # three isn't needed; #s2 is the same page
        self.assertIn('Nothing is waiting.', out)

    def test_an_unread_second_page_still_lists_what_wasnt_found(self):
        two = 'https://example.gov/aa2'
        rec = record('A retirement plan is exempt from attachment', 'Support orders are not affected by this')
        with mock.patch.object(P, 'MORE', {'AA': [two]}):
            out = run({'AA': rec}, {PAGE: html(BODY), two: refuse(403)}, cases=())
        words = part(out, 'Words to read again')
        self.assertIn('“Support orders are not affected by this”', words)
        self.assertIn('not on the pages that could be read', words)
        self.assertIn(f'({two})', words)
        self.assertIn('the site refused (403)', words)
        self.assertNotIn('is waiting', out)
        self.assertEqual(part(out, 'By hand'), '')

    def test_the_states_own_page_is_linked_beside_one_that_wasnt_read(self):
        two = 'https://example.gov/aa2'
        rec = record('A retirement plan is exempt from attachment', 'Support orders are not affected by this')
        with mock.patch.object(P, 'MORE', {'AA': [two]}):
            words = part(run({'AA': rec}, {PAGE: html(BODY), two: refuse(403)}, cases=()), 'Words to read again')
        self.assertIn(f'({PAGE})', words)
        self.assertIn(f'({two})', words)

    def test_every_page_that_wasnt_read_is_linked(self):
        two, three = 'https://example.gov/aa2', 'https://example.gov/aa3'
        with mock.patch.object(P, 'MORE', {'AA': [two, three]}):
            out = run({'AA': record('Support orders are not affected by this')}, {PAGE: refuse(403), two: refuse(403), three: TimeoutError()}, cases=())
        for url in (PAGE, two, three):
            self.assertIn(f'({url})', part(out, 'By hand'))
        self.assertIn('The site refused (403); the page took too long: ', out)


class FixedPages(unittest.TestCase):
    def test_an_address_for_a_year_that_has_passed_is_by_hand(self):
        url, asked = 'https://example.gov/crs2026-title-13.htm', []
        out = run({'AA': record('A retirement plan is exempt', url=url)}, {url: html(BODY)}, asked=asked, cases=())
        self.assertIn(f'The link is the 2026 edition, which doesn’t change: [Alpha]({url})', part(out, 'By hand'))
        self.assertEqual(asked, [])

    def test_this_years_address_and_section_numbers_are_compared(self):
        for url in ('https://example.gov/ic/2027/x', 'https://example.gov/section-2026.66', 'https://example.gov/x?id=120199'):
            out = run({'AA': record('A retirement plan is exempt', url=url)}, {url: html(BODY)}, cases=())
            self.assertIn('1 of 1 places', out, url)

    def test_dated_acts_are_always_by_hand(self):
        for url, year in TEST_ACTS.items():
            asked = []
            out = run({'AA': record('A retirement plan is exempt', url=url)}, asked=asked, cases=())
            self.assertIn(f'The link is the {year} act, which doesn’t change', out)
            self.assertEqual(asked, [])

    def test_a_year_right_before_a_full_stop_counts(self):
        today = dt.date(2026, 12, 23)
        for url in ('https://example.gov/laws2024.pdf', 'https://example.gov/title13-2020.htm', 'https://example.gov/v.2024/x'):
            self.assertIsNotNone(P.fixed(url, today), url)
        for url in ('https://example.gov/section-2024.5', 'https://example.gov/s/1.2024', 'https://example.gov/2024.5.pdf'):
            self.assertIsNone(P.fixed(url, today), url)

    def test_the_real_tables_have_the_right_shape(self):
        for code, urls in REAL_MORE.items():
            self.assertIn(code, P.CODES)
            for url in urls:
                self.assertTrue(url.startswith('https://'), url)
        for url, year in REAL_ACTS.items():
            self.assertTrue(url.startswith('https://'), url)
            self.assertIsInstance(year, int, url)


# Connecticut, Iowa, Michigan, Nebraska, Oklahoma and Texas quote pieces this short
SHORT = ('if', 'and', 'or', 'plan', 'For', 'include', 'includes:')
NOT_THE_STATUTE = {
    'human check': html('Please verify you are a human before you go on. If you include a plan, and or for it, it includes: that.'),
    'maintenance': html('This site is down for maintenance. For help, and if you plan a visit, or include a note: includes: hours. ' * 8),
    'script': '<html><body><p>Home and search. If you plan, or for members: includes: include.</p><script src="a.js"></script></body></html>',
}


class NeverChangedLaw(unittest.TestCase):
    def test_a_page_without_the_statute_is_never_a_change_in_the_law(self):
        states = {'AA': record(*SHORT, 'A retirement plan is exempt from attachment'), 'BB': record('if', 'or', name='Beta', beam='and')}
        for what, page in NOT_THE_STATUTE.items():
            out = run(states, {PAGE: page}, cases=())
            self.assertEqual(part(out, 'Words to read again'), '', what)
            if what != 'maintenance':
                self.assertIn('Alpha', part(out, 'By hand'), what)

    def test_the_reason_is_given_even_when_small_words_turn_up(self):
        states = {'AA': record(*SHORT, 'A retirement plan is exempt from attachment')}
        self.assertIn('It asks to prove you’re human: [Alpha]', run(states, {PAGE: NOT_THE_STATUTE['human check']}))
        self.assertIn('No text in the page itself', run(states, {PAGE: NOT_THE_STATUTE['script']}))
        self.assertIn('None of the quoted words are in the page', run(states, {PAGE: NOT_THE_STATUTE['maintenance']}))


class Amounts(unittest.TestCase):
    def listed(self, quote, page):
        out = run({'AA': record(quote, beam='a long quotation that stays on the page')}, {PAGE: html('A long quotation that stays on the page. ' + page)}, cases=())
        return bool(part(out, 'Words to read again'))

    def test_a_longer_number_doesnt_match(self):
        self.assertTrue(self.listed('up to $100,000', 'up to $1,000,000.'))
        self.assertTrue(self.listed('up to $100', 'up to $100,000.'))
        self.assertTrue(self.listed('401(a) of the Code', 'section 1401(a) of the Code'))
        self.assertTrue(self.listed('under section 40', 'under section 408'))

    def test_an_upright_bar_on_the_page_doesnt_split_a_quote(self):
        self.assertFalse(self.listed('a plan of the debtor', 'a plan | of the debtor'))

    def test_the_same_number_still_matches(self):
        self.assertFalse(self.listed('shall not exceed $1,000,000', 'shall not exceed $1,000,000\u202f<sup>1</sup> in a case'))
        self.assertFalse(self.listed('shall not exceed $1,000,000', 'shall not exceed $1,000,000<sup>1</sup>, and'))
        self.assertFalse(self.listed('up to $1,000,000', 'up to $1,000,000, adjusted'))
        self.assertFalse(self.listed('401(a), 403(a), 408', 'sections 401(a), 403(a), 408, or 409'))


class Count(unittest.TestCase):
    FIFTY_ONE = dict(P.CODES)

    def test_the_51_places_are_all_named(self):
        self.assertEqual(len(P.CODES), 51)
        self.assertEqual(len(set(P.CODES.values())), 51)

    def test_missing_records_and_empty_ones_are_named(self):
        states = {'AA': record('A retirement plan is exempt'), 'BB': record(name='Beta', beam='…')}
        out = run(states, codes={'AA': 'Alpha', 'BB': 'Beta', 'IL': 'Illinois'}, cases=())
        self.assertIn('1 of 3 places were compared and every quote was found', out)
        self.assertIn('The website has no record for it: Illinois', out)
        self.assertIn('Its record has no quoted words: [Beta](', out)
        self.assertNotIn('is waiting', out)

    def test_an_empty_file_is_not_quiet(self):
        out = run({}, codes=self.FIFTY_ONE, cases=())
        self.assertIn('0 of 51 places', out)
        self.assertIn('Illinois', part(out, 'By hand'))
        self.assertNotIn('is waiting', out)

    def test_each_place_lands_in_exactly_one_group(self):
        good = 'A retirement plan is exempt from attachment'
        kinds = {
            'fine': (record(good), html(BODY)),
            'changed': (record(good, 'Support orders are not affected by this'), html(BODY)),
            'refused': (record(good), refuse(403)),
            'pdf': (record(good), '%PDF'),
            'other': (record(good), html('Something else entirely. ' * 100)),
            'empty': (record(beam='…'), html(BODY)),
            'broken': ({}, None),
            'missing': (None, None),
        }
        for seed in range(20):
            chance, states, pages, want = random.Random(seed), {}, {}, {}
            for code, name in self.FIFTY_ONE.items():
                kind = chance.choice(list(kinds))
                rec, page = kinds[kind]
                url = f'https://{code.lower()}.example.gov/x'
                if rec is not None:
                    states[code] = dict(rec, url=url) if rec else {}
                    pages[url] = page
                want[name] = kind
            out = run(states, pages, codes=self.FIFTY_ONE)
            listed = {title: re.findall(pattern, part(out, title), re.M) for title, pattern in
                      (('Words to read again', r'^- \[ \] \*\*(.+?)\*\*'), ('By hand', r'^- [^:]+: (.+)$'))}
            words = listed['Words to read again']
            hand = [re.sub(r'\[(.+?)\]\(.*', r'\1', n) for line in listed['By hand'] for n in line.split(' · ')]
            self.assertCountEqual(words, [n for n, k in want.items() if k == 'changed'], seed)
            self.assertCountEqual(hand, [n for n, k in want.items() if k not in ('fine', 'changed')], seed)
            fine, total = map(int, re.search(COUNT, out).groups())
            self.assertEqual((fine, total), (list(want.values()).count('fine'), 51), seed)
            self.assertEqual(fine + len(words) + len(hand), 51, seed)


class ByHand(unittest.TestCase):
    def only(self, page, reason):
        out = run({'AA': record('A retirement plan is exempt')}, {PAGE: page}, cases=())
        self.assertIn('### By hand', out)
        self.assertIn(f'- {reason[0].upper()}{reason[1:]}: [Alpha]({PAGE})', out)
        self.assertNotIn('### Words', out)
        self.assertIn('Nothing is waiting.', out)
        return out

    def test_a_refusal(self):
        self.only(refuse(403), 'the site refused (403)')

    def test_a_missing_page(self):
        self.only(refuse(404), 'the page wasn’t found (404)')

    def test_a_time_out(self):
        self.only(TimeoutError(), 'the page took too long')
        self.only(urllib.error.URLError(TimeoutError()), 'the page took too long')

    def test_no_connection(self):
        self.only(urllib.error.URLError('no route'), 'no connection')

    def test_a_certificate_that_cant_be_checked(self):
        self.only(urllib.error.URLError(ssl.SSLCertVerificationError('unable to get local issuer certificate')), 'its security certificate couldn’t be checked')

    def test_a_pdf(self):
        self.only('%PDF-1.7\n1 0 obj', 'a PDF, which this check can’t read')

    def test_a_page_drawn_by_script(self):
        self.only('<html><body><div id="app"></div><script>var t = "A retirement plan is exempt from attachment";</script></body></html>',
                  'no text in the page itself (it may be drawn by script)')

    def test_a_prove_youre_human_page(self):
        out = self.only(html('Just a moment... Verify you are a human. SECRET-WORDS'), 'it asks to prove you’re human')
        self.assertNotIn('SECRET', out)
        self.only(html('We sometimes ask visitors to verify they are human.'), 'it asks to prove you’re human')

    def test_a_turned_away_page(self):
        self.only(html('Access Denied'), 'the site turned the check away')

    def test_a_page_with_none_of_the_words(self):
        self.only(html('Something else entirely. ' * 100), 'none of the quoted words are in the page itself (it may be drawn by script)')

    def test_a_link_that_isnt_https_is_never_opened(self):
        asked = []
        out = run({'AA': record('x', url='file:///etc/passwd')}, asked=asked, cases=())
        self.assertEqual(asked, [])
        self.assertIn('### By hand', out)

    def test_one_broken_record_doesnt_stop_the_rest(self):
        out = run({'AA': {'name': 'Alpha'}, 'BB': record('A retirement plan is exempt from attachment', 'gone words', name='Beta')})
        self.assertIn('record couldn’t be read: Alpha', out)
        self.assertIn('“gone words”', out)

    def test_it_says_what_to_do(self):
        out = run({'AA': record('A retirement plan is exempt')}, {PAGE: refuse(403)})
        self.assertIn('compare it with the words quoted for that state on [What Stays Protected](https://devanaire02.github.io/what-stays-protected/)', out)
        for word in ('research/records', 'creditor-protection.json', '`CASES`'):
            self.assertIn(word, out.split('\nTo finish')[1])


class Hostile(unittest.TestCase):
    def test_unclosed_comments_and_scripts_dont_stall(self):
        for opener in ('<!--', '<script ', '<style>', '<a class="reference" href="', '<'):
            page = 'kept words ' + opener * (500_000 // len(opener))
            start = time.monotonic()
            self.assertIn('kept words', P.words_on(page))
            self.assertLess(time.monotonic() - start, 1, opener)

    def test_comments_and_scripts_still_come_out(self):
        page = 'a<!-- <script> -->b<script>x = "<!--"</script >c<STYLE>d</STYLE>e<scripted>f'
        self.assertEqual(P.words_on(page).split(), ['ab', 'c', 'e', 'f'])

    def test_only_so_much_of_a_page_is_read(self):
        with mock.patch.object(P, 'BIGGEST', 10), self.assertRaisesRegex(P.Unreadable, 'too large'):
            P.Fetcher(lambda req, timeout: Reply(b'x' * 11))('https://a.gov/1')


class Records(unittest.TestCase):
    def test_states_js_is_read_as_json(self):
        self.assertEqual(P.parse_states('// Generated\nvar STATES = {\n "AA": {"name": "Alpha; {x}"}\n};\n'), {'AA': {'name': 'Alpha; {x}'}})
        for bad in ('<html>404</html>', 'var STATES = {a: 1};', 'var STATES = [];'):
            with self.assertRaises(ValueError):
                P.parse_states(bad)

    def test_unreadable_records_are_said_in_one_line(self):
        out = run(None, figs=figures('2027-02-01'))
        self.assertEqual(sum('state records couldn’t be read' in line for line in out.splitlines()), 1)
        self.assertIn('February 1, 2027', out)                                              # the figures are still checked
        self.assertNotIn('is waiting', run(None))


class Review(unittest.TestCase):
    TAX = '## To decide\n\nNothing is waiting.\n\n## To finish\n\nOpen Claude Code.\n'

    def test_the_section_goes_just_before_to_finish(self):
        out = P.put_in(self.TAX, '## Creditor protection\n\nx\n')
        self.assertEqual(out, self.TAX.replace('## To finish', '## Creditor protection\n\nx\n\n## To finish'))
        self.assertTrue(P.put_in('no heading\n', '## Creditor protection\n').endswith('## Creditor protection\n'))

    def test_a_long_quote_is_shown_to_its_end(self):
        quote = 'a plan of this kind, and more, ' * 20 + 'up to $84,000'
        self.assertIn('up to $84,000”', run({'AA': record('A retirement plan is exempt from attachment', quote)}))

    def stopped(self, **patch):
        with tempfile.TemporaryDirectory() as d:
            review = pathlib.Path(d) / 'review.md'
            review.write_text(self.TAX)
            with mock.patch.object(P, 'Fetcher', lambda: web({})), mock.patch.object(P, 'CODES', {}), contextlib.redirect_stdout(io.StringIO()):
                with mock.patch(*patch['at']), self.assertRaises(KeyboardInterrupt):
                    P.main(['--states', __file__ + '.none', '--into', str(review)])
            return review.read_text()

    def test_a_stop_during_the_write_leaves_the_tax_review_whole(self):
        real = pathlib.Path.write_text

        def half(path, text, **kw):
            real(path, text[:20], **kw)
            raise KeyboardInterrupt
        self.assertEqual(self.stopped(at=('pathlib.Path.write_text', half)), self.TAX)
        self.assertEqual(self.stopped(at=('os.replace', mock.Mock(side_effect=KeyboardInterrupt))), self.TAX)

    def test_the_issue_never_grows_past_what_github_takes(self):
        out = P.put_in(self.TAX, '## Creditor protection\n\n' + 'x' * 70000)
        self.assertLess(len(out), 1000)
        self.assertIn('too long', out)
        self.assertIn('## To finish', out)

    def test_the_command_writes_into_the_review(self):
        with tempfile.TemporaryDirectory() as d:
            review, local = pathlib.Path(d) / 'review.md', pathlib.Path(d) / 'states.js'
            review.write_text(self.TAX)
            local.write_text('var STATES = ' + json.dumps({'AA': record('A retirement plan is exempt from attachment', 'gone words')}) + ';\n')
            with mock.patch.object(P, 'Fetcher', lambda: web({PAGE: html(BODY)})), mock.patch.object(P, 'CODES', {'AA': 'Alpha'}), contextlib.redirect_stdout(io.StringIO()):
                P.main(['--states', str(local), '--into', str(review)])
            out = review.read_text()
        self.assertLess(out.index('“gone words”'), out.index('## To finish'))
        self.assertLess(out.index('## To decide'), out.index('## Creditor protection'))


class Reply:
    def __init__(self, data, kind='text/html', charset=None, length=None):
        self.data, self.reads = io.BytesIO(data), 0
        self.headers = email.message.Message()
        self.headers['Content-Type'] = kind + (f'; charset={charset}' if charset else '')
        if length is not None:
            self.headers['Content-Length'] = str(length)

    def read1(self, n):
        self.reads += 1
        return self.data.read(n)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass


class Manners(unittest.TestCase):
    def setUp(self):
        self.now, self.slept, self.asked = 0.0, [], []

    def fetcher(self, reply=lambda: Reply(b'words'), takes=0.0):
        def opener(req, timeout):
            self.asked.append((req, timeout))
            self.now += takes
            return reply()

        def sleep(s):
            self.slept.append(s)
            self.now += s
        return P.Fetcher(opener, clock=lambda: self.now, sleep=sleep)

    def test_pauses_between_two_pages_of_one_site_only(self):
        f = self.fetcher()
        for url in ('https://a.gov/1', 'https://b.gov/1', 'https://a.gov/2'):
            self.assertEqual(f(url), 'words')
        self.assertEqual(self.slept, [P.PAUSE])
        req, timeout = self.asked[0]
        self.assertEqual(timeout, 20)
        self.assertNotIn('@', req.get_header('User-agent'))

    def test_a_slow_page_is_dropped_at_20_seconds(self):
        f = self.fetcher(lambda: Reply(b'x' * 200000), takes=21)
        with self.assertRaises(TimeoutError):
            f('https://a.gov/1')

    def test_stops_itself_at_four_minutes(self):
        f = self.fetcher(takes=19)
        with self.assertRaises(P.OutOfTime):
            for n in range(100):
                f(f'https://{n}.gov/')
        self.assertLessEqual(self.now, 260)
        asked = len(self.asked)
        with self.assertRaises(P.OutOfTime):
            f('https://last.gov/')
        self.assertEqual(len(self.asked), asked)

    def test_places_not_reached_go_by_hand(self):
        states = {f'S{n}': record('A retirement plan is exempt from attachment', name=f'N{n}', url=f'https://{n}.gov/') for n in range(30)}
        f = self.fetcher(lambda: Reply(html(BODY).encode()), takes=19)
        with mock.patch.object(P, 'CODES', names(states)), mock.patch.object(P, 'CASES', ()):
            out = P.section(figures(), states, DAY, f)
        fine = int(re.search(COUNT, out)[1])
        self.assertGreater(fine, 5)
        line = next(x for x in out.splitlines() if x.startswith('- Time ran out: '))
        self.assertEqual(line.count('](https://'), 30 - fine)

    def test_one_request_ends_on_time_whatever_its_doing(self):
        def opener(req, timeout):
            time.sleep(1)                       # connecting, redirecting or waiting for headers
            return Reply(b'late')
        with mock.patch.object(P, 'TIMEOUT', 0.1):
            start = time.monotonic()
            with self.assertRaises(TimeoutError):
                P.Fetcher(opener)('https://a.gov/1')
        self.assertLess(time.monotonic() - start, 0.6)

    def test_a_page_cut_short(self):
        with self.assertRaisesRegex(P.Unreadable, 'the page was cut short'):
            self.fetcher(lambda: Reply(b'half', length=900))('https://a.gov/1')
        self.assertEqual(self.fetcher(lambda: Reply(b'whole', length=5))('https://a.gov/1'), 'whole')
        self.assertEqual(P.why(http.client.IncompleteRead(b'x')), 'the page was cut short')

    def test_one_bad_byte_doesnt_change_the_whole_page(self):
        data = '“Plan” § 5 — café '.encode() * 20 + b'\xff'
        for charset in ('utf-8', 'UTF8', None, 'windows-1252'):
            self.assertIn('“Plan” § 5 — café', self.fetcher(lambda: Reply(data, charset=charset))('https://a.gov/1'), charset)
        self.assertEqual(P.decode('§ “x”'.encode('cp1252'), 'windows-1252'), '§ “x”')

    def test_an_odd_character_set_name_falls_back(self):
        for named in ('hex', 'zlib', 'rot13'):
            self.assertEqual(P.decode('café'.encode('cp1252'), named), 'café', named)

    def test_a_pdf_is_never_downloaded(self):
        reply = Reply(b'x' * 100, 'application/pdf')
        self.assertEqual(self.fetcher(lambda: reply)('https://a.gov/1'), '%PDF')
        self.assertEqual(reply.reads, 0)

    def test_a_redirect_off_https_is_refused(self):
        handler = P.HttpsOnly()
        req = P.urllib.request.Request('https://a.gov/1')
        with self.assertRaisesRegex(P.Unreadable, 'isn’t secure'):
            handler.redirect_request(req, None, 302, 'Found', {}, 'http://a.gov/1')
        self.assertEqual(handler.redirect_request(req, None, 302, 'Found', {}, 'https://a.gov/2').full_url, 'https://a.gov/2')
        self.assertTrue(any(isinstance(h, P.HttpsOnly) for h in P.OPENER.handlers))

    def test_a_pdf_and_an_old_character_set(self):
        self.assertTrue(self.fetcher(lambda: Reply(b'\x00', 'application/pdf'))('https://a.gov/x').startswith('%PDF'))
        self.assertEqual(self.fetcher(lambda: Reply('café'.encode('cp1252')))('https://a.gov/y'), 'café')
        self.assertEqual(self.fetcher(lambda: Reply('café'.encode('cp1252'), charset='no-such-set'))('https://a.gov/z'), 'café')


if __name__ == '__main__':
    unittest.main()
