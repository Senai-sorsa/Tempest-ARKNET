"""Q3 (handover 2026-12-01 global mode F): corrected HRES (mode F global) vs B3 against real IGRA balloons.

    python scripts/global/modeF_balloons.py --model results/MF_global/v4p300_do01.pt --year 2021 --out results/MF_global/balloons_do01_2021
    python scripts/global/modeF_balloons.py ... --year 2022 --confirm-test      # once per final candidate (logged)

Stations: the 44 comparison stations (data/kit/global_stations.csv; the locked holdout stations are not in data/igra_heights).
Each station goes to its nearest store point. Every HRES record whose valid hour equals a sounding hour (launch time rounded
to the hour) is one case. Heights: the balloon above its launch site, the model above its grid orography (the gap per
station is in cases.csv). Gaussian CRPS per height for u, v, T: F (corrector mean/sd on the HRES profile) and B3 (HRES +
per-lead/zone/column bias and sd, train years). F - B3 per band x variable (all leads, and per lead bin) with a
station-block bootstrap (2,000 draws). Gate (d): no band x variable cell with the 95 % interval above 0.
"""
import argparse
import datetime as _dt
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]

from tempest.forecast import modeF_global as mf                    # noqa: E402
from tempest.forecast import modeF_global_eval as ev               # noqa: E402
from tempest.profiles.to_heights import HEIGHTS, PROFILE           # noqa: E402

NH = len(HEIGHTS)
VARS = ("u", "v", "T")
STATIONS = os.path.join(ROOT, "data", "kit", "global_stations.csv")
B3_TABLE = os.path.join(ROOT, "results", "MF_global", "b3_tables_p100.npz")


def nearest(pts, lat, lon):
    def xyz(a, b):
        a, b = np.radians(a), np.radians(b)
        return np.stack([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)], -1)
    return int(np.argmax(xyz(pts["lat"], pts["lon"]) @ xyz(lat, lon)))


def b3_table(rows):
    if os.path.exists(B3_TABLE):
        with np.load(B3_TABLE) as t:
            return {k: t[k] for k in t.files}
    with np.load(rows) as z:
        r = {k: z[k] for k in ("fc", "obs", "lead_h", "lat", "lon", "year")}
    tab = ev.fit_baselines(r)
    np.savez(B3_TABLE, **tab)
    return tab


def cases(year, log=print):
    """-> dict fc (n, D), obs {u, v, T} (n, 44), lead_h, valid, lat, lon, oro (store point), station, elev (launch)."""
    from earthgram_global import load_station
    from tempest.geo import global_store as gs
    st = pd.read_csv(STATIONS)
    pts = gs.points(gs.STORE)
    snd = {}
    for s in st.itertuples():
        t, la, lo, el, p = load_station(os.path.join(ROOT, "data", "igra_heights", f"{s.station}.npz"))
        k = t.year == year
        hr = np.asarray(t[k].round("h"), "datetime64[h]")
        hr, first = np.unique(hr, return_index=True)                             # one sounding per hour
        snd[s.station] = dict(p=nearest(pts, s.lat, s.lon), hr=hr, elev=float(s.elev),
                              obs={v: p[v][k][first] for v in VARS})
    out = []
    for f in sorted(os.listdir(gs.HRES)):
        if len(f) != 10 or f[:4] != str(year):
            continue
        h = gs.hres(f[:6], gs.HRES)
        m, oro = mf.hres_month(h, pts)
        valid = np.asarray(h["valid"], "datetime64[h]")
        for sid, d in snd.items():
            i = np.flatnonzero(np.isin(valid, d["hr"]))
            if not len(i):
                continue
            j = np.searchsorted(d["hr"], valid[i])
            p = d["p"]
            fc, _ = gs.profiles(m, pts, np.array([p]), t=i, oro_m=oro[[p]])
            out.append(dict(fc=np.concatenate([fc[v][:, 0] for v in PROFILE], -1),
                            **{f"obs_{v}": d["obs"][v][j] for v in VARS},
                            lead_h=np.asarray(h["lead_h"])[i], valid=valid[i], lat=np.full(len(i), pts["lat"][p]),
                            lon=np.full(len(i), pts["lon"][p]), oro=np.full(len(i), oro[p]),
                            station=np.full(len(i), sid), elev=np.full(len(i), d["elev"])))
        log(f"{f[:6]}: {sum(len(q['lat']) for q in out)} cases")
    r = {k: np.concatenate([q[k] for q in out]) for k in out[0]}
    ok = np.isfinite(r["fc"]).all(1)
    return {k: v[ok] for k, v in r.items()}


