"""V3 R3 truth (0pw): NDACC lidar temperature profiles from the Ames FFI 2110 text files (fetch_d9_ndacc_lidar.py).

    python scripts/global/parse_ndacc_lidar.py [--src data/raw/dl_ndacc_lidar] [--out data/raw/ndacc_lidar_T.npz] [--test]

Ames 2110 layout: line 1 = NLHEAD FFI; then ONAME, ORG, SNAME, MNAME, IVOL NVOL, DATE RDATE, DX1 DX2, XNAME1 (altitude,
the inner variable), XNAME2 (time, the outer one), NV, VSCAL, VMISS, NV names, NAUXV, ASCAL, AMISS, NAUXV names, then
comments up to NLHEAD. Data: per record X2, NAUXV aux values (the first = number of altitudes), then that many rows of
X1 + NV values. Values are read as one token stream, so wrapped lines do not matter. Missing = the raw value >= VMISS.
The temperature column is the variable named "...temperature..." that is not potential temperature, an error,
uncertainty or standard deviation, in K. Files with no such column (ozone, aerosol only) are counted and skipped.
Records after LAST_YEAR (2023) are dropped and never written. Output (new file, never overwrites): per profile site,
time (datetime64[m], the record's mean time), lat, lon, z_m (list of altitudes, m MSL) and T_K, as a flat table
(prof_start offsets into z_m / T_K).
"""
import argparse
import os
import re
import sys

import numpy as np

LAST_YEAR = 2023
_T = re.compile(r"temperature", re.I)
_NOT_T = re.compile(r"potential|error|uncertaint|std|sigma|deviation|resolution|flag|reference|a priori|apriori", re.I)


def parse(text):
    """Ames 2110 text -> dict(vnames, anames, records=[(x2, aux (NAUXV,), x1 (n,), v (n, NV))]) with scaling applied and
    missing as NaN; raises ValueError if the file is not FFI 2110."""
    lines = text.splitlines()
    off = next((n for n, ln in enumerate(lines[:3]) if re.match(r"^\s*\d+\s+\d{4}\b", ln)), None)
    if off is None:                                           # NDACC copies carry one descriptor line before NLHEAD FFI
        raise ValueError("no NLHEAD FFI line")
    lines = lines[off:]
    nlhead, ffi = (int(float(t)) for t in lines[0].split()[:2])
    if ffi != 2110:
        raise ValueError(f"FFI {ffi}")
    i = 9                                                     # lines[7] = DX1 DX2, lines[8] / [9] = XNAME1 / XNAME2
    nv = int(lines[i + 1].split()[0])
    vscal = np.array(lines[i + 2].split()[:nv], float)
    vmiss = np.array(lines[i + 3].split()[:nv], float)
    vnames = [s.strip() for s in lines[i + 4:i + 4 + nv]]
    j = i + 4 + nv
    na = int(lines[j].split()[0])
    ascal = np.array(lines[j + 1].split()[:na], float) if na else np.zeros(0)
    amiss = np.array(lines[j + 2].split()[:na], float) if na else np.zeros(0)
    anames = [s.strip() for s in lines[j + 3:j + 3 + na]]
    tok = np.array(" ".join(lines[nlhead:]).split(), dtype=object)
    vals = np.array([float(t) for t in tok]) if len(tok) else np.zeros(0)
    recs, k = [], 0
    while k + 1 + na <= len(vals):
        x2 = vals[k]
        aux = vals[k + 1:k + 1 + na].copy()
        n = int(aux[0]) if na else 0
        k += 1 + na
        if n <= 0 or k + n * (1 + nv) > len(vals):
            break
        blk = vals[k:k + n * (1 + nv)].reshape(n, 1 + nv)
        k += n * (1 + nv)
        v = blk[:, 1:].copy()
        v[v >= vmiss[None, :] * 0.999] = np.nan              # VMISS is the "larger than any real value" code
        aux = np.where(aux >= amiss * 0.999, np.nan, aux * ascal)
        recs.append((x2, aux, blk[:, 0], v * vscal[None, :]))
    return dict(vnames=vnames, anames=anames, records=recs)


def t_column(vnames):
    c = [i for i, s in enumerate(vnames) if _T.search(s) and not _NOT_T.search(s)]
    return c[0] if c else None


def _aux(anames, aux, pat):
    for i, s in enumerate(anames):
        if re.search(pat, s, re.I):
            return aux[i]
    return np.nan


def record_time(anames, aux):
    y, mo, d = (_aux(anames, aux, p) for p in (r"^year", r"^month", r"^day \(|^day$|^day\b(?! of)"))
    h, mi = _aux(anames, aux, r"^hour.*mean|^hour"), _aux(anames, aux, r"^minute.*mean|^minute")
    if not np.isfinite([y, mo, d]).all():
        return None
    h, mi = (0 if not np.isfinite(x) else int(x) for x in (h, mi))
    try:
        return np.datetime64(f"{int(y):04d}-{int(mo):02d}-{int(d):02d}T{min(h, 23):02d}:{min(mi, 59):02d}", "m")
    except ValueError:
        return None


