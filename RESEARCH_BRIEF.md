> **Superseded (2026-12-27).** This brief is a snapshot of 2026-12-23 and is no longer the entry point.

> Newer state (2026-12-29): [CURRENT_STATE.md](CURRENT_STATE.md).
> Start with `SNAPSHOT_MANIFEST.md`: source commit, contents, disk and data sizes.
> Then read `docs/plans/V3_HANDOVER_2026-12-24.md`: current state and next steps.
> The newest records are at the end of section 7 in `docs/plans/MASTER_PLAN.md`; the live plan is `docs/plans/V3_SPRINT_PLAN.md`.
> Where this brief and those files disagree, those files are right.

# Research brief: where Tempest-ARKNET stands (2026-12-23)

This file gives a researcher the present state: what the tool is, what we want, what is measured, what is open, and the limits any proposal has to respect. The earlier brief (2026-12-03, with updates to 2026-12-17) is kept in [docs/results/RESEARCH_BRIEF_HISTORY_2026-12-17.md](docs/results/RESEARCH_BRIEF_HISTORY_2026-12-17.md). Where they disagree, this file wins.

How to read the numbers:
- CRPS is the score of a whole ensemble: lower is better, and a minus sign means better.
- Truth is balloons of 2022-23 unless stated. Fits use data up to 2021.
- Earth-GRAM results are ratios or win / tie / loss only.
- "Served" is what a user gets today. "Recipe" is the best tested stack, which is not wired in yet.
- Ids such as s1.196 are rows of [the plan](docs/plans/V3_SPRINT_PLAN.md). Ids such as 0x14 are records in [MASTER_PLAN](docs/plans/MASTER_PLAN.md) section 7. Codes such as G0 or P1 are sections of [the issue report](docs/results/report-2026-12-23.md).

## 1. The goal

Set by the project owner on 2026-12-23 (plan section 1.0), for climatology mode, 0-80 km:

1. No known fixable loss against Earth-GRAM climatology.
2. Clearly more useful than Earth-GRAM for flight simulation and rocketry. Working measure: at least 5 % better on most flight measures, a loss on none.
3. Very accurate from 0 to 100 ft (0-30 m).

On top of all three: **one continuous 0-80 km profile from one call and one setting, with no visible join, keeping all accuracy reached so far.** That is row s1.211: rules set, not built.

## 2. The tool

You give a place, a date and an hour. The tool draws an ensemble of profiles of wind (u, v), temperature, humidity, pressure and density. There are two uses: climatology (no weather known) and day of launch (a forecast or a pad measurement comes in).

| Height | Part |
| --- | --- |
| 0-10 m | wind held constant at its 10 m value |
| 10-50 m | straight line between the two lowest model heights |
| 0-18 km | generator: 4 MLP blocks x 512, about 2.8 M weights, 44 heights, 32 random numbers fed in through layer-norm scaling. Loss: fair CRPS plus energy, shear and variogram terms. Trained on ERA5, then a short fine-tune on balloons up to 2021. Post steps reorder and rescale the members |
| 18-34 km | regression chain on the member's own top values, with its own noise |
| 34-80 km | a second chain (36-76 km), then the MSIS model |
| Fine detail | turbulence added below the model's height spacing |

Key code:
- Generator: `tempest/generator/model.py`, `tempest/generator/train.py`
- User calls: `tempest_arknet/api.py`, `tempest_arknet/corridor.py`, `tempest_arknet/subgrid.py`
- Upper parts: `tempest/output/strat_ext.py`, `tempest/output/upper_f1a.py`
- Post steps: `tempest/output/v3_post.py`, `scripts/global/v3_post_stack_snap.py`

## 3. The recipe of record (0-18 km)

Tested offline, **not served**. Built up in this order:

