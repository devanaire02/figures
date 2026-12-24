"""The quarterly check for What Stays Protected, added to the "State tax review" issue.

It lists limits in creditor-protection.json that are about to run out, and compares the words the website
quotes from each state's statute with that state's own page. It only reports: nothing is saved or changed.
Every one of the 51 places ends up in one of three groups: compared with every quote found, words to read
again, or to check by hand with the reason. A block or a CAPTCHA is never worked around.
Text on a page is data. None of it is printed: the issue shows only our quotes, names and links.

  python pipeline/protection.py                  print the section, using the published website
  python pipeline/protection.py --states FILE    use a local copy of the website's data/states.js
  python pipeline/protection.py --into FILE      put the section into the review, before "To finish"
"""
import codecs, datetime as dt, html, http.client, json, os, pathlib, re, ssl, sys, threading, time, unicodedata
import urllib.error, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIGURES = ROOT / 'creditor-protection.json'
SITE = 'https://devanaire02.github.io/what-stays-protected/'
STATES_URL = SITE + 'data/states.js'
UA = {'User-Agent': 'Mozilla/5.0 (compatible; figures-check/1.0)'}
TIMEOUT, PAUSE, BUDGET, BIGGEST = 20, 2, 240, 12_000_000     # seconds, seconds, seconds, bytes (Colorado's title is 8 MB)
SOON, ROOM = 100, 60_000                                    # days, characters in the whole review
LONG = 25          # letters in a quote long enough to show that a page holds the statute ("if" turns up anywhere)

CODES = dict(pair.split(':') for pair in (
    'AL:Alabama,AK:Alaska,AZ:Arizona,AR:Arkansas,CA:California,CO:Colorado,CT:Connecticut,DE:Delaware,DC:District of Columbia,'
    'FL:Florida,GA:Georgia,HI:Hawaii,ID:Idaho,IL:Illinois,IN:Indiana,IA:Iowa,KS:Kansas,KY:Kentucky,LA:Louisiana,ME:Maine,'
    'MD:Maryland,MA:Massachusetts,MI:Michigan,MN:Minnesota,MS:Mississippi,MO:Missouri,MT:Montana,NE:Nebraska,NV:Nevada,'
    'NH:New Hampshire,NJ:New Jersey,NM:New Mexico,NY:New York,NC:North Carolina,ND:North Dakota,OH:Ohio,OK:Oklahoma,'
    'OR:Oregon,PA:Pennsylvania,RI:Rhode Island,SC:South Carolina,SD:South Dakota,TN:Tennessee,TX:Texas,UT:Utah,VT:Vermont,'
    'VA:Virginia,WA:Washington,WV:West Virginia,WI:Wisconsin,WY:Wyoming').split(','))

# Links to an act as passed: the page never changes, so comparing with it would show nothing. A link with a past
# year in it (an edition) is caught by fixed() without being listed here.
ACTS = {
    'https://billstatus.ls.state.ms.us/documents/2020/html/HB/1000-1099/HB1071SG.htm': 2020,
    'https://pub.njleg.gov/Bills/2020/PL21/92_.HTM': 2021,
    'https://www.nmlegis.gov/Sessions/23%20Regular/final/SB0216.pdf': 2023,
}

# A state's record links to one section. These are the other pages its quotes come from
# (the addresses are in the website's research/texts/XX.txt). Add a state's second page here.
MORE = {
    'AK': ['https://www.akleg.gov/basis/statutes.asp?media=print&secStart=09.38.015&secEnd=09.38.065'],
    'CA': ['https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=CCP&sectionNum=703.080'],
    'IN': ['https://iga.in.gov/ic/2026/Title_34/Article_6/Chapter_2.1.pdf'],
    'SD': ['https://sdlegislature.gov/Statutes/43-45-17', 'https://sdlegislature.gov/Statutes/43-45-18'],
    'TN': ['https://law.justia.com/codes/tennessee/title-26/chapter-2/part-1/section-26-2-111/'],
    # the statutes site draws its page by script; this is the chapter file it loads
    'TX': ['https://tcss.legis.texas.gov/resources/PR/htm/PR.42.htm'],
    'UT': ['https://le.utah.gov/xcode/Title78B/Chapter5/78B-5-S508.html'],
    'VA': ['https://uscode.house.gov/us/usc/t11/s522/'],      # the House keeps this one current
    'WV': ['https://code.wvlegislature.gov/38-8-3/'],
}

