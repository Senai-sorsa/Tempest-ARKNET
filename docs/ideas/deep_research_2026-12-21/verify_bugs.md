# Independent check of the claimed bugs (`verify_bugs`)

Scripts and logs: `scripts_verify_bugs/` (v1 targets, v4 resume, v5 post steps, v6 pairs, v7 station skew, v8 climatology, v9 patch tests). CPU only, no gate run, no source file changed.
"Measured" = my own run. "Claimed" = the other agent's number, not re-measured. b5 = 2019-21, 1538 cases, 44 stations, 100 members; these are training years for the nets, so b5 is not a held-out test of the model. I loaded no DEV bench file, because `dev_cases.csv` also holds 2024 rows.
Brackets are 95 % station-block bootstrap intervals. Negative = better.

## 1. Bottom line

1. **Fix before Grace, no retraining needed:** the resume check (item 4), the Grace array/config mapping, the payload check that skips missing files, and the default data table.
2. **Real training defect, moderate prize:** a random T departure is added on top of T that is already balloon below 1 km. The tropics are 1.30-1.40 over-spread at 100-1000 m. Upper-level tropical wind (17.5-18 km) has the related state-independence problem, but that one sits in the base model.
3. **Climatology leak: real, small.** At most about 1.8 % of the squared error about climatology; it does not reach 2024+.
4. **Station/grid skew: refuted as a problem.** Changes CRPS by 0.02 % or less.
5. **No change advised** for joint u/v pairing (gain not reproduced) or the seed mixture verdict (it stands).

| Item | Verdict | Size (measured unless noted) | Past verdicts change? | Before Grace? | Touches frozen kit? |
|---|---|---|---|---|---|
| 1a state-blind departures (dr.14) | CONFIRMED (cause); proposed cure not re-tested | sd ratio, ERA5 + random departure / balloon, tropics 17.5/18 km: u 1.22/1.30, v 1.33/1.41 | no | only if the base is retrained | yes, new base |
| 1b T departure on balloon T < 1 km | CONFIRMED; deliberate, tropics not looked at | b5 spread/error 1.30-1.40; shrinking gives CRPS -2.1 to -2.6 % at 500-1000 m | RA78h stays; its "spread fixed" is wrong for the tropics | worth a two-seed test first | yes, if adopted (config + code) |
| 2 climatology to 2023 | CONFIRMED leak, small | <= 1.8 % of squared error (upper bound) | none expected | not needed; use <= 2021 tables if the base is rebuilt | yes, if changed |
| 3 `depart_prob`, zmin, T mean | CONFIRMED as code facts; little harm shown | T mean +0.13 to +0.42 K added to targets | no | no | no |
| 4 resume fingerprint | CONFIRMED | changed lr accepted and ignored | none known, not audited | **yes** | **yes** (`train.py`) |
| 5a own-station templates | CONFIRMED, small | v vario -0.71 -> -0.59 % with station out | no | no | no |
| 5b u, v different templates | fact CONFIRMED, gain REFUTED | energy -0.02 % [-0.10, +0.05] | no | no | no |
| 5c lapse map unstable layers | CONFIRMED, minor share | 100-200 m share .219 -> .244 | no | no | no |
| 5d shear 10-14 km | PARTLY | u +0.45 %, v +0.55 %, not +1.23 % | no | no | no |
| 5e seed mix uses half the nets | CONFIRMED, harmless | block mix vs shipped: -0.14 to +0.09 %, all CIs cross 0 | no, only the stated reason | no | no |
| 6 station vs grid inputs | REFUTED as a material problem | CRPS change <= 0.02 % | no | no | no |

## 2. Findings

### 2.1 Item 1a: departures ignore the state (`v6_pairs.log`)
- **Code:** `tempest/generator/train.py:1383-1387` draws a bank row by latitude zone x month only. Nothing links it to the row's ERA5 profile.
- **Measured** on all 756,812 balloon/ERA5 pairs (1991-2021), station x month means removed:

