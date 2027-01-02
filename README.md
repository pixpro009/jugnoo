# Jugnoo

Jugnoo turns a public web listing into a clean CSV or Excel file. You describe the page once in a small JSON file, and Jugnoo reads every page of results, remembers where it stopped, and stamps each row with its source and date.

Use it as a command-line tool, or as a skill inside Claude.

## What it does

- Reads listings, search forms and profile pages on sites that send ready-made HTML, such as most PHP sites.
- Resumes after a stop, so a long job never starts again from zero.
- Removes duplicates using the columns you choose.
- Exports `records.csv` and a `run_report.json` with the source, date and status.
- Sorts records for architecture, engineering and construction: architects, civil engineers, BIM, project management and infrastructure.

## What it will not do

- It follows robots.txt and waits at least 2 seconds between requests.
- It stops at logins, CAPTCHAs and search limits. It does not try to get around them.
- It does not collect phone numbers or emails. Contact columns are refused, and numbers or emails it recognises in other text are removed.
- It needs a note on what the site's terms say before it will run.

You are responsible for checking a site's terms and the privacy law that applies to you.

## Install

You need Python 3.9 or later.

```bash
pip install git+https://github.com/pixpro009/jugnoo.git
```

### As a Claude skill

For Claude Code:

```bash
git clone https://github.com/pixpro009/jugnoo.git ~/.claude/skills/jugnoo
cd ~/.claude/skills/jugnoo && pip install -r requirements.txt
```

Then ask Claude: "Use Jugnoo to turn this course list into Excel", with the link.

## Try it safely first

The repository includes a practice website with 60 invented people. It runs only on your computer and needs PHP.

```bash
git clone https://github.com/pixpro009/jugnoo.git && cd jugnoo
pip install .
bash scripts/start_test_server.sh
```

In a second terminal, in the same folder:

```bash
jugnoo-scrape assets/configs/test-server.json --out runs/practice
jugnoo-filter runs/practice/records.csv --out relevant.xlsx
```

## Use it on a real page

1. Copy `assets/configs/template.json` and fill it in:

```json
{
  "url": "https://example.com/courses.php",
  "permission_note": "Terms checked 27 Dec 2026: reuse allowed with credit",
  "purpose": "Compare BIM courses",
  "row": "table tbody tr",
  "columns": {"name": "td:nth-of-type(1)", "city": "td:nth-of-type(2)", "link": "a@href"},
  "unique_by": ["link"],
  "pagination": {"type": "param", "name": "page", "start": 1}
}
```

`row` finds each record on the page. Each column is a CSS selector inside that row, and `a@href` takes the link instead of the text.

2. Check that the site allows it, then take a small sample:

```bash
jugnoo-scrape my.json --out runs/my --check
jugnoo-scrape my.json --out runs/my --max-requests 5
```

3. Compare a few rows with the live page. If they match, run it in full. It continues from the sample:

```bash
jugnoo-scrape my.json --out runs/my
```

More page types, such as search forms and profile pages, are in [references/php-sites.md](references/php-sites.md).

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Finished |
| 1 | Paused at a cap. Run the same command again |
| 2 | Problem with the config, the page or the network |
| 3 | The site does not permit it. Do not retry |

## Test

```bash
python3 scripts/selftest.py
```

This runs 11 checks against the practice site and touches no outside website.

## Contribute and report problems

- [How to contribute](CONTRIBUTING.md)
- [Security policy](SECURITY.md): please report security problems by email, not in an issue
- [Code of conduct](CODE_OF_CONDUCT.md)

## Licence

MIT, by Manish Thakur ([Pixels to Product](https://pixels-to-product.vercel.app/)). Some reference notes come from other open projects under MIT and Apache-2.0. See [licenses/SOURCES.md](licenses/SOURCES.md).