# Court cases that could change what the page says. Take one off once it's settled and the website says so.
CASES = (
    'Illinois, *In re Marriage of Raine*, 2026 IL App (3d) 250121: whether the Illinois Supreme Court (No. 133596) takes it. '
    'A reversal could change what the page says about support orders.',
    'California, *In re Bode* (Bankr. C.D. Cal., No. LA-24-19904): whether an inherited IRA is covered under § 704.115.',
)

NOTICES = {'ME': ('Maine', 'the court\'s new order'), 'MN': ('Minnesota', 'the Commerce Department\'s notice')}
CAP_NOTICE = 'the Judicial Conference\'s notice in the Federal Register'


class Unreadable(Exception):
    """The page can't be compared, for the reason given."""


class OutOfTime(Unreadable):
    def __init__(self):
        super().__init__('time ran out')


# ---------- fetching, gently ----------
class HttpsOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith('https://'):
            raise Unreadable('the site sends it to a page that isn’t secure')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(HttpsOnly)


def within(seconds, work):
    """`work()`, or TimeoutError after this long, whatever it's doing: looking a site up, redirects, slow headers."""
    done = []

    def go():
        try:
            done.append((True, work()))
        except BaseException as err:
            done.append((False, err))
    thread = threading.Thread(target=go, daemon=True)      # left behind if it's late; it ends with the program
    thread.start()
    thread.join(seconds)
    if not done:
        raise TimeoutError()
    ok, value = done[0]
    if not ok:
        raise value
    return value


class Fetcher:
    """One request at a time, a pause between two to the same site, 20 seconds each and four minutes for the run."""

    def __init__(self, opener=None, clock=time.monotonic, sleep=time.sleep):
        self.opener, self.clock, self.sleep = opener or OPENER.open, clock, sleep
        self.end, self.last = clock() + BUDGET, {}

    def __call__(self, url):
        host = urllib.parse.urlsplit(url).netloc
        if host in self.last and self.clock() < self.end:
            wait = self.last[host] + PAUSE - self.clock()
            if wait > 0:
                self.sleep(wait)
        start = self.clock()
        limit = min(TIMEOUT, self.end - start)
        if limit <= 0:
            raise OutOfTime()
        try:
            return within(limit, lambda: self.read(url, start, limit))
        except OSError as err:                              # URLError and timeouts are OSErrors
            if limit < TIMEOUT and isinstance(getattr(err, 'reason', err), TimeoutError):
                raise OutOfTime()                           # it was the run's time that ended, not the page's
            raise
        finally:
            self.last[host] = self.clock()

    def read(self, url, start, limit):
        with self.opener(urllib.request.Request(url, headers=UA), timeout=limit) as reply:
            if 'pdf' in reply.headers.get_content_type():
                return '%PDF'
            data = b''
            while chunk := reply.read1(65536):              # a page that trickles in stops too
                data += chunk
                if self.clock() - start > limit:
                    raise TimeoutError()
                if len(data) > BIGGEST:
                    raise Unreadable('the page is too large')
            said = reply.headers.get('Content-Length', '')
            if said.isdigit() and len(data) < int(said):
                raise Unreadable('the page was cut short')
            return decode(data, reply.headers.get_content_charset())


def decode(data, charset):
    """UTF-8 when the page says so or nearly all of it is, so one bad byte doesn't change every § and quote mark."""
    named = charset or ((m := re.search(rb'charset=["\']?([\w-]+)', data[:4000])) and m[1].decode())
    try:
        named = named and codecs.lookup(named).name
    except LookupError:
        named = None
    text = data.decode('utf-8', 'replace')
    bad = text.count('\ufffd')
    if named == 'utf-8' or not bad or sum(c > '\x7f' for c in text) - bad > 10 * bad:
        return text
    try:
        return data.decode(named or 'cp1252', 'replace')
    except LookupError:                                     # a name Python knows but can't read text with
        return data.decode('cp1252', 'replace')


