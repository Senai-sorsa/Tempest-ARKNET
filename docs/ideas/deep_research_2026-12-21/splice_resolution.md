# splice_resolution: one spec for the anchor splice, and the cause of the narrow T at 14-18 km

Everything is a CPU check. No arm was trained and no gate was run. Scripts and logs: `scripts_splice_resolution/`.
Labels: **M** measured here, **R** reported by another agent, **I** inferred.

## 1. Bottom line

1. The maths and the bug are confirmed (M). The taper narrows wind targets at 13-15 km to .88-.96 of the base spread, and it turns the T see-saw (5-11 against 12-18 km) from -.46 in the data to **+.11** in the target.
2. One spec: a regression splice, by latitude zone, behind one key, `ft_anchor_gain`. u and v use the base model's own gain at 10.5 km. T uses a balloon gain on three predictors, with the innovation shrunk to keep the variance. Targets on 2011-2021 rows: T see-saw **-.46**, spread .99-1.03 of the base (M). The patch function ran and passed its selftest.
3. The narrow T at 14-18 km is **not** the splice. Early in the fine-tune the noise response shrinks, and the EMA of a 4000-step run has not caught up at the end. Removing the lag from saved weights brings T sd at 17 km from .88 to 1.00 of the base, without training (M, seed 100).
4. Do not adopt the lag removal alone: no CRPS cell from 12 to 18 km gains significantly, and 10 of 12 tail cells get significantly worse.
5. Main risk of the spec: wider wind at 12-15 km can cost `tw spd>q90 12-18 km`, because the gate's thresholds favour narrow ensembles (dr.12).

## 2. Findings

### 2.1 What the code does (`tempest/generator/train.py`)

- `anchor_splice`, l.387-408: levels in physical units (normalised differences x `ts` + `tm`, cumulated). From the seam up, lev = la + w (ld - la at the level below the seam). As the reports say.
- Seam index = first height >= 11 km, so the reference level is 10.5 km. Taper 4500 m: w = 1 / .78 / .56 / .33 / .11 at 11 / 12 / 13 / 14 / 15 km, 0 from 15.5 km. One w for u, v and T; RH is not anchored.
- **Correction to the brief.** The splice is applied to **every** row from 11 km up, not only above balloon tops. 663k of 667k rows are complete to 18 km, so real balloon data above 11 km are replaced, and the balloon's own see-saw is discarded.
- The splice runs after the random departure is added (l.1396-1406). One draw comes from a random init member; 4 are computed and 3 thrown away.
- `cross_on_data` scores only the u, v cross term on pre-splice data. The shear-tail, cross and jet terms are wind only, so none acts directly on T.

### 2.2 The maths

With a = base draw, d = data and s = the reference level: Var = sz² + 2w²ss² - 2w r sz ss, if d and a have equal variance and are independent given the inputs. It is below sz² for 0 < w < r sz/ss and smallest at half of that. w = K = r sz/ss restores both Var(z) and Cov(z, s). Confirmed on real rows (`splice_check.log`, 4000 rows, 1991-2021), sd ratio to the base:

| | 11 | 12 | 13 | 14 | 15 | 16 | 18 km |
|---|---|---|---|---|---|---|---|
| u taper / gain | 1.11 / 1.03 | 1.04 / 1.03 | .99 / 1.03 | .91 / 1.01 | .94 / 1.03 | .99 / 1.01 | .99 / 1.01 |
| v taper / gain | 1.06 / .99 | .96 / .97 | .91 / .98 | .83 / .97 | .89 / .96 | .99 / .97 | .98 / 1.00 |
| T taper | 1.02 | 1.03 | 1.04 | 1.00 | .97 | 1.00 | .98 |

The taper also cuts the correlation of u at 10.5 km with u at 15 / 18 km from .68 / .42 to .19 / .03; the gain keeps .58 / .36.

On DEV the formula predicts the fine-tuned model's wind spread profile within .025 (u) and .017 (v), correlation .97 / .98 (`d2_taper.log`). So **the wind dip is the taper**. For T it predicts .97-1.05 at 14-18 km where .85-.89 is measured, so **the T shortage is something else** (2.4).

### 2.3 The proposals on real rows (`compare.log`)

