# Yearly planning figures

One small file of figures that change once a year, published at
https://devanaire02.github.io/figures/figures.json so pages can pull the current year.
Pages that use it keep their own built-in copy and fall back to it if the pull is blocked.

## Fields (per year, U.S. dollars, per person)

| Field | What it is |
|---|---|
| `fedExemption` | Federal estate and lifetime gift tax basic exclusion amount |
| `annualExclusion` | Annual gift tax exclusion, per recipient |
| `gstExemption` | Generation-skipping transfer tax exemption |
| `ilExemption` | Illinois estate tax exclusion amount |
| `source` | Where the year's figures come from |
| `lastVerified` | When they were last checked against the source (YYYY-MM-DD) |

Keep past years. Add a year once its figures are published (the IRS usually releases
next year's inflation adjustments in October or November).

## Yearly update

Each mid-December a scheduled task checks the sources, adds or corrects the coming year,
and opens a pull request here. Nothing changes until the pull request is merged.

## Checking the file

```bash
python3 -c "import json; d=json.load(open('figures.json')); print(sorted(d['years']))"
```