def why(err):
    """A few plain words for a page that couldn't be fetched."""
    if isinstance(err, Unreadable):
        return str(err)
    if isinstance(err, http.client.IncompleteRead):
        return 'the page was cut short'
    if isinstance(err, urllib.error.HTTPError):
        if err.code == 404:
            return 'the page wasn’t found (404)'
        return f'the site refused ({err.code})' if err.code < 500 else f'the site had an error ({err.code})'
    cause = getattr(err, 'reason', err)
    if isinstance(cause, TimeoutError):
        return 'the page took too long'
    if isinstance(cause, ssl.SSLCertVerificationError):      # never switched off: some sites send half a certificate chain
        return 'its security certificate couldn’t be checked'
    return 'no connection'


# ---------- comparing, as the website's tools/check-states.mjs does ----------
def bare(s):
    """Letters, digits and $ only, so line breaks, hyphens and quote marks don't count."""
    return ''.join(c for c in unicodedata.normalize('NFKC', s).lower() if c == '$' or unicodedata.category(c)[0] in 'LN')


def phrases(rec):
    """A paragraph's pieces are one quotation, joined and then split where it skips ("…") or brackets words."""
    quotes = [rec['beam']] + [''.join(piece[0] for piece in para) for para in rec['text']]
    return list(dict.fromkeys(s.strip() for q in quotes for s in re.split(r'[…\[\]]', q) if bare(s)))


def key(s):
    """bare(), with each number fenced off, so "$100,000" isn't found inside "$1,000,000", nor "401" inside "1401".
    Commas within a number don't count. Only here: the website's checker compares saved text."""
    s = re.sub(r'\d+(?:,\d+)*', lambda m: '|' + m[0].replace(',', '') + '|', s.replace('|', ' '))
    return ''.join(c for c in unicodedata.normalize('NFKC', s).lower() if c in '$|' or unicodedata.category(c)[0] in 'LN')


CODE = re.compile(r'<!--|<(script|style|noscript)\b', re.I)
ENDS = {name: re.compile(rf'</{name}\s*>', re.I) for name in ('script', 'style', 'noscript')}


def without_code(page):
    """The page without comments and scripts, in one pass forward. One that never closes takes the rest with it."""
    kept, at = [], 0
    while opening := CODE.search(page, at):
        kept.append(page[at:opening.start()])
        if opening[1]:
            end = ENDS[opening[1].lower()].search(page, opening.end())
            kept.append(' ')
            at = end.end() if end else len(page)
        else:
            end = page.find('-->', opening.end())
            at = len(page) if end < 0 else end + 3
    kept.append(page[at:])
    return ''.join(kept)


def words_on(page):
    """The page's visible text."""
    if page.lstrip().startswith('%PDF'):
        raise Unreadable('a PDF, which this check can’t read')
    page = without_code(page)
    # Wisconsin puts each paragraph's full number, as a link, in front of its letter
    page = re.sub(r'<a class="reference" href="[^"<>]*">[^<]*</a>(?=<span class="qsnum)', ' ', page)
    return html.unescape(re.sub(r'<[^<>]*>', ' ', page))


def turned_away(text):
    """Why a page without the statute on it isn't the statute's page, if that can be told."""
    seen = ' '.join(text.split())
    if re.search(r'captcha|turnstile|verify (that )?(you|they) are (a )?human|are you a (human|robot)|checking your browser|just a moment\b', seen, re.I):
        return 'it asks to prove you’re human'
    if re.search(r'access denied|request rejected', seen, re.I):
        return 'the site turned the check away'
    if len(seen) < 500:
        return 'no text in the page itself (it may be drawn by script)'
    return None


NOT_THERE = 'none of the quoted words are in the page itself (it may be drawn by script)'


def fixed(url, today):
    """Why this address can't show a change in the law, or None."""
    if url in ACTS:
        return f'the link is the {ACTS[url]} act, which doesn’t change'
    parts = urllib.parse.urlsplit(url)
    # not part of a longer number: "2024.pdf" is a year, "2024.5" is a section
    for year in re.findall(r'(?<!\d)(?<!\d\.)(?:19|20)\d\d(?!\.?\d)', f'{parts.path}?{parts.query}'):
        if int(year) < today.year:
            return f'the link is the {year} edition, which doesn’t change'
    return None