16,000 rows <= 2021 with the recipe's departure. Gains fitted on years <= 2010, numbers from 6,862 rows of 2011-2021. "Gap" = rms difference of the 12 x 12 correlation matrix (u, v, T x 4 layers) from the undeparted / departed data. (c) and (d) are my re-implementations, fitted on training rows.

| target | corr 5-11 x 12-18 km, u / v / T | gap | u, v spread at 14 km | T spread 12-18 km |
|---|---|---|---|---|
| data | +.69 / +.75 / **-.46** | 0 / .041 | .97 / 1.01 | .91-.97 |
| base draw | +.62 / +.74 / -.13 | .097 / .072 | 1 | 1 |
| present taper | +.41 / +.45 / **+.11** | .187 / .158 | .95 / .88 | .96-1.06 |
| (a) one global gain | not better than by zone | .141 / .106 | - | - |
| (a) gain by zone | +.61 / +.70 / +.09 | .130 / .095 | .98-1.04 (12-18 km) | .98-1.01 |
| (b) T only, no shrink, wind taper | wind as now / -.44 | .136 / .134 | as now | 1.08-1.16 (too wide) |
| (c) pick 1 of 8 draws | +.43 / +.46 / -.29 | .149 / .131 | v .86 | - |
| (d) kriged base gain | +.64 / +.74 / -.20 | .080 / .052 | .96-1.03 | .96-1.03 |
| (d) + balloon T gain + shrink | +.64 / +.74 / -.48 | .049 / .061 | as (d) | about 1 |
| **(a) by zone for u, v + (b) with shrink for T** | **+.61 / +.70 / -.48** | **.051 / .061** | .98-1.04 (12-18 km) | **.99-1.01** |

- T by zone (<30 / 30-50 / >50 deg): data -.59 / -.67 / -.28; chosen -.67 / -.66 / -.26 (`compare.log`).
- (d) puts a step into wind at the seam (step sd 1.17 / 1.29 of the data at 11 km); the chosen form gives 1.06-1.12. T step at 11 / 11.5 km: now 1.41 / 1.47, chosen 1.07 / 1.21.
- The observed T gain must be fitted on **undeparted** rows. On departed rows the tropics fall to -.33 and the T seam step rises to 3.35 times the data.
- The gains are stable: fits on <= 2010 and on >= 2011 differ by .06 at most.
- Base mean from few draws (`mcount.log`): 8 draws lose .01 or less of T correlation against 96 in every zone; 4 lose up to .03.
- (e), dr.08, is a loss, not a target, so it has no row here.

### 2.4 Why T is too narrow at 14-18 km

3000 training rows <= 2021, same noise for every net (`cause.log`, `cause_raw.log`); within-member T sd in K:

| weights (seed 100) | 9 | 14 | 16 | 17 | 18 km |
|---|---|---|---|---|---|
| base `i5e_base` | 3.23 | 3.20 | 3.30 | 3.26 | 3.45 |
| EMA at step 2500 | 3.06 | 2.44 | 2.42 | 2.34 | 2.55 |
| final EMA, step 4000 | 3.27 | 2.89 | 2.95 | 2.86 | 3.08 |
| lag removed, steps 2500-3000 | 3.34 | 3.01 | 3.10 | 3.02 | 3.23 |
| lag removed, steps 3000-3500 | 3.42 | 3.17 | 3.27 | 3.21 | 3.42 |
| **lag removed, steps 3500-4000** | 3.44 | 3.22 | 3.34 | 3.28 | 3.49 |

The error of the mean at 17 km is the same in all of them (3.31-3.32), so only the spread moves.

"Lag removed" uses an exact identity: EMA(b) = d^(b-a) EMA(a) + (1 - d^(b-a)) x (weighted mean of the raw weights in (a, b]). With d = .999 and 500 steps: window mean = (EMA_4000 - .6064 EMA_3500) / .3936. It is a mean of raw weights, not the last raw weights.

**Reading.** The raw weights are narrow aloft early and widen as the learning rate decays (M: windows rise .92, .98, 1.00). The EMA remembers about 1000 steps, a quarter of the run, and starts late (M). Why a high rate shrinks T first is **I**: the spread gradient is weak and noisy steps blur the noise response.
It fits the arms (`arms.log`, DEV error/spread at 17 km): 2k / 3k / 4k / 6k steps 1.295 / 1.24-1.25 / 1.20 / 1.149; lr 3 / 4 / 5 / 6e-4 at 3k steps 1.218 / 1.25 / 1.275 / 1.295; lr 1e-4 with 6k steps 1.05-1.07.

