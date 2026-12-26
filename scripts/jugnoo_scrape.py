#!/usr/bin/env python3
"""Jugnoo: config-driven scraper for server-rendered (mostly PHP) listing pages.

  python3 jugnoo_scrape.py CONFIG.json --out DIR [--max-requests N] [--fresh] [--check]

Resumes by default. Exit codes: 0 finished, 1 paused at a cap (run again to continue),
2 config/parse/network problem, 3 the site does not permit it (robots, login, captcha, quota).
"""
import argparse, csv, hashlib, itertools, json, random, re, sqlite3, sys, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

UA = "JugnooBot/1.0"
LOCAL = {"127.0.0.1", "localhost"}
EMAIL = re.compile(r"[\w.+-]+\s*(?:@|\[at\]|\(at\))\s*[\w-]+(?:\s*(?:\.|\[dot\]|\(dot\))\s*[\w-]+)+", re.I)
PHONE = re.compile(r"(?<![\w/])(?:\+?91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\w)|(?<![\w/])\(?0\d{2,4}\)?[\s-]\d{6,8}(?!\w)")
CONTACT_COL = re.compile(r"(^|[_\s])(e-?mail|phone|mobile|telephone|tel|whatsapp|contact)([_\s]|$)", re.I)
CAPTCHA = re.compile(r"g-recaptcha|h-captcha|cf-turnstile|cf-chl|captcha", re.I)
QUOTA = re.compile(r"(search|query|daily|request)s?\s+(limit|quota)|limit\s+(exceeded|reached)|subscribe\s+(to|for)", re.I)


class NotPermitted(Exception): pass
class Paused(Exception): pass
class Problem(Exception): pass


def clean(text):
    text = " ".join((text or "").split())
    return PHONE.sub("[contact removed]", EMAIL.sub("[contact removed]", text))


def pick(node, spec, base):
    """spec: 'css' -> text, 'css@attr' -> attribute, '@attr' -> attribute of the row itself."""
    css, _, attr = spec.partition("@")
    el = node.select_one(css) if css.strip() else node
    if el is None:
        return ""
    if not attr:
        return clean(el.get_text(" "))
    val = el.get(attr) or ""
    if val.lower().startswith(("mailto:", "tel:")):
        return ""
    return urljoin(base, val) if attr in ("href", "src") else clean(val)


