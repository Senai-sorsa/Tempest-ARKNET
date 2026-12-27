# Answer to task_017

answered 2026-12-25 06:05; check it before use

# task_017, Q1 only. Q2 and Q3 follow as a proposal.

## 1. Answer
The reader is below, ran on real nets, control near 0. A fall by a third is well outside seed noise, so the rule on `V3_SPRINT_PLAN.md:818` can stand, but "no belt up" must allow +3 directions.
I expect `mr84_nd64_v2` to miss: in an older pair of nets, doubling the noise numbers did not lower the count.

## 2. Evidence
All MEASURED, 6000 rows per belt, 70 held-out blocks, years to 2018. Order: tropics / 30-60 / polar. Directions in the 99 % set: 86 / 62 / 58. Control for <.5: at most .9 / 0 / 0.

| net | below .5 | below .67 | above 2 |
|---|---|---|---|
| mr16_base | 44.9 [43.5,46.0] / 22.1 [21.5,23.0] / 20.6 [19.0,21.0] | 52.0 / 30.2 / 26.1 | 10.8 / 8.1 / 8.1 |
| mr16_base2 (seed 100) | 46.3 [45.5,48.0] / 24.7 [24.0,25.5] / 19.1 [17.5,20.5] | 52.8 / 30.3 / 25.9 | 11.0 / 9.3 / 8.9 |
| seed change | +1.5 [+1.0,+3.5] / +2.6 [+1.0,+3.5] / -1.5 [-2.5,0] | +.8 / +.1 / -.2 | small |

**Limits, fixed before the net exists.**
- Fall by a third = -15 / -7.4 / -6.9. The seed difference is 1.5 / 2.6 / 1.5, so the fall is about 10, 2.8 and 4.6 times as large. Keep it, in at least 2 of 3 belts.
- "No belt up" = no belt more than +3 on <.5.
- "Under 10 % change = closed" is -4.5 / -2.2 / -2.1. At 30-60 that is smaller than the seed difference: a change between -2.2 and -3 there reads as no change.
- Compare against `mr16_base` only if the recipe is the same apart from noise size. The config sits on `i5e_base.toml`; that net reads 45.1 / 23.0 / 19.9, inside seed noise of `mr16_base`.
- The block ranges leave out seed noise; do not use them alone.

**What moves the count.**

| pair | change below .5 |
|---|---|
| 32 to 64 noise numbers (`e2_k1` to `e2_k1z64`, one net, width 192) | +.9 [0,+2.0] / +.1 [-1.5,+1.0] / -.5 [-2.0,+.5], from 61.3 / 39.3 / 35.0 |
| width 192 to 384 (`e2_k1w384`) | 63.0 / 38.3 / 34.0, no fall |
| 8k to 16k steps (`i5e_base16k` against `i5e_base`) | +2.1 / +2.4 / +.8 |
| width 768 (`i5e_w768_base`) | 45.4 / 25.3 / 21.2, no fall |

Number of nets in the file does move it (members of `mr16_base` and `mr16_base2`, read as subsets):

| nets pooled | below .5 |
|---|---|
| 1 | 60.3 / 36.4 / 32.7 and 65.0 / 40.2 / 35.6 |
| 2 | 52.6 / 30.6 / 27.0 |
| 4 | 44.9 / 22.1 / 20.6 |
| 8 | 36.0 / 17.1 / 13.4 |

So one net is much narrower than the file suggests, and disagreement between nets fills part of the gap. That filling is net error rather than learned weather spread (GUESS: I did not split it into between-net and within-net variance). **Always compare files with the same number of nets.** `>2` hardly changes with pooling up to 4 nets.

Reading: noise size, width and steps do not lower the count, which points to a weak loss signal on low-variance directions (GUESS, Q2.3 tests it). I would still let the one run go, since the evidence below has caveats.