| Correlation of ERA5 anomaly with departure, tropics | 10 m | 100 m | 200 m | 1-10 km | 16 km | 17.5 km | 18 km |
|---|---|---|---|---|---|---|---|
| u | -0.35 | -0.33 | -0.16 | about 0 | +0.05 | -0.33 | -0.41 |
| v | -0.36 | -0.33 | -0.15 | about 0 | -0.06 | -0.45 | -0.53 |
| T | -0.12 | -0.21 | -0.20 | -0.04 to +0.05 | -0.16 | -0.25 | -0.33 |

- Mid-latitude wind has the same sign at 10-100 m (-0.28 / -0.39) and is weaker at 18 km (-0.19 to -0.22). Polar wind aloft is near 0.
- **Meaning (inferred):** ERA5 already carries variance that the balloon does not show, so adding an independent departure counts variance twice.
- **In the model, b5:** tropical spread/error at 17.5/18 km is u 1.14/1.13 and v 1.14/1.16.
- Above 11 km the fine-tune takes its targets from the init model (`anchor_splice`). So a cure at 18 km must go into the **base** (`i5e_base`), not the fine-tune.
- **Not explained by this:** wind is too narrow at 13-14.5 km (0.81-0.89 in tropics and mid-latitudes). The correlation there is only about +/-0.1.
- **Not re-tested:** the claimed conditional result (v 1.42 -> 1.01, u 1.21 -> 0.99, T 15-16 km worse).

### 2.2 Item 1b: T departure on balloon T (`v5_post.log`, `v6_pairs.log`, `v1_targets.log`)
- **Data:** the fine-tune table has balloon T up to about 1 km. The trainer still adds a T departure to 70 % of rows.

| b5 tropics, T | 10 m | 100 m | 200 m | 500 m | 1000 m |
|---|---|---|---|---|---|
| spread/error | 1.09 | 1.30 | 1.30 | 1.40 | 1.34 |
| ratio if the departure variance is removed (arithmetic) | 0.69 | 0.88 | 0.89 | 1.01 | 1.04 |
| departure sd factor that gives ratio 1 (arithmetic) | 0.86 | 0.50 | 0.48 | 0 | 0 |

- All 7 tropical stations are above 1 at 100-1000 m. Mid-latitudes are 0.95-1.00 and polar 0.95-1.03 at the same heights.
- The arithmetic assumes the departure variance adds one-for-one to member variance. That is an inference, not a trained result.
- **Prize:** shrinking tropical members about their mean, factor fitted on the other years: 500 m -2.5 % [-4.3, -0.2], 750 m -2.6 % [-4.2, -0.8], 1000 m -2.1 % [-2.9, -1.2]. The 0-1 km mean is -1.3 % [-2.7, +0.3], so not significant as a band.
- **Why it was built so:** RA78f (no fix) ran too warm, RA78g removed the station-month mean T offset, and RA78h set the T bank to x1 below 1 km. RA78h was adopted as PARTIAL with "spread back near nominal" (`docs/results/REBUILD_LOCAL_EXPERIMENTS.md:7300-7365`). That was judged on all stations pooled.
- So the bank acts as a spread patch near the ground. It suits mid and polar latitudes and overshoots in the tropics. Removing it everywhere would make mid-latitudes too narrow.

