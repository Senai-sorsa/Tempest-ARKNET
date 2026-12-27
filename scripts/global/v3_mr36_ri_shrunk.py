"""mr.36 (rescue 4): the turbulence-true columns of s1.207 / s1.215 with ONE near-ground weight set and noise-shrunk targets.
  form A  strong limit (Ri up to .5, floor at the balloons' 90 % level); form B  (Ri up to .25, 75 % level), as in s1.215.
Near-ground link = mean over cases of rank(wind feature) x rank(T feature), five pairs, three latitude belts. The balloon link of a belt is a
mean of few cases, so it is pulled towards the mean of the three belts by the part of its variance that is sampling noise (station
bootstrap). One set of five weights is moved until the members' links meet these targets, on one half of the stations, and used on the other
half, both ways: no station is scored by its own fit. The Ri and lapse limits come from balloons up to 2018, none within 200 km of a scored station.
Pass, mean of the seeds: low-Ri excess (rule 1 of s1.207) 2 or less; mean |link error| over the 15 cells not above the 95 % point of what a
perfect model gets (the balloon replaced by a random member of the repaired set); no CRPS or tail cell more than 1 % worse with its range above 0.
--per-belt (third try, after A and B failed on the link with the same leftover): a weight set for each belt, same targets, halves and rule.
--fit-floor (fourth try, after A per belt met the link and missed Ri by .04): the lapse floor too is chosen on the fitting half, the weakest of
FLOORS whose low-Ri excess there is 1.8 or less (the strongest if none is); the limit on the scored half stays 2.
  python scripts/global/v3_mr36_ri_shrunk.py --form A|B --arms b5_A b5_B b5_C --out F.json [--smoke]
"""
import argparse, sys, time

sys.path[:0] = [".", "scripts/global"]
import numpy as np

import v3_served as S

FLOORS = (.9, .925, .95, .975)
FORMS = {"A": dict(top=.5, floor=.9), "B": dict(top=.25, floor=.75)}


def by_belt(v, belt):
    """(n, 5) -> (5, 3) means per belt, NaN where a belt has no case"""
    return np.stack([np.nanmean(v[belt == b], 0) if np.isfinite(v[belt == b]).any() else np.full(v.shape[1], np.nan) for b in range(3)], 1)


def shrunk(TG, belt, st, n=400, seed=5):
    """balloon links per case (n, 5) -> (targets (5, 3), raw means, share of the belt difference that is kept (5, 3))"""
    us = np.unique(st); rows = {s: np.flatnonzero(st == s) for s in us}; rng = np.random.default_rng(seed); raw = by_belt(TG, belt); bs = []
    for _ in range(n):
        k = np.concatenate([rows[s] for s in rng.choice(us, len(us))]); bs.append(by_belt(TG[k], belt[k]))
    se2 = np.maximum(np.nanvar(np.array(bs), 0), 1e-12); w = np.where(np.isfinite(raw), 1 / se2, 0); mid = (w * np.nan_to_num(raw)).sum(1, keepdims=True) / w.sum(1, keepdims=True)
    tau2 = np.maximum(np.nanvar(raw, 1, ddof=1) - np.nanmean(se2, 1), 0)[:, None]; keep = tau2 / (tau2 + se2)
    return mid + keep * (raw - mid), raw, keep