## 3. What could make it wrong
- The 32/64 pair has one net each, width 192, one seed, an older bank and training years to 2021. At width 512 the answer could differ.
- Two seeds give one difference per belt, a rough size for seed noise.
- The count is sharp at .5; read <.67 beside it.
- The pooled 8-net row mixes two seeds of the same recipe.
- The bank part is taken exactly (mean and second moment), so the reader refuses configs that change the target per case (`depart_stab_n2`, `flow_scale`, `by_shear`, `depart_cond`, `op_mask`, `init`, `site_effect`).
- Not checked: RH, heights beyond the 99 % set, and whether narrow directions cost balloon CRPS.

## 4. Next experiment and rule
Run the reader on `mr16_base mr16_base2 mr84_nd64_v2` with the limits above. Under a 10 % change in every belt: noise size closed. Time: 56 s for one net, about 95 s for two, 241 s for five.

Command:
`.venv/Scripts/python scripts/global/v3_dircount_read.py --nets models/rebuild/mr16_base.pt models/rebuild/mr16_base2.pt models/rebuild/mr84_nd64_v2.pt --data data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25_tle2018.npz --config configs/rebuild/mr16_base.toml --rows 6000 --out <new file>`

`--out NONE` writes nothing; an existing file is refused.
Test ideas: `ratios` with net = target gives a count of 0; one direction shrunk to .3 of its variance is counted once.

## Script: `scripts/global/v3_dircount_read.py`

