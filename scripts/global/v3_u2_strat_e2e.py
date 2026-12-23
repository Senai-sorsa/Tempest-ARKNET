"""V3 s1.112 (U2): 19-34 km end to end on DEV 2022-23. The bench's 16-18 km members (default: the GX25b recipe output
lr4nf4k_msw3a_lqm70s50_sshigh_uv) feed strat_ext; scored on the same IGRA balloons above 18 km (strat_rows, station + hour).
Arms: 'strat' = --bundle fed with the model top; 'oracle' = --bundle fed with the balloon's own 16-18 km (what the model top
costs); 'v1' = --vs bundle fed with the model top; 'current' = the old std76 rule on the model top; 'clim' = station 1991-2020.
    PYTHONPATH=. python -W ignore scripts/global/v3_u2_strat_e2e.py [--bench NAME] [--bundle ...] [--vs ...] --out DIR"""
import argparse, json, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import strat_ext as SE  # noqa: E402
from earthgram_global import heights  # noqa: E402
from tempest.output.strat_ext import EXT_M, VARS, StratExt  # noqa: E402

REB = os.path.join(ROOT, "data", "kit", "rebuild")


def match(d, c):
    """cases -> row index in strat_rows (station + launch hour), -1 if none."""
    name_to_st = {n: i for i, n in enumerate(d["station"])}
    key = pd.Series(np.arange(len(d["time"])), index=pd.MultiIndex.from_arrays([d["st"], pd.DatetimeIndex(d["time"])]))
    key = key[~key.index.duplicated()]
    ct = pd.DatetimeIndex(pd.to_datetime(c.time_utc)).floor("h")
    st = c.station.map(name_to_st)
    return np.array([key.get((int(s), t), -1) if s == s else -1 for s, t in zip(st, ct)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", default="lr4nf4k_msw3a_lqm70s50_sshigh_uv")
    ap.add_argument("--bundle", default="models/global/strat_v2_fit2021")
    ap.add_argument("--vs", default="models/global/strat_v1")
    ap.add_argument("--members", type=int, default=50)
    ap.add_argument("--out", default="data/kit/v3/upper/strat_e2e_s1_112")
    a = ap.parse_args()
    out = os.path.join(ROOT, a.out)
    if os.path.exists(out):
        sys.exit(f"{a.out} exists; never overwritten - pick a new --out")
    c = pd.read_csv(os.path.join(REB, "dev_cases.csv"))
    b = np.load(os.path.join(REB, a.bench + ".npz"))
    assert (b["case"] == c.case.to_numpy(str)).all()
    dev = c.year.isin([2022, 2023]).to_numpy()            # the old dev_cases.csv still holds 2024 rows: never scored
    H = heights()
    ic = [int(np.flatnonzero(H == h)[0]) for h in SE.COND]
    d = SE.load_rows()
    ri = match(d, c)
    k = dev & (ri >= 0)
    cc, ri = c[k].reset_index(drop=True), ri[k]
    assert set(cc.year) <= {2022, 2023} and set(pd.to_datetime(cc.time_utc).dt.year) <= {2022, 2023}
    print(f"DEV cases {dev.sum()}, matched to a balloon in strat_rows {len(cc)}", flush=True)
    obs = {v: d[v + "_e"][ri] for v in VARS}
    otop = {v: d[v + "_c"][ri] for v in VARS}
    M = a.members
    top = {v: b[v][k][:, :M][:, :, ic].astype(np.float64) for v in VARS}       # (n, M, 3)
    n = len(cc)
    good = np.all([np.isfinite(top[v].reshape(n * M, 3)).all(1) for v in VARS], 0)
    tab = SE.qbo_table()
    rep = lambda x: np.repeat(np.asarray(x), M)
    when = pd.DatetimeIndex(pd.to_datetime(cc.time_utc)).floor("h").to_numpy("datetime64[h]")

    def from_model(bundle):
        ext = StratExt(os.path.join(ROOT, bundle))
        s = {v: np.full((n * M, len(EXT_M)), np.nan, np.float32) for v in VARS}
        o = SE.sample_ext(ext, rep(cc.lat)[good], rep(cc.lon)[good], rep(when)[good], rep(cc.elev)[good],
                          {v: top[v].reshape(n * M, 3)[good] for v in VARS}, tab, seed=11)
        for v in VARS:
            s[v][good] = o[v]
        return {v: s[v].reshape(n, M, -1) for v in VARS}

    srcs = {"strat": from_model(a.bundle), "v1": from_model(a.vs)}
    ext = StratExt(os.path.join(ROOT, a.bundle))
    srcs["oracle"] = {v: np.empty((n, M, len(EXT_M)), np.float32) for v in VARS}
    for m in range(M):
        s = SE.sample_ext(ext, cc.lat.to_numpy(), cc.lon.to_numpy(), when, cc.elev.to_numpy(), otop, tab, seed=1000 + m)
        for v in VARS:
            srcs["oracle"][v][:, m] = s[v]
    srcs["current"] = SE.current_ext(top, cc.elev.to_numpy())
    rng = np.random.default_rng(7)
    srcs["clim"] = SE.clim(d, cc.station.map({nm: i for i, nm in enumerate(d["station"])}).to_numpy(),
                           pd.to_datetime(cc.time_utc), rng, M)
    # model top vs balloon top at 18 km: the input error the extension inherits
    top_err = {v: dict(bias=float(np.nanmean(np.nanmean(top[v][:, :, -1], 1) - otop[v][:, -1])),
                       mae=float(np.nanmean(np.abs(np.nanmean(top[v][:, :, -1], 1) - otop[v][:, -1]))),
                       spread=float(np.nanmean(np.nanstd(top[v][:, :, -1], 1)))) for v in VARS}
    os.makedirs(out)
    pd.set_option("display.width", 220)
    r, dd = SE.score(srcs, obs, cc.station.to_numpy(), rng)
    r.to_csv(os.path.join(out, "scores.csv"), index=False)
    dd.to_csv(os.path.join(out, "deltas.csv"), index=False)
    json.dump({"bench": a.bench, "bundle": a.bundle, "vs": a.vs, "n": n, "members": M, "top18_err": top_err},
              open(os.path.join(out, "manifest.json"), "w"), indent=1)
    print(f"18 km model top vs balloon: {json.dumps(top_err)}")
    print(f"\nscores\n{r.round(3).to_string(index=False)}\n\ndeltas (strat - base)\n{dd.round(3).to_string(index=False)}")


if __name__ == "__main__":
    main()