### 2.3 Item 2: climatology fitted to 2023 (`v6_pairs.log`, `v8_clim.log`)
- **Code:** `tempest/geo/clim_global.py:109` and `:217`, `scripts/global/g4.sh:33`. `build_balloon_ft.py:87` defaults to that table. It feeds 51 inputs.
- **Size:** for each station and year I computed how far one year in 33 pulls the mean, and how much squared error about climatology that removes in the same year. Result: 0.2-0.8 % in mid-latitudes, 0.3-1.4 % polar, 0.4-1.7 % in the tropics; the highest upper bound is 1.8 %. The CRPS effect is roughly half (inferred).
- This is an upper bound on what the means can give, because the 12-EOF cut is ignored. The 12 variance inputs were not bounded.
- Table against table (1991-2023 at 2 degrees vs 1991-2020 at 1 degree) differs by 0.05-0.15 climate sd for wind and up to 0.34 for low-level T. Most of the T part is probably grid step over terrain: it drops to 0.21 at stations below 150 m. This cannot separate the leak.
- **Tropopause table:** 1991-2023 and <= 2021 differ on 5.7 % of station-months at the b5 stations, rms 647 m where they differ. The claimant's runtime swap changed every cell by 0.0 % (claimed).
- **Grace:** no 2024+ data is in either table, so a test on 2024 or later is clean. DEV levels are slightly flattering. DEV comparisons between arms with the same inputs mostly cancel (inferred).

### 2.4 Item 3: three code facts (`v1_targets.log`)
- **`depart_prob` 0.7 keeps 70 % of the mean correction:** CONFIRMED (`train.py:1386`). T mean added at 100-1000 m: tropics +0.13 to +0.25 K (full bank +0.17 to +0.35), mid +0.31 to +0.42 (+0.44 to +0.60), polar +0.27 to +0.33 (+0.39 to +0.47).
- **`depart_var_zmin` 1000 only fades to half:** CONFIRMED (`train.py:466-467`). The weight is 0.505 at 10 m because the fade is 2 km deep. History shows x0.5 near the ground was tuned (T46), so this is a naming trap, not an error.
- **T mean removed, then added back:** CONFIRMED in the targets. But b5 T bias at 100-1000 m is -0.22 to +0.19 K tropics, -0.04 to +0.10 mid, -0.30 to -0.15 polar. The harm near the ground is small.
- Mid-latitude T at 17.5-18 km has a +0.75 K bias on b5. I did not establish that `depart_prob` causes it.
- De-meaning (T6c) and `depart_prob` 0.85 (s1.80) both failed before. No fix advised.

### 2.5 Item 4: resume fingerprint (`v4_resume.log`)
- **Code:** `train.py:1340` checks only steps, seed, members, row count and column counts.
- **Measured** on a toy run stopped at step 20 of 40 and resumed with one changed key. All five changes were accepted:

| Changed key | Weight distance to the OLD-config run | to a clean NEW-config run |
|---|---|---|
| lr | 0.0000 | 0.1792 |
| weight_decay | 0.0000 | 0.0202 |
| ssr_weight | 0.0472 | 0.1629 |
| cross_corr_weight | 0.0007 | 0.1321 |
| batch | 0.0127 | 0.0945 |

- A changed learning rate or weight decay is ignored completely: the restored optimizer and scheduler state wins.
- **Grace relevance:** the slurm script uses `--resume auto` and names the output after the config file. An edited config with the same name resumes the old run silently.

### 2.6 Item 5: post-processing (`v5_post.log`)
Templates and tables leave out the scored year; the second variant also leaves out the station.
- **Own station:** 14.2 % of templates on b5 (18.6 % claimed on DEV). Variogram vs no shuffle: u -0.14 % [-0.50, +0.20] and v -0.71 % [-1.07, -0.35]; with the station out, u -0.14 % [-0.52, +0.20] and v -0.59 % [-0.96, -0.17]. The v gain survives. The u gain is not significant on b5 either way.
- **u and v templates:** the same template is used 1.0 % of the time (`scripts/global/v3_simschaake.py:39-48,114-118`). My joint pairing gave energy -0.02 % [-0.10, +0.05], and variogram u +0.11 %, v +0.24 % (both worse, CIs above 0). My pairing is a linear assignment and may differ in detail from the claimant's.
- **Lapse map:** share steeper than 10.5 K/km before / after / sonde: 100-150 m .219 / .243 / .112; 150-200 m .219 / .244 / .079. Most of the excess is already in the members. The map's CRPS gain at 10-200 m holds: -7.95 % year out, -7.35 % [-10.30, -4.41] with the station out too.
- **Shear 10-14 km:** u +0.45 % [+0.19, +0.71], v +0.55 % [+0.34, +0.80]. The direction holds; the size is under half the claim.
- **Seed mix:** `scripts/global/v3_seed_mix.py:12-16` takes nets 0, 2 from A and 1, 3 from B, because K = 4. Mixing in blocks of 4 uses all eight. Block vs shipped: u -0.14 % [-0.40, +0.11], v +0.08 % [-0.13, +0.28], T +0.09 % [-0.08, +0.28]. The s1.51 FAIL is supported (one seed pair, all-height mean); its written reason rested on half of each model.

