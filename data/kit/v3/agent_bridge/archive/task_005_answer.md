# Answer to task_005

answered 2026-12-24 21:01; check it before use

# Answer to task_005 (mr.48 repair, layer loss .3, mr.36 attack, six hardest cells)

All numbers: 2019-21 or earlier, CPU, inline diagnostics, no file written. "b5_x" means `data/kit/rebuild/b5_x.npz` (1538 cases, 44 stations). [a, b] is a 95 % range from resampling stations.

## 1. Answer in 3 lines or less

- **A:** 48 columns fail as sent (.162 against .141, limit .02) and pass once everything cut goes into the noise. All 16 judge cells are reachable, so my "12 of 16" clause is withdrawn; but today 6 of 16 miss, so **mr.48 is still a FAIL by its own rule: do not queue it as a pass.**
- **B:** the T link repair is right in shape in all belts and both seeds; the wind cost is seed noise. Today's splice at 11 km cuts the link again, so the next test is `mr33_lw3` with the dr.20 splice. **C:** the mr.36 repair is real (9.56 to about 2), but its pass at limit 2 is a coin toss (37 % of station resamples) and it hides too many unstable T layers.
- **D:** no cell shows a proven lasting station offset. v 1-5, v 5-12 and wind above q90 12-18 km look like all weather: they should lose their queue place.

## 2. Evidence

### A. mr.48

Fit data: `v3_mr48_memory.balloons(2009, 2018, hours, None, means=True)`, 674 stations (152 / 343 / 179 per belt), 500,054 balloons in 2016-18.

**Attack 1, half the columns.** Rms log error of (1 - likeness), fit 2016-17, tested on 2018, at 12 / 24 / 48 h and 100-300 / 300-600 / 600-1200 km:

| form | 12 h | 24 h | 48 h | 100-300 | 300-600 | 600-1200 | rule (each within .02) |
|---|---|---|---|---|---|---|---|
| four full fields | .141 | .053 | .028 | .138 | .057 | .049 | reference |
| 48 columns, plain cut (as sent) | .162 | .049 | .047 | .144 | .063 | .068 | **fails** (12 h by .001) |
| 72 columns, plain cut | .148 | .044 | .036 | .128 | .049 | .056 | passes |
| **60 km / 5 h field as full-rank noise, 48 columns for the other three, the cut part goes to the noise** | .131 | .057 | .027 | .142 | .057 | .047 | **passes** |
| same, 36 columns | .135 | .063 | .027 | .150 | .065 | .045 | passes |

I propose the bold row. 32 of its 144 belt x lag x band x (wind, T) ratios are still outside .9-1.1. The table is about .3 MB (float32).

**Attack 2, scales picked on 2018.** Right. Picked again with 2018 unseen (fit 2016, tested 2017): the four-field set is still first, mean error .0862; next .0877, .0880, .0915, .0924, .0925; without the 60 km field .2991. Seven of the eight sets were run; the 12-field grid was not. The first two are close, so the exact scales are weakly fixed; the 60 km field is not in doubt.

**Attack 3, clause (b).** Right, withdrawn. Size of the change between two draws over the balloon's, 2019-21, 130 pairs each (119 places for 24 h, 44 place pairs for 100-300 km), table fitted 2016-18. "Cap" is the same column spread with the balloons' own 2018 likeness, so perfect memory:

| band | 24 h now | 24 h cap | 24 h no memory | 100-300 km now | 100-300 km cap | 100-300 km no memory |
|---|---|---|---|---|---|---|
| wind 0-1 | 1.09 [.98, 1.23] | 1.10 | 1.32 | 1.04 | .93 | 1.59 |
| T 0-1 | **1.19 [1.02, 1.39]** | 1.08 | 1.84 | 1.04 | .96 | 1.60 |
| wind 1-5 | .96 | .95 | 1.28 | **1.11 [1.00, 1.25]** | .95 | 2.05 |
| T 1-5 | 1.07 | 1.02 | 1.65 | 1.10 | 1.00 | 1.88 |
| wind 5-12 | .93 | .93 | 1.33 | **1.22 [1.13, 1.33]** | 1.01 | 2.53 |
| T 5-12 | 1.09 | 1.04 | 1.63 | 1.05 | .96 | 1.62 |
| wind 12-18 | .96 | .90 | 1.50 | **1.17 [1.07, 1.30]** | 1.00 | 2.40 |
| T 12-18 | **1.14 [1.01, 1.29]** | 1.05 | 1.85 | 1.03 | .92 | 1.82 |

