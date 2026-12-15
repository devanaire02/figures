"""Keep states.json current: a monthly check of four states, and one review a quarter for the rest.

Updated here without a person, because the source is steady and the result can be verified:
  New York      the exclusion table on the Tax Department's estate tax page, one row per year
  Connecticut   equals the federal exemption by law, so it follows figures.json, as long as the
                state's own page still says so
Read here, but never changed here. A difference waits for the quarterly review:
  Washington    the exclusion amounts and the rate table
  D.C.          the exclusion amount in the yearly October 1 notice
Every other state is only checked in the quarterly review.

Nothing is saved unless the whole file passes validate(). A page that can't be read changes nothing
and is listed in the next review.

  python pipeline/states.py                  check, then save states.json and state-checks.json
  python pipeline/states.py --dry            check and print, save nothing
  python pipeline/states.py --review FILE    also write the quarterly review to FILE
"""
import datetime as dt, html, http.client, json, pathlib, re, sys, urllib.error, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATES, CHECKS, FIGURES = ROOT / 'states.json', ROOT / 'state-checks.json', ROOT / 'figures.json'
UA = {'User-Agent': 'Mozilla/5.0 (compatible; figures-check/1.0)'}
NY = 'https://www.tax.ny.gov/pit/estate/etidx.htm'
CT = 'https://portal.ct.gov/drs/individuals/individual-income-tax-portal/estate-and-gift-taxes/tax-information'
WA = 'https://dor.wa.gov/taxes-rates/other-taxes/estate-tax-tables'
DC = 'https://otr.cfo.dc.gov/release/notice-oct-1-%d-tax-changes'
METHODS = {'whole', 'excess', 'credit', 'capped', 'cliff', 'interrelated'}
HEIRS = {'spouse', 'children', 'grandchildren', 'sibling', 'friend'}
RETIREMENT = {'Not taxed', 'Partly taxed', 'Mostly taxed'}
FIRST = 2026                       # the first year on file


class Unreadable(Exception):
    """The page is there, but doesn't hold what it used to."""


# ---------- reading pages ----------
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read().decode('utf-8', 'replace')


