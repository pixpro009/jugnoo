# When the rows are not in the HTML

If `--check` passes but a sample run returns zero rows, the page may load its data separately.

1. Open the page in a browser, then Developer Tools, Network, Fetch/XHR. Reload, or press the search button.
2. Look for a response that holds the rows. DataTables pages often call a `.php` file with `draw`, `start` and `length`. WordPress pages often call `admin-ajax.php` with an `action` value.
3. Also view the page source. Some sites place the data in a `<script type="application/json">` or `application/ld+json` block.
4. Check that robots.txt and the site's terms allow that address too. If it needs a login, a private key or a CAPTCHA, stop.
5. Write a small script with `requests` for that address. Keep the same manners: a named User-Agent, a pause of 2 seconds or more, a request cap, and no contact fields.

If there is no such response, the browser is building the rows itself. See `upstream/playwright.md`.