All 16 caps lie in .90-1.10, two at the edge (1.098 and .90). So 16 of 16 is a fair rule. Now 11 are inside; T 1-5 km at 100-300 km sits on the limit (1.10); the five bold cells miss.

**Attack 4, positive definiteness.** Values are a fixed linear map of independent normal draws, so the joint covariance over any places and times is non-negative definite by construction. The likeness must use the straight-line (chord) distance: Matern-3/2 with great-circle distance is not valid in general (space only, 400 points, smallest eigenvalue -2.2e-4 at L = 3000 km and -.71 at 9000 km; chord +8.7e-7 and +3e-8). At 1200 km the two distances differ by under .15 %.

**A fault of mine, found and fixed.** The belts' patterns had arbitrary signs and rotations, so two launches either side of 20 or 50 deg shared little memory (likeness at the same place .22 / .30). Turning each belt's patterns onto the middle belt's gives .71 / .91 (last lines of the fit code).

**Time and safety.** Busy machine, 4 threads: this noise 87 ms, today's `patterns` 356 ms, the generator's sample 166 ms. Scaled to the idle 131 ms: about 69 ms, so roughly 200 ms in all; **not measured idle**. Members are the same for 40, 100 and 300. Dealing leaves the values at each height unchanged; 0-5 km mean wind CRPS dealt / own is 1.003.

**What still fails.** At 100-300 km the likeness is too low in the two belts from 20 deg up, in the fit years too. It is not drift (balloon likeness steady 2013-18). Other weights, an extra (5 h, 300 km) field, and shorter fast fields ((3,900), (2,900), (3,600), with (14,450) or (14,600)) all leave the change 1.10-1.30 times too large there. So more scales are not the cure. Untested reasons: one table per belt pools unlike regions; balloon error sits in the zero-lag term; weather moves, which a sum of (time) x (space) terms cannot express.

**Code, ready to paste.** `keyed_memory.py` (needs `functools`, already imported):

```python
MIX, SMALL = ((20., 450.), (60., 900.), (5., 900.)), (5., 60.)     # hours, km


@functools.lru_cache(maxsize=16)
def _waves32(f):
    """wave vectors x L for the 3-D Matern-3/2 likeness (1 + d / L) exp(-d / L), d the chord"""
    r = np.geomspace(1e-3, 1e4, 20000); cdf = 2 / np.pi * (np.arctan(r) + r * (r * r - 1) / (1 + r * r) ** 2); d = _waves(f)
    return np.interp((np.arange(WAVES) + .5) / WAVES, cdf, r)[:, None] * (d / np.linalg.norm(d, axis=1, keepdims=True))


def _mix_nodes(t, s):
    j = np.arange(int(np.floor(t / s - 3)), int(np.ceil(t / s + 3)) + 1); w = np.exp(-np.abs(t / s - j)); return j, w / np.sqrt((w * w).sum())


def _key(seed, *k):
    return np.random.default_rng([int(seed), STREAM, 48, *(int(a) + 10 ** 6 for a in k)])


def mixed(M, seed, t, xyz, b, members):
    """-> (members, 3, 44) standard normal; M: rank (belt, 3), A (belt, 3, columns, 132), S (belt, 132, 132)"""
    out = []; p = xyz * KM / SMALL[1]; i = np.floor(p).astype(int); r = p - i
    cor = [(i + o, np.prod(np.where(o, r, 1 - r))) for o in np.ndindex(2, 2, 2)]; size = np.sqrt(sum(v * v for _, v in cor))
    for blk in range(-(-members // 100)):
        z = np.zeros((100, 132), np.float32); x = np.zeros((100, 132), np.float32)
        for j, w in zip(*_mix_nodes(t, SMALL[0])):
            for o, v in cor:
                z += np.float32(w * v / size) * _key(seed, 9, j, blk, *o).standard_normal((100, 132), np.float32)
        x += z @ M["S"][b].astype(np.float32)
        for f, (s, L) in enumerate(MIX):
            n = int(M["rank"][:, f].max()); g = _waves32(f) @ xyz * KM / L; q = (np.concatenate([np.cos(g), np.sin(g)]) / WAVES ** .5).astype(np.float32)
            y = sum(np.float32(w) * (_key(seed, f, j, blk).standard_normal((100, n, 2 * WAVES), np.float32) @ q) for j, w in zip(*_mix_nodes(t, s)))
            x += y @ M["A"][b, f, :n].astype(np.float32)
        out.append(x)
    return np.concatenate(out)[:members].reshape(members, 3, 44)
```