def clean(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def text(page):
    return clean(re.sub(r'<(script|style)\b.*?</\1>', ' ', page, flags=re.S | re.I))


def table_rows(page):
    return [[clean(c) for c in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>', tr, re.S | re.I)]
            for tr in re.findall(r'<tr\b[^>]*>(.*?)</tr>', page, re.S | re.I)]


def dollars(s):
    return int(re.sub(r'[^\d]', '', s))


def read_ny(page):
    """{2026: 7350000, 2027: 7590000} for calendar years on file."""
    out = {}
    for cells in table_rows(page):
        m = len(cells) == 2 and re.fullmatch(r'January 1, (20\d\d), through December 31, (20\d\d)', cells[0])
        if m and m[1] == m[2] and int(m[1]) >= FIRST and re.fullmatch(r'\$[\d,]+', cells[1]):
            out[int(m[1])] = dollars(cells[1])
    if not out:
        raise Unreadable('the exclusion table has no rows it can read')
    for y, amount in re.findall(r'on or after January 1, (20\d\d), through December 31, 20\d\d is (\$[\d,]+)', text(page)):
        if out.get(int(y), dollars(amount)) != dollars(amount):
            raise Unreadable(f'the page gives two amounts for {y}')
    return out


def read_ct(page):
    """Confirms the state still follows the federal exemption. Returns any amount it names: {2026: '15'} (in millions)."""
    t = text(page)
    if not re.search(r'12% of the excess over the federal basic exclusion amount', t, re.I):
        raise Unreadable('the page no longer says the tax is 12% of the excess over the federal basic exclusion amount')
    return {int(y): n for y, n in re.findall(r'decedents dying during (20\d\d), the Connecticut estate tax exemption amount is \$([\d.]+\d|\d+) million', t)}


def read_wa(page, last):
    """({2026: 3000000, 2027: 3000000}, rate table in force) as of December 31 of each year through `last`."""
    ex, rows = {}, table_rows(page)
    for cells in rows:
        if len(cells) != 3 or not re.fullmatch(r'[\d,]+', cells[2]):
            continue
        if m := re.fullmatch(r'(20\d\d) and after', cells[0]):
            for y in range(int(m[1]), max(int(m[1]), last) + 1):
                ex.setdefault(y, dollars(cells[2]))
        elif (m := re.fullmatch(r'\d+/\d+/(20\d\d) to 12/31/(20\d\d)', cells[0])) and m[1] == m[2]:
            ex.setdefault(int(m[2]), dollars(cells[2]))
        elif m := re.fullmatch(r'(20\d\d)', cells[0]):
            ex.setdefault(int(m[1]), dollars(cells[2]))
    ex = {y: v for y, v in ex.items() if y >= FIRST}
    # the rate table whose heading ends "and after" is the one in force
    parts = re.split(r'(For dates of death[^<]*)', page)
    now = [body for head, body in zip(parts[1::2], parts[2::2]) if re.search(r'and after\W*$', clean(head))]
    table = []
    for cells in table_rows(now[0].split('</table>')[0]) if now else []:
        if len(cells) == 3 and (m := re.match(r'\$([\d,]+) (?:to|and up)', cells[0])) and (r := re.fullmatch(r'([\d.]+)%', cells[1])):
            base = re.match(r'\$([\d,]+) plus', cells[2])
            table.append([dollars(m[1]), dollars(base[1]) if base else 0, float(r[1])])
    if not ex or len(table) < 2:
        raise Unreadable('the exclusion amounts or the rate table could not be read')
    return ex, table


def read_dc(page):
    out = {int(y): dollars(a) for y, a in re.findall(
        r'die on or after Jan\. 1, (20\d\d), and on or before Dec\. 31, \1, the exclusion \(zero bracket\) amount (?:is increased|increases|increased) to [\$ ]*([\d,]+)', text(page))}
    if not out:
        raise Unreadable('the notice has no estate tax exclusion it can read')
    return out


# ---------- comparing with what's on file ----------
def money(v):
    return f'${v:,.0f}'


def in_force(estate, y):
    """A year's exemption. One fixed by law carries forward; one adjusted each year has to be on file."""
    years = [k for k, v in estate['byYear'].items() if v and (k == str(y) or (not estate['indexed'] and k < str(y)))]
    return estate['byYear'][max(years)] if years else None


def follow(on_file, found, changes, review, name, source):
    """Adds a newly published year. An amount already on file is never changed here."""
    for y in sorted(found):
        have = on_file.get(str(y))
        if have == found[y]:
            continue
        if have:
            review.append(f'{name}, {y}: the source says {money(found[y])} and the file says {money(have)}. [Source]({source})')
            continue
        before = on_file.get(str(y - 1))
        if not before or not 0 <= found[y] / before - 1 <= .10:
            review.append(f'{name}, {y}: the source says {money(found[y])}, which is outside the usual yearly change. [Source]({source})')
            continue
        on_file[str(y)] = found[y]
        changes.append(f'{name}: {y} exemption added, {money(found[y])} ({money(before)} in {y - 1}).')


def compare(estate, found, review, name, source):
    for y in sorted(found):
        have = in_force(estate, y)
        if have != found[y]:
            review.append(f'{name}, {y}: the source says {money(found[y])} and the file ' + (f'says {money(have)}' if have else 'has no figure for that year') + f'. [Source]({source})')


def check(states, figures, today, fetch=get):
    """Changes `states` in place. Returns (changes made, items for the review, what was confirmed)."""
    changes, review, confirmed = [], [], []
    stamp = today.isoformat()

    def attempt(code, url, work):
        e = states[code]['estate']
        before = len(review)
        try:
            work(e)
        except (Unreadable, OSError, http.client.HTTPException, ValueError, IndexError) as err:   # URLError and timeouts are OSErrors
            review.append(f"{states[code]['name']}: the page couldn't be checked ({err}). [Open it]({url})")
        if len(review) == before:
            e['checked'] = stamp
            confirmed.append(code)

    attempt('NY', NY, lambda e: follow(e['byYear'], read_ny(fetch(NY)), changes, review, 'New York', NY))

    def ct(e):
        named = read_ct(fetch(CT))
        federal = {int(y): f['fedExemption'] for y, f in figures['years'].items() if int(y) >= FIRST}
        for y, n in named.items():
            if y in federal and abs(federal[y] - float(n) * 1e6) > 1:
                review.append(f'Connecticut, {y}: the state says ${n} million and the federal exemption is {money(federal[y])}. [Source]({CT})')
                return
        follow(e['byYear'], federal, changes, review, 'Connecticut', CT)
    attempt('CT', CT, ct)

    def wa(e):
        ex, table = read_wa(fetch(WA), today.year + 1)
        compare(e, {y: v for y, v in ex.items() if str(y) in figures['years']}, review, 'Washington', WA)
        if table != [[a, b, float(c)] for a, b, c in e['table']]:
            review.append(f'Washington: the rate table on the state’s page no longer matches the file. [Source]({WA})')
    attempt('WA', WA, wa)

    def dc(e):
        found, newest = {}, None
        for y in (today.year, today.year - 1):           # the notice for next year comes out around October 1
            try:
                found = {**read_dc(fetch(DC % y)), **found}
                newest = newest or DC % y
            except urllib.error.HTTPError as err:
                if err.code != 404:
                    raise
        if not found:
            raise Unreadable('no October 1 notice was found for this year or last')
        compare(e, {y: v for y, v in found.items() if y >= FIRST}, review, 'Washington, D.C.', newest)
    attempt('DC', DC % today.year, dc)

    for y, f in figures['years'].items():
        have = in_force(states['IL']['estate'], y)
        if have and f.get('ilExemption') and have != f['ilExemption']:
            review.append(f"Illinois, {y}: figures.json says {money(f['ilExemption'])} and states.json says {money(have)}.")
    return changes, review, confirmed


# ---------- the file has to be sound before it's saved ----------
def validate(doc):
    bad = []

    def rows(t, least):
        return isinstance(t, list) and least <= len(t) < 40 and all(
            isinstance(r, list) and len(r) == 3 and all(isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1e10 for v in r) and r[2] <= 40 for r in t) and all(a[0] < b[0] for a, b in zip(t, t[1:]))

    def day(v):
        return isinstance(v, str) and re.fullmatch(r'\d{4}-\d\d-\d\d', v)

    def words(v):
        return isinstance(v, str) and 0 < len(v) < 400 and not re.search(r'[<>]', v)

    s = doc.get('states', {})
    if len(s) != 51:
        bad.append(f'{len(s)} places, expected 51')
    for c, v in s.items():
        if not words(v.get('name')) or not day(v.get('checked')):
            bad.append(f'{c}: name or checked date')
        if ('estate' in v['tax']) != ('estate' in v) or ('inheritance' in v['tax']) != ('inherit' in v):
            bad.append(f'{c}: the kinds of tax listed don’t match its figures')
        if e := v.get('estate'):
            if e['method'] not in METHODS or not rows(e['table'], 1) or not day(e['lawChanged']) or not day(e.get('checked', v['checked'])) or not e['source']['u'].startswith('https://'):
                bad.append(f'{c}: estate tax method, table, date or source')
            if not any(e['byYear'].values()) or not all(re.fullmatch(r'20\d\d', y) and (x is None or 5e5 <= x <= 1e8) for y, x in e['byYear'].items()):
                bad.append(f'{c}: exemption out of range')
        if i := v.get('inherit'):
            if set(i) != HEIRS or not all(t == [] or rows(t, 1) for t in i.values()):
                bad.append(f'{c}: inheritance tax table')
        n = v.get('income')
        if not n or not 0 <= n['top'] <= 15 or not 0 <= n['gains'] <= 15 or n['retirement'] not in RETIREMENT or not words(n['detail']):
            bad.append(f'{c}: income tax')
    return bad


# ---------- the quarterly review ----------
LOOK = {  # what to look for, beyond "is the amount still right"
    'HI': 'Fixed by state law. Check for a change.',
    'IL': 'Fixed by state law. Check for a change, and for a newer Attorney General calculator.',
    'ME': 'Adjusted each year. The state posts the new amount on its estate tax page.',
    'MD': 'Fixed by state law. Maryland also has an inheritance tax.',
    'MA': 'Fixed by state law, through a credit. Check for a change to either one.',
    'MN': 'Fixed by state law. Check the newest Form M706 instructions.',
    'OR': 'Fixed by state law. Check the newest Form OR-706 instructions.',
    'RI': 'Adjusted each year. An advisory near year-end gives the new amount and credit.',
    'VT': 'Fixed by state law. Check for a change.',
    'NY': 'The amount is checked monthly. Check the rate table, the cliff and the three-year gift rule.',
    'CT': 'The amount is checked monthly. Check the rate and the cap on the total tax.',
    'WA': 'Read monthly. Check for new legislation.',
    'DC': 'Read monthly. Check for new legislation.',
}


def review_text(doc, log, today):
    s, quarter, since = doc['states'], today.strftime('%B %Y'), (today - dt.timedelta(days=100)).isoformat()
    years = [str(today.year), str(today.year + 1)]
    recent = [c for c in log['changes'] if c['date'] >= since]
    out = [f'The state figures behind Estate Plan, Connected are due for their {quarter} review. The page keeps using the figures below until a change is confirmed.', '',
           '## To decide', '']
    waiting = [f'- [ ] {r}' for r in log['review']]
    for v in s.values():
        if (e := v.get('estate')) and e['indexed']:
            waiting += [f"- [ ] {v['name']}, {y}: no exemption on file yet. The page uses the latest year it has. [Source]({e['source']['u']})" for y in years if not in_force(e, y) and (y == years[0] or today.month >= 10)]
    out += waiting or ['Nothing is waiting.']
    out += ['', '## Updated on its own since the last review', ''] + ([f"- {c['what']} ({c['date']})" for c in recent] or ['Nothing changed.'])
    out += ['', '## Estate tax', '', '| State | ' + ' | '.join(f'{y} exemption' for y in years) + ' | Law last changed | Last checked | What to look for |', '|---|' + '---|' * (len(years) + 3)]
    for c, v in sorted(s.items(), key=lambda kv: kv[1]['name']):
        if e := v.get('estate'):
            out.append(f"| [{v['name']}]({e['source']['u']}) | " + ' | '.join(money(in_force(e, y)) if in_force(e, y) else 'not on file' for y in years) + f" | {e['lawChanged']} | {max(e.get('checked', ''), v['checked'])} | {LOOK.get(c, 'Check for a change.')} |")
    out += ['', '## Inheritance tax', '', 'Check each state’s rates and exemptions by type of heir.', '']
    out += [f"- [{v['name']}]({v['inheritSource']['u']}), last checked {v['checked']}" for v in sorted(s.values(), key=lambda v: v['name']) if 'inherit' in v]
    out += ['', '## The states with neither tax', '', 'Check that none of them has passed an estate or inheritance tax.']
    if today.month == 1:
        out += ['', '## Income tax for people who move', '', 'Most rate changes start January 1. Check each state’s top rate, its rate on long-term gains, and how it taxes retirement income against the [Federation of Tax Administrators’ table](https://taxadmin.org/tax-rates-new/) and the state’s own page.']
    out += ['', '## To finish', '', 'Open Claude Code and say “do the state tax review in the figures project.” It will check the sources above, list what changed, and wait for your approval before it updates anything. If you’ve checked and nothing changed, close this.', '']
    return '\n'.join(out)


def main(args):
    today = dt.date.today()
    doc, figures = json.loads(STATES.read_text()), json.loads(FIGURES.read_text())
    log = json.loads(CHECKS.read_text()) if CHECKS.exists() else {'changes': []}
    changes, review, confirmed = check(doc['states'], figures, today)
    if bad := validate(doc):
        sys.exit('Not saved:\n  ' + '\n  '.join(bad))
    if changes:
        doc['updated'] = today.isoformat()
    log = {'about': 'What the monthly check of states.json found. Anything under review waits for the quarterly review.', 'lastRun': today.isoformat(),
           'confirmed': confirmed, 'review': review, 'changes': log['changes'] + [{'date': today.isoformat(), 'what': c} for c in changes]}
    print('confirmed:', ', '.join(confirmed) or 'none')
    for c in changes:
        print('changed:  ', c)
    for r in review:
        print('review:   ', r)
    if '--review' in args:
        pathlib.Path(args[args.index('--review') + 1]).write_text(review_text(doc, log, today))
    if '--dry' not in args:
        STATES.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
        CHECKS.write_text(json.dumps(log, indent=1, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main(sys.argv[1:])