class Jugnoo:
    def __init__(self, cfg, out, max_requests):
        self.cfg, self.out = cfg, out
        self.host = urlsplit(cfg["url"]).netloc
        self.is_local = urlsplit(cfg["url"]).hostname in LOCAL
        self.delay = float(cfg.get("delay_seconds", 3))
        if not self.is_local:
            self.delay = max(self.delay, 2.0)
        self.cap, self.used = max_requests, 0
        self.daily = cfg.get("daily_request_limit")
        self.last = 0.0
        contact = cfg.get("bot_contact", "")
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": f"{UA} (+{contact})" if contact else UA,
                               "Accept-Language": "en-IN,en;q=0.9"})
        self.db = sqlite3.connect(out / "jugnoo.sqlite")
        self.db.executescript("""
          create table if not exists records(key text primary key, data text);
          create table if not exists jobs(id text primary key, page int, next_url text, done int);
          create table if not exists log(day text, host text, url text, status int);
          create table if not exists meta(k text primary key, v text);""")
        sig = hashlib.sha256(json.dumps({k: cfg.get(k) for k in
              ("url", "form", "params", "row", "columns", "pagination", "detail")}, sort_keys=True).encode()).hexdigest()
        old = self.db.execute("select v from meta where k='config'").fetchone()
        if old and old[0] != sig:
            raise Problem("The config changed since the last run in this folder. Use a new --out folder, or --fresh.")
        self.db.execute("insert or replace into meta values('config',?)", (sig,))
        self.db.commit()
        self.robots = None

    # network -----------------------------------------------------------
    def load_robots(self):
        p = urlsplit(self.cfg["url"])
        try:
            r = self.s.get(f"{p.scheme}://{p.netloc}/robots.txt", timeout=30)
        except requests.RequestException as e:
            raise Problem(f"Could not reach {self.host}: {e}")
        rp = RobotFileParser()
        if r.status_code in (401, 403) or r.status_code >= 500:
            raise NotPermitted(f"robots.txt answered HTTP {r.status_code}, so crawling is treated as not allowed.")
        rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        self.robots = rp
        wait = rp.crawl_delay(UA)
        if wait:
            self.delay = max(self.delay, float(wait))

    def fetch(self, method, url, **kw):
        if urlsplit(url).netloc != self.host:
            raise Problem(f"Refusing to leave {self.host}: {url}")
        full = requests.Request(method, url, params=kw.get("params")).prepare().url
        if not self.robots.can_fetch(UA, full):
            raise NotPermitted(f"robots.txt does not allow {full}")
        today = datetime.now().date().isoformat()
        for attempt in range(3):
            if self.used >= self.cap:
                raise Paused(f"Reached this run's cap of {self.cap} requests.")
            if self.daily is not None:
                n = self.db.execute("select count(*) from log where day=? and host=?", (today, self.host)).fetchone()[0]
                if n >= self.daily:
                    raise Paused(f"Reached the daily limit of {self.daily} requests for {self.host}.")
            gap = self.delay * random.uniform(1, 1.4) - (time.monotonic() - self.last)
            if gap > 0:
                time.sleep(gap)
            self.used += 1
            try:
                r = self.s.request(method, url, timeout=45, allow_redirects=True, **kw)
                status = r.status_code
            except requests.RequestException as e:
                r, status, err = None, 0, e
            self.last = time.monotonic()
            self.db.execute("insert into log values(?,?,?,?)", (today, self.host, full, status))
            self.db.commit()
            if status in (401, 403):
                raise NotPermitted(f"The site refused access (HTTP {status}) at {full}")
            if status == 429:
                ra = r.headers.get("Retry-After", "")
                if attempt == 2 or not ra.isdigit() or int(ra) > 120:
                    raise NotPermitted("The site says we are sending too many requests (HTTP 429).")
                time.sleep(int(ra)); continue
            if status == 0 or status >= 500:
                if attempt == 2:
                    raise Problem(f"{full} failed three times ({status or err}).")
                time.sleep(3 * 2 ** attempt); continue
            if status >= 400:
                raise Problem(f"HTTP {status} at {full}")
            if urlsplit(r.url).netloc != self.host:
                raise Problem(f"Redirected to another site: {r.url}")
            if not self.robots.can_fetch(UA, r.url):
                raise NotPermitted(f"Redirected to a page robots.txt does not allow: {r.url}")
            declared = "charset" in r.headers.get("Content-Type", "").lower()
            return r.url, BeautifulSoup(r.content, "lxml", from_encoding=r.encoding if declared else None)

    # jobs --------------------------------------------------------------
    def combos(self):
        params = self.cfg.get("params", {})
        keys = list(params)
        for vals in itertools.product(*[v if isinstance(v, list) else [v] for v in params.values()]):
            yield dict(zip(keys, vals))

    def first_page(self, combo, page_param=None):
        form = self.cfg.get("form")
        data = dict(combo, **(page_param or {}))
        if not form:
            return self.fetch("GET", self.cfg["url"], params=data)
        base, soup = self.fetch("GET", self.cfg["url"])
        f = soup.select_one(form.get("selector", "form"))
        if f is None:
            raise Problem("Search form not found. Check form.selector.")
        if CAPTCHA.search(str(f)):
            raise NotPermitted("The search form has a CAPTCHA, so it is meant for people only.")
        hidden = {i["name"]: i.get("value", "") for i in f.select("input[type=hidden][name]")}
        data = {**hidden, **data}
        action = urljoin(base, f.get("action") or base)
        if (f.get("method") or "get").lower() == "post":
            return self.fetch("POST", action, data=data)
        return self.fetch("GET", action, params=data)

    def check_empty(self, soup):
        for t in soup(["script", "style"]): 
            if t.name == "style": t.decompose()
        text = soup.get_text(" ")
        if soup.select_one("input[type=password]"):
            raise NotPermitted("The results need a login.")
        if CAPTCHA.search(str(soup)):
            raise NotPermitted("A CAPTCHA was shown instead of results.")
        if QUOTA.search(text):
            raise NotPermitted("The site shows a search limit or subscription notice instead of results.")

    def rows(self, url, soup, combo):
        out = []
        for row in soup.select(self.cfg["row"]):
            rec = {k: pick(row, spec, url) for k, spec in self.cfg["columns"].items()}
            if any(rec.values()):
                rec.update({f"query_{k}": v for k, v in combo.items()} if self.cfg.get("keep_query") else {})
                rec["source_url"] = url
                rec["collected_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                out.append(rec)
        return out

    def add_details(self, recs):
        d = self.cfg.get("detail")
        for rec in recs if d else []:
            link = rec.get(d["link_column"])
            if link and not self.db.execute("select 1 from records where key=?", (self.key(rec),)).fetchone():
                url, soup = self.fetch("GET", link)
                rec.update({k: pick(soup, spec, url) for k, spec in d["columns"].items()})

    def key(self, rec):
        keys = self.cfg.get("unique_by") or list(self.cfg["columns"])
        return hashlib.sha256(json.dumps([rec.get(k) for k in keys]).encode()).hexdigest()

    def run(self):
        self.load_robots()
        pg = self.cfg.get("pagination", {"type": "none"})
        limit = int(self.cfg.get("max_records", 1000))
        for combo in self.combos():
            job = json.dumps(combo, sort_keys=True)
            row = self.db.execute("select page,next_url,done from jobs where id=?", (job,)).fetchone()
            page, nxt, done = row or (int(pg.get("start", 1)), None, 0)
            if done:
                continue
            resumed, seen = row is not None, None
            while True:
                if self.db.execute("select count(*) from records").fetchone()[0] >= limit:
                    raise Paused(f"Reached max_records ({limit}).")
                if pg["type"] == "param":
                    url, soup = self.first_page(combo, {pg["name"]: page})
                elif nxt:
                    if resumed and self.cfg.get("form"):
                        self.first_page(combo)      # PHP keeps the search in the session
                    resumed = False
                    url, soup = self.fetch("GET", nxt)
                else:
                    url, soup = self.first_page(combo)
                recs = self.rows(url, soup, combo)
                if not recs:
                    self.check_empty(soup)
                marks = [self.key(r) for r in recs]
                repeat = bool(recs) and marks == seen   # PHP often repeats the last page for ever
                if recs and not repeat:
                    self.add_details(recs)
                    self.db.executemany("insert or ignore into records values(?,?)",
                                        [(k, json.dumps(r, ensure_ascii=False)) for k, r in zip(marks, recs)])
                seen, nxt = marks, None
                if recs and not repeat and pg["type"] == "next_link":
                    a = soup.select_one(pg["selector"])
                    href = a.get("href") if a else None
                    if href and not href.startswith(("#", "javascript:")):
                        nxt = urljoin(url, href)
                        nxt = None if nxt == url else nxt
                more = bool(recs) and not repeat and (pg["type"] == "param" or nxt is not None)
                page += 1
                self.db.execute("insert or replace into jobs values(?,?,?,?)", (job, page, nxt, int(not more)))
                self.db.commit()
                print(f"{job} page {page-1}: {len(recs)} rows", file=sys.stderr)
                if not more:
                    break

    def export(self, status):
        recs = [json.loads(d) for (d,) in self.db.execute("select data from records order by rowid")]
        safe = lambda v: "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") else v
        cols = list(dict.fromkeys(k for r in recs for k in r))
        if recs:
            with open(self.out / "records.csv", "w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, cols); w.writeheader()
                w.writerows({k: safe(v) for k, v in r.items()} for r in recs)
        report = {"site": self.host, "status": status, "records": len(recs), "requests_this_run": self.used,
                  "permission_note": self.cfg["permission_note"], "purpose": self.cfg["purpose"],
                  "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        (self.out / "run_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
        print(json.dumps(report, indent=2, ensure_ascii=False))


def validate(cfg):
    for k in ("url", "row", "columns", "permission_note", "purpose"):
        if not cfg.get(k) or (isinstance(cfg[k], str) and cfg[k].startswith("TODO")):
            raise Problem(f"Config needs '{k}'.")
    if urlsplit(cfg["url"]).scheme not in ("http", "https"):
        raise Problem("url must start with http:// or https://")
    names = list(cfg["columns"]) + list(cfg.get("detail", {}).get("columns", {}))
    bad = [n for n in names if CONTACT_COL.search(n)]
    if bad:
        raise Problem(f"Contact columns are not collected: {', '.join(bad)}. Use opt-in forms for contact details.")
    if cfg.get("pagination", {}).get("type", "none") not in ("none", "param", "next_link"):
        raise Problem("pagination.type must be none, param or next_link")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", type=Path); ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--max-requests", type=int, default=200)
    ap.add_argument("--fresh", action="store_true", help="forget earlier progress in this folder (the daily count is kept)")
    ap.add_argument("--check", action="store_true", help="check config and robots.txt only")
    a = ap.parse_args()
    j, code, status = None, 0, "finished"
    try:
        cfg = json.loads(a.config.read_text(encoding="utf-8")); validate(cfg)
        a.out.mkdir(parents=True, exist_ok=True)
        dbp = a.out / "jugnoo.sqlite"
        if a.fresh and dbp.exists():
            db = sqlite3.connect(dbp)
            db.executescript("delete from records; delete from jobs; delete from meta;"); db.close()
        j = Jugnoo(cfg, a.out, a.max_requests)
        if a.check:
            j.load_robots()
            ok = j.robots.can_fetch(UA, cfg["url"])
            print(f"robots.txt: {'allowed' if ok else 'NOT allowed'}; delay {j.delay}s"); return 0 if ok else 3
        j.run()
    except Paused as e: code, status = 1, f"paused: {e}"
    except NotPermitted as e: code, status = 3, f"stopped, not permitted: {e}"
    except (Problem, json.JSONDecodeError, OSError) as e: code, status = 2, f"problem: {e}"
    except KeyboardInterrupt: code, status = 1, "paused: interrupted"
    if j and not a.check: j.export(status)
    else: print(status, file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