In `deal`, if `"S" in M`: `o = mixed(M, seed, hours(when), place(lat, lon), belt(M, lat), len(x))` in place of the pattern sum, then `rank` as now. The table also needs today's `belts` and `E` (used by `belt`); `load` turns whole-number arrays through unchanged, so `rank` stays an integer.

Fit code for `v3_mr48_memory.py`. `D` is `balloons(..., means=True)` with each station's columns divided by their own sd and reshaped to (n, 132); `cs = [lagcov(D, rows of belt b, km) for b in range(3)]`, `km = np.triu(km_table(D), 1)`:

```python
MIX, SMALL = ((20., 450.), (60., 900.), (5., 900.)), (5., 60.)
LAG = (12, 24, 48); KB = ((100, 300), (300, 600), (600, 1200)); W7 = np.array([4, 1, 3, 1, 4, 2, 1.]); CO = (SMALL,) + MIX


def mat(l, s):
    return (1 + l / s) * np.exp(-l / s)


def lagcov(D, ii, km):
    C0 = np.zeros((132, 132)); n0 = 0; T = []; X = []; dm = []
    for i in ii:
        C0 += D[i][5].T @ D[i][5]; n0 += len(D[i][5])
    C0 /= n0; s0 = np.sqrt(np.diag(C0))

    def add(ps):
        c = np.zeros((132, 132)); va = np.zeros(132); vb = va.copy(); n = s = 0
        for i, j, l in ps:
            _, p, q = np.intersect1d(D[i][4], D[j][4] - l, return_indices=True); a, b = D[i][5][p], D[j][5][q]
            c += a.T @ b; va += (a * a).sum(0); vb += (b * b).sum(0); n += len(p); s += len(p) * km[i, j]
        f = s0 / (va * vb) ** .25; return (c + c.T) / 2 * np.outer(f, f), s / max(n, 1)
    for l in LAG:
        T.append(add([(i, i, l) for i in ii])[0])
    for lo, hi in KB:
        I, J = np.where((km[np.ix_(ii, ii)] >= lo) & (km[np.ix_(ii, ii)] < hi))
        c, d = add([(ii[I[u]], ii[J[u]], 0) for u in np.random.default_rng(0).permutation(len(I))[:500]]); X.append(c); dm.append(d)
    return C0, T, X, dm


def phi(dm):
    p = np.array([[1] + [mat(l, s) for l in LAG] + [mat(d, L) for d in dm] for s, L in CO]); p[0, 1:] = 0; return p     # small field: noise at every lag used


def fitmix(cs, columns=48, it=300):
    rk = np.zeros((3, 3), int); A = np.zeros((3, 3, columns, 132)); S = []
    for b, (C0, T, X, dm) in enumerate(cs):
        ph = phi(dm); Cs = np.array([C0] + T + X); B = [C0 / 4] * 4; P = sum(np.multiply.outer(ph[j], B[j]) for j in range(4))
        for _ in range(it):
            for j in range(4):
                g = np.tensordot(W7 * ph[j], Cs - P + np.multiply.outer(ph[j], B[j]), 1) / (W7 * ph[j] ** 2).sum(); e, U = np.linalg.eigh((g + g.T) / 2)
                nb = (U * np.maximum(e, 0)) @ U.T; P += np.multiply.outer(ph[j], nb - B[j]); B[j] = nb
        d = 1 / np.sqrt(np.diag(sum(B))); B = [x * np.outer(d, d) for x in B]; E = [np.linalg.eigh(x) for x in B[1:]]
        cut = np.sort(np.concatenate([e for e, _ in E]))[-columns]; left = sum(B)
        for f, (e, U) in enumerate(E):
            k = e >= cut; rk[b, f] = k.sum(); A[b, f, :rk[b, f]] = (U[:, k] * np.sqrt(e[k])).T; left = left - A[b, f].T @ A[b, f]
        e, U = np.linalg.eigh(left); S.append((U * np.sqrt(np.maximum(e, 0))) @ U.T)
    for f in range(3):      # same streams in all belts: turn each belt's patterns onto the middle belt's, so neighbours across 20 / 50 deg agree
        n = rk[:, f].max()
        for b in (0, 2):
            U, _, Vt = np.linalg.svd(A[1, f, :n] @ A[b, f, :n].T); A[b, f, :n] = U @ Vt @ A[b, f, :n]
    return dict(rank=rk, A=A, S=np.array(S))
```

