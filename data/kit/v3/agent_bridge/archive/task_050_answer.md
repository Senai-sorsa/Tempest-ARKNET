# Answer to task_050

answered 2026-12-26 02:28; check it before use

**1. Answer.** One reader is specified below; all seven measures can be read from the b5 draw files today, but the win against Earth-GRAM cannot: no Earth-GRAM file exists for the b5 cases.
On 2019-21, arm I is level with the station's own past balloons on most measures, better on density at 12 km (-4.9 %) and landing from 17.5 km (-4.6 %), and **worse on turbulent layers (CRPS x1.96), 3-12 km peak shear (+14.7 %) and pad wind (+14.8 %)**.
Those three are what goal 2 needs fixed; the target "5 % better on 4 of 7" must be judged against Earth-GRAM, because the station climatology leaves almost no such room.

**2. Evidence**

Where the definitions are now: goal and target `docs/plans/V3_SPRINT_PLAN.md:92-93`, scoreboard `:641` (G2), `:642` (G2-x), `:646` (G3-d); win / tie / loss `:88`. The shipping gate has no flight skill measure, only bounds: `docs/plans/V3_SHIPPING_GATE.md:27` (profile physics) and `:29` (Max-Q member count).

*(1)+(2) Specification.* Score = FAIR CRPS (pair term divided by m(m-1)); energy score for landing. Observed reference = the b5 balloons, complete columns, after `wind_qc.clean`.

| # | Measure (primary number) | Formula and band | Code today | Guard |
|---|---|---|---|---|
| 1 | Wind change | size of the vector difference between levels 250, 500, 1000, 2000 m apart, 0.5-12 km; mean of the 4 CRPS ratios | **no such CRPS found**; two lines in the outline | mean size within 10 % of balloons |
| 2 | Turbulent layers | share of layers with Ri < .25, 1-18 km, per case | `v3_shadow_card.py:37`, `:43` (shares only, no CRPS) | share within 20 % |
| 3 | Peak loads | mean of 3 ratios: q-alpha 0.5-3 km, wind pressure below 12 km, peak shear 3-12 km | `v3_shadow_card.py:144-151` | p95 within 10 % |
| 4 | Density on the climb | density at 3, 6, 12, 18 km from own T, ground pressure fixed | `v3_report_rows.py:64` (12 and 18 km only, relative to 1 km) | mean within .3 % |
| 5 | Landing spread | density-descent drift, apogee 3, 10, 17.5 km | `v3_shadow_card.py:115`, `:125`, `:138-141`; cover test `v3_mr04_descent.py` | 90 % ellipse cover .86-.94 |
| 6 | Rare extremes | tail-weighted CRPS: speed > q90, T > q90, T < q10 | `v3_report_rows.py:69`, `:72`, `:88-100` | rate outside all members, over the honest 2/101 (1/101 per side), within .67-1.5 |
| 7 | Pad wind with inversions | 0-30 m mean wind CRPS | `v3_shadow_card.py:142-143` | calm-and-inversion share (`:168-169`) within 20 % |

The primary numbers and guards that the plan does not state are my proposals; Main or the user can change them before the first run.

Files: `data/kit/rebuild/b5_<name>.npz` (u, v, T; 100 members) feeds all seven. Missing today: a third seed of arm I (`_s300`), any Earth-GRAM draw on b5 (`rebuild_bench.py:437 cmd_gram` is written for the DEV cases only), and measured pressure (density uses one ground pressure for both sides, so it tests T only).

**Target and pass rule per measure.** Win: ratio to Earth-GRAM ≤ .95 with the station range clear of 1. Tie: range includes 1 and ratio ≤ 1.01. Loss: anything else. A better score that is clear of 1 but short of 5 % is shown as "better, short of target" and is not a loss. Goal 2 passes with ≥ 4 wins, 0 losses, and every guard met. Three-seed mean = per-case scores averaged over seeds first, then 2000 station resamples.

**Noise floor.** Half the mean difference between two balloons of the same station and calendar month in different years. It is the fair CRPS of a perfect station-month climatology. No climate-conditioned model should be expected to go far below 1.00 against it. (It mixes launch hours, so it is slightly generous.)