1. **GX23** (0tg): the balloon fine-tune with 6000 steps, step weight 1.0 and a larger T departure.
2. **lr4nf, 4000 steps**: learning rate 4e-4, T anchor not faded aloft (0tn, 0u6, s1.95b).
3. **GX25**: ensemble mean taken over 3 seeds, a lapse-rate map, and member re-ordering at 10-18 km.
4. **GX25b**: the re-ordering acts on u and v only.
5. **dr.01** (0wp): 50/50 quantile blend with the base net above 11 km.
6. **dr.26** (0wq): a base net trained with 16k batches, used aloft only.
7. **dr.02** (0wr): T members re-ordered.

The post steps are ported to `tempest/output/v3_post.py` and match the bench bit for bit (s1.106).

## 4. Measured strengths

- **10 m:** better than both Earth-GRAM versions on speed, u, v and T.
- **16-18 km T:** the recipe beats Earth-GRAM by 10 %.
- **19-22 km T:** with the recipe below it, the chain beats station climatology by 13 % (2022-23).
- **Pad mode, 0-3 km:** a pad reading lowers CRPS by 22-25 % (s2.14).
- **Joins:** no visible step at 18, 34, 36, 70 or 76 km. Pressure and T agree within .06 % below 70 km.
- **Recent opt-in repairs:** shear of the default model -16.6 and -12.5 % (s1.196); changes over a launch window -5.8 to -8.0 % (s1.198). See section 6.

Recipe CRPS against the station's own climatology (1.00 = level, lower is better):

| | 0-1 km | 1-5 km | 5-12 km | 12-18 km |
| --- | --- | --- | --- | --- |
| u | 1.01 | 1.00 | .98 | .95 |
| v | .99 | 1.00 | 1.00 | 1.01 |
| T | .98 | .95 | .93 | .92 |

So wind below 12 km is about level with a station's own long record. The value there is that the tool also works where no station exists.

## 5. Open problems

Full list with evidence, causes and an order of work: [docs/results/report-2026-12-23.md](docs/results/report-2026-12-23.md). Machine-readable: [docs/ideas/issues.jsonl](docs/ideas/issues.jsonl).

### 5.1 The product is not what we tested
- Every repair is a separate switch, all are off, and no setting turns on "all that passed" (P2).
- The default top is 30 km (P4). Single profiles, corridors and `rocketry.global_monte_carlo` do not run the same steps (P5).
- A regional model takes over inside a few launch-site boxes. At a box edge, T changes by 2.4 K and the 10 m wind by about 1.4 m/s within 10 km (P6, row s1.218).

### 5.2 Joins: the parts do not act as one draw (`iss.22`)
- Members are too smooth across 13-20 km. Correlation of levels 3 km apart, tool / balloons:

| Belt, variable | 14-17 km | 16-19 km | 17-20 km |
| --- | --- | --- | --- |
| 30-60 deg u | .91 / .71 | .86 / .70 | .84 / .63 |
| 30-60 deg v | | .85 / .69 | |
| 30-60 deg T | .87 / .65 | | |
| 15-30 deg v | .82 / .50 | | |
| 0-15 deg u | .61 / .06 | | |
| 0-15 deg v | .61 / -.14 | | |
| 0-15 deg T | .12 / -.37 | | |

- The lower and upper parts of a member are almost unrelated: T at 1-5 km against 12-18 km is -.07 in members and -.44 in balloons.
- The error at 18 km is carried up: at 19-22 km CRPS is 36-44 % worse than with the balloon's own top. Most of that is day-to-day weather.
- Pressure and T differ by 1.1 % at 70-80 km.
- A single 0-80 km net was tested in emulation. It was within .5 % of the chain in every band, but worse right at 18 km. Not tested: training the 0-18 km generator together with the upper levels, or large generative nets.
- **0-80 km has never been scored as one product** (T1).