### 2.7 Item 6: station vs grid inputs (`v7_skew.log`)
- Training rows carry inputs at the 0.25-degree store point; bench and runtime build them at the station. 6000 random rows (1991-2021), 805 stations. Rebuilding at the store point reproduces the table (largest difference 0.0000 sd).
- Distance: median 9.5 km, 95th percentile 15.0 km. Largest input change: `ple_tpi_m_*` 0.08-0.09 sd rms, probably from the 0.2 % of rows whose terrain cell differs. Climatology inputs change by 0.034 sd or less.
- All terrain features (tf, tfd8, tfd25) already use **station** coordinates: equal to the station values on 100 % of rows.
- Same noise, both input versions, model of record: the ensemble mean moves 0.003-0.015 member sd. CRPS changes by -0.02 to +0.02 % in all nine variable/band cells, every CI inside +/-0.06 %. Rows with a terrain offset above 100 m: within 0.03 %.
- **Height frame:** station minus grid elevation exceeds 100 m at 24 % of stations and 300 m at 6 %. b5 T bias shows no significant slope against this offset at any of 7 heights, but the intervals are wide (10 m: +0.88 [-1.23, +3.52] K/km). Stations beyond 100 m have a larger mean absolute bias at 10-100 m (about 1.0 vs 0.6-0.7 K).

### 2.8 Item 7: not reported before, or only in part
1. **Members are far too often unstable at 500-1000 m** (measured, b5, all zones): share steeper than 10.5 K/km is .092 at 500-750 m (sonde .005) and .064 at 750-1000 m (sonde .003), before any map. Likely cause (inferred): random-day T departures, as in s1.44. `depart_stab_n2` does not act here because its `depart_stab_zmin` default is 1500 m. dr.11 treats the symptom.
2. **Grace array mapping** (`scripts/global/v3_grace_gx22le.slurm`): every task other than 0 runs CFG1, so `--array=0-2` trains seed 2 twice into the same output file. The shipped 0-1 array is fine.
3. **Payload check** (`scripts/global/v3_check_payload.py:76`): a config that names a missing `data/` or `models/` file passes silently. Reproduced.
4. **Default data table in the slurm script** is the non-`_tle` one. Already noted in `V3_SPRINT_PLAN.md:120`, still open.
5. **`v3_seed_mix` selftest** uses constant members, so it cannot see the K = 4 problem.
6. **Claimant script `d5_cond.py`** has no year filter although it says <= 2021. Harmless: the pairs file ends in 2021 (measured).
7. **Other agents' DEV loaders** read `dev_truth.npz` and `dev_cases.csv` whole, including 2024 rows, before selecting. I saw no 2024 row used in a result, but did not audit every script.

## 3. Fixes, ranked by value before Grace

Fixes A-E were tested on in-memory copies (`v4_resume.py`, `v9_low.py`). F was not tested. None has been applied.