DEV 2022-23, 1056 cases, my own sampling, not a gate run (`score_raw.log`):

| error/spread | T 14 | 15 | 16 | 17 | 18 km | u 14 | v 14 km |
|---|---|---|---|---|---|---|---|
| final EMA | 1.15 | 1.21 | 1.14 | 1.22 | 1.11 | 1.14 | 1.22 |
| lag removed | 1.03 | 1.06 | 1.01 | 1.07 | .99 | 1.10 | 1.19 |
| base | 1.01 | 1.01 | 1.00 | 1.05 | .98 | .98 | 1.01 |

Wind at 14 km barely moves, as expected if its cause is the taper.

**Ruled out:** the taper (2.2); a drift between members (the between-member sd shrinks with the rest); one latitude zone (.87 / .88 / .88); averaging within a run (the 3- and 4-snapshot soups sit within 1-2 % of the mean of their parts); a loss term that acts only on T (2.1). R: memorising years (`theory_year_uncertainty.md`); the audited losses ask for *more* T spread aloft.

**Scores of lag removal against the final EMA** (negative = better, 95 % interval): crps T 12-18 -.11 [-.36, +.16]; minT -.37 [-.68, -.01]; crps u 5-12 +.17, crps T 5-12 +.18, vario u and v +.14, all significant; tw T>q90 12-18 **+1.95 [+1.17, +2.92]**; tw T<q10 12-18 +.79 [+.14, +1.58]; speed tail +.42 to +.88 in all four bands, significant. These use the gate's thresholds, which favour narrow ensembles. A pure spread map fitted on b5 gave the same picture (`d3_oracle.log`): crps T 12-18 -.4 %, tw T>q90 12-18 +1.7 %, tw speed 12-18 +1.0 %.

### 2.5 The patch as run (`splice_gain.py`, `splice_gain.log`)

1. Taper weights passed as the gain reproduce `anchor_splice` within 4e-6.
2. Below the seam, RH and surface columns are bit-identical.
3. Synthetic Gaussians with a known covariance: sd ratio .98-1.03 at every level; T correlation -.037 against -.035 true (base .453).
4. Real rows 2011-2021, M = 8: corr u / v / T +.62 / +.71 / **-.46**; T by zone -.62 / -.64 / -.23; spread at 12-18 km u 1.00-1.02, v 1.00-1.02, T .99-1.03. With the T taper kept (`uv` fallback) T stays at +.13.

## 3. The spec

### 3.1 Idea 1 (before Grace): `ft_anchor_gain`

**Equation**, per zone and variable, x = predictors from levels below the seam, m = mean of 8 base draws, a = one of them:

    up = m_up + lam * (a_up - m_up - Gb x(a - m)) + Go x(d - m)

- u, v: x = level at 10.5 km; Gb = Go = K(z) = Cov/Var of the base's own draws; lam = 1. m cancels.
- T: x = (mean T 1-5 km, mean T 5-11 km, T at 10.5 km); Gb from base draws, Go from balloons; lam(z) keeps the total variance at the base's own.
- Zones: |lat| < 30, 30-50, > 50 deg.

**Config**

    ft_anchor_gain = "data/train/splice_gain_i5e_le2021.npz"   # "" (default) = as before, bit for bit
    ft_anchor_taper = 0.0                                       # set together with a taper -> ValueError
    # ft_anchor_zmin = 11000.0, ft_anchor_vars = ["u","v","T"], ft_anchor_fade = {} stay as they are

**Table fit** (new `scripts/fit_splice_gain.py`; CPU, minutes; `fit()` in `splice_gain.py` is the working version)

- Rows: training split only (`split()`), years <= 2021, 16,000 or more. No DEV and no comparison station.
- K, Gb: within-row covariance of 96 base draws per row, by zone.
- Go: ridge (1e-3, scaled) of balloon T minus the base mean on the predictors, **undeparted** rows.
- lam: clip(sqrt((Var_base - Var(Go x_departed)) / Var(innovation)), .3, 1).
- Stored: `P, Gb, Go, lam, heights, seam, zone_edges, vars, base_sha256, year_max, n_rows`. **Refit for every new base.**

