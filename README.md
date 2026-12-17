# Planning figures

Small files of U.S. planning figures, published so pages can pull the current ones. Pages that use them keep
their own built-in copy and fall back to it if a pull is blocked.

| File | What it holds | Who updates it |
|---|---|---|
| [`figures.json`](https://devanaire02.github.io/figures/figures.json) | Federal estate, gift and GST figures, and the Illinois exemption and small-estate limit, by year | A pull request each mid-December, for approval |
| [`trust-and-giving.json`](https://devanaire02.github.io/figures/trust-and-giving.json) | Trust income tax brackets and charitable gift limits, by year | The same December pull request |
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
file and in `trust-and-giving.json`, and opens one pull request here. Nothing in either file changes
until the pull request is merged.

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

### Doing the quarterly review

1. Open the review issue and check each item against the state's own site. Start with "To decide."
2. List what changed, with the source for each, and get the owner's approval before changing anything.
3. Update `states.json`. Set `checked` to today for each entry that was fully checked, changed or not, and `updated` at the top.
   A new kind of calculation (a different `method`, or a state adding or dropping a tax) also needs a change to the pages that use it.
4. Run the checks below, push, and close the issue with a line on what changed.

## Checks

```bash
python3 -m unittest tests/test_giving.py    # the trust brackets and charity limits
python3 -m unittest tests/test_states.py    # the reader, the rules and the published file
python3 pipeline/states.py --dry            # reads the four live pages, saves nothing
```