### A. Full-config resume check. Before Grace: yes. Touches the frozen kit: yes, user decision.
`tempest/generator/train.py`. New, directly before `def train(`:
```python
RESUME_FREE = ("eval_every",)                            # logging only when keep_last; checked otherwise


def resume_config(cfg, cond, target, tr_idx):
    """Everything that decides the weights: the merged config, the content of every file it names, and a data sample."""
    import hashlib
    import json
    free = RESUME_FREE if cfg.get("keep_last") else ()
    out = {k: json.dumps(v, sort_keys=True, default=str) for k, v in cfg.items() if k not in free}
    for k, v in cfg.items():
        if isinstance(v, str) and os.path.isfile(v):
            h = hashlib.sha256()
            with open(v, "rb") as f:
                for b in iter(lambda: f.read(1 << 22), b""):
                    h.update(b)
            out[k] = "sha256:" + h.hexdigest()           # content, not path: a moved file still resumes
    i = tr_idx[np.linspace(0, len(tr_idx) - 1, min(4096, len(tr_idx))).astype(np.int64)]
    out["data_sample"] = hashlib.sha256(np.ascontiguousarray(cond[i]).tobytes() + np.ascontiguousarray(target[i]).tobytes()).hexdigest()
    return out
```
After the line `fp = dict(steps=cfg["steps"], ... n_out=target.shape[1])` (1340) add:
```python
        full = resume_config(cfg, cond, target, tr_idx)
```
After `raise ValueError(f"resume file {rpath} is from another run: {rs['fingerprint']} vs {fp}")` add:
```python
            if "config" not in rs:                       # written before the full check existed: still loads
                log(f"WARNING: {rpath} has no full config; only {sorted(fp)} were checked")
            elif rs["config"] != full:
                bad = {k: (rs["config"].get(k), full.get(k)) for k in sorted(set(rs["config"]) | set(full)) if rs["config"].get(k) != full.get(k)}
                raise ValueError(f"resume file {rpath} is from another run, changed (file, now): {bad}")
```
In `save_resume`, old / new:
```python
        torch.save(dict(step=step, fingerprint=fp, members=[_member_state(M) for M in mem], rng=torch.get_rng_state(),
        torch.save(dict(step=step, fingerprint=fp, config=full, members=[_member_state(M) for M in mem], rng=torch.get_rng_state(),
```
- **Selftest:** `v4_resume.py`. An unbroken run and a same-config resume are bit-identical; changed lr, ssr_weight and batch are refused with the key named; an old file still resumes with a warning; an init file with the same name but other content is seen. Port these cases to `tests/test_v3_resume.py`, which today only checks a changed seed.
- **Limits:** the data check is a 4096-row sample. `row_weight`, `depart_skip` and `pairs` arrays, code version, device and AMP are covered only where they appear in the config.

### B. Payload check refuses missing files. Before Grace: yes. Kit check script: user decision.
`scripts/global/v3_check_payload.py:76`, old / new:
```python
                elif isinstance(v, str) and v.startswith(("data/", "models/")) and os.path.exists(os.path.join(ROOT, v)):
                elif isinstance(v, str) and v.startswith(("data/", "models/")):
```
`expand()` then stops with "missing ...". Also point `DEFAULT` (line 18) at the frozen seed configs.

### C. Data table and array mapping. Before Grace: yes. Touches the frozen kit: yes, user decision.
`scripts/global/v3_grace_gx22le.slurm`, old / new:
```bash
DATA=${DATA:-data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix.npz}
DATA=${DATA:-data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz}

[ "$T" = 0 ] && CFG=$CFG0 || CFG=$CFG1
V=CFG$T; CFG=${!V:-}; [ -n "$CFG" ] || { echo "no $V for array task $T" >&2; exit 1; }
```
The mapping was run in bash for tasks 0, 1 and 2: a, b, refused.

### D. Zone factor for the low-level T departure. Test on two seeds before Grace; kit changes only if it passes.
- **Exact change** in `depart_tables`: add argument `scale_low=None`, pass `cfg["depart_scale_low"]` as the last argument at 1318-1321, add default `depart_scale_low={}`. Then, after `a = a * fz` and at the indentation of its `else:`, add:
```python
                if v in (scale_low or {}):   # anomaly factor below 1 km by the row's zone, back to x1 at 2 km
                    lo = np.asarray(scale_low[v], np.float64)[zrow][:, None]
                    a = a * (lo + (1.0 - lo) * np.clip((h - 1000.0) / 1000.0, 0.0, 1.0))
```
  and with the other asserts:
