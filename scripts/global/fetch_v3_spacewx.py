"""V3 stage 2 data: space-weather indices for JB2008 / HWM14 / MSIS presets (a few MB, public, no account).

    python -I scripts/global/fetch_v3_spacewx.py [--out data/raw/spacewx]

Files:
  SW-All.csv    CelesTrak daily F10.7 (obs / adj, 81-day centred), Ap, Kp, 1957 on
  SOLFSMY.TXT   JB2008 solar indices (F10, S10, M10, Y10 and 81-day means), Space Environment Technologies
  DTCFILE.TXT   JB2008 geomagnetic temperature change (dTc, hourly per day)
Every row dated 2026 or later is dropped while the file streams in, before anything is written, so no 2026 value
reaches disk (the hard lock). An existing output is never overwritten: a new file gets a _<n> suffix.
"""
import argparse
import os
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LAST_YEAR = 2025
SRC = {
    "SW-All.csv": "https://celestrak.org/SpaceData/SW-All.csv",
    "SOLFSMY.TXT": "https://sol.spacenvironment.net/jb2008/indices/SOLFSMY.TXT",
    "DTCFILE.TXT": "https://sol.spacenvironment.net/jb2008/indices/DTCFILE.TXT",
}


def year_of(name, line):
    """Year of a data row, or None for a header / comment line (kept)."""
    s = line.strip()
    if not s or s.startswith("#"):
        return None
    if name == "SW-All.csv":
        y = s[:4]
    elif name == "DTCFILE.TXT":
        p = s.split()
        y = p[1] if len(p) > 1 and p[0] == "DTC" else ""
    else:
        y = s.split()[0]
    if not (len(y) in (2, 4) and y.isdigit()):
        return None
    y = int(y)
    return y + (1900 if y >= 50 else 2000) if y < 100 else y


def fetch(name, url, out):
    req = urllib.request.Request(url, headers={"User-Agent": "tempest-spacewx"})
    with urllib.request.urlopen(req, timeout=120) as r:
        text = r.read().decode("ascii", "replace")
    keep, n_drop, last = [], 0, None
    for line in text.splitlines():
        y = year_of(name, line)
        if y is not None and y > LAST_YEAR:
            n_drop += 1
            continue
        if y is not None:
            last = y
        keep.append(line)
    dst = os.path.join(out, name)
    k = 1
    while os.path.exists(dst):
        stem, ext = os.path.splitext(name)
        dst = os.path.join(out, f"{stem}_{k}{ext}")
        k += 1
    with open(dst, "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(keep) + "\n")
    print(f"{name}: {len(keep)} lines kept (last year {last}), {n_drop} rows after {LAST_YEAR} dropped -> {dst}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "raw", "spacewx"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for name, url in SRC.items():
        try:
            fetch(name, url, a.out)
        except Exception as e:  # one source down must not stop the others
            print(f"{name}: FAILED ({e})")


if __name__ == "__main__":
    main()
