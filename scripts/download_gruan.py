"""Bulk-download GRUAN Level-2 GDP radiosonde NetCDF files (years <= 2023).

gruan.org lists folders and files through AJAX POSTs (see gruan_access.js):
  dirload : POST {dir, currentRecord}    -> HTML fragment with sub-folders/files
  download: POST {target, currentRecord} -> plain-text URL of the file
Both need a logged-in session cookie.

Usage:
  set GRUAN_COOKIE=<Cookie header from DevTools>   (or --cookie-file cookies.txt)
  python scripts/download_gruan.py --limit 2        # trial: 2 files, then stop
  python scripts/download_gruan.py                  # full, resumable run
  python scripts/download_gruan.py --japan          # also IMS-100 / RS-11G
"""
import argparse
import html
import os
import re
import sys
import time
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urljoin

import requests

BASE = "https://www.gruan.org"
OUT = os.path.join("data", "raw", "dl_gruan")
MAX_YEAR = 2023
PRODUCTS = {
    "RS41-GDP.1": "/data/file-archive/rs41-gdp1-at-lc",
    "RS92-GDP.2": "/data/file-archive/rs92-gdp2-at-lc",
}
JAPAN = {
    "IMS-100-GDP.2": "/data/file-archive/ims-100-gdp2-at-lc",
    "RS-11G-GDP.1": "/data/file-archive/rs-11g-gdp1-at-lc",
}
MAGIC = (b"\x89HDF", b"CDF\x01", b"CDF\x02", b"CDF\x05")


class Links(HTMLParser):
    """Collect <a> tags with class gruan-dirload / gruan-download, plus #listId uid."""

    def __init__(self):
        super().__init__()
        self.dirs, self.files, self.list_uid = [], [], None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id") == "listId" and a.get("data-uid"):
            self.list_uid = a["data-uid"]
        if tag != "a":
            return
        cls = (a.get("class") or "").split()
        if "gruan-dirload" in cls and a.get("data-dir"):
            self.dirs.append((html.unescape(a["href"]), a["data-dir"], a.get("data-uid")))
        elif "gruan-download" in cls and a.get("data-target"):
            self.files.append((html.unescape(a["href"]), a["data-target"]))


def parse(text):
    p = Links()
    p.feed(text)
    return p


def year_of(path):
    """Year from a '/YYYY' path segment, else from a '_YYYYMMDDT' filename stamp."""
    m = re.search(r"(?:^|/)((?:19|20)\d{2})(?:/|$)", path) or re.search(
        r"_((?:19|20)\d{2})\d{4}T", path)
    return int(m.group(1)) if m else None


def site_of(path):
    m = re.search(r"\b([A-Z]{3}-RS-\d{2})\b", path)
    return m.group(1) if m else "unknown"


def load_cookie(args):
    if args.cookie_file:  # Netscape cookies.txt, or a file holding the raw Cookie header
        jar = {}
        with open(args.cookie_file, encoding="utf-8") as f:
            text = f.read()
        if "\t" not in text:
            return re.sub(r"^\s*cookie:\s*", "", text.strip(), flags=re.I)
        for line in text.splitlines():
                line = line.strip()
                if line.startswith("#HttpOnly_"):
                    line = line[len("#HttpOnly_"):]
                parts = line.split("\t")
                if len(parts) == 7 and "gruan.org" in parts[0]:
                    jar[parts[5]] = parts[6]
        return "; ".join(f"{k}={v}" for k, v in jar.items())
    return os.environ.get("GRUAN_COOKIE", "").strip()