```python
    assert set(scale_low or {}) <= set(scale_zmin or {}) and all(len(z) == 3 for z in (scale_low or {}).values()), \
        f"depart_scale_low: keys in depart_scale_zmin, 3 factors each (tropics, mid, polar); got {scale_low}"
```
- **Config:** `depart_scale_low = {T = [0.4, 1.0, 1.0]}`. The 0.4 is a compromise between the arithmetic values 0.5 (100-200 m) and 0 (500-1000 m), not a fitted optimum.
- **Tested:** default leaves the bank bit-identical; with the factor, tropical T sd is x0.40 to 1 km, x0.70 at 1.5 km, x1 from 2 km; cell means, wind and other zones unchanged.
- **Target cells:** tropical T 0-1 km. Expected CRPS about -1 to -2.5 % there; pooled T 0-1 km much less (252 of 1538 cases).
- **Cheapest kill test:** one fine-tune, two seeds, tropical T ratio at 100-1000 m and T 0-1 km CRPS. **Most likely to get worse:** tropical T at 10 m, which needs 0.86, and warm tails. **Closest earlier work:** RA78g / RA78h.

### E. Seed mixture in blocks of K. Not needed before Grace. Kit: no.
`scripts/global/v3_seed_mix.py`, old / new:
```python
def mix(a, b):
    out = a.copy(); out[:, 1::2] = b[:, 1::2]

def mix(a, b, k=4):   # k = networks per checkpoint: member i comes from network i % k
    out = a.copy(); j = (np.arange(a.shape[1]) // k) % 2 == 1; out[:, j] = b[:, j]
```
The selftest must use `k=1` for its current assert and add a K = 4 case. Correct the reason text of s1.51 and s1.50; keep the verdicts.

### F. Climatology and tropopause tables to 2021. Only when the base is rebuilt. Kit: yes.
`scripts/global/g4.sh:29` and `:33`: `--last-year 2023` -> `--last-year 2021`, with new output names. `clim_global.py:109,217` and `tropo_clim.py:47,118`: default 2023 -> 2021. Do **not** swap the climatology under an existing model: its EOF inputs change basis.

### G. State-aware departures (dr.14). Later, or with a base rebuild. Design change, not a patch.
Smallest version: per zone, variable and height, fit `departure = slope x ERA5 anomaly + rest` on pairs up to 2021, store the rest in the bank and add `slope x the row's own anomaly` when a draw is on. Measured slopes at 18 km, tropics: u -0.44, v -0.80. Apply it to wind only at first. No tested code. Closest closed idea: T6b (shear terciles).

## 4. Rejected
- Joint u/v template pairing: gain not reproduced, variogram worse.
- Re-opening s1.51 because of the half-used models: no gain with all eight nets.
- Rebuilding the training table at station coordinates: 0.02 % effect.
- Raising `depart_prob` or de-meaning the bank to fix the mean: both failed earlier.
- Removing the T bank below 1 km in all zones: arithmetic gives about 0.84 at 500 m in mid-latitudes (computed without the 0.7 draw share, so somewhat too low).

## 5. Open
- Were any past runs resumed after a config edit? Old resume files hold no config, so this needs the run records.
- Why is wind too narrow at 13-14.5 km? The random splice is a candidate; not tested here.
- What causes the +0.75 K mid-latitude T bias at 17.5-18 km on b5?
- Does the T departure cause the unstable layers at 500-1000 m? The run for fix D would show it in the tropics.
- Splice variance (dr.04, dr.05), a hash check of the code archive on Grace, and AMP or device changes across a resume were not checked.