def check_state(code, rec, read, today):
    """(missing, unread): quotes not found, and the pages that couldn't be compared as (reason, link).
    `missing` is None when nothing can be said about the words. Stops opening pages once every quote is found."""
    main, quotes = rec['url'], phrases(rec)
    urls = [main] + MORE.get(code, [])
    if not quotes:
        return None, [('its record has no quoted words', main)]
    if reason := fixed(main, today):
        return None, [(reason, url) for url in urls]
    left = [(p, key(p)) for p in quotes]
    long = [k for p, k in left if len(bare(p)) >= LONG] or [max(left, key=lambda pair: len(bare(pair[0])))[1]]
    unread, held = [], False                                # held: some page really has the statute on it
    for url in urls:
        if not left:
            break
        if reason := fixed(url, today):
            unread.append((reason, url))
            continue
        try:
            text = read(url)
        except (Unreadable, OSError, http.client.HTTPException, ValueError) as err:
            unread.append((why(err), url))
            continue
        found = key(text)
        if any(k in found for k in long):
            held = True
        else:
            reason = turned_away(text)
            unread.append((reason or NOT_THERE, url))
            if reason:                                      # a block page: "if" or "or" on it means nothing
                continue
        left = [(p, k) for p, k in left if k not in found]
    if not left:
        return [], []
    return ([p for p, _ in left] if held else None), unread


def check_words(states, fetch, today):
    """(places compared with every quote found, lines for words to read again, lines by hand, whether any place
    has no usable record). Every code in CODES is counted in exactly one of the first three."""
    cache = {}

    def read(url):
        if not url.startswith('https://'):
            raise Unreadable('the record’s link isn’t a web address')
        page = url.split('#')[0]
        if page not in cache:
            try:
                cache[page] = words_on(fetch(page))
            except (Unreadable, OSError, http.client.HTTPException, ValueError) as err:
                cache[page] = err
        if isinstance(cache[page], Exception):
            raise cache[page]
        return cache[page]

    fine, changed, by_hand, unaccounted = 0, [], {}, False

    def hand(reason, entry):
        by_hand.setdefault(reason, []).append(entry)

    for code, name in sorted(CODES.items(), key=lambda pair: pair[1]):
        if code not in states:
            hand('the website has no record for it', name)
            unaccounted = True
            continue
        rec = states[code]
        try:
            missing, unread = check_state(code, rec, read, today)
            if missing is None and unread[0][0] == 'its record has no quoted words':
                unaccounted = True
        except (KeyError, TypeError, AttributeError, IndexError):
            hand('the website’s record couldn’t be read', name)
            unaccounted = True
            continue
        if missing is None:
            more = ''.join(f" ({link(f'page {n}', url)})" for n, (_, url) in enumerate(unread[1:], 2))
            hand('; '.join(dict.fromkeys(reason for reason, _ in unread)), link(name, unread[0][1]) + more)
        elif missing:
            if unread:
                pages = ', '.join(f"{link('this page', url)} ({reason})" for reason, url in unread)
                own = rec['url']                            # already in `pages` if it's the one that wasn't read
                seen = '' if any(url == own for _, url in unread) else f" ({link('the state’s page', own)})"
                said = f"not on the pages that could be read{seen}. Not compared: {pages}"
            else:
                said = f"no longer on the state’s page as written ({link('open the page', rec['url'])})"
            changed += [f'- [ ] **{name}**: {said}'] + [f'  - “{plain(p)}”' for p in missing]
        else:
            fine += 1
    return fine, changed, [f'- {reason[0].upper()}{reason[1:]}: ' + ' · '.join(entries) for reason, entries in by_hand.items()], unaccounted


# ---------- writing it ----------
def plain(s):
    """Our own quote, on one line and with nothing Markdown or GitHub would act on."""
    s = ' '.join(s.split())
    s = s if len(s) <= 700 else s[:700].rsplit(' ', 1)[0] + ' …'       # every quote on file fits whole
    return re.sub(r'([\\`*_\[\]<>#|~])', r'\\\1', s).replace('@', '@\u200b')


def link(label, url):
    return f"[{label}]({urllib.parse.quote(url, safe=':/?&=#%.,;+-_~')})" if url.startswith('https://') else label


def long_date(d):
    return f'{d:%B} {d.day}, {d.year}'