### B. Layer loss .3

Files b5_mr16_base, b5_mr16_base2, b5_mr33_lw3, b5_mr33_lw3_b2, b5_mr16_s100, b5_truth. Belts below 30 / 30-60 / above 60 deg: 552 / 482 / 504 cases.

**B1. Right in shape, with one small trade.** Rms gap of the whole 44 x 44 T correlation matrix (member departures against balloon departures, station mean out), base seed 1 / 2, then lw3 seed 1 / 2:

| belt | base | lw3 | balloon sampling noise |
|---|---|---|---|
| < 30 | .202 / .202 | .116 / .116 | .058 |
| 30-60 | .180 / .151 | .087 / .086 | .055 |
| > 60 | .098 / .098 | .071 / .074 | .050 |

- T at 8 km with T at 12 / 14 / 16 / 18 km, below 30 deg: balloons .07 / -.42 / -.55 / -.39; base .30 / -.02 / -.12 / -.08; lw3 .09 / -.38 / -.42 / -.25. The profile is right, about three quarters of the strength at the top.
- The trade: 0-1 km with 10-12.5 km goes from about right (gap -.04 / -.02) to too low (-.19 / -.21) below 30 deg, and to -.12 / -.14 at 30-60. No row of `layer_matrix` (train.py, dr.23) covers 0-1 or 10-12.5 km, so nothing holds that link.

**B2. The wind cost does not repeat.** `mr33_lw3_b2_score.json` is a PASS: link -.065 to -.507, change -.443 [-.473, -.412]; mean of the 15 cells -.105 % [-.272, .057] (seed 1: +.168 [-.032, .395]); no cell worse, no shadow-card fault. Seed 1 | seed 2 in %: CRPS v 5-12 +.49 | +.08; v 12-18 +.49 | +.01; v shear 0-1 +.65 | +.15; T 1-5 +.65 | -.20. So a warm-up or a tropics-only weight solves nothing, and tropics-only would lose the gain at 30-60 deg.

**B3. Today's fine-tune cuts it.**
- `mr16_s100` against its base: layer link (5-10 with 12.5-17 km) -.06 to +.14 below 30 deg, -.25 to -.10 at 30-60; matrix gap .202 to .262, .180 to .244, .098 to .139.
- Target the fine-tune sees, rebuilt from the b5 files (411 / 324 / 229 complete balloons; balloons themselves -.64 / -.73 / -.15 here). Independent member above 11 km: 0 in all belts for all four nets. Miss faded out by 15 km: +.12 to +.17 below 30 deg, also for lw3. So **a better base does not help while that splice stays.** Upper levels moved by the net's own member regression: base -.03 / -.28, base2 -.05 / -.36, lw3 -.46 / -.60, lw3_b2 -.46 / -.64 (below 30 / 30-60).
- That last line is not dr.20: dr.20 takes the T gain from balloons, and its card reports -.48 to -.51 in the target even with an old base. So the queued `q7_dr20_s100` is the right first test. What lw3 may add is a start that already agrees with that target.
- `layer_score` in a fine-tune uses the data before the splice while the main score uses the spliced target. With today's splice the two pull against each other.

