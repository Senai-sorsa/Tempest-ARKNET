"""V3 s1.53: monthly QBO winds and solar F10.7 table for the 18-80 km model (F1a), capped at 2023 (year locks).

    python scripts/global/build_qbo_f107.py [--raw data/raw/indices_v3] [--out data/kit/v3/indices/qbo_f107_to2023.npz]
    python scripts/global/build_qbo_f107.py --test

Sources (public, monthly, in --raw): singapore.dat (FU Berlin / KIT, Singapore radiosonde zonal wind, 0.1 m/s, from 1987),
qbo.data (NOAA PSL, 30 hPa equatorial zonal-mean wind, m/s, from 1948; used as a cross-check) and solar.data (NOAA PSL,
F10.7 in 0.1 sfu). Rows after LAST_YEAR are dropped while parsing and never kept, printed or written.
Output: ym (year * 12 + month - 1), u<level> (m/s) for the Singapore levels, u30_psl (m/s), f107 (sfu); NaN = missing.
"""
import argparse
import os
import sys

import numpy as np

LAST_YEAR = 2023
LEVELS = (10, 15, 20, 30, 40, 50, 70)


def parse_psl(text, scale=1.0, last=LAST_YEAR):
    """PSL correlation-table format: first line 'y0 y1', then 'year v1..v12' rows, then -999 and notes -> {ym: value}."""
    lines = text.splitlines()
    miss = None
    out = {}
    for ln in lines[1:]:
        t = ln.split()
        if len(t) == 13 and t[0].isdigit() and len(t[0]) == 4:
            y = int(t[0])
            if y > last:
                continue
            for m, v in enumerate(t[1:]):
                out[y * 12 + m] = float(v)
        elif len(t) == 1 and miss is None:
            try:
                miss = float(t[0])
            except ValueError:
                pass
    return {k: (np.nan if miss is not None and v == miss else v * scale) for k, v in out.items()}


def parse_singapore(text, last=LAST_YEAR):
    """Blocks: a year line, a 'hPa JAN..DEC' header, then 'level v1..v12' (0.1 m/s; non-numeric or blank = missing)
    -> {level: {ym: m/s}}. Years after `last` are skipped."""
    out = {}
    year = None
    for ln in text.splitlines():
        t = ln.split()
        if len(t) == 1 and t[0].isdigit() and len(t[0]) == 4:
            year = int(t[0])
            continue
        if year is None or year > last or not t or not t[0].isdigit() or t[0] == str(year):
            continue
        lev = int(t[0])
        vals = t[1:]
        if len(vals) != 12:   # shortcut: a short row (missing months at the end) is skipped whole; none seen up to 2023
            continue
        for m, v in enumerate(vals):
            try:
                out.setdefault(lev, {})[year * 12 + m] = int(v) / 10.0
            except ValueError:
                out.setdefault(lev, {})[year * 12 + m] = np.nan
    return out


def build(raw):
    rd = lambda n: open(os.path.join(raw, n), encoding="latin-1").read()
    sg = parse_singapore(rd("singapore.dat"))
    psl = parse_psl(rd("qbo.data"))
    sol = parse_psl(rd("solar.data"), scale=0.1)
    y0 = min(min(d) for d in sg.values())
    ym = np.arange(y0, LAST_YEAR * 12 + 12)
    col = lambda d: np.array([d.get(k, np.nan) for k in ym], np.float32)
    out = {"ym": ym, "u30_psl": col(psl), "f107": col(sol)}
    for lev in LEVELS:
        if lev in sg:
            out[f"u{lev}"] = col(sg[lev])
    assert ym.max() // 12 <= LAST_YEAR
    return out


def report(t):
    ok = ~np.isnan(t["u30"]) & ~np.isnan(t["u30_psl"])
    r = np.corrcoef(t["u30"][ok], t["u30_psl"][ok])[0, 1]
    f = t["f107"][~np.isnan(t["f107"])]
    y = t["ym"] // 12
    print(f"years {y.min()}-{y.max()}  months {len(y)}  levels {[k for k in t if k.startswith('u') and k[1:].isdigit()]}")
    print(f"u30 Singapore vs PSL: r {r:.3f} over {ok.sum()} months;  u30 range {np.nanmin(t['u30']):.1f}..{np.nanmax(t['u30']):.1f} m/s")
    print(f"F10.7 {f.min():.0f}..{f.max():.0f} sfu, mean {f.mean():.0f};  missing: " +
          ", ".join(f"{k} {int(np.isnan(v).sum())}" for k, v in t.items() if k != "ym"))
    return r, f


def selftest():
    psl = "  1990 2025\n1990" + " 1.0" * 11 + " -999.0\n2025" + " 9.0" * 12 + "\n  -999.0\n note\n"
    d = parse_psl(psl)
    assert d[1990 * 12] == 1.0 and np.isnan(d[1990 * 12 + 11]) and 2025 * 12 not in d
    sg = "header\n\n1990\nhPa JAN\n30" + " -125" * 12 + "\n50" + " 30" * 11 + " xx\n\n2024\nhPa JAN\n30" + " 999" * 12 + "\n"
    s = parse_singapore(sg)
    assert s[30][1990 * 12] == -12.5 and s[50][1990 * 12] == 3.0 and np.isnan(s[50][1990 * 12 + 11])
    assert all(k // 12 <= 2023 for v in s.values() for k in v)
    print("build_qbo_f107 selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw/indices_v3")
    ap.add_argument("--out", default="data/kit/v3/indices/qbo_f107_to2023.npz")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        return selftest()
    t = build(a.raw)
    r, f = report(t)
    if r < 0.8 or not 50 < f.mean() < 250:
        sys.exit(f"sanity check failed (r {r:.3f}, F10.7 mean {f.mean():.0f}): check the parser and units")
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists: new name needed")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    np.savez(a.out, **t)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
