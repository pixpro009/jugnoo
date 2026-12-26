#!/usr/bin/env python3
"""Runs Jugnoo against the local PHP practice server. Needs PHP. Touches no outside website."""
import csv, json, os, socket, subprocess, sys, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1,localhost"
fails = 0
def check(name, ok, info=""):
    global fails; fails += not ok; print("PASS" if ok else "FAIL", name, "" if ok else info)
with socket.socket() as s: s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
srv = subprocess.Popen(["php", "-S", f"127.0.0.1:{port}"], cwd=ROOT/"assets/test-server", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try: socket.create_connection(("127.0.0.1", port), 1).close(); break
        except OSError: time.sleep(.1)
    tmp = Path(tempfile.mkdtemp()); base = json.loads((ROOT/"assets/configs/test-server.json").read_text())
    def run(name, page="search.php", args=(), drop=(), **over):
        c = {k: v for k, v in {**base, "url": f"http://127.0.0.1:{port}/{page}", **over}.items() if k not in drop}
        p = tmp/f"{name}.json"; p.write_text(json.dumps(c))
        return subprocess.run([sys.executable, ROOT/"scripts/jugnoo_scrape.py", p, "--out", tmp/name, *args], capture_output=True, text=True)
    def rows(name): return list(csv.DictReader(open(tmp/name/"records.csv", encoding="utf-8-sig")))
    r = run("main", args=("--max-requests", "25")); check("pauses at the request cap", r.returncode == 1, r.stdout + r.stderr)
    n = len(rows("main")); check("partial records saved", 0 < n < 60, n)
    r = run("main"); d = rows("main")
    check("resumes and finishes", r.returncode == 0, r.stdout + r.stderr)
    check("60 unique people, detail pages read", len(d) == 60 and len({x["registration_no"] for x in d}) == 60, len(d))
    raw = (tmp/"main/records.csv").read_text(); check("no emails or phones", "example.com" not in raw and "98765" not in raw)
    plain = dict(drop=("form", "detail"), params={}, columns={"name": "td:nth-of-type(1)", "role": "td:nth-of-type(2)"}, unique_by=["name"])
    r = run("list", "list.php", pagination={"type": "param", "name": "page"}, **plain)
    check("stops when last page repeats", r.returncode == 0 and len(rows("list")) == 60, r.stdout + r.stderr)
    r = run("private", "private.php", **plain); check("obeys robots.txt", r.returncode == 3 and "robots" in r.stdout, r.stdout)
    r = run("limited", "limited.php", **plain); check("stops at a search limit notice", r.returncode == 3 and "limit" in r.stdout, r.stdout)
    r = run("daily", "list.php", pagination={"type": "param", "name": "page"}, daily_request_limit=3, **plain)
    r2 = run("daily", "list.php", args=("--fresh",), pagination={"type": "param", "name": "page"}, daily_request_limit=3, **plain)
    check("daily limit holds across runs", r.returncode == r2.returncode == 1 and '"requests_this_run": 0' in r2.stdout, r2.stdout)
    r = run("contact", columns={"name": "td", "email": "td:nth-of-type(4)"}); check("refuses contact columns", r.returncode == 2)
    f = subprocess.run([sys.executable, ROOT/"scripts/jugnoo_filter.py", tmp/"main/records.csv", "--out", tmp/"r.xlsx"], capture_output=True, text=True)
    c = dict(l.split() for l in f.stdout.splitlines() if len(l.split()) == 2)
    check("filter groups A/B/Out = 20/20/20", (c.get("A"), c.get("B"), c.get("Out")) == ("20", "20", "20"), f.stdout + f.stderr)
finally: srv.terminate()
print("All passed" if not fails else f"{fails} failed"); sys.exit(bool(fails))