**Patch text** (not applied; the function is the tested one, the wiring is untested)

```python
# DEFAULTS, beside ft_anchor_taper (l.169)
ft_anchor_gain="",   # regression splice: table from scripts/fit_splice_gain.py; replaces ft_anchor_taper; "" = off

# beside anchor_splice (after l.408)
def anchor_splice_gain(t, A, j, zone, seam, tm, ts, nh, tab):
    out, r = t.clone(), torch.arange(len(t), device=t.device)
    for i, v in enumerate(tab["vars"]):
        c = slice(v * nh, v * nh + nh)
        lev = lambda y: (y[..., c] * ts[c] + tm[c]).cumsum(-1)
        d, L = lev(t), lev(A.to(t.dtype)); a, m = L[r, j], L.mean(1)
        g = lambda G, x: torch.einsum("bhp,bp->bh", G[zone, i], x @ tab["P"])
        up = m[:, seam:] + tab["lam"][zone, i] * (a[:, seam:] - m[:, seam:] - g(tab["Gb"], a - m)) + g(tab["Go"], d - m)
        dz = torch.diff(torch.cat([d[:, seam - 1:seam], up], 1), dim=1)
        s = slice(v * nh + seam, v * nh + nh)
        out[:, s] = (dz - tm[s]) / ts[s]
    return out

# setup, after the ft_anchor_taper block (l.1274)
anc_g = None
if cfg["ft_anchor_gain"]:
    if cfg["ft_anchor_taper"]:
        raise ValueError("ft_anchor_gain replaces ft_anchor_taper")
    z = np.load(cfg["ft_anchor_gain"])
    sha = hashlib.sha256(Path(cfg["init"]).read_bytes()).hexdigest()
    if str(z["base_sha256"]) != sha or int(z["seam"]) != anc_hi or not np.array_equal(z["heights"], np.asarray(HEIGHTS)) or int(z["year_max"]) > 2021:
        raise ValueError("ft_anchor_gain: table fitted for another base, seam, height grid or year range")
    if anc_vi != [int(v) for v in z["vars"]]:
        raise ValueError("ft_anchor_gain: ft_anchor_vars must match the table")
    anc_g = {k: torch.as_tensor(z[k], dtype=torch.float32, device=device) for k in ("P", "Gb", "Go", "lam")} | {"vars": anc_vi}
    Xz = torch.as_tensor(np.digitize(np.abs(np.asarray(cond[tr_idx, names.index("lat")], np.float64)), z["zone_edges"]), device=store_dev)

# use, l.1400-1403
if anc_g is not None:
    A = anchor(c[:, :n_anc], 8).float()
    j = torch.randint(A.shape[1], (len(A),), device=A.device)
    ts_ = anchor_splice_gain(t, A, j, Xz[idx].to(device), anc_hi, anc_tm, anc_ts, len(HEIGHTS), anc_g)
else:
    ...   # present three lines, unchanged
```

Check `hashlib` / `Path` imports, autocast (level sums in float32) and that `idx` indexes `tr_idx` rows, as `Xt[idx]` does. Cost: 8 no-grad draws instead of 4 per row; GPU time not measured.

**Selftest** (`tests/test_obs_op.py`, beside `test_anchor_splice_taper`): the first three checks of 2.5; the default run unchanged bit for bit (same RNG use); a wrong hash, seam or height grid raises; gain and taper together raise.

**Expected effect (I).** Wind error/spread at 12.5-15 km from 1.10-1.22 to about 1.0-1.08 (the rest is EMA lag). T see-saw clearly stronger, but not the full -.46: the net follows its targets only in part. The balloon benches show -.02 for the fine-tuned model where the target has +.11, and `breakthrough_lit.md` F5 (R) finds that the net keeps most of the base's structure. CRPS gain probably a few tenths of a percent at best; low confidence. The T spread shortage at 14-18 km will **stay**.

**Most at risk:** tw spd>q90 12-18 km (wider wind), then tw T 12-18.
**Closest closed or open rows:** `anchor-floor`, fade and mix change *how much* anchor is used; this changes the conditional law of the anchored part. It merges the open `matheron-splice-obs-t` and `splice-gain-uv`.