```python
"""Fine directions of a raw net against its own training target (mr.84, task_016 / task_017).

    python scripts/global/v3_dircount_read.py --nets REF.pt ARM.pt ... --data DATA.npz --config BASE.toml --rows 6000 --out OUT.json

Per belt, on held-out 14-day blocks <= 2018 (the split of train.py): covariance of u, v, T on the 44 heights around the net's mean, scaled by the target's sd.
net = the members; target = ERA5 row + bank departure on a share depart_prob of the rows. The bank part is exact (cell mean and second moment, no draw).
The blocks are cut in two halves at random. In one half the target's 99 % directions are kept and turned to those where net over target is lowest;
the ratio is then read in the other half. Counts: ratio < .5, < .67, > 2. Point = mean over SPLITS cuts and both ways; range = blocks drawn again inside each half.
All nets share rows, cuts and draws, so differences are paired. Control: one drawn target per row (own departure) in place of the net, on rows of OTHER blocks than the target it is read against; must be about 0.
--out NONE writes nothing."""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.getcwd())
BELTS = {"<30": (0, 30), "30-60": (30, 60), ">60": (60, 91)}; M, SPLITS, BOOT, KEEP = 16, 20, 200, .99
NAMES = ("<.5", "<.67", ">2", "in 99 %")
REFUSE = ("depart_stab_n2", "depart_flow_scale", "depart_by_shear", "depart_cond", "op_mask", "init", "site_effect")   # change the target in ways this file does not follow


def ratios(A1, C1, A2, C2, keep=KEEP):
    """directions of the target C1 that hold `keep` of its variance, turned to where A1 / C1 is extreme -> A2 / C2 along them, lowest first"""
    s = 1 / np.sqrt(np.diag(C1)); w = np.outer(s, s); A1, C1, A2, C2 = (x * w for x in (A1, C1, A2, C2))
    e, Q = np.linalg.eigh(C1); e, Q = e[::-1], Q[:, ::-1]; k = int(np.searchsorted(np.cumsum(e) / e.sum(), keep) + 1)
    L = Q[:, :k] / np.sqrt(e[:k]); R = L @ np.linalg.eigh(L.T @ A1 @ L)[1]; f = lambda C: np.einsum("ik,ij,jk->k", R, C, R)
    return f(A2) / np.maximum(f(C2), 1e-12)


def counts(r):
    return np.array([(r < .5).sum(), (r < .67).sum(), (r > 2).sum(), len(r)], float)


def read(A, C, nA, nC, half, w):
    """block sums A (net) and C (target), rows per block, half (bool per block), block weights -> counts, mean of both ways"""
    m = lambda S, n, h: np.tensordot(w * h, S, 1) / max((w * h * n).sum(), 1)
    p = [(m(A, nA, h), m(C, nC, h)) for h in (half, ~half)]
    return .5 * (counts(ratios(*p[0], *p[1])) + counts(ratios(*p[1], *p[0])))


def control(D, C, n, q, w):
    """as read(), with drawn targets D in place of the net and four groups of blocks q: chosen on D0 / C1, read on D2 / C3"""
    m = lambda S, g: np.tensordot(w * (q == g), S, 1) / max((w * (q == g) * n).sum(), 1)
    return counts(ratios(m(D, 0), m(C, 1), m(D, 2), m(C, 3)))


def halves(nb, rng, k=2):
    return rng.permutation(np.arange(nb) % k)


def main():
    p = argparse.ArgumentParser(); p.add_argument("--nets", nargs="+", required=True); p.add_argument("--data", required=True); p.add_argument("--config", required=True)
    p.add_argument("--rows", type=int, default=6000, help="per belt"); p.add_argument("--out", required=True); a = p.parse_args()
    if a.out != "NONE" and os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists")
    import torch
    from tempest.generator import train as TR
    from tempest.generator.sample import Sampler
    torch.set_num_threads(4); cfg = {**TR.DEFAULTS, **TR.load_config(a.config)}
    bad = [k for k in REFUSE if cfg.get(k)]
    if bad or not cfg["depart_bank"]:
        raise SystemExit(f"config: no departure bank, or target options this reader does not follow: {bad}")
    D = TR.load_npz(a.data); names = [str(x) for x in D["cond_names"]]; nh = len(TR.HEIGHTS); nk = 3 * nh
    if [str(x) for x in TR.PROFILE[:3]] != ["u", "v", "T"]:
        raise SystemExit("first three profile variables are not u, v, T")
    yr = np.asarray(D["year"]); old = np.flatnonzero((yr <= 2018) & (yr >= 1991)); cond, Y = D["cond"], D["target"]
    lat, ds, dc = (np.asarray(cond[:, names.index(c)], float) for c in ("lat", "doy_sin", "doy_cos")); doy = np.arctan2(ds, dc) / (2 * np.pi) * 365.25 % 365.25
    day = (yr.astype(np.int64) - 1970).astype("datetime64[Y]").astype("datetime64[D]").astype(np.int64) + np.minimum(doy.astype(np.int64), 364)
    vb = np.random.default_rng(12345).random(int(day[old].max()) // 14 + 2) < cfg["val_block_frac"]; held = old[vb[day[old] // 14]]   # same blocks as train.split
    S = {}
    for f in a.nets:
        ck = torch.load(f, map_location="cpu", weights_only=True); k = ck.get("members", [ck])[0]
        if list(k["cond_names"]) != names:
            raise SystemExit(f"{f}: other inputs than {a.data}")
        S[os.path.basename(f)[:-3]] = Sampler(ck, device="cpu"); ts = k["norm"]["ts"].numpy().astype(float)
    ref = next(iter(S))
    dep = TR.depart_tables(cfg["depart_bank"], cfg["depart_vars"], ts, lat, doy, Y.shape[1], cfg["depart_var_scale"], None, cfg["depart_demean"], cfg["depart_var_zmin"], cfg["depart_scale_anom"], cfg["depart_scale_zmax"],
                           cfg["depart_zone_scale"], cfg["depart_scale_zmin"], cfg["depart_scale_smooth"], cfg["depart_var_zmax"], cfg["depart_demean_zmin"], cfg["depart_scale_smooth_ramp"], cfg["depart_station_demean"], cfg["depart_col_trim"], cfg["depart_lowmode_gain"])
    cum = lambda x: np.cumsum(np.asarray(x, float).reshape(-1, 3, nh), 2).reshape(-1, nk)
    B = cum(dep["bank"][:, :nk] * ts[:nk]) * cfg["depart_scale"]; pr = cfg["depart_prob"]; mu_c, S_c = np.zeros((len(dep["cnt"]), nk)), np.zeros((len(dep["cnt"]), nk, nk))
    for c, (s, n) in enumerate(zip(dep["start"], dep["cnt"])):
        if n:
            mu_c[c], S_c[c] = B[s:s + n].mean(0), B[s:s + n].T @ B[s:s + n] / n
    out = {}; rng = np.random.default_rng(17)
    for belt, (lo, hi) in BELTS.items():
        ix = held[(abs(lat[held]) >= lo) & (abs(lat[held]) < hi)]; j = np.sort(rng.choice(ix, min(a.rows, len(ix)), False)); y = cum(Y[j][:, :nk]); ok = np.isfinite(y).all(1); j, y = j[ok], y[ok]
        kk = dep["key"][j]; ub, b = np.unique(day[j] // 14, return_inverse=True); nb = len(ub); n = np.bincount(b).astype(float); X = np.asarray(cond[j], np.float32); acc = {}
        cn = dep["cnt"][kk]; on = (rng.random(len(j)) < pr) & (cn > 0); draw = B[np.minimum(dep["start"][kk] + (rng.random(len(j)) * cn).astype(int), len(B) - 1)] * on[:, None]
        for name, net in S.items():
            torch.manual_seed(2); A, C, Dr = (np.zeros((nb, nk, nk)) for _ in range(3)); mean, var = np.zeros_like(y), None
            for g in range(nb):
                i = np.flatnonzero(b == g); P = cum(net(np.repeat(X[i], M, 0))[:, :nk]).reshape(len(i), M, nk); mu = P.mean(1); d = (P - mu[:, None]).reshape(-1, nk); A[g] = d.T @ d / (M - 1)
                e = y[i] - mu; q = pr * mu_c[kk[i]]; x = e.T @ q; C[g] = e.T @ e + x + x.T + pr * np.tensordot(np.bincount(kk[i], minlength=len(S_c)).astype(float), S_c, 1) - A[g] / M
                t = e + draw[i]; Dr[g] = t.T @ t - A[g] / M
            acc[name] = A, C, Dr
        r = np.random.default_rng(5); cuts = [halves(nb, r) == 0 for _ in range(SPLITS)]; quart = [halves(nb, r, 4) for _ in range(SPLITS)]; one = np.ones(nb); boots = []
        for _ in range(BOOT):
            h = halves(nb, r) == 0; w = np.zeros(nb)
            for g in (h, ~h):
                i = np.flatnonzero(g); w += np.bincount(r.choice(i, len(i)), minlength=nb)
            boots.append((h, w))
        out[belt] = dict(rows=len(j), blocks=nb, nets={}); base = None
        for name, (A, C, Dr) in acc.items():
            pt = np.mean([read(A, C, n, n, h, one) for h in cuts], 0); bt = np.array([read(A, C, n, n, h, w) for h, w in boots]); ct = np.mean([control(Dr, C, n, q, one) for q in quart], 0)
            base = (pt, bt) if name == ref else base
            out[belt]["nets"][name] = {m: dict(count=pt[i], range=[*np.percentile(bt[:, i], [2.5, 97.5])], control=ct[i], **({} if name == ref else dict(change=pt[i] - base[0][i], change_range=[*np.percentile(bt[:, i] - base[1][:, i], [2.5, 97.5])]))) for i, m in enumerate(NAMES)}
            for m, q in out[belt]["nets"][name].items():
                print(f"{belt:6s}{name:18s}{m:8s} {q['count']:5.1f} [{q['range'][0]:.1f}, {q['range'][1]:.1f}] control {q['control']:.1f}" + (f" | against {ref} {q['change']:+.1f} [{q['change_range'][0]:+.1f}, {q['change_range'][1]:+.1f}]" if "change" in q else ""), flush=True)
        print(f"{belt} {len(j)} rows, {nb} blocks", flush=True)
    if a.out != "NONE":
        with open(a.out, "x", encoding="utf-8") as f:
            json.dump(dict(row="mr.84 direction count", nets=a.nets, data=a.data, config=a.config, members=M, splits=SPLITS, boot=BOOT, belts=out), f, indent=1)


if __name__ == "__main__":
    import time; t0 = time.time()
    main(); print(f"{time.time() - t0:.0f} s")
```
