"""mr.38 (rescue 10a): more spread for u and v at 12-18 km only, temperature untouched. No training.
Each member's distance from the member mean is multiplied by one factor from 12 km up (no change to 11 km, half of it at 11.5 km, so no step).
The factor is chosen on two of the years 2019, 2020, 2021 (lowest u + v CRPS 12-18 km, all seeds together) and scored on the third, three times.
Pass, on the three left-out years joined and the seeds averaged: u or v CRPS 12-18 km at least .3 % better with its range below 0, no other cell
more than 1 % worse with its range above 0, temperature cold tail unchanged. Raw nets only (b5 benches).
  python scripts/global/v3_mr38_hi12uv.py --arms b5_A b5_B b5_C [--factors 1.04 1.08 1.12] --out F.json [--smoke]
"""
import argparse, sys, time

sys.path[:0] = [".", "scripts/global"]
import numpy as np

import v3_served as S

YEARS = (2019, 2020, 2021)


def widen(x, f, H):
    """{var: (n, m, 44)} -> the same dict with wider u, v; f (n,) or one number; T is the same array"""
    g = np.interp(H, [11000., 12000.], [0., 1.]); f = np.broadcast_to(np.asarray(f, float), (len(x["u"]),))
    k = 1 + (f[:, None, None] - 1) * g; out = dict(x)
    for v in "uv":
        m = x[v].mean(1, keepdims=True); out[v] = np.where(g > 0, m + (x[v] - m) * k, x[v])
    return out


def pick(tot, year, factors):
    """tot (factors, n) summed u + v score -> {left-out year: factor chosen on the other two}"""
    return {q: factors[int(np.argmin(np.nanmean(tot[:, year != q], 1)))] for q in YEARS}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arms", nargs="+", required=True); ap.add_argument("--factors", type=float, nargs="+", default=[1.04, 1.08, 1.12])
    ap.add_argument("--out", required=True); ap.add_argument("--smoke", action="store_true"); a = ap.parse_args(); t0 = time.time()
    import rebuild_exp as RE
    from tempest.scoring import tail_thresholds as TT
    c, y, H, X = S.nets(a.arms, .25 if a.smoke else 1.); thr = TT.load()["thresholds"]; st = c.station.to_numpy(str); yr = c.year.to_numpy(); al = np.ones(len(c), bool)
    hi = RE.BAND["12-18 km"]; score = lambda e: {**RE.scores(e, y, al), **RE.tails(e, y, al, st, thr=thr)}  # noqa: E731
    uv = lambda e: sum(np.nanmean(S.crps(e[v][..., hi], y[v][:, hi]), 1) for v in "uv")  # noqa: E731
    tot = np.mean([[uv(widen(x, f, H)) for f in a.factors] for x in X], 0); f = pick(tot, yr, a.factors); fac = np.array([f[q] for q in yr])
    print("chosen factor per left-out year:", f, f"({time.time() - t0:.0f} s)", flush=True)
    s0, s1 = S.mean_cells([score(x) for x in X]), S.mean_cells([score(widen(x, fac, H)) for x in X]); r = {k: S.change(s0[k], s1[k], st) for k in s0 if np.isfinite(s0[k]).any()}
    tgt = ["crps u 12-18 km", "crps v 12-18 km"]; cold = [k for k in r if "T<q10" in k]
    if not set(tgt) <= set(r) or not cold:
        raise SystemExit(f"cells not found: {tgt} {cold}")
    for k, q in r.items():
        print(f"  {k:26s} {q[0]:+.2f} % ({q[1]:+.2f} .. {q[2]:+.2f})")
    win = [k for k in tgt if r[k][0] <= -.3 and r[k][2] < 0]; bad = [k for k, q in r.items() if q[0] > 1 and q[1] > 0]; same = all(abs(r[k][0]) < 1e-9 for k in cold); ok = bool(win and not bad and same)
    w = lambda k: f"{k} {r[k][0]:+.2f} % ({r[k][1]:+.2f} .. {r[k][2]:+.2f})"  # noqa: E731
    S.finish(a.out, "mr.38", ok, "; ".join(map(w, tgt)) + f" (need -.3 with range below 0); cells over 1 % worse: {bad or 'none'}; T cold tail {'unchanged' if same else 'CHANGED'}",
             {k: q for k, q in r.items()}, a.smoke, t0, factor_by_year={str(k): v for k, v in f.items()}, arms=a.arms, cases=len(c))


if __name__ == "__main__":
    main()
