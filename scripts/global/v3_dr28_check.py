"""V3 s1.138 (dr.28): three noise matrices at 24-34 km, run once through the served strat path on DEV 2022-23.
Both arms take the same bench 16-18 km members and the same seed (11), so they share means, spreads and the normal draws;
only the noise matrix differs. Scored on the IGRA balloons above 18 km (strat_rows, station + launch hour), as s1.112.
RULE (plan s1.138, set before the run): 2 km step CRPS better with CI < 0 for u, v, T at 24-30 and 30-34 km;
step sd ratio at 30-34 km within 0.90-1.10; per-height CRPS within 0.3 %.
    PYTHONPATH=. python -W ignore scripts/global/v3_dr28_check.py [--bench NAME] [--arm DIR] [--base DIR] --out FILE.json"""
import argparse, json, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import strat_ext as SE  # noqa: E402
from earthgram_global import heights  # noqa: E402
from tempest.output.strat_ext import EXT_M, VARS, StratExt  # noqa: E402
from v3_u2_strat_e2e import match, REB  # noqa: E402

STEPS = {"24-30": (24000, 26000, 28000), "30-34": (30000, 32000)}


def crps(x, y):
    """fair CRPS; x (n, M, ...), y (n, ...) -> (n, ...)."""
    M = x.shape[1]
    s = np.sort(x, 1)
    w = 2 * np.arange(1, M + 1) - M - 1
    return np.abs(x - y[:, None]).mean(1) - np.einsum("m,nm...->n...", w, s) / (M * (M - 1))


def change(a, b, gi, R):
    """% change of sum(a) vs sum(b) over cases with both finite; station-block bootstrap CI."""
    m = np.isfinite(a) & np.isfinite(b)
    A, B = (np.bincount(gi[m], q[m], gi.max() + 1) for q in (a, b))
    q = 100 * (A[R].sum(1) / B[R].sum(1) - 1)
    return [float(100 * (A.sum() / B.sum() - 1)), *map(float, np.percentile(q, [2.5, 97.5]))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", default="lr4nf4k_msw3a_lqm70s50_sshigh_uv")
    ap.add_argument("--arm", default="models/global/strat_v2_fit2021_sd3")
    ap.add_argument("--base", default="models/global/strat_v2_fit2021")
    ap.add_argument("--members", type=int, default=50)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = os.path.join(ROOT, a.out)
    if os.path.exists(out):
        sys.exit(f"{a.out} exists; never overwritten - pick a new --out")
    c = pd.read_csv(os.path.join(REB, "dev_cases.csv"))
    b = np.load(os.path.join(REB, a.bench + ".npz"))
    assert (b["case"] == c.case.to_numpy(str)).all()
    dev = c.year.isin([2022, 2023]).to_numpy()
    H = heights()
    ic = [int(np.flatnonzero(H == h)[0]) for h in SE.COND]
    d = SE.load_rows()
    ri = match(d, c)
    k = dev & (ri >= 0)
    cc, ri = c[k].reset_index(drop=True), ri[k]
    assert set(pd.to_datetime(cc.time_utc).dt.year) <= {2022, 2023}
    n, M = len(cc), a.members
    obs = {v: d[v + "_e"][ri].astype(np.float64) for v in VARS}
    top = {v: b[v][k][:, :M][:, :, ic].astype(np.float64) for v in VARS}
    good = np.all([np.isfinite(top[v].reshape(n * M, 3)).all(1) for v in VARS], 0)
    tab = SE.qbo_table()
    rep = lambda x: np.repeat(np.asarray(x), M)
    when = pd.DatetimeIndex(pd.to_datetime(cc.time_utc)).floor("h").to_numpy("datetime64[h]")

    def run(bundle):
        ext = StratExt(os.path.join(ROOT, bundle))
        s = {v: np.full((n * M, len(EXT_M)), np.nan) for v in VARS}
        o = SE.sample_ext(ext, rep(cc.lat)[good], rep(cc.lon)[good], rep(when)[good], rep(cc.elev)[good],
                          {v: top[v].reshape(n * M, 3)[good] for v in VARS}, tab, seed=11)
        for v in VARS:
            s[v][good] = o[v]
        return ext, {v: s[v].reshape(n, M, -1) for v in VARS}

    ea, A = run(a.arm)
    eb, B = run(a.base)
    assert ea.sd3 is not None and eb.sd3 is None, "arm must carry the dr.28 keys, base must not"
    us, gi = np.unique(cc.station.to_numpy(), return_inverse=True)
    R = np.random.default_rng(0).integers(0, len(us), (2000, len(us)))
    at = lambda h: int(np.flatnonzero(EXT_M == h)[0])
    res, ok = {"bench": a.bench, "arm": a.arm, "base": a.base, "n": n, "stations": len(us), "members": M}, []
    for v in VARS:
        t = obs[v]
        ca, cb = crps(A[v], t), crps(B[v], t)
        ph = change(np.nanmean(ca, 1), np.nanmean(cb, 1), gi, R)
        ok.append(abs(ph[0]) <= 0.3)
        res[f"{v} per-height"] = ph
        print(f"{v} per-height CRPS {ph[0]:+.2f} [{ph[1]:+.2f}, {ph[2]:+.2f}] %", flush=True)
        for nm, lo in STEPS.items():
            st = lambda q: np.stack([q[..., at(h + 2000)] - q[..., at(h)] for h in lo], -1)
            tt, sa, sb = st(t), st(A[v]), st(B[v])
            cs = change(np.nanmean(crps(sa, tt), 1), np.nanmean(crps(sb, tt), 1), gi, R)
            w = np.isfinite(tt) & np.isfinite(sa).all(1) & np.isfinite(sb).all(1)
            rt = {q: float(s.transpose(0, 2, 1)[w].std() / tt[w].std()) for q, s in (("arm", sa), ("base", sb))}
            ok.append(cs[2] < 0)
            if nm == "30-34":
                ok.append(0.90 <= rt["arm"] <= 1.10)
            res[f"{v} steps {nm}"] = dict(crps=cs, sd_ratio=rt)
            print(f"{v} steps {nm} km CRPS {cs[0]:+.2f} [{cs[1]:+.2f}, {cs[2]:+.2f}] %, step sd ratio "
                  f"{rt['base']:.2f} -> {rt['arm']:.2f}", flush=True)
    res["verdict"] = "PASS" if all(ok) else "FAIL"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(res, open(out, "w"), indent=1)
    print(f"=> {res['verdict']}  (n {n}, stations {len(us)})")


if __name__ == "__main__":
    main()