### 5.3 The lowest 100 ft (`iss.21`)
- **The 10 m wind does not know the time of day (G0, row s1.217).** At 23 airports the real mean goes from 3.2 m/s at 06 h to 5.0 m/s at 15 h local time. The served model stays at 4.4-4.55 m/s. The recipe has about a quarter of the real cycle, so switching to it does not repair this. ERA5 itself holds only about a fifth.
- We did not see it earlier because about 95 % of the test cases are at 00 or 12 UTC (T9).
- Only two model heights, 10 and 50 m, carry the layer (G1). No table at 2 m or 30 m exists yet (G6).
- 10 m speed is 5.5 % worse than the site's own climatology (G2). Calm hours are too rare (G3).
- Temperature does follow the hour: it has about three quarters of the real daily cycle (G8). So the input is there, and the wind part does not use it.
- Ground T, humidity and density are too sure of themselves. The 5-95 % range holds 79, 74 and 81 % of 816 balloon surface values, where about 87 % would be honest. Many sites have a fixed offset that the members do not know about (G7).
- Ground inversions above 2 K: 16 % of balloons, 10 % of members (G4). A repair is queued (s1.208).

### 5.4 Members that are too smooth or not physical
- **Turbulent layers (B1).** Richardson number below .25 at 1-5 km: 8.1 % of member layers against 4.2 % in balloons. At 5-12 km: 9.0 against 4.4 %. Without a repair this loses to Earth-GRAM at 6-18 km. The strong form of the repair wins by 20-46 % offline (s1.206, s1.207 queued).
- **Wind and temperature are not tied (B5).** Correlation of v and T in the lowest km: .10 in members, .32 in the training targets, .29 in balloons. The generator does not learn a tie that its targets contain.
- **Tropical shear at 12-18 km:** a re-ordering step removes about 40 % of the squared 1 km wind steps. The repair lowers the shear score by 14.4 %, but its low part failed (s1.195). The high part alone is judged again as s1.214.
- **Wind ignores the pad height (B10):** T, pressure and density are read again at the height of the real site, the wind is not. This matters for pads more than about 200 m above or below the model's ground.
- **Places without a station (B8):** the balloon gain almost vanishes (+.1 %).

### 5.5 Above 18 km
- 18-34 km: many stations share the same error for weeks (polar warmings, QBO), but members treat them as independent (S6). The QBO table ends in 2025-12 (S2).
- 34-80 km: the spread is too small (U8), most waves of a few kilometres are missing (U9), and v hardly varies (U1).
- Month edges jump by up to 12 K and 32 m/s, and the turn of the year is the worst at 45 km (U3). The full repair failed (s1.188, 0x8), but its QBO and wind-table parts pass and exist as a switch.
- Close to a pole the winds of neighbouring points disagree by 13-43 m/s at 30-60 km (U14).
- Density is 4.5-6.5 % too high at 78-90 km (U12). Pressure changes with the height step the user asks for: 2.3-3.5 % at 5 km steps (U6).

### 5.6 Flight use
- Landing drift from high apogees is far too long: 25-39 % at 10 km apogee and 44-209 % at 30 km. The default descent rule ignores that thin air makes a parachute fall faster (F4). A density-scaled rule passed as an opt-in, `descent="density"` (s1.219); the default is still the old rule.
- Same-day ground reports are used only near the home region (P8).
- Vertical wind is missing outside the boxes (F6). The choice of launch hour has no signal (F5).

### 5.7 Clean failures
These had a real test and failed. Do not propose them again without a new reason:
- low-rank noise per height in place of the present noise;
- more width, depth or steps, and further learning-rate sweeps;
- loss changes without a new signal (strong-wind weight, shear energy score, lapse hinge), and 8 samples per row;
- blends with climatology in the training stage;
- monthly vortex and annular-mode inputs;
- localised pad updating with one length;
- balloon targets for T at all heights;
- donor balloons from other stations for pad winds.

The full list, split into "tested and failed" and "never got a real test", is in [TRIED.md](TRIED.md).

## 6. Decided, running and queued (2026-12-23, 14:45)

Decided in the last days. All passes are opt-in switches, off by default:

