"""I17b (follow-up to 0g6): is the small upper-air wind gain of the climate-index analog real out of time?
0g6 (DEV 2022-23, balloons) closed I17 on its v 1-5 / 5-12 rule, but 'all x1' gave u 5-12 -0.62 %, u 12-18 -0.82 %,
v 12-18 -0.42 % with CI < 0. That pattern was found on DEV, so it is re-tested on data that never touched DEV:
queries = 3000 random training-store rows of 2021 (ERA5 truth = the row's own target), analog library = rows <= 2020.
Rule (set before the run): 'all x1' replicates if u 5-12 or u 12-18 is <= -0.5 % with week-block CI < 0, and no
0-1 km cell is worse by > 0.5 % with CI > 0. Only <= 2021 data is read (store years 2022-23 are masked out).
    PYTHONPATH=. python scripts/global/i17b_oot2021.py [--n 3000] [--k 100] [--increment]
--increment (I17b2): the generator already has 'ad' (AO / AAO 5-day mean, T43), so the base becomes analog + ao, aao x1 and
the variants add NAO, PNA and MJO on top. Rule (set before): GX-I17c gets a GPU run only if 'all6 vs ao+aao' gives u or v
1-5 / 5-12 / 12-18 <= -0.3 % with week-block CI < 0 and no 0-1 km cell > +0.3 % worse with CI > 0.
"""
import argparse, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG
from h3a_ceiling import knn, DATA
from i17_index_analog import load_indices, crps, selfcheck


def block_ci(A, B, blk, rng, nb=1000):
    """Ratio change in % of mean(A)/mean(B), with a bootstrap over blocks."""
    us = np.unique(blk); ix = [np.flatnonzero(blk == u) for u in us]; bs = []
    for _ in range(nb):
        j = np.concatenate([ix[q] for q in rng.integers(0, len(us), len(us))])
        bs.append(100 * (np.nanmean(A[j]) / np.nanmean(B[j]) - 1))
    return 100 * (np.nanmean(A) / np.nanmean(B) - 1), *np.nanpercentile(bs, [2.5, 97.5])   # audit AUD-128


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=3000); ap.add_argument("--k", type=int, default=100)
    ap.add_argument("--increment", action="store_true")
    a = ap.parse_args()
    T = load_indices(); selfcheck(T)
    from tempest.output.global_atmosphere import GlobalAtmosphere
    from tempest.generator.sample import to_physical
    from tempest.scoring.score import physical_names
    f = GlobalAtmosphere("models/global/bundle_v3").aoa
    d = np.load(DATA, mmap_mode="r"); yr = d["year"][:]
    TG = d["target"]  # npz member: index once in memory, d["target"] re-reads the whole array per access
    lib = np.flatnonzero(yr <= 2020)
    qry = np.sort(np.random.default_rng(0).choice(np.flatnonzero(yr == 2021), a.n, replace=False))
    assert yr[lib].max() <= 2020 and (yr[qry] == 2021).all()
    Z = lambda ix: ((d["cond"][ix].astype(np.float64) - f["mu"]) / f["sd"] * f["w"]).astype(np.float32)
    I = lambda ix: T.reindex(pd.to_datetime(d["row_time"][ix]).normalize()).to_numpy(np.float32)
    Zr, Zq, Ir, Iq = Z(lib), Z(qry), I(lib), I(qry)
    assert np.isfinite(Ir).all() and np.isfinite(Iq).all()
    sd = np.abs(Zr).std(0); scale = float(np.median(sd[sd > 0]))
    names = physical_names(); H = EG.heights(); col = {v: [names.index(f"{v}_{int(h)}") for h in H] for v in EG.VARS}
    Yq = to_physical(TG[qry].astype(np.float32))
    tq = pd.to_datetime(d["row_time"][qry]); week = (tq.dayofyear.to_numpy() - 1) // 7
    print(f"2021 queries {len(qry)}, library {len(lib)} rows <= 2020, {len(np.unique(week))} week blocks, scale {scale:.3f}", flush=True)
    variants = {"base": None, "all x1": (list(range(6)), 1.), "all x2": (list(range(6)), 2.), "tele x1": ([0, 1, 2, 3], 1.)}
    if a.increment:   # columns: nao pna ao aao rmm1 rmm2; base = what the model already sees (ao, aao)
        variants = {"base": ([2, 3], 1.), "all6 vs ao+aao": (list(range(6)), 1.), "nao+pna vs ao+aao": ([0, 1, 2, 3], 1.),
                    "mjo vs ao+aao": ([2, 3, 4, 5], 1.)}
    res = {}
    for name, sp in variants.items():
        nb = knn(Zq, Zr, a.k) if sp is None else knn(np.hstack([Zq, sp[1] * scale * Iq[:, sp[0]]]),
                                                     np.hstack([Zr, sp[1] * scale * Ir[:, sp[0]]]), a.k)
        X = np.stack([to_physical(TG[np.sort(lib[nb[j]])].astype(np.float32)) for j in range(len(qry))])
        res[name] = {v: crps(X[:, :, col[v]], Yq[:, col[v]]) for v in EG.VARS}; print(f"{name}: done", flush=True)
    rng = np.random.default_rng(0)
    bands = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}
    for name in list(variants)[1:]:
        out, up, bad = [], False, False
        for v in EG.VARS:
            for b, (lo, hi) in bands.items():
                m = (H >= lo) & (H < hi)
                pt, l, h = block_ci(np.nanmean(res[name][v][:, m], 1), np.nanmean(res["base"][v][:, m], 1), week, rng)
                if a.increment:
                    up |= b != "0-1" and v in ("u", "v") and pt <= -0.3 and h < 0
                    bad |= b == "0-1" and pt > 0.3 and l > 0
                else:
                    up |= v == "u" and b in ("5-12", "12-18") and pt <= -0.5 and h < 0
                    bad |= b == "0-1" and pt > 0.5 and l > 0
                out.append(f"{v}{b} {pt:+.2f}[{l:+.2f},{h:+.2f}]")
        print(f"\n== {name}: {'REPLICATES' if up and not bad else 'NO'}\n  " + "\n  ".join("  ".join(out[i:i + 4]) for i in range(0, len(out), 4)))


if __name__ == "__main__":
    main()