def running_out(figures, today):
    limits = [('The federal bankruptcy cap', figures['cap'], CAP_NOTICE)]
    for code, periods in figures['states'].items():
        name, notice = NOTICES.get(code, (CODES.get(code, code), 'the state\'s new notice'))
        limits.append((f"{name}'s limit", periods, notice))
    out = []
    for label, periods, notice in limits:
        until = dt.date.fromisoformat(periods[-1]['until'])
        if (until - today).days <= SOON:
            when = f'ran through {long_date(until)}, which has passed' if until < today else f'runs through {long_date(until)}'
            out.append(f'- [ ] {label} {when}. Add the next period from {notice}.')
    return out


def section(figures, states, today, fetch):
    """The Markdown for "## Creditor protection". `states` is None when the website's records can't be read."""
    ending = running_out(figures, today)
    out = ['## Creditor protection', '', 'For What Stays Protected. This check only reports: nothing has been changed.']
    changed, by_hand, quiet = [], [], False
    if states is None:
        out += ['', 'The website’s state records couldn’t be read, so no quoted words were compared.']
    else:
        fine, changed, by_hand, unaccounted = check_words(states, fetch, today)
        out += ['', f'**{fine} of {len(CODES)} places were compared and every quote was found.**']
        quiet = not ending and not changed and not unaccounted
    if quiet and not CASES:
        out += ['', 'Nothing is waiting.']
    if ending:
        out += ['', '### Figures', '', 'In `creditor-protection.json`, in this project.', ''] + ending
    if changed:
        out += ['', '### Words to read again', '', 'The website quotes these, and they weren’t found as written.', ''] + changed
    if CASES:
        out += ['', '### Cases to look up', ''] + [f'- {c}' for c in CASES]
    if quiet and CASES:
        out += ['', 'Nothing else is waiting.']
    if by_hand:
        out += ['', '### By hand', '', f'These couldn’t be compared. Open each page and compare it with the words quoted for that '
                f'state on [What Stays Protected]({SITE}). If they differ, correct the state’s record as below.', ''] + by_hand
    out += ['', 'To finish, since nothing here changes on its own:', '',
            '- Words that differ: correct the state’s record and its read date in the What Stays Protected project '
            '(`research/records`), then republish the website.',
            '- A figure: add its next period in `creditor-protection.json`, in this project.',
            '- A case that has been decided: update the website, then take the case off `CASES` in `pipeline/protection.py`.',
            '', 'Claude Code can do it: say “finish the creditor protection review.”']
    return '\n'.join(out) + '\n'


def put_in(review, part):
    """The review with this section just before "To finish", or at the end. GitHub refuses an issue over 65,536 characters."""
    if len(review) + len(part) > ROOM:
        part = '## Creditor protection\n\nThis section is too long for the issue. It’s in full in the log of the run.\n'
    at = review.find('## To finish')
    return review + '\n' + part if at < 0 else review[:at] + part + '\n' + review[at:]


def save(path, text):
    """Written beside the file and swapped in, so a stop part way leaves the old one whole."""
    new = path.with_name(path.name + '.new')
    new.write_text(text, encoding='utf-8')
    os.replace(new, path)


def parse_states(script):
    """data/states.js is `var STATES = {…};` with plain JSON inside. It is read, never run."""
    start = re.search(r'^var STATES = (?=\{)', script, re.M)
    if not start:
        raise ValueError('no STATES in the file')
    return json.JSONDecoder().raw_decode(script, start.end())[0]


def main(args):
    option = lambda name: args[args.index(name) + 1] if name in args else None
    fetch = Fetcher()
    try:
        local = option('--states')
        states = parse_states(pathlib.Path(local).read_text(encoding='utf-8') if local else fetch(STATES_URL))
    except (Unreadable, OSError, http.client.HTTPException, ValueError) as err:
        print('state records not read:', why(err) if not isinstance(err, ValueError) else err, file=sys.stderr)
        states = None
    part = section(json.loads(FIGURES.read_text(encoding='utf-8')), states, dt.date.today(), fetch)
    print(part)
    if into := option('--into'):
        review = pathlib.Path(into)
        save(review, put_in(review.read_text(encoding='utf-8'), part))


if __name__ == '__main__':
    main(sys.argv[1:])