def score(r, mu, sd, b3mu, b3sd, rng, nb=2000):
    """-> long table: lead bin (or 'all') x band x var: n cases, n stations, CRPS F, B3, skill, F - B3 and its interval."""
    band = ev.band_of_height()
    lb = np.array(list(ev.LEAD_BINS))[ev.lead_bin_index(np.round(r["lead_h"] / 24).astype(int))]
    rows = []
    for v in VARS:
        c = ev.var_cols(v)
        y = r[f"obs_{v}"] - r["fc"][:, c]
        cf, cb = mf.crps_gauss(mu[:, c], sd[:, c], y), mf.crps_gauss(b3mu[:, c], b3sd[:, c], y)
        for b in ev.BANDS:
            hb = band == b
            for L in ["all", *ev.LEAD_BINS]:
                k = np.ones(len(lb), bool) if L == "all" else lb == L
                F, B = cf[k][:, hb], cb[k][:, hb]
                ok = np.isfinite(F) & np.isfinite(B)   # audit AUD-115: a NaN B3 height would poison the band mean
                cnt = ok.sum(1)
                use = cnt > 0
                if use.sum() < 5:
                    continue
                f = np.where(ok, F, 0).sum(1)[use] / cnt[use]                    # per-case mean over the heights it has
                g = np.where(ok, B, 0).sum(1)[use] / cnt[use]
                stn = r["station"][k][use]
                d, lo, hi = ev.boot_diff(f - g, stn, rng, nb)
                rows.append(dict(lead_bin=L, band=b, var=v, n=int(use.sum()), stations=len(np.unique(stn)),
                                 crps_F=float(f.mean()), crps_B3=float(g.mean()), skill_vs_B3=1 - f.mean() / g.mean(),
                                 d_vs_B3=d, lo_vs_B3=lo, hi_vs_B3=hi))
    return pd.DataFrame(rows)


def main():
    import torch
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rows", default="data/train/mfg_rows_p100.npz", help="train rows for the B3 table (cached once)")
    ap.add_argument("--confirm-test", action="store_true")
    g = ap.parse_args()
    if g.year >= 2026:
        raise SystemExit("never score 2026")
    if g.year < mf.VAL[0]:
        raise SystemExit("balloon scoring is for the validation (2021) or test (2022) year")
    if os.path.exists(os.path.join(g.out, "balloons.csv")):
        raise SystemExit(f"{g.out} already holds results: use a new --out")
    if g.year >= mf.TEST[0]:
        if not g.confirm_test:
            raise SystemExit("the test year needs --confirm-test (score it once per final candidate)")
        with open(ev.TEST_LOG, "a") as fh:
            fh.write(f"{_dt.datetime.now().isoformat(timespec='seconds')} BALLOONS model={g.model} year={g.year} out={g.out}\n")
    os.makedirs(g.out, exist_ok=True)
    ck = torch.load(g.model, map_location="cpu", weights_only=False)
    if ck.get("clim"):
        raise SystemExit("clim-prior models are not supported here")
    tab = b3_table(g.rows)
    r = cases(g.year)
    mu, sd = mf.predict(ck, mf.inputs(r))
    m = dict(lead_d=np.round(r["lead_h"] / 24).astype(int), zone=ev.zone(r["lat"]))
    b3mu, b3sd = ev.baseline_params(tab, m, "B3")
    df = score(r, mu, sd, b3mu, b3sd, np.random.default_rng(0))
    df.to_csv(os.path.join(g.out, "balloons.csv"), index=False)
    pd.DataFrame(dict(station=r["station"], elev=r["elev"], oro=r["oro"])).groupby("station").agg(
        n=("elev", "size"), launch_m=("elev", "first"), grid_oro_m=("oro", "first")).to_csv(os.path.join(g.out, "cases.csv"))
    pd.set_option("display.width", 200)
    print(df[df.lead_bin == "all"].to_string(index=False))
    bad = df[df.lo_vs_B3 > 0]
    print(f"cases {len(r['lat'])}, stations {len(np.unique(r['station']))}; cells significantly worse than B3: {len(bad)}"
          f" (all-lead: {int((bad.lead_bin == 'all').sum())})")


if __name__ == "__main__":
    main()