| Row | What | Verdict |
| --- | --- | --- |
| s1.196 (0x14) | default model's re-ordering, repaired | PASS: shear -16.6 / -12.5 %, T steps -3.2 % |
| s1.197 (0x15) | 20 flights that stand in for 100 | PASS for 0-18 km only. The 0-80 km part was missed |
| s1.198 (0x16) | memory per wind pattern over a launch window | PASS: change over time -5.8 to -8.0 % |
| s1.199 (0x17) | likeness per wind pattern for corridors | FAIL, near miss. 100-300 km improves by 12.7 %, but landing gets 1.2-1.5 % worse and the u-v link is 1.19 (limit 1.1) |
| s1.219 (0x18) | parachute descent that speeds up in thin air | PASS: drift equals an independent density formula. A physics fix checked against a formula, not against real flights |

Running or queued, so **no verdict yet**:

| Row | What | Known so far |
| --- | --- | --- |
| s1.200, dr.31 | launch-day update from one earlier balloon | tests running |
| s1.201 | sharpest 100-200 m wind changes in the fine detail | queued |
| s1.206 | softer limit on steep T layers | offline PASS |
| s1.207 | strong shear placed where the air is stable | form A narrowly failed offline, form B is open |
| s1.208 | ground inversions | offline CRPS of the T rise -2.4 % (2019-21). A smoke run on 2022-23 cases already showed about the balloons' share, so the fault may not carry over |
| s1.209 | site's own past blended in at 10 m to 1 km | balloon truth: speed -6.3 %, T -4.4 %. On airport truth the 90 % coverage falls when a balloon past is used |
| s1.199v2 | s1.199 again with changed distance laws (u and v share one law; longer reach for the largest patterns; both) | rule written before the screen. It is a second look at the 2022-23 cases that judged s1.199 |
| s1.212-s1.216 | near misses judged again on fresh cases | the rules were set after the first verdict, so read them with care |
| sl.01-sl.07 | cheap screens of bold ideas (list below) | queued |

The bold screens are: height measured from the tropopause; weather type first and detail second; one net that fills in any partial profile; a season of profiles that hang together; several places at once; scoring by flight outcome; and a net that starts from balloons with ERA5 as helper. Variants and better forms are welcome.

Rules set, not run: s1.210 (wind curve below 50 m), s1.211 (one 0-80 km call). Proposed on 2026-12-23, not built: s1.217, s1.218.

## 7. Comparisons that do not exist

- Earth-GRAM 2026 above 18 km.
- The whole 0-80 km profile as one product.
- Anything against Earth-GRAM above 76 km.

They are run once, and only after the owner says so. For 36-76 km there is an older comparison with Earth-GRAM 2016 (rows 0qt and 0qz).

## 8. Data

[DATA_GUIDE.md](DATA_GUIDE.md) lists what is on this branch and how to load it. In the working tree, not on this branch:
- **Training:** ERA5 (daily store, 1991 on) and IGRA balloons. 58 % of the training balloons are from before 2010. Many of those hold no reported wind between the ground and 300 m, and the archive filled the gap with a straight line.
- **Upper air:** Aura MLS, SABER, NDACC lidar, COSMIC-2, WIRA-C, TIDI, and high-resolution sondes.
- **Near ground:** airport reports of 2016-21 at 19 sites.

A new download has to be named in a proposal, with its licence and size.

## 9. Limits every proposal has to respect

- **Machine:** one laptop, a GPU with 12 GB, one training at a time (hours, not days), at most 16 CPU threads. A profile call has to stay fast on a normal PC.
- **Years:** fit on data up to 2021. Choose on 2019-21 with a fit up to 2018. Judge once on 2022-23. Nothing from 2024 on, and no held-out place.
- **Inputs:** no station id, and no raw latitude and longitude, as network input for places without records.
- **Switches:** every new part is an option first. Off means unchanged output, bit for bit.
- **Rules first:** the pass rule is written before the run. A gain has to hold on all three seeds.

## 10. Newer than sections 1-9

After section 6 was written, the issue report gained rounds 4-8. The new findings (cold design limits at 20-30 km, members alike across launch hours and dates, gaps in the rocketry paths, the daily wind cycle by height) are listed in [STATE.md](docs/gemini/prompts_2026-12-23/STATE.md), sections E and J, with rows s1.217 and s1.220-s1.231 of [the plan](docs/plans/V3_SPRINT_PLAN.md).