*(4) What the table reads now*, `b5_mr33_ftI_noix_lr1_s100`. Lower is better; brackets are 95 % station ranges. "Floor" uses 875 complete cases of 2019-21 (719 have a partner). "Station climatology" = `b5_clim.npz`, **2021 only**, 213 cases, 27 stations.

| Measure | / noise floor | / station climatology | members / balloons (mean) |
|---|---|---|---|
| 1 wind change 250 m | 1.050 [1.015, 1.098] | .996 [.958, 1.037] | 1.130 |
| 1 at 500 / 1000 / 2000 m | 1.009 / 1.005 / 1.006 | 1.001 / 1.002 / 1.007 (ties) | 1.042 / 1.028 / 1.024 |
| 2 Ri < .25 share | **2.149 [1.837, 2.551]** | **1.962 [1.600, 2.490]** | **5.26** |
| 3 q-alpha | .991 [.950, 1.038] | .986 [.940, 1.038] | 1.014 |
| 3 wind pressure | .961 [.916, 1.014] | .950 [.902, 1.003] | 1.000 |
| 3 peak shear 3-12 km | **1.218 [1.141, 1.290]** | **1.147 [1.084, 1.224]** | .840 |
| 4 density 3 / 6 km | .998 / 1.021 | .975 / .991 (ties) | 1.000 |
| 4 density 12 km | .971 [.911, 1.032] | .951 [.911, .995] | .999 |
| 4 density 18 km | .973 [.918, 1.030] | 1.039 [.955, 1.118] | .998 |
| 5 landing 3 km | 1.017 [.984, 1.052] | 1.010 [.982, 1.043] | 1.015 |
| 5 landing 10 km | .984 [.947, 1.025] | .975 [.947, 1.005] | .998 |
| 5 landing 17.5 km | .973 [.943, 1.006] | .954 [.925, .984] | .979 |
| 7 pad wind 0-30 m | 1.075 [.983, 1.196] | **1.148 [1.046, 1.280]** | 1.108 |

- Measure 6, rate outside the members over the honest rate (high side / low side). Speed: 0-1 km .81 / **1.83**, 1-5 km .68 / 1.34, 5-12 km 1.00 / 1.29, 12-18 km 1.31 / 1.10. T: 0-1 km .95 / .59, 1-5 km 1.09 / 1.02, 5-12 km 1.11 / 1.22, 12-18 km 1.31 / **1.91**. The tail-weighted CRPS itself was not computed here.
- The low-side speed misses at 0-1 km are balloons calmer than every member, the same direction as the fault in measure 7.
- Calm (< 2 m/s) with an inversion (> 2 K over 10-300 m), members / balloons: 23.5-50° .029 / .097, 50-90° .028 / .108. Both parts are too rare (23.5-50°: calm .229 / .351, inversion .091 / .133) and they are also linked too weakly: they occur together 1.40 times as often as by chance in the members and 2.07 times in the balloons; poleward of 50°, 1.08 against 1.95. This agrees with iss.47.
- Turbulent layers: about half of the member count is layers that are unstable by temperature alone, whatever the shear. At 6-10 km that is 3.4 % of member layers against .17 % of balloon layers; at 1-3 km 3.4 % against .46 %. So a wind-only fix cannot close measure 2.
- Seeds: `_s200` gives nearly the same table (largest gap .006 on the climatology ratios, .025 on the three-year ratios). The three weak rows are not seed noise.
- Early look at `b5_stack_base` (one seed, against arm I, 2019-21): pad wind 1.128 [1.060, 1.206], peak shear 3-12 km 1.098 [1.077, 1.119], peak shear 0-3 km 1.077 [1.009, 1.161], landing 1.014-1.016 (clear of 1), density level. **It is worse on goal 2 than arm I**; its registered score job still decides its own row.