def _selftest():
    hdr = ["30 2110", "PI", "ORG", "SITE LIDAR", "NDACC", "1 1", "2000 01 05  2001 01 01", "60.0 0.0",
           "Geometric altitude (meters above MSL)", "Day of Year (UT)", "3", "1 0.1 1", "99999 9999 99999",
           "Temperature (K)", "Temperature Error (K)", "Potential Temperature (K)", "7", "1 1 1 1 1 1 1",
           "999 9999 99 99 99 99 99", "Number of altitudes reported", "Year (UT)", "Month (UT)", "Day (UT)",
           "Hour - Mean (UT)", "Minute - Mean (UT)", "Latitude of observing station (degrees)", "0", "0"]
    hdr += [""] * (30 - len(hdr))
    data = ["5.25 2 2000 1 5 6 30 34", "30000 230 25 99999", "30060 99999 30 900", "6.5 1 2000 1 6",
            "7 0 45", "40000 250 20 800"]
    p = parse("\n".join(hdr + data))
    assert len(parse("\n".join(["PI  LIDAR  SITE  TEMPERATURE  05-JAN-2000"] + hdr + data))["records"]) == 2   # descriptor line first
    assert t_column(p["vnames"]) == 0, p["vnames"]
    (x2, aux, z, v), (_, aux2, z2, v2) = p["records"]
    assert x2 == 5.25 and list(z) == [30000, 30060] and v[0, 0] == 230 and np.isnan(v[1, 0]) and abs(v[0, 1] - 2.5) < 1e-9
    assert record_time(p["anames"], aux) == np.datetime64("2000-01-05T06:30") and list(z2) == [40000] and v2[0, 0] == 250
    assert t_column(["Ozone Number Density", "Derived Potential Temperature (K)"]) is None
    print("selftest ok", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default="data/raw/dl_ndacc_lidar")
    ap.add_argument("--out", default="data/raw/ndacc_lidar_T.npz")
    ap.add_argument("--test", action="store_true", help="selftest + a per-site / per-extension census, nothing written")
    a = ap.parse_args()
    _selftest()
    if os.path.exists(a.out) and not a.test:
        sys.exit(f"{a.out} exists: pick a new --out (never overwrite)")
    site_l, time_l, lat_l, lon_l, start, zs, ts = [], [], [], [], [], [], []
    census, dropped, n0 = {}, 0, 0
    for site in sorted(os.listdir(a.src)):
        sd = os.path.join(a.src, site)
        if not os.path.isdir(sd):
            continue
        for f in sorted(os.listdir(sd)):
            ext = f.rsplit(".", 1)[-1]
            c = census.setdefault((site, ext), [0, 0, 0, 0])            # files, with T, profiles kept, parse errors
            c[0] += 1
            try:
                with open(os.path.join(sd, f), encoding="latin-1") as fh:
                    p = parse(fh.read())
            except (ValueError, IndexError) as e:
                c[3] += 1
                continue
            j = t_column(p["vnames"])
            if j is None:
                continue
            c[1] += 1
            for x2, aux, z, v in p["records"]:
                t = record_time(p["anames"], aux)
                if t is None:
                    continue
                if t.astype("datetime64[Y]").astype(int) + 1970 > LAST_YEAR:
                    dropped += 1
                    continue
                T = v[:, j]
                ok = np.isfinite(T) & (T > 100) & (T < 400) & np.isfinite(z)
                if ok.sum() < 5:
                    continue
                c[2] += 1
                site_l.append(site)
                time_l.append(t)
                lat_l.append(_aux(p["anames"], aux, r"^latitude"))
                lon_l.append(_aux(p["anames"], aux, r"^longitude"))
                start.append(n0)
                zs.append(z[ok].astype(np.float32))
                ts.append(T[ok].astype(np.float32))
                n0 += int(ok.sum())
    for (s, e), (nf, nt, npf, ne) in sorted(census.items()):
        print(f"{s:20s} .{e}: {nf:5d} files, {nt:5d} with T, {npf:6d} T profiles, {ne} not 2110 / unreadable", flush=True)
    print(f"{len(time_l):,} T profiles, {n0:,} levels, {dropped} records after {LAST_YEAR} dropped", flush=True)
    if a.test or not time_l:
        return
    z = np.concatenate(zs)
    print(f"  altitude {np.percentile(z, 1):.0f}-{np.percentile(z, 99):.0f} m, time {min(time_l)} - {max(time_l)}", flush=True)
    tmp = a.out[:-4] + ".part.npz"
    np.savez(tmp, site=np.array(site_l), time=np.array(time_l, "datetime64[m]"), lat=np.array(lat_l, np.float32),
             lon=np.array(lon_l, np.float32), prof_start=np.array(start, np.int64), z_m=z, T_K=np.concatenate(ts))
    os.replace(tmp, a.out)
    print("wrote", a.out, flush=True)


if __name__ == "__main__":
    main()
