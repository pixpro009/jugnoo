# Reading PHP sites

PHP runs on the server, so a visitor only ever gets HTML or JSON. Scraping a PHP site means reading that output.

| What you see | Config |
|---|---|
| `list.php?page=2` | `pagination: {"type":"param","name":"page","start":1}` |
| A Next link | `pagination: {"type":"next_link","selector":"a.next"}` |
| Search form using POST, hidden token | `form: {"selector":"form"}`; hidden fields are picked up, put your own fields in `params` |
| Same search for many cities | `params: {"city":["Delhi","Pune"]}` runs each value |
| More fields on a profile page | `detail: {"link_column":"profile_url","columns":{...}}` |
| DataTables or admin-ajax.php | Find the JSON endpoint (json-endpoints.md) and write a small script |
| Rows drawn by JavaScript | upstream/playwright.md |

Column values are CSS selectors inside one row: `td:nth-of-type(2)` gives text, `a@href` gives a link.

Common traps
- The last page repeats for ever when the page number is too high. Jugnoo stops on a repeated page.
- Search terms live in the PHP session. On resume, Jugnoo sends the search again first.
- Zero rows can mean a wrong selector, a login or a limit notice. Open the page before changing the config.
- Rows without a reliable ID: set `unique_by` to columns that together identify a person, or namesakes get merged.
