# Current state (2026-12-29): read this first

Written for external reviewers and research agents. It is newer than `RESEARCH_BRIEF.md` (2026-12-23) and `V3_HANDOVER_2026-12-24.md`; where they disagree, this file and the newest record in `docs/plans/MASTER_PLAN.md` section 7 win. Ids like `0x109` are records in that section; one line per record is in [docs/results/VERDICT_INDEX.md](docs/results/VERDICT_INDEX.md). Source: branch `earthgram-comparison` at `4d145806` plus uncommitted work.

## 1. Goals (set by the user, plan section 1.0)

1. No known fixable loss against Earth-GRAM climatology, any variable and height band.
2. At least 5 % better than Earth-GRAM on most flight measures and a loss on none: wind change over 250 m to 2 km, turbulent layers, peak loads, density on the climb, landing spread, rare extremes, pad winds with inversions.
3. Very accurate winds, T, humidity and pressure at 2, 10 and 30 m, against stations and towers.
4. One continuous 0-80 km profile from one call and one setting, with no visible join (row s1.211).

The line-by-line scoreboard (last updated 2026-12-25) is in plan section 2.12.1.

## 2. Where the model is

- **Served to users:** the older bundle. It has not changed; most V3 repairs are opt-in switches.
- **Recipe of record at the 12-24 handover:** GX25b (`gxs_lr4nf4k`, 3 seeds) with its post steps.
- **Research stack now (0-18 km):** base `b5_mr33_siteT10_lw3`, plus Wave 2 steps 2.1-2.3 (balloon operator rows, anisotropic noise, censoring-aware and Mundlak terms; configs `configs/rebuild/w2_p2_s2*.toml`). Step 2.3 passes on three seeds with no veto (`0x115`). The gain is small and near the ground only; the u gain over all heights is not confirmed (`0x113`).
- **Upper net (above 34-36 km):** keep on three seeds, CRPS 36-76 km 2.88-2.89 against 3.60 for the relaxation baseline and 5.62 for the shipped chain, against MLS 2019-21 (`0x111`).
- **Forecast mode, defaults changed:** members for several places are tied (`0xee`, `0xf7`); rougher members with the north/south mirror are on for lead days 4-10 (`0xf8`, `0x102`).
- **Next step, waiting for the user (D-36):** Wave 3, the retrain with data up to 2021. It costs a look at the 2022-23 development years.

## 3. Verdicts since 2026-12-27 and other recent closures

| Line | Verdict | Why | Record |
|---|---|---|---|
| Turned departure without ground fade (`depart-turn-nofade`, dr.48) | closed | wind tie below 1 km better, but low Ri gets worse, on 2019-21 and again on 1995-2000 | `0x10d`, `0x110` |
| BARRA2 near-ground wind rows (step 2.4) | closed, no gain | safety limits met, no wind gain at 0-1 km | `0x114` |
| Track 5B v4 | FAIL, paused by the user | CRPS +1.34 % (limit +1.00); 10 m strong wind 1.88x | `0x10a` |
| 2001-2018 training pair, every row with a departure (dr.47) | closed | failed by one cell | `0x108` |
| Stable-output law plus T-wind tie (dr.46) | closed in the base net | failed by one limit | `0x103` |
| Launch-day update without a net (mr.50) | FAIL by its rule, idea open | the older dr.31 / dr.32 stay | `0x105` |
| Launch-day update with the fill-any-profile net (sl.03) | FAIL | the net never sees the 6 h old balloon | `0xf9`, `0xff` |
| Local layer noise (dr.43) | closed as built, issue open | the free noise stayed near its start size | `0xf1`, `0xfa` |
| Trained random site effect (mr.31) | closed | no clear gain at left-out stations | `0xf0` |
| Variogram weight 1.0 (mr.35) | closed | made the target worse | `0xe9`, `0xea` |
| Airport hour term for the 10 m daily cycle (mr.44) | FAIL | it shrinks every airport to the mean of all airports | `0xe8`, `0xeb` |

Older closed lines: [TRIED.md](TRIED.md) and the verdict index.

## 4. Open problems, where ideas are wanted

1. **Too many unstable layers at 3-6 km** (Richardson number below .25): about 34 per 1,000 in the model against about 8 in balloons. Tying the T step to the wind step reaches about 28 (`0xfc`); adding the stable-output law reaches 23.8 but fails another limit (`0x103`). With the balloons' own link it would still be about 22, because over half of the rest are layers past the dry adiabat (`0x100`).
2. **Peak shear and the link between nearby layers:** mean peak 3-12 km 11.8 against a target of 12.7; correlation of layers four apart .50 against .35 (`0xf1`).
3. **10 m wind:** the raw net keeps about .30 of the observed daily swing at land airports; calm nights are far too rare (.23 against .39 in reports). Per-station means must survive any repair (`0xeb`). Maps of terrain and land cover explain only about a fifth of the station-to-station error (`0x104`).
4. **Strong 10 m wind over land:** ERA5 and the training target have too few, the finished nets have 1.1-1.6 times the observed share above 8 m/s (`0xfe`).
5. **Southern-hemisphere turning of wind with height:** wrong sign or too weak in the served model; forecast members repair it by mirroring, climatology mode does not yet.
6. **One call 0-80 km:** the first full recipe failed (`0x46`): the troposphere-stratosphere T link at 17-20 km is too strong, and the cause is in the 0-18 km net.
7. **No 2 m or 30 m table** on stations and towers; RH and pressure near the ground are not measured.

## 5. Rules any proposal must respect

- Fit on data up to 2021. Screens fit up to 2018 and choose on 2019-21. 2022-23 is only for judges written down beforehand. 2024 and later, and held-out stations, are locked for one final test.
- Pass rules are written before the run, with a number and a limit. One seed screens, three seeds judge. A screen compares raw nets (blend and post steps off).
- A failed idea is not closed after one variant, but do not propose a closed line again without saying what is different.
- Every new option is off by default, and off means bit-identical output.
- Hardware: one laptop, one 12 GB GPU, one training at a time, 16 CPU threads. Run time without torch.
- External data needs a name, licence and size. Downloaded data is on hold except BARRA2 (2026-12-28).
- Earth-GRAM numbers are only ever quoted as ratios or win / tie / loss.

## 6. A useful answer looks like

An idea with: the problem number above; the mechanism; why it is not already in the verdict index or TRIED.md; the cheapest test that could kill it (CPU first); the pass rule as a number; and the risk that it only hides the fault (a blend or clip) instead of fixing it.