class Crawler:
    def __init__(self, cookie, limit, per_year=None, max_gb=None):
        self.per_year, self.max_bytes = per_year, (max_gb or 0) * 1024**3
        self.used = disk_bytes(OUT)
        self.s = requests.Session()
        self.s.headers.update({"Cookie": cookie, "User-Agent": "Mozilla/5.0",
                               "X-Requested-With": "XMLHttpRequest"})
        self.limit, self.new, self.skipped, self.seen = limit, 0, 0, set()

    def post(self, url, data):
        for attempt in range(4):
            try:
                r = self.s.post(urljoin(BASE, url), data=data, timeout=60)
                r.raise_for_status()
                return r.text
            except requests.RequestException as e:
                if attempt == 3:
                    raise
                print(f"  retry {attempt + 1} ({e})", flush=True)
                time.sleep(5 * (attempt + 1))

    def walk(self, product, href, d, uid):
        if d in self.seen or self.done():
            return
        self.seen.add(d)
        y = year_of(d)
        if y and y > MAX_YEAR:
            return
        text = self.post(href, {"dir": d, "currentRecord": uid})
        page = parse(text)
        if not page.files and 'class="file-name"' in text:  # files listed, no links = logged out
            sys.exit(f"STOP: not logged in (no download links in {d}); refresh the cookie and rerun")
        files =sorted((t, h) for h, t in page.files if t.lower().endswith(".nc"))
        for target, f_href in pick_even(files, self.per_year):
            if self.done():
                return
            self.fetch(product, f_href, target, page.list_uid or uid)
        for sub_href, sub_dir, sub_uid in page.dirs:
            if sub_dir.startswith(d.rstrip("/") + "/"):  # descend only, never back up
                self.walk(product, sub_href, sub_dir, sub_uid or uid)

    def fetch(self, product, href, target, uid):
        name = target.rsplit("/", 1)[-1]
        if name == ".nc":  # junk listing entry with no name; server answers 403
            return
        y = year_of(target)
        if y is None or y > MAX_YEAR:
            return
        dest = os.path.join(OUT, product, site_of(target), str(y), name)
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            self.skipped += 1
            return
        for attempt in range(4):  # "Something went wrong - try again later!" is often transient
            link = self.post(href, {"target": target, "currentRecord": uid}).strip()
            if link.startswith(("http", "/")):
                break
            print(f"  retry {name} in {30 * (attempt + 1)} s: {link[:80]!r}", flush=True)
            time.sleep(30 * (attempt + 1))
        else:
            print(f"  SKIP {name}: server keeps refusing ({link[:80]!r})", flush=True)
            return
        r = self.s.get(urljoin(BASE, link), timeout=120)
        if r.status_code in (403, 404):  # one bad file: log it, keep going
            print(f"  SKIP {name}: HTTP {r.status_code}", flush=True)
            return
        r.raise_for_status()
        if not r.content.startswith(MAGIC):  # login page / error, not NetCDF
            sys.exit(f"STOP: {name} is not NetCDF ({len(r.content)} B, starts "
                     f"{r.content[:40]!r}); refresh the cookie and rerun")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest + ".part", "wb") as f:
            f.write(r.content)
        os.replace(dest + ".part", dest)
        self.new += 1
        self.used += len(r.content)
        print(f"  {dest} ({len(r.content) / 1e6:.2f} MB)", flush=True)
        time.sleep(0.2)

    def done(self):
        if self.max_bytes and self.used >= self.max_bytes:
            print(f"STOP: size cap reached ({self.used / 1024**3:.1f} GB)", flush=True)
            return True
        return self.limit is not None and self.new >= self.limit


def pick_even(items, n):
    """At most n items, evenly spaced through the (time-sorted) list."""
    if not n or len(items) <= n:
        return items
    return [items[i * len(items) // n] for i in range(n)]


def disk_bytes(root):
    return sum(os.path.getsize(os.path.join(dp, f))
               for dp, _, fs in os.walk(root) for f in fs)


def write_source(products, per_year=None):
    """Manifest from what is on disk, so resumed runs stay complete."""
    lines = [f"Downloaded from gruan.org (GRUAN Level-2 GDP) on {date.today().isoformat()}",
             f"Year filter: <= {MAX_YEAR}",
             f"Subsample: at most {per_year} files per site-year, evenly spaced in time"
             if per_year else "Subsample: none (all files)",
             "Skipped: *-EDT.1 products, RS92-GDP.1 (superseded), years >= 2024",
             "Script: scripts/download_gruan.py", ""]
    total = 0
    for prod in products:
        root = os.path.join(OUT, prod)
        if not os.path.isdir(root):
            continue
        lines.append(f"[{prod}]  {BASE}{products[prod]}")
        for site in sorted(os.listdir(root)):
            yrs = []
            for y in sorted(os.listdir(os.path.join(root, site))):
                n = sum(fn.endswith(".nc") for fn in os.listdir(os.path.join(root, site, y)))
                if n:
                    yrs.append(f"{y}({n})")
                    total += n
            lines.append(f"  {site}: {', '.join(yrs)}")
        lines.append("")
    lines.append(f"Total files: {total}")
    with open(os.path.join(OUT, "SOURCE.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cookie-file")
    ap.add_argument("--limit", type=int, help="stop after N new files (trial run)")
    ap.add_argument("--japan", action="store_true", help="also IMS-100-GDP.2, RS-11G-GDP.1")
    ap.add_argument("--only", help="comma list of products to crawl")
    ap.add_argument("--per-year", type=int, help="max files per site-year, evenly spaced")
    ap.add_argument("--max-gb", type=float, help="stop once data/raw/dl_gruan reaches this size")
    args = ap.parse_args()

    cookie = load_cookie(args)
    if not cookie:
        sys.exit("No cookie: set GRUAN_COOKIE or pass --cookie-file")
    products = dict(PRODUCTS, **(JAPAN if args.japan else {}))
    todo = args.only.split(",") if args.only else list(products)
    c = Crawler(cookie, args.limit, args.per_year, args.max_gb)
    for prod in todo:
        print(f"=== {prod}", flush=True)
        top = parse(c.s.get(urljoin(BASE, products[prod]), timeout=60).text)
        if not top.dirs:
            sys.exit(f"STOP: no folders on {products[prod]} page")
        for href, d, uid in top.dirs:
            if d.startswith(f"products/{prod}/"):
                c.walk(prod, href, d, uid or top.list_uid)
        if c.done():
            break
    os.makedirs(OUT, exist_ok=True)
    total = write_source(products, args.per_year)
    print(f"new={c.new} already-had={c.skipped} total-on-disk={total}")


if __name__ == "__main__":
    main()