*(3) Pairs that measure the same thing* (rank correlation of the observed values over cases):
- Wind change 500 / 1000 / 2000 m: .85-.96. Count as one measure (done above); 250 m stays visible as its own line.
- Landing 10 / 17.5 km: .90. One measure; report 10 km as primary.
- Wind pressure with landing 17.5 km .89 and 10 km .80; q-alpha with landing 3 km .83. So measures 3 and 5 partly count the same wind twice: a model with a better mean wind wins both. Peak shear is the most separate part of measure 3 (.59 with wind pressure), but it goes with wind change (.72-.77).
- Density 3 km against 12 and 18 km: -.88 and -.91, because the ground pressure is fixed. Effectively one measurement of column temperature.
- My reading: about five independent measures, not seven.

*(5) Script outline*, `scripts/global/v3_goal2_table.py`, about 120 lines. My inline version, with four draw files, took 23 s on 4 threads.
```
args: --arm NAME [NAME NAME] --ref NAME --out OUT.json --smoke      # refuse if OUT exists
load(name): b5 file, assert case order equals the case table, assert year.max() <= 2021
ok = complete u, v, T columns after wind_qc.clean                   # print the count
features(q): dict of the numbers above, same code for members and balloons
    imports: richardson, fall_drift from v3_shadow_card; TAILS, fair_thresholds from v3_report_rows
score(k, a, o): fair CRPS, or energy score for landing              # not v3_shadow_card.crps / energy, see section 3
floor(k): pairs of same station, same month, different year; half the mean difference
rates(): share above / below all members * 101, by band
combine seeds per case -> ratio of sums, 2000 station resamples
table: ratio to ref, ratio to floor, members / balloons, guard met, W / T / L; then goal line "wins n of 7, losses n"
selftest: other-year balloons of the same station-month as "model" give ratio 1 to the floor within .05;
          a member held out as truth gives outside rate 1 within .15
```
Load one arm at a time: about 170 MB of draws per arm in float64, before working copies. I did not measure the peak.

**3. What could make it wrong**
- `b5_clim.npz` draws from 1991-2020 balloons (`earthgram_global.py:163`), so it **holds the scored balloon itself in 24 % of the 2019 and 2020 cases** (.2 % in 2021). Any 2019-20 score against it is biased towards the climatology. I used 2021 only; other readers that load this file should be checked (`v3_10_lowwind.py:142` and `v3_11_seam.py:15` do).
- That bank also knows the station; our model does not. It draws with repeats when it has under 100 balloons, which makes its score slightly too high. It is a hard reference, but not Earth-GRAM.
- `v3_shadow_card.crps` divides by m², and `energy` shrinks its pair term. Both are the unfair forms and mildly punish spread. Fine for paired arms of equal size, wrong against the floor.
- Complete columns are 875 of 1,538, which favours stations with good balloons. Pad wind: only 17 % of the b5 soundings report a wind near 50 m, so its upper point is mostly interpolated; its weight in the 0-30 m mean is 1/6.
- Balloon layers are smoothed by reporting levels, which can lower the observed Ri < .25 share. Part of the factor 5 may be this; I did not separate it.
- Not checked: measure 6 as a CRPS, a third seed, humidity in the density, whether two of the seven should be merged in the goal's wording (that is the user's call).
- **Correction to task_051:** I wrote that 26 % and 33 % of soundings report near 50 and 100 m. The right numbers are **17 % and 26 %**. The conclusion there does not change.

**4. Next experiment**
Write the reader (CPU, no training) and run it on arm I seeds 100 and 200, then on every finished arm's b5 file. Pass rule, set now: (a) both selftest lines hold; (b) it reproduces the ratios above within .01; (c) seeds 100 and 200 agree in W / T / L on at least 6 of 7 measures. If (c) fails, the table needs three seeds before it may be quoted.
Then use it as a futility line for the next wave: a new arm at seed 101 goes on to more seeds only if at least one of the three weak rows (turbulent layers, peak shear 3-12 km, pad wind) improves by ≥ 3 % with its range clear of 0 and none of the other rows gets > 1 % worse with a clear range. This is a line for goal-2 arms only; it does not replace Rule S or S2.
The Earth-GRAM column needs one new CPU run of Earth-GRAM on the 1,538 b5 cases (2019-21, no locked year), shown as ratios only. I did not size that run; please do so before queueing it.