### C. mr.36 (form A, fitted floor, b5_mr16_s100, 875 cases with balloon Ri; I reproduce your 1.91)

- **Few stations, heights, belts?** The raw excess is everywhere: 9.56 in all; 8.44 / 9.49 / 14.56 by belt; every height, nearly all from Ri below .25. After the step: 1.91 pooled but **3.17 / 2.48 / 6.65 by belt** (186 / 448 / 241 cases). The pooled number hides belt errors of opposite sign. Above 60 deg, 3.98 of the 6.65 is one cell, 12-18 km, where balloons have almost no low Ri.
- **Stations left out.** One at a time: 1.69 to 2.22. **Stations resampled: median 2.16 [1.50, 3.08]; 37 % of draws are at or under 2.** A perfect model gets median 1.01 and stays under 1.84 in 95 % of draws. So most of the repair is far beyond noise, but 1.91 / 1.95 / 1.98 against a limit of 2 decides nothing.
- **Training fault hidden: yes.** Layers steeper than 9.8 K/km per 1000, members | balloons: 1-2 km 41.7 | 6.9; 2-4 17.5 | 2.3; 4-8 20.7 | 2.0; 8-12 37.3 | 1.3; 12-18 18.0 | .2. They are about half of all low-Ri layers and the base net has them too. Lapse beyond 8.5 K/km is about right, so the fault is a tail that does not stop at the dry limit. The step sets that tail to exactly 0 and raises lapse beyond 8.5 at 8-12 km to 190 (balloons 163).
- Shuffling T between members of a case barely changes raw low Ri (79.9 to 83.4 at 1-2 km, 66.8 to 68.9 at 8-12): the net ties wind shear and stability inside a member no better than chance.
- **Should a loss fix it?** Not the one we have: `superadiabatic_weight` was tried as RA23a, c, d, e, f (`REBUILD_LOCAL_EXPERIMENTS.md` 6201, 6649, 6851-6870, 6901). It works on the layers but costs the cold tail (T below q10, 0-1 km: -3.1 to -1.7 %), because it also trims spread; on the ensemble mean it does nothing. dr.11 (cap as last T step) already covers iss.12. I propose no new loss.
- **Fresh check:** the same frozen table on open stations outside these 44, 2019-21, scored once, per belt.

### D. Six hardest cells (mean of b5_mr16_s100 / 200 / 300, 1538 cases; 2021: 524)

"Over reachable" is how far CRPS lies above what the net would get if the balloon were one of its own members. Offset and spread are per station, shrunk, picked on 2019-20 and scored on 2021; gain in % of the 2021 CRPS, minus is better or worse as marked.

| cell | over reachable 2019-21, % | gain from lasting offset, % | gain from lasting spread, % | station excess 2019-20 against 2021, corr. | reading |
|---|---|---|---|---|---|
| CRPS v 1-5 | +1.0 [-2.4, 4.4] | 0 | -.29 (worse) | -.10 | **weather, drop** |
| CRPS v 5-12 | +1.2 [-3.3, 5.5] | 0 | -.01 | +.26 | **weather, drop** |
| wind > q90 12-18 | +2.4 [-8.7, 13.3] | +.02 | -1.25 (worse) | -.23 | **weather, drop** |
| CRPS u 5-12 | +3.8 [.6, 6.7] | 0 | -.21 | -.14 | small real excess, not tied to place |
| T < q10 12-18 | +17.8 [7.3, 26.9]; 2021 alone +.6 [-27.8, 22.0] | 0 | -1.15 [-3.12, .38] | -.02 | real excess, not tied to place; keep, not as a station idea |
| T < q10 1-5 | -.1 [-19.2, 17.7]; 2021 alone +17.3 [-4.2, 34.8] | +.40 [-.19, 1.13] | +.44 [-.61, 1.36] | +.24 | only hint of place; both together +.88 [-.30, 1.94] |

