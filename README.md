# Planning figures

Small files of U.S. planning figures, published so pages can pull the current ones. Pages that use them keep
their own built-in copy and fall back to it if a pull is blocked.

| File | What it holds | Who updates it |
|---|---|---|
| [`figures.json`](https://devanaire02.github.io/figures/figures.json) | Federal estate, gift and GST figures, and the Illinois exemption and small-estate limit, by year | A pull request each mid-December, for approval |
| [`trust-and-giving.json`](https://devanaire02.github.io/figures/trust-and-giving.json) | Trust income tax brackets and charitable gift limits, by year | The same December pull request |
| [`limits.json`](https://devanaire02.github.io/figures/limits.json) | Yearly tax, retirement-plan, Medicare and Social Security figures, by year | The same December pull request |
| [`strategy-limits.json`](https://devanaire02.github.io/figures/strategy-limits.json) | Limits behind tax strategies: qualified small business stock caps, Opportunity Zone step-ups, by year | The same December pull request |
| [`business.json`](https://devanaire02.github.io/figures/business.json) | Business-owner figures: the 20% pass-through deduction, NIIT and Additional Medicare thresholds, Illinois entity rates, small-employer SIMPLE IRA limits, SALT cap, top state rates, by year | The same December pull request |
| [`state-income.json`](https://devanaire02.github.io/figures/state-income.json) | State income tax brackets on retirement income for California and New York (Illinois taxes none), by year | The same December pull request |
| [`creditor-protection.json`](https://devanaire02.github.io/figures/creditor-protection.json) | The federal bankruptcy cap on IRA money, and Maine's and Minnesota's indexed exemptions, by period | The same December pull request |
| [`states.json`](https://devanaire02.github.io/figures/states.json) | Estate, inheritance and income tax for every state and D.C. | A monthly check and a quarterly review |
| `state-checks.json` | What the last monthly check found | The monthly check |

## figures.json

Per year, U.S. dollars, per person.

| Field | What it is |
|---|---|
| `fedExemption` | Federal estate and lifetime gift tax basic exclusion amount |
| `annualExclusion` | Annual gift tax exclusion, per recipient |
| `gstExemption` | Generation-skipping transfer tax exemption |
| `ilExemption` | Illinois estate tax exclusion amount |
| `ilSmallEstate` | Illinois small-estate affidavit limit, before vehicles (755 ILCS 5/25-1). Changes only when the law does; check it each December |
| `source` | Where the year's figures come from |
| `lastVerified` | When they were last checked against the source (YYYY-MM-DD) |

Keep past years. Add a year once its figures are published (the IRS usually releases
next year's inflation adjustments in October or November).

Each mid-December a scheduled task checks the sources, adds or corrects the coming year in this
file, in `trust-and-giving.json` and in `limits.json`, and opens one pull request here. Nothing in any of
them changes until the pull request is merged. The task follows "The December update" below.

## trust-and-giving.json

Per year, U.S. dollars.

| Field | What it is |
|---|---|
| `trust` | Federal income tax brackets for trusts and estates: over this amount, tax so far, rate on the next dollar |
| `gains15` | Trust income where the 15% rate on long-term gains starts (the maximum zero rate amount) |
| `gains20` | Trust income where the 20% rate on long-term gains starts (the maximum 15% rate amount) |
| `joint37` | Where the 37% bracket starts for a married couple filing jointly |
| `qcd` | Yearly limit on qualified charitable distributions from an IRA, per person |
| `qcdSplit` | The one-time limit for one that goes to a charitable trust or gift annuity |
| `source`, `lastVerified` | The same as above |

The brackets, gains amounts and `joint37` come from the IRS's yearly inflation Revenue Procedure. The IRA limits
come from the yearly Notice on retirement plan limits.

## limits.json

Used by [Limits & Levers](https://devanaire02.github.io/limits-and-levers/). Per year, U.S. dollars unless marked as a
rate (a decimal). `MFJ` is married filing jointly, `S` single. `null` means not yet published: the page shows a dash.
A page ignores any year whose fields don't match the others, so every year keeps exactly the same fields.

| Field | What it is | Source |
|---|---|---|
| `docs.rp`, `docs.notice`, `docs.hsa` | Numbers of the three IRS documents below, e.g. `2026-35`. The page cites them | — |
| `MFJ.br`, `S.br` | Taxable income where the 12%, 22%, 24%, 32%, 35% and 37% brackets start | Rev. Proc. (`docs.rp`) |
| `MFJ.std`, `S.std` | Standard deduction | Rev. Proc. |
| `MFJ.add`, `S.add` | Added to it at 65 or older (or blind), per person | Rev. Proc. |
| `MFJ.cg0`, `S.cg0` / `cg15` | Taxable income where the 0% and 15% long-term gains rates end | Rev. Proc. |
| `senior.amt`, `senior.phase`, `senior.thr` | Senior deduction per person 65 or older, the rate it phases out at, and where the phase-out starts | P.L. 119-21 (not indexed; 2025 to 2028 only) |
| `k401` | 401(k), 403(b) and 457 deferral limit | Notice (`docs.notice`) |
| `catch50`, `catch6063` | Catch-up at 50 or older, and the larger one at 60 to 63 | Notice |
| `rothCatchWage` | Last year's FICA wages above which catch-ups must go to Roth | Notice |
| `dc`, `db`, `comp`, `hce` | §415(c) limit on all additions to a plan, §415(b) pension limit, §401(a)(17) pay limit, highly compensated threshold | Notice |
| `simple`, `simpleCatch`, `simple6063` | SIMPLE IRA limit and its catch-ups | Notice |
| `ira`, `iraCatch` | IRA limit and catch-up at 50 or older | Notice |
| `iraDed.S`, `iraDed.MFJ`, `iraDed.sp` | Ranges where the IRA deduction phases out: single and covered by a plan; married and covered; married, not covered, spouse covered | Notice |
| `rothIra.S`, `rothIra.MFJ` | Ranges where Roth IRA contributions phase out | Notice |
| `qcd`, `qcdSplit`, `qlac` | QCD limit per person, the one-time limit for a charitable trust or gift annuity, and the QLAC premium limit | Notice |
| `hsa.self`, `hsa.fam`, `hsa.catch` | HSA limits; the catch-up at 55 is set in law | Rev. Proc. (`docs.hsa`) |
| `fsa` | Health FSA salary reduction limit | Rev. Proc. (`docs.rp`) |
| `med.partB`, `med.partBDed`, `med.partADed` | Standard monthly Part B premium, Part B deductible, Part A hospital deductible | CMS Medicare Parts A & B premiums and deductibles fact sheet |
| `med.partDOOP` | Part D yearly out-of-pocket cap | CMS Part D announcement for the year |
| `med.magiYear` | Tax year whose income sets the year's Medicare surcharges (the year minus two) | — |
| `med.th.S`, `med.th.MFJ` | Income where each of the five surcharge steps starts | CMS fact sheet |
| `med.B`, `med.D` | Monthly surcharge added at each step, Part B and Part D (the first is 0) | CMS fact sheet |
| `ss.cola`, `ss.wageBase` | Cost-of-living adjustment (rate) and the wage base | SSA COLA fact sheet |
| `ss.earnUnder`, `ss.earnFRA` | Earnings test: the yearly limit before full retirement age, and in the year it's reached | SSA COLA fact sheet |
| `ss.maxFRA` | Largest monthly benefit at full retirement age | SSA COLA fact sheet |
| `gift.annual`, `gift.exemption`, `gift.gst`, `gift.il` | Annual gift exclusion, federal estate and gift exemption, GST exemption, Illinois estate exemption | Rev. Proc.; IRC §2631(c); 35 ILCS 405 |
| `giving.nonItem`, `giving.floor` | Cash gifts deductible without itemizing, and the share of income itemized gifts must pass | P.L. 119-21 (not indexed) |
| `rates.ordinary`, `rates.qualified` | Federal ordinary income rates, and the rates on qualified dividends and long-term gains, lowest first (decimals) | IRC §1(j) and §1(h) (the ordinary rates made permanent by P.L. 119-21) |
| `rates.niit`, `rates.reitDeduction` | Net investment income tax rate, and the deduction on REIT dividends under §199A (decimals) | IRC §1411; IRC §199A (made permanent by P.L. 119-21) |
| `rates.src`, `rates.lastVerified` | Where the rates come from, and when they were last checked against it (YYYY-MM-DD) | — |

Check: `python3 -m unittest tests/test_limits.py`. `python3 tests/test_limits.py` also lists every figure that moved
more than 10% from the year before, to confirm against its source.

## strategy-limits.json

Used by [Every gain has an ending](https://devanaire02.github.io/every-gain/). Limits behind tax strategies, per year.
U.S. dollars unless marked as a rate (a decimal). A page ignores any year whose fields don't match the others.

| Field | What it is | Source |
|---|---|---|
| `qsbs.cap` | Per-issuer cap on excluded gain for qualified small business stock issued after July 4, 2025 (or ten times basis, if larger). Indexed from 2027 | IRC §1202(b)(4); the yearly Rev. Proc. |
| `qsbs.capOld` | The $10M cap for stock issued on or before July 4, 2025. Not indexed | IRC §1202(b)(1) |
| `qsbs.assets` | Gross-assets test for stock issued after July 4, 2025. Indexed from 2027 | IRC §1202(d)(1); the yearly Rev. Proc. |
| `qsbs.assetsOld` | The $50M test for older stock. Not indexed | IRC §1202(d)(1) |
| `oz.step5`, `oz.step5Rural` | Share of a deferred gain excused after five years in a qualified Opportunity Fund (rural funds get more) | IRC §1400Z-2(b)(2)(B), as amended by P.L. 119-21 |
| `source`, `lastVerified` | Where the year's figures come from, and when they were last checked | — |

## business.json

Used by From Profit to Proceeds (not published yet). Per year, U.S. dollars unless marked as a rate (a decimal).
`mfj` is married filing jointly, `single` single, `mfs` married filing separately. A page ignores any year whose fields
don't match the built-in copy, so every year keeps exactly the same fields.

| Field | What it is | Source |
|---|---|---|
| `qbi.mfj`, `qbi.single`, `qbi.mfs` | Where the 20% pass-through deduction (§199A) starts to phase in (`start`) and how wide the phase-in range is (`width`) | Rev. Proc. (the §199A threshold section) |
| `qbi.minDed`, `qbi.minQbi` | Minimum deduction and the qualified business income it needs | IRC §199A(i), as amended by P.L. 119-21; Rev. Proc. |
| `niit.mfj`, `niit.single` | Income where the 3.8% net investment income tax applies. Set in law, not indexed | IRC §1411 |
| `addlMedicare.mfj`, `addlMedicare.single` | Wages and self-employment income above which the 0.9% Additional Medicare Tax applies. Set in law, not indexed | IRC §3101(b)(2) |
| `il.ind`, `il.repl` | Illinois individual income tax rate, and the personal property replacement tax on partnerships and S corporations | 35 ILCS 5/201 |
| `il.corp`, `il.corpRepl` | Illinois C corporation income tax rate and its replacement tax | 35 ILCS 5/201 |
| `fedCorp` | Federal C corporation rate | IRC §11 |
| `simpleSmall.deferral`, `.catch50`, `.catch6063` | SIMPLE IRA limit for a small employer (the higher limit), with the catch-up at 50 and the larger one at 60 to 63 | IRS Notice on retirement plan limits |
| `salt.cap`, `salt.phaseStart` | State and local tax deduction cap, and the income where it starts to phase down | P.L. 119-21 (indexed 1% a year through 2029) |
| `ref.CA`, `ref.NY` | Top state income tax rates, shown as reference lines only | State tax agencies |
| `source`, `lastVerified` | Where the year's figures come from, and when they were last checked | — |

## state-income.json

Used by [From Saving to Spending](https://devanaire02.github.io/saving-to-spending/). Per tax year. Brackets are
`[up to, rate]`, and the last row's top is `null` (no top). `mfj` is married filing jointly, `single` single. U.S. dollars;
rates as decimals. A page ignores any year whose fields don't match the built-in copy, so every year keeps the same fields.
`states.json` is separate and unchanged: it holds estate and inheritance taxes and top rates, not brackets.

| Field | What it is | Source |
|---|---|---|
| `CA.mfj`, `CA.single` | California tax rate schedules (Y and X) | FTB tax rate schedules, ftb.ca.gov (published each fall for the coming year) |
| `CA.std`, `CA.stdYear` | California standard deduction, and the year it is from (the prior year until the FTB publishes the new one) | FTB Form 540 booklet |
| `CA.surcharge` | The 1% Mental Health Services Tax on taxable income over $1,000,000. Set in law | Cal. Rev. & Tax. Code §17043 |
| `NY.mfj`, `NY.single` | New York tax rate schedule | NY Form IT-201-I, tax.ny.gov |
| `NY.std` | New York standard deduction | NY Form IT-201-I |
| `NY.pensionExclusion`, `NY.exclusionAge` | Pension and annuity income exclusion per person, and the age it starts. Set in law | NY Form IT-201-I |
| `source`, `lastVerified` | Where the year's figures come from, and when they were last checked | — |

## creditor-protection.json

Amounts that change on a set date rather than each tax year, so each list holds periods, oldest first, with no gap.
A period covers `from` through `until`, both included. U.S. dollars. `states.json` is separate and unchanged.

**Never edit a period's `from` date once it's published** without making the same change in the page that reads this file. The
page matches periods to its built-in copy by `from`, so a changed date looks like a new period that overlaps the old one, and
the page then ignores the whole file. `amount`, `until` and `source` can be corrected; set a later `lastVerified`, or the page
keeps what it has. Only the last period's `until` can change on its own. Correct an earlier one together with the next period,
which has to start the day after, so its `from` and the page change too.

| Field | What it is | Source |
|---|---|---|
| `cap` | The most IRA and Roth IRA money that is exempt in bankruptcy, per person (a court may raise it in the interests of justice). Not counted toward it: SEP and SIMPLE IRAs, and money rolled over under the tax code sections §522(n) lists (§§402(c), 402(e)(6), 403(a)(4), 403(a)(5), 403(b)(8); for example from a 401(k) or a 403(b)), with its earnings. A governmental 457(b) rollover (§457(e)(16)) is not on that list | 11 U.S.C. §522(n), adjusted every three years under §104; the Judicial Conference notice in the Federal Register |
| `states.ME` | Maine's limit on retirement funds, IRAs included, as a total. Whether more is exempt isn't settled | 14 M.R.S. §4422(13-A), adjusted every three years under the last paragraph of §4422; Maine Supreme Judicial Court administrative order |
| `states.MN` | Minnesota's limit on retirement plans and IRAs. More is exempt to the extent reasonably necessary for support | Minn. Stat. §550.37, subd. 24, indexed July 1 of even years under subd. 4a; Minnesota Department of Commerce notice |
| `amount`, `from`, `until` | The limit, the first day it applies and the last | — |
| `source`, `lastVerified` | The notice or table the period comes from, and when it was last checked against it | — |

## The December update

Each mid-December, for next year (NEXT), re-checking this year (THIS):

1. `figures.json`: the fields in its table above.
2. `trust-and-giving.json`: the fields in its table above.
3. `limits.json`: the fields in its table above. Copy `years[THIS]` as the start of `years[NEXT]`, then replace every figure
   that the sources index or change. Figures set in law and not indexed (`senior`, `giving`, `hsa.catch`) stay the same unless
   the law changed. Set `med.magiYear` to NEXT − 2 and `docs` to the documents used.
   Check that `rates` still matches the Internal Revenue Code. These rates change only by law.
   After checking, set `rates.lastVerified`.
   From 2029 the senior deduction ends under current law: stop and say so rather than editing it, since the page needs
   a change for that.
4. `strategy-limits.json`: copy `years[THIS]` as the start of `years[NEXT]`, then set `qsbs.cap` and `qsbs.assets` from the
   Rev. Proc.'s §1202 section. `capOld`, `assetsOld` and `oz` are set in law: change them only if the law changed.
5. `business.json`: copy `years[THIS]` as the start of `years[NEXT]`, then re-check against primary sources:
   - `qbi`: the §199A threshold and phase-in range, and the minimum deduction and minimum qualified business income, in the
     yearly Rev. Proc. (irs.gov).
   - `salt`: the cap and the phase-down threshold under P.L. 119-21 (they rise 1% a year through 2029; from 2030 the cap
     returns to $10,000 under current law: stop and say so rather than editing it).
   - `niit` and `addlMedicare`: set in statute and not indexed. Confirm they are unchanged ($250,000 joint, $200,000 single).
   - `il`: the Illinois rates in 35 ILCS 5/201 (individual 4.95%, replacement 1.5%, corporate 7% plus 2.5% replacement),
     on ilga.gov. Change only if the law changed.
   - `fedCorp`: 21% under IRC §11. Change only if the law changed.
   - `ref.CA` and `ref.NY`: the top rates, from each state's tax agency. These are reference lines only.
   - `simpleSmall`: the small-employer SIMPLE IRA limit and catch-ups in the IRS Notice on retirement plan limits
     (the same Notice as `limits.json`).
   Set `source` and `lastVerified` for the new year.

6. `state-income.json`: copy `years[THIS]` as the start of `years[NEXT]`, then re-check against each state's own site:
   - `CA.mfj`, `CA.single`: the FTB tax rate schedules for NEXT (ftb.ca.gov/forms/NEXT/NEXT-540-tax-rate-schedules.pdf).
   - `CA.std`: the FTB Form 540 booklet for NEXT once it is out; until then keep the latest published amount and set
     `CA.stdYear` to its year. Also update `CA.std` in `years[THIS]` and set its `stdYear` to THIS once THIS's booklet is out.
   - `CA.surcharge`: set in law; change only if the law changed.
   - `NY.mfj`, `NY.single`, `NY.std`: Form IT-201-I for NEXT (tax.ny.gov). If NEXT's form isn't out by mid-December, keep
     only THIS and say so in the pull request; the page uses the latest year on file.
   - `NY.pensionExclusion`, `NY.exclusionAge`: set in law; change only if the law changed.
   Set `source` and `lastVerified` for the new year, and run `tests/test_state_income.py`.

7. `creditor-protection.json`: confirm the cap in force and each state's indexed limit. Maine's next changes April 1, 2027;
   the cap, April 1, 2028; Minnesota's, July 1, 2028.
   - `cap`: the Judicial Conference publishes the new amount in the Federal Register about February 2028
     (federalregister.gov). Read any correction notice too.
   - `states.ME`: the Supreme Judicial Court publishes the new amounts in an administrative order
     (courts.maine.gov/adminorders); use the "Retirement funds" line, subsection 13-A. The statute
     (legislature.maine.gov/statutes/14/title14sec4422.html) still prints the 2021 amount, so don't take the figure from
     there. The next adjustment is due April 1, 2027. The last one, JB-24-02, was due April 1, 2024 but came out on
     October 24, 2024 and took effect that day. If the next is late too, use the effective date in the order as the new
     `from`, move the current period's `until` to the day before it, and give that period a new `lastVerified` too.
   - `states.MN`: the Department of Commerce publishes by April 30, 2028
     (mn.gov/commerce/money/depository/interest-rates/dollar-amounts). The 2026 notice was first published with wrong
     amounts and then corrected, so use the latest version.
   - All three come out between December runs. Add each when it's published rather than waiting: Maine's from early 2027
     (look again each month until it's out), the cap and Minnesota's in spring 2028. The December 2027 run can only confirm
     the current cap and Minnesota limit.
   Add each new period at the end of its list and keep past ones. Set `lastVerified` for the period in force and `updated`
   at the top, and run `tests/test_protection.py`.

Use primary sources only (irs.gov, cms.gov, ssa.gov, ilga.gov, ftb.ca.gov, tax.ny.gov, federalregister.gov, mn.gov, courts.maine.gov, legislature.maine.gov), reading PDFs as text. If a figure isn't published yet,
use `null` in `limits.json` (the page shows a dash) and say so in the pull request; in `figures.json` and
`trust-and-giving.json` a missing figure means waiting and running the task again later. Run every check, list each
change over 10% with its reason, and open one pull request. Nothing is published until it's merged.

## states.json

One entry per state, by postal code.

| Field | What it is |
|---|---|
| `tax` | `estate`, `inheritance`, both or neither |
| `estate.method` | How the tax is figured: `whole`, `excess`, `credit`, `capped`, `cliff` or `interrelated` |
| `estate.byYear` | Exemption by year. `null` means the state hasn't published it |
| `estate.creditByYear` | Rhode Island's credit, which changes with its exemption |
| `estate.table` | Brackets: over this amount, tax so far, rate on the next dollar |
| `estate.indexed` | `true` if the exemption is adjusted each year. Otherwise the latest amount carries forward |
| `estate.lawChanged`, `estate.source` | When the law last changed, and where the figures come from |
| `estate.checked` | When the monthly check last confirmed the exemption |
| `inherit` | Inheritance tax brackets by type of heir |
| `income` | Top rate, rate on long-term gains, and how retirement income is taxed at 67 or older |
| `checked` | When a person last checked the whole entry |

**Each month**, on the 5th, `.github/workflows/states.yml` runs `pipeline/states.py`:

| State | What happens |
|---|---|
| New York | A newly published year is added from the Tax Department's table |
| Connecticut | A new year is added when `figures.json` has it, as long as the state's page still ties its exemption to the federal one |
| Washington State and D.C. | Read only. A difference waits for the review |

It never changes an amount that's already on file, and a jump of more than 10% waits for the review. If a page
can't be read, nothing changes and the review says so. It also runs when `figures.json` changes.

**Each quarter** (January, April, July and October) the same job opens one issue, "State tax review," with what's
waiting for a decision, what updated on its own, and what to check for every other state.

In those four months the job also runs `pipeline/protection.py` and adds a "Creditor protection" section to the same
issue (see below). It only reports. If it breaks or takes too long, the issue says it didn't run, and nothing else changes.

### Doing the quarterly review

1. Open the review issue and check each item against the state's own site. Start with "To decide."
2. List what changed, with the source for each, and get the owner's approval before changing anything.
3. Update `states.json`. Set `checked` to today for each entry that was fully checked, changed or not, and `updated` at the top.
   A new kind of calculation (a different `method`, or a state adding or dropping a tax) also needs a change to the pages that use it.
4. Run the checks below, push, and close the issue with a line on what changed.

### Creditor protection

The section is for [What Stays Protected](https://devanaire02.github.io/what-stays-protected/), a page that quotes each
state's law on whether creditors can reach an IRA. Its records are in its own project (`research/records`), not here.

The section starts with how many of the 51 places were compared with every quote found. Every other place is listed once,
under words to read again or by hand.

| In the issue | What to do |
|---|---|
| Figures | A limit in `creditor-protection.json` ends within 100 days or has ended. Add the next period (step 7 of the December update) |
| Words to read again | Quotes that weren't found as written. Read the statute, correct the record and its read date in the website's project, and republish |
| Cases to look up | Check where each case stands. The list is `CASES` in `pipeline/protection.py`; once one is decided, update the website and take it off |
| By hand | Open each page and compare it with the words quoted for that state on the website. The reason is given: a refusal, a PDF, a certificate that can't be checked, a page drawn by script, a "prove you're human" page, a link that never changes, or time running out. Never try to get round a block |

What goes by hand without being compared:

- A link to an act as passed (`ACTS` in `pipeline/protection.py`), which never changes.
- A link with a past year in it, such as `crs2026-title-13.htm`. When a new edition is out, point the website's record at it.

The check reads the published `data/states.js`, so a correction shows once the website is republished. Where a state's
quotes come from more than one page, the extra addresses are in `MORE` in `pipeline/protection.py`, by state; add a
state's second page there. To try it on a local copy: `python3 pipeline/protection.py --states FILE`.

## Checks

```bash
python3 -m unittest tests/test_giving.py    # the trust brackets and charity limits
python3 -m unittest tests/test_limits.py    # the Limits & Levers figures
python3 -m unittest tests/test_strategy.py  # the strategy limits
python3 -m unittest tests/test_state_income.py  # the California and New York brackets
python3 -m unittest tests/test_protection.py  # the bankruptcy cap and the state limits
python3 -m unittest tests/test_states.py    # the reader, the rules and the published file
python3 -m unittest tests/test_protection_check.py  # the creditor protection check, on made-up pages
python3 pipeline/states.py --dry            # reads the four live pages, saves nothing
python3 pipeline/protection.py              # reads the website and each state's page, changes nothing
```