### 3.2 Screening order

1. Fit the table; run the selftest and the real-row check (CPU). Stop if a held-back-year T see-saw target is weaker than -.35 or a spread ratio leaves .95-1.05.
2. Seed 100: `gxs_lr4nf4k_s100` + `ft_anchor_gain`, all else equal, against `gxs_lr4nf4k_s100`.
3. Seed 200, same comparison, unless step 2 has a FAIL cell.
4. Only if 2 or 3 fails, or if attribution is wanted: the `uv` table (T entries: Gb = Go = taper weight on the 10.5 km predictor, lam = 1) and the T-only table. Same code, other table.
5. Repeat the comparison with the accepted post steps on both sides. dr.01, dr.02 and dr.10 repair part of the same errors, so the gain may shrink.

### 3.3 Pass rule (fixed now, before any run)

PASS needs all of these, on **both** seeds:

- **T:** member T correlation 5-12 x 12-18 km at 0-50 deg falls by at least .2; crps T 12-18 and tw T 12-18 not worse than .5 %.
- **Wind:** error/spread of u and v within .95-1.05 over 12.5-15 km; at least one of crps u 12-18, crps v 12-18, vario u, vario v better with its interval below 0.
- **All:** no gate cell more than .5 % worse with its interval above 0.

This is dr.04 and dr.05 joined, with "better" tightened to an interval below 0. Note before the run: EMA lag alone leaves u and v at 14 km up to about 1.03-1.08, so the wind band may be missed for that reason. Report that as a miss, do not move the band. If only a tail cell fails, print it with the dr.12 thresholds and leave the decision to the user.

### 3.4 Fallback

- T block fails, wind passes: `uv` table only; leave T to dr.02 (re-ordering).
- Wind fails, T passes: T-only table.
- Both fail: keep `ft_anchor_taper = 4500`.
- T passes but the see-saw stays weaker than -.3: dr.08, scored on pre-splice data.

### 3.5 Idea 2 (separate arm, after the splice): shorter EMA memory

`ema_decay` .998 or .995 on the chosen recipe, or save the last raw weights beside the EMA. The mechanism is measured; the benefit is not, and the tail cells got worse in 2.4. Not `ema_warmup`: that is closed ("no change") and changes only the first steps. Kill: crps T 12-18 not better on two seeds. Do not put it in the same arm as idea 1.

## 4. Dropped, and why

- **(a) for T:** the base has almost no see-saw to copy (-.13), so its gain cannot create one (+.09). Kept for u and v, by zone.
- **(a) with one global gain:** gap .141 against .130 by zone.
- **(b) without shrink:** T targets 8-16 % too wide.
- **(c) choose among 8 draws:** weaker (-.29), keeps the wind dip, and costs the same 8 draws.
- **(d) kriged draw:** best on wind coupling (+.03 to +.04), but T only -.20 and a wind step at the seam. With the balloon T gain it equals the chosen form (gap .049 against .051) with many more fitted numbers.
- **(e) / dr.08 now:** the loss would pull against a target that has the wrong sign. Conditional follow-up only.
- **Lag removal as an adoption:** 2.4.
- **An earlier reading of mine:** that soups show averaging narrows the spread. They do not; their parts are already narrow.

## 5. Open questions and what was not checked

- No arm with the new targets has been trained; every effect on scores is inferred.
- Lag removal: one seed, DEV only, not b5. Why a high rate shrinks T aloft first is not shown. Cheapest test: log raw and EMA T sd at 17 km every 250 steps in the next planned fine-tune.
- Only `i5e_base` was used. The b16 and 16k bases need their own table.
- The zone edges are hard steps at 30 and 50 deg. Interpolating the gains in |lat| is easy; not tested.
- u, v and T are spliced separately. Cross-variable coupling above the seam is judged only through the 12 x 12 gap.
- `breakthrough_lit.md` idea 3 (no drawn target aloft; tie the net to the base with the same noise) competes with this spec. It should keep the base's see-saw, which is too weak (-.13 here), so it cannot supply the balloon's. Compare it only after step 3.
- `prep.npz` (input of `splice_gain.py`) is a temporary file; `prep.py` rebuilds it in minutes.
- In my 16,000-row sample I checked the year limit (<= 2021) but did not apply `split()`; the final table must.