- Even an offset fitted on 2021 itself gains at most .7 % in the u and v cells and 1.3 % in any cell.
- T < q10 1-5: the 7 worst stations of 2019-20 (17 % of cases) hold 67 % of the 2021 excess: CAM00071917, USM00070026, SFM00068816, RSM00020292, SPM00060018, CIM00085586, AYM00089002.
- T < q10 12-18 fits a lack of spread made by the fine-tune: rms mean error / spread at 12-18 km is 2.71 / 2.53, 3.87 / 3.34, 4.36 / 3.52 by belt in s100, and 2.70 / 2.68, 3.87 / 3.56, 4.39 / 4.01 in the base. That points at the splice again.

## 3. What could make it wrong

- **A:** month means (2009-18) and each station's sd (2016-18) include the 2018 test year, so the six errors are a little kind to every form alike. Only 44 place pairs at 100-300 km. The time is scaled, not measured idle. The table form was changed after seeing 2018 (noise instead of the 60 km field), so the .02 pass is not a blind one; the 2019-21 table is the fairer view.
- **B:** the fine-tune reading is one seed (s100). The lw3 fine-tune was never run: B3 rests on rebuilt targets, with my own fade to 15 km standing in for `ft_anchor_taper`.
- **C:** resampling was done on s100 only. "44 stations" are the ones you fitted on, in halves; the halves give 1.59 and 3.02.
- **D:** "reachable" uses the net's own spread, so a wrong spread shifts it. About 12 cases per station and year: an offset under about a tenth of the spread cannot be seen. **"Weather" here means "nothing lasting at the station and no excess over the net's own spread". It does not prove that better inputs could not help.**
- Not checked: Procrustes effect on scores beyond the judge pairs; lw3 on 2022-23; whether the cap at 100-300 km holds per belt.

## 4. Next experiment, with a pass rule written first

At most three arms, in this order. All fitted through 2018, raw, rule S, against the same-seed `mr16_s100`.

1. **`q7_dr20_s100` as queued.** Add one reading, no new run: layer link and matrix gap per belt.
2. **`mr33_lw3` fine-tuned, seed 100, with a dr.20 table refitted on `mr33_lw3`** (`fit_splice_gain.py --max-year 2018`; a table of another base is refused). Only if arm 1 is not worse than `mr16_s100` under rule S.
   PASS: link 5-10 with 12.5-17 km at most -.30 below 30 deg and at most -.45 at 30-60; matrix gap at most .15 in both; no other cell more than 1 % worse with the range clear of 0. Then seed 200 with the same rule. FAIL on the link while arm 1 passes it: lw3 adds nothing after the fine-tune, close the pair.
3. **Base arm `mr33_lw3` plus two layer rows (0-1 and 10-12.5 km), weight .3,** only if arm 2 passes. This needs an opt-in key, default as now.
   PASS: gap of 0-1 with 10-12.5 km within .10 in all belts; matrix gap below 30 deg still at most .116 + .02; rule S otherwise.

**mr.36, before adoption (CPU):** frozen table, open stations outside the 44, 2019-21, once. PASS: in every belt the median over station resamples is at or under the 95 % point of a perfect model on the same cases. If a belt fails, keep it opt-in and state the belt.

**mr.48:** no queue place yet. One CPU test decides whether the form can be saved: fit the 100-300 km likeness for North America, Europe and East Asia apart (2016-17, tested on 2018). PASS: change ratio for wind 5-12 km inside .90-1.10 in all three; then regional tables are the cure. FAIL: a sum of time x space terms is the limit; park the row until a moving form exists.

**Queue:** take v 1-5, v 5-12 and wind above q90 12-18 km out as targets of station or offset ideas; leave them on the score card.