def fit(C0, RW, RT, tg, belt, steps=30, per_belt=False):
    """one weight set (5,), or one per belt (3, 5), by the small steps of s1.207; C0 (s, n, M, M), RW / RT (s, n, M, 5) over seeds s"""
    from scipy.optimize import linear_sum_assignment
    w = np.zeros((3, 5)); miss = np.zeros(5)
    for it in range(steps):
        L = np.empty((*C0.shape[:2], 5))
        for s in range(C0.shape[0]):
            for i in range(C0.shape[1]):
                r, k = linear_sum_assignment(C0[s, i] - (RW[s, i] * w[belt[i]]) @ RT[s, i].T); L[s, i] = (RW[s, i][r] * RT[s, i][k]).mean(0)
        gap = tg - by_belt(L.mean(0), belt); miss = np.nan_to_num(gap.T) if per_belt else np.nanmean(gap, 1); w = w + .0012 / (1 + it / 8) * miss
    return (w if per_belt else w[0]), miss


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--form", choices=sorted(FORMS), required=True); ap.add_argument("--arms", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--per-belt", action="store_true", help="one near-ground weight set per latitude belt"); ap.add_argument("--fit-floor", action="store_true", help="choose the lapse floor on the fitting half"); ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args(); t0 = time.time()
    import rebuild_exp as RE
    from tempest.output import turb_pair as TP
    from tempest.output.member_snap import load_bank
    from tempest.scoring import tail_thresholds as TT
    arms = a.arms[:1] if a.smoke else a.arms; c, y, H, X = S.nets(arms, .3 if a.smoke else 1.); ok = np.all([np.isfinite(y[v]).all(1) for v in "uvT"] + [np.isfinite(x[v]).all((1, 2)) for x in X for v in "uvT"], 0)
    c = c[ok].reset_index(drop=True); y = {v: y[v][ok] for v in y}; X = [np.stack([x[v][ok] for v in "uvT"], 2) for x in X]; Y = np.stack([y[v] for v in "uvT"], 1); lat, st = c.lat.to_numpy(float), c.station.to_numpy(str); belt = TP.belt(lat)
    B = load_bank(); keep = B["year"] <= 2018
    for r in c.drop_duplicates("station").itertuples():
        keep &= S.far(B["lat"], B["lon"], r.lat, r.lon)
    B = {k: v[keep] for k, v in B.items()}; us, ix = np.unique(st, return_inverse=True); half = np.random.default_rng(16).permutation(len(us))[ix] % 2
    F = [TP.ground_feats(x, H) for x in X]; yw, yt = TP.ground_feats(Y, H); TG = np.mean([(TP.ranks(yw[:, None], gw) * TP.ranks(yt[:, None], gt))[:, 0] for gw, gt in F], 0)
    RW, RT = (np.stack([TP.ranks(f[q], f[q]) for f in F]) for q in (0, 1)); C0 = np.stack([[TP.cost(q, H, np.zeros(5)) for q in x] for x in X]).astype(np.float32)
    print(f"{len(c)} cases, {len(us)} stations, bank {len(B['lat'])} balloons ({time.time() - t0:.0f} s)", flush=True); W, fits = np.zeros((2, 3, 5)), []
    for h in (0, 1):
        k = half != h; tg, raw, kp = shrunk(TG[k], belt[k], st[k]); W[h], miss = fit(C0[:, k], RW[:, k], RT[:, k], tg, belt[k], 8 if a.smoke else 30, a.per_belt); fits.append(dict(weights=(W[h] if a.per_belt else W[h][0]).tolist(), kept=kp.tolist(), left=miss.tolist()))
        print(f"  weights for half {h}: {np.round(W[h], 5)}, belt difference kept {np.round(np.nanmean(kp, 1), 2)}, left {np.round(miss, 2)} ({time.time() - t0:.0f} s)", flush=True)
    thr = TT.load()["thresholds"]; al = np.ones(len(c), bool); tgt = by_belt(TG, belt); rng = np.random.default_rng(7); Q, s0, s1 = [], [], []

    def parts(q):
        return {v: q[:, :, j] for j, v in enumerate("uvT")}

    frm = [dict(FORMS[a.form]) for _ in (0, 1)]
    for h in (0, 1) if a.fit_floor else ():   # weakest floor that meets 1.8 on the other half
        k = half != h; seen = {}
        for f in FLOORS:
            frm[h]["floor"] = f; seen[f] = float(np.mean([S.ri_excess(parts(TP.apply(x[k], lat[k], H, B, lim=2018, weights=W[h], **frm[h])), {v: y[v][k] for v in y}, H) for x in X]))
            if seen[f] <= 1.8:
                break
        fits[h].update(floor=frm[h]["floor"], floor_ri=seen); print(f"  floor for half {h}: {seen} ({time.time() - t0:.0f} s)", flush=True)

    def score(e):
        return {**RE.scores(e, y, al), **RE.tails(e, y, al, st, thr=thr)}
    for x, (gw, gt) in zip(X, F):
        Z = x.copy()
        for h in (0, 1):
            k = half == h; Z[k] = TP.apply(x[k], lat[k], H, B, lim=2018, weights=W[h], **frm[h])
        zw, zt = TP.ground_feats(Z, H); P = TP.ranks(zw, gw) * TP.ranks(zt, gt); L = by_belt(P.mean(1), belt); n = np.arange(len(P))
        pf = [np.nanmean(abs(L - by_belt(P[n, rng.integers(0, P.shape[1], len(P))], belt))) for _ in range(400)]
        Q.append(dict(ri=[S.ri_excess(parts(x), y, H), S.ri_excess(parts(Z), y, H)], link_before=float(np.nanmean(abs(by_belt((RW[len(Q)] * RT[len(Q)]).mean(1), belt) - tgt))), link=float(np.nanmean(abs(L - tgt))),
                      perfect95=float(np.quantile(pf, .95)), perfect_median=float(np.median(pf))))
        s0.append(score(parts(x))); s1.append(score(parts(Z))); print("  ", {k: np.round(v, 3).tolist() for k, v in Q[-1].items()}, f"({time.time() - t0:.0f} s)", flush=True)
    s0, s1 = S.mean_cells(s0), S.mean_cells(s1); r = {k: S.change(s0[k], s1[k], st) for k in s0 if np.isfinite(s0[k]).any()}; bad = [k for k, q in r.items() if q[0] > 1 and q[1] > 0]
    m = {k: float(np.mean([q[k] for q in Q])) for k in ("link", "link_before", "perfect95")}; ri = np.mean([q["ri"] for q in Q], 0); good = bool(ri[1] <= 2 and m["link"] <= m["perfect95"] and not bad)
    S.finish(a.out, "mr.36", good, f"form {a.form}{', weights per belt' if a.per_belt else ''}{', floor fitted' if a.fit_floor else ''}: low-Ri excess {ri[0]:.2f} -> {ri[1]:.2f} (limit 2); near-ground link error {m['link_before']:.3f} -> {m['link']:.3f} (a perfect model stays under {m['perfect95']:.3f} in 95 % of draws); "
             f"cells over 1 % worse: {bad or 'none'}", r, a.smoke, t0, seeds=Q, fits=fits, arms=arms, cases=len(c), form=a.form, per_belt=a.per_belt, fit_floor=a.fit_floor)


if __name__ == "__main__":
    main()
