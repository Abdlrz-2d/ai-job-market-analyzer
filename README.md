# AI Job Market Analyzer

Compare skill mentions across AI, machine learning and junior job postings.
A standard-library Python CLI produces a standalone interactive HTML dashboard,
a CSV for spreadsheets and a JSON summary. No API key or package install required.

## Quick start

Run from this directory using Python 3.10+:

```sh
python analyzer.py --know Python,SQL
python -m unittest -v
```

Open **reports/index.html** in a browser. Switch cohorts and toggle **Hide my skills**
to see other frequently mentioned skills. Filtering leaves the denominator unchanged.
Use **reports/skills.csv** or **reports/summary.json** for further analysis.

The synthetic fixture contains 14 rows. After removing one invalid row and one
duplicate, 9 of 12 postings mention Python (75%). This is a reproducible example,
not a labor-market estimate.

## Bring your own data

```sh
python analyzer.py jobs.csv --out reports/local
python analyzer.py jobs.json --know Python,K8s
python analyzer.py https://example.org/jobs.json --out reports/api
```

Replace the example URL with a trusted HTTPS endpoint returning the schema below.
One request, 15-second socket timeout, 10 MB limit, no pagination or authentication.
Use plain-text descriptions. CSV must have the same field names as the JSON keys.

```json
{"jobs":[{"id":"42","title":"Junior ML Engineer","description":"Python and PyTorch"}]}
```

A top-level JSON array also works. Use UTF-8. IDs are trimmed strings or integers;
the first valid row per ID wins. Use unique IDs across sources. Blank titles and
descriptions are rejected. Output files with the same names are replaced on rerun.
Keep personal input under data/ and out of source control.

## Method and limits

- Case-insensitive patterns in analyzer.py map aliases to canonical skills.
  Each recognized skill counts once per posting, even when repeated.
- Shares use all valid unique jobs in each cohort, including jobs with no matches.
  Zero-count skills are omitted. Percentages are rounded to one decimal.
- Title rules identify AI Engineer, ML Engineer and Junior independently.
  A junior AI engineer belongs to both groups. Unmatched titles remain in All.
- Mentions can be optional or negated. The rules miss unfamiliar titles and aliases.
  Sample selection and job-board coverage affect rankings. No hiring predictions.
- To extend coverage, edit ALIASES and add a boundary test in test_analyzer.py.

## Project map

- analyzer.py — input validation, skill detection, aggregation and exports
- dashboard.py — offline HTML, CSS and JavaScript
- data/demo.csv — synthetic data, including deliberate quality issues
- test_analyzer.py — deterministic unit and command-line tests
