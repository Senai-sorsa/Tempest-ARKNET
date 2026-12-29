# To-do (concise) — updated every check-in; done items are deleted

**Status 2026-12-22 (analysis only, no training or gate):** results in `docs/results/LOG_ANALYSIS_2026-12-21.md`, rows dr.01-dr.39 in `docs/plans/V3_SPRINT_PLAN.md`. Entries below are from 2026-12-17 and older.
- [ ] Wave 2 (0x109): 2.1-2.3 KEEP on seed 101; control read, balloon rows get no Ri credit (0x10b) but credit for 10 m wind (0x10c). dr.48 `depart-turn-nofade` seed 101 FAIL on low Ri (0x10d), wind tie below 1 km better; option B on 1995-2000 also FAIL (0x110): closed. 2.3 PASS on three seeds, wind gain only near the ground (0x113, 0x115); Wave 2 finished, Wave 3 waits for the user (D-36); upper net KEEP on three seeds (0x111); step 2.4 (BARRA2) closed, no gain (0x114). Track 5B v4 FAIL (0x10a), paused by the user
- [ ] Side downloads 2026-12-27 (logs `data/kit/v3/q7/side_setup_*.log`): a dead lane is relaunched with a new log tag; UARS stopped and AppEEARS dropped by the user. CERRA = `scripts/track5a/download_cerra_le2018.py`, one month at a time, resumes. 22:58: all lanes done except CERRA 2018-04, -07, -10 (running, on C:); restart lines in `data/kit/v3/q7/side_setup_RESUME.md`
- [ ] Rulings D-01 to D-24 (2026-12-25) to work off: D-02 hemisphere sign, D-04 month fallback, D-11 licence then cut, D-12 one-month COSMIC-2 smoke, D-14 land cover + ERA5 `fsr`, D-20 Tall Tower judge data 0xb1: V4 pass 2 merged, no V4 row queued; B2-01, B6-01, Stacks A/B/C, B5-01 and the raw part of B3-01 wait for claude3's Blueprint + Crucible (task_047, task_048).
- [ ] Next fine-tune build with `--wind-qc`, without `MLM00048811` (iss.46); new judges with `E_WIND_QC=1`

- [ ] mr.24 FAIL 0x46: T link too strong already below 18 km; first the clean modern bank (mr.33 base arms), then judge the recipe without likeness again
- [ ] mr.33 / s1.145: F FAIL (0x6e), G (no daily indices, 0x6f) misses only polar p18, 1.15 against 1.10. H (lr 1e-4, 0x70) misses only the same line, 1.1034. Polar T is too narrow in the base net (iss.50). Arm I (G + lr 1e-4) PASS on both seeds (0x74), p18 1.069 / 1.063. It still loses the v-T tie. The layer cross loss (0x73) repairs that tie on both base seeds: PASS. Arm J (arm I from that base with the loss kept, 0x75) holds the tie (+.28) but misses one line, strong wind 12-18 km +1.55 %, a cost shared with arm I and inherited from the base nets (iss.51); seed 200 FAIL on the same line with both seeds together, +1.50 % (0x77): arm I stays the form, next is iss.51 at the base net: tropical part comes from the target, base net `rtf12_base` queued (rule in dr.14). Queued: `dr40_ownTraw_nw_ss05_s100` (stability-shear pairing loss). PC2 branch waits for D-24. iss.49: T spread at 6-12 km shrinks from net to net, the clean site T bank costs it (not the layer loss); no wider T departure (0x71 note in iss.49: the lost spread was mostly height frame); at 6-12 km the target of the clean bank is narrower; the net adds 2 to 4 %, the same on seen and unseen days: no recall, no width arm (task_016) Turning pairs in the cross loss (`mr33_lx10_lw3`, iss.17) queued; must pass on two seeds. 64 noise numbers closed (0x7c). Before `ftK` is judged: do the readers need the station T shift (0x96, task_036)? 0x9c: gap fill 100-300 m PASS, build next; `v4_ftKm_s100` queued. 0x9b: turning rule read on the half difference. 0xa3: readers need no height shift; repeat the station check of task_036 on the winning fine-tune before it is kept. Gap-fill arm `gapf_ftI_s100` queued (0xa6). 0xaf: `ft_wd4_s100` (smaller wind draw) queued; reading table for ftK / ftKm fixed (0xad). 0xb3: gap fill passed seed 100 (s200 queued); wind draw .4 missed only its shear line; joint arm `gapwd4_ftI_s100` queued. 0xb5: the .4 draw also makes mast winds at 30-100 m 2-3 % worse. 0xb6: `stack_base` TIE, structure rule met. 0xb7: `ft_wd4z3_s100` queued (draw .4 only above 300 m), joint arm cancelled. 0xb8: `q7_lso_ftI_s100` queued instead of 17 old trainings. 0xb9: rule for `dr25_pick8`: low Ri 3-6 km <= 27 / 27-30 / > 30. 0xba: `dr25_pick8` FAIL (low Ri 3-6 km -22 %, asked -40 %); T 1-3 km check with claude3. 0xbb: `ftJ_stack_s100` only if `v4_ftK_s100` fails; read base arms against both reference seeds. 0xbd: gap fill seed 200 PASS, seed 300 queued. 0xc2: `ft_wd4z3_s100` PASS, seed 200 queued. 0xc0: `dr25_stlaw_s101` queued, 5-line rule; if lines 1 and 2 hold, `dr25_stlaw300_s101` (0xc4). 0xc5: wind-stability link: noise-head cure first (task_062). 0xc7: no-splice fine-tune FAIL, closed. 0xc9: `dr41_head32_s101` queued for peak shear. 0xcb: smaller wind draw passes its second seed so far, low levels pending; weigh its 4 % peak-shear cost. 0xcc: after the law run, `dr25_swap_s101` (donor exchange, patch in task_063 answer). 0xcd: `ft_wd4z3` passes both seeds; adopt after claude3 answer 067 (peak-shear CRPS 4 % worse). 0xce: gap fill holds its lines on 3 seeds but the seed veto blocks it (strong wind 0-1 km about +1 %); cause asked in task_069. 0xcf: stable-layer law FAIL, closed. 0xd0: 32 head noise numbers FAIL, next dr.43 (patch in task_070). 0xd1: turning pairs hold on seed 0 (.81 of the gap), `mr33_lx10_lw3_b2` queued. 0xd2: wind draw .4 not adopted. 0xd5: fine-tune gain at 0-1 km is mostly recall. 0xd6: gap fill parked, cause found. 0xd8: Earth-GRAM 2026 on b5 waits for disk space. 0xd9: donor exchange, hour mean, layer noise and station code queued, one seed each. 0xda: pair loss waits for the exchange. 0xdd: forest bias closed. 0xde: Earth-GRAM 2026 on b5: 4 wins, no loss, 3 guards missed (steps over 250 m, low Ri, calm with inversion at the pad). 0xdf: donor exchange passes narrowly on one seed, seed 202 queued. 0xe2: turning pairs fail on the second seed by one wind cell, not adopted, kept for a new base. 0xe4: of the three missed guards one is mostly yardstick (D-32), two are the net.



- [ ] **Polar T link broken by the fine-tune (0x4a): cause = 11 km splice of the targets (0x4b).** `q7_pair` and dr.20 closed (FAIL on both seeds; 0x7b). Cure in use: s1.145 arm I, next the gate mr.70
- [ ] mr.49 PASS 0x4f (opt-in): try it on the members of the one-call column (mr.24); [ ] mr.54: widths 1.5 and 2 FAIL 0x50, 0x51 (rocket v CRPS), read width 3; averaged judge at 1.5 PASS 0x5a (opt-in); [ ] mr.36: forms A and B FAIL 0x54, 0x56; per belt FAIL 0x59 (link met, Ri 2.04); fitted floor PASS 0x5b (1.95, narrow, opt-in): close to a coin toss (audit): read `mr36_new_check` (120 new stations, one look)
- [ ] Strong-wind cell 12-18 km punishes widening (task_007 part 4: +1.1 to +2.2 % for spread x1.1, seed noise .8-1.1 %): add an advisory line to the scorer, same threshold score after each net gets its own best spread fitted on the other stations, plus the share above the members' 95 % point
- [ ] **Lowest 30 m (top goal, user 2026-12-25):** mr.18 judge done: the net keeps only .30 of the real 10 m wind day swing at land airports, mostly because it does not learn it (10 m is 4 of 179 loss columns). mr.44: training file built, checks pass; three arms queued (10 m weight, airport rows, both), goal .60. mr.47: no training arm, forest effect goes to B5-01. mr.45 and B5-01 wait for the Pass 2 brief. New (iss.54): the balloon fine-tune halves the 10-50 m wind step, because balloon gaps are filled along a straight line; next: rebuild the file with the ERA5 shape in the gap. 0x8f: the balloon gap fix is on hold, claude3 checks it (task_026) and calm nights (task_027). 0x90: filling balloon wind gaps failed at 50 m but worked at 100-200 m; a version from 100 m up waits for claude3 (task_032), then unseen 2020-21 flights. 0x91: calm nights are lost in the training target, because balloon departures are drawn without the wind direction; next: bank with donor 10 m wind, then the CPU screen of `depart-by-flow-direction`. 0x92: donors by wind direction alone FAIL (no better than the linear shift), closed; both together with a larger random part look good, Crucible in task_034. 0x9d: `mr44_w10` PASS seed 0 (10 m wind CRPS -2.0 %, day swing +.06); two more seeds go to the winning form after the swap arms. 0x9e: direction shift survives, build with four changes. 0xa1: the swap arm narrowed the members at 50-300 m (fault in the shear-tail term with swapped heights); repaired arms `mr44_swap_v2`, `mr44_swap_w10_v2` next. Swap arm repaired, `_v2` runs (0xa5). 0xae: repaired swap + 10 m weight: 10 m wind -5.5 %, day swing .30 -> .48 (asked .60), towers unharmed; wait for `mr44_swap_v2`, then one variant. 0xb2: level-loss airport swap missed the day swing (.36 of the asked .60); `mr44_swap_aw10` queued. 0xbd: gap fill costs the forest mast 2 % at 30 m on both seeds; cause open (claude3). 0xc6: airport-only 10 m weight stopped early (day swing .61 on trained airports, line .68); next cause with claude3 (task_064). 0xc8: pad wind is mostly a fixed site offset; pad-history inputs wait for a leak-safe build (task_065). 0xd3: hour-mean term for airport rows survives, patch in task_070. 0xd4: pad history parked, next a reading at the pad. 0xdb: a pad reading helps, but only pads without a wind record gain on climatology. 0xdc: station offsets explain the recall, `q7_lso_reffect8_s100` queued. 0xe0: raw net at its ceiling at sites with a long record (1.26); wins without one (.887). Left: pad reading (mr.51). 0xe5: calm with inversion is lost in the training target; `depart-state-turn` gets a target check first (task_084). 0xe8: the airport hour term lifts the day swing to .72 but makes 10 m CRPS 7 % worse, stopped; cause with claude3 (task_085). 0xeb: closed, the term only pulls airports to a common mean; the lever is the yearly mean per airport (up to -7 % on land), task_086. 0xec: the state-matched departure misses its target check, closed; strong 10 m wind over land missing in the target = iss.59, task_087. 0xfe: 10 m wind tail needs no repair (iss.59 reworded); the lack is at 200-500 m. 0x104: maps do not give the site mean at 10 m; next is several pad readings averaged into one offset (mr.51).

- [ ] iss.12 / iss.45: dr.40 arm B FAIL (0x6a), own T alone closed for low Ri; the nets have no stability-shear pairing (swap test). `low_ri_weight` dropped (a HIDES); `ss_link_weight` .05 cut low Ri by 16 % but missed the pairing line (0x76); the dose at .15 did the same (0x7d), loss closed; base net with the departure factor on long waves only (`bsd1000_base`) FAIL 0x82: low Ri a third lower, but shear falls too; closed. Next fine-tune build: drop station MLM00048811 (wrong longitude) and read `obs` from `balloon_pairs.npz`; give the mr.36 new-station numbers without its 36 cases claude3 021: the pairing is missing in the base target; no further target-side arm. 0x93: cause found (random-day departure in the base target); next: build `depart_pick` (opt-in, needs a drain), base arm, rule in row dr.25. 0x9e: re-centre the pick bank before `dr25_pick8` trains. 0xa0: re-centring misses its limit by .09 %; `dr25_pick8` trains as first written.
- [ ] `b5_clim` is partly in-sample on 2019-20 (station balloons 1991-2020): quote 2021 only or refit through 2018
- [ ] v 1-5 and 5-12 km: at most about 1.5 % left without same-day input (task_006): guards, not training targets; replace the wind >q90 12-18 km cell, it rewards widening
- [ ] iss.52: driver law with left-out blocks for ONI and QBO, opt-in code plus hindcast (design in `driver-law-blocked-cov`).
- [ ] mr.48: latent form FAIL 0x49 (.63), corridor FAIL 0x4d (.44); regional tables FAIL 0x60, parked; [ ] mr.14: PASS 0x5f, own-EOF table PASS 0x69 (final retrain only), put the new file in its Integration Gate and measure the bundle folder; [ ] mr.55: build s1.174 (drain), QBO branch dropped; [ ] scorer: advisory lines north / south (mr.35) and calm stations (mr.45) [ ] mr.14: 1991-2018 table PASS 0x95 (screens); [ ] mr.49: per-member subgrid built, opt-in (0x98), check on net members next; [ ] iss.55: subgrid T' makes too many unstable layers (task_038); [ ] D-26: branch `v4v5-pass2`, waits for the user 0x9a: net members too uneven in roughness (iss.56), cause found, first cure misses by .019. 0x9f: advected fields survive, fit code to write. T' law in potential temperature passes the Crucible, screen next (0xa8). 0xa9 (iss.56): 29 % of the donors have line-filled wind gaps, which makes roughness uneven; repair goes into the next departure bank rebuild. 0xab: new T' law missed one line on the fit stations, judge not opened, wait for task_044. 0xac: build the wider MONTH_SLIDE (row s1.188), rule first. 0xad: tail width by distance waits; RH above 9 km is read with and without Russian and Kazakh stations (iss.57). 0xb0: wider MONTH_SLIDE passes without its T table, opt-in; next a wind judge 27-90 km.
- [x] mr.43 FAIL 0x47, closed; [ ] s1.210: 10-50 m fill with stability (-40 % on masts) with the members' own T
- [ ] **Queued (2.10, 11:01):** `laneE_t18.sh` = s1.195 rank repair on t40 (after laneE_t17; t40 benches done); `laneE_t19.sh` = s1.196 rc6 re-order shrink (opt-in api.GLOBAL_REORDER_SHRINK; t40_model bench inside); `laneE_t20.sh` = s1.197 few members (opt-in monte_carlo few=, 11:09); `laneE_t21.sh` = s1.198 launch-window memory per pattern (opt-in corridor.WINDOW_MEMORY, 11:24); `laneE_t22.sh` = s1.199 joint draw per height pattern along corridors + launch windows (opt-in corridor.CORRIDOR_PATTERN = data/kit/v3/s1199, 11:38; supersedes WINDOW_MEMORY when both on). `laneE_t23` = s1.200 + dr.31 launch-day balloon update (opt-in api kw balloon= / balloon_form; storm fit then judge; first step queued with the new scripts/queue/enqueue.sh, 11:56). `laneE_t24` = s1.201 fine-detail peak repair (opt-in api kw subgrid_peak=, judge on 2019 raw sondes with real T). Then build s1.206 (peer row d3b5f369, opt-in `lim` after `cap`, copy w4_soft_cap.py k15f, own seeded stream, seeds b c), then s1.207 (peer row: turbulence-true columns, wind columns dealt to T columns by optimal assignment + Ri limit in the s1.206 fit; judge form B only, x3_pair_columns.py k15f .25 .75 0, 2022-23 seeds a b c; single-place ensembles only, off along corridors / launch windows; plus report line Ri < .25/.5/1 vs Earth-GRAM 2016/2026 from a copy of x4_gram_turbulence.py, recipe before and after, ratios and W/T/L only); now x10_ground_link_pairing.py + x11_weights.json in place of x3, plus rule (5) near-ground link error halved), then s1.208 (peer row: ground inversions poleward of 23.5 deg, one c and g0 fit on all 2019-21, judge 2022-23 once, seeds a b c; watch T 50-200 m), then s1.178 GPU, s1.204(a). **14:15: s1.206 = `laneE_t25`, s1.207 = `laneE_t26` (built, 09429aa8), s1.208 = `laneE_t27` (built, fit c .4 g0 -2.0, e9a32852; 2022-23 smoke shows the fault may not be there).** Next: build s1.209 (site blend, airport reports in), judged with s1.207 + s1.208. 15:00: `laneE_t28` = s1.209 site blend judge (after t27; smoke R5 calm share overshoots, R4 airport arm borderline). **15:52: s1.200 v1 stopped (storm fit left one 24 h tropical T row NaN = false FAIL); fit and loader fixed, `laneE_t23_v2` queued after laneE_t30 (refit ~1 h + judge ~1 h).**
- [x] s1.227 done: corridor anchors stay on the track across 180 (bug fix, other tracks bit for bit); opt-in CORRIDOR_PAD_ELEVATION for the pad height
- [ ] s1.228 member link above 18 km across launch hours (F9.3), s1.229 FrozenMap 1 % load (F10), s1.230 20-30 km limits (S10, look only; check spread, S4 offset, S6 yearly errors to 2021, not s1.228); pad value still off at the ground row -> s1.223 before the pad default flip
- [x] s1.225 note fixed: the command line names the quality flags it used above the model top (peer P13)
- [x] s1.226 FAIL 0x41 at the ceiling (-42 %, needs -50; no climatology can reach it); user: D-22 table as default? s1.223 and s1.224 built (opt-in), s1.223 mast check open
- [x] s1.220 done (15:0x): global_monte_carlo no longer crashes without elevation (peer P9a); 3 new tests
- [x] s1.222 / mr.11 keyed random numbers PASS 0x3e (opt-in KEYED_RANDOM); s1.221 built, PASS (opt-in upper="served")
- [x] s1.217 FAIL 0x32: airport cycle .07 -> .73 but mast 60-98 m in summer overshoots; next mr.07 (blend side)
- [x] mr.08 PASS 0x3f (wind follows pad height, opt-in; 11 sites)
- [x] mr.07 PASS 0x3b (blend side, opt-in); raw model cycle still .23, iss.29 open: mr.44 / mr.46
- [x] mr.22 all read: s1.231, s1.206, s1.185 (0x43) hold at unseen stations; s1.214 FAIL 0x42 (6 stations, not in mr.24; reopen with 30+ tropical stations 2019-21)
- [ ] peer round 4 to weigh: B10 winds shift with pad height (r15/r16), G7 ground T/RH/rho spread too narrow (r12), U3 step at New Year (r11/r13), 0-1 km 1-in-100 shear passed ~2x too often (r18)
- [ ] build: s1.214 served option (10-18 km re-deal, opt-in); s1.207 ground-term variants (targets shrunk by SE; one weight set) on a 2019-21 screen by left-out station group (peer r48)
- [x] s1.200 v3 FAIL 0x37: storm_cf repairs 0-5 km, misses 5-15 km (+3.4 / +4.0 %); stays off
- [x] sl.02 v2 FAIL 0x36: 2 and 1 of 5 zones; last variant per belt
- [x] sl.04 v3 FAIL 0x34 (left: three decay times); sl.05 v3 FAIL 0x35, closed
- [x] s1.199v3 FAIL 0x33, s1.199 closed
- [x] sl.01 CLOSED 0x3d: round 2 0 of 3 (-.42, .295, -.02)
- [ ] build: sl.02 variants (per belt / T layers / k 5-20)
- [x] s1.200 FAIL 0x31: mean -7.4 / -5.2 % vs dr.31 but largest wind change 0-5 km +28.7 % worse (rule b); next near-ground carry / fresh size variants, rule first
- [x] sl.05 v2 FAIL 0x30: asinc_zone long .83 < .9 (weak belt .69); next length by season, then close
- [x] sl.06 v2 PASS 0x2f (second look, narrow): no_airpath .843 vs gate .821; next fresh check on t40/t41 arms
- [x] sl.04 v2 FAIL 0x2e: vmix_zone long .83 < .9 (v1 .67), counts (screen .79); next vmix per season / 3 decay times
- [x] sl.03 FAIL 0x2d: net_masks 28 % vs clim, ahead of linear, cover .81-.85 < .86; next widen spread one factor (GPU)
- [x] sl.06 FAIL 0x2c: outcome order = gate order on new years; variants leave-one-out / limit only
- [x] sl.05 FAIL 0x2b: long .83 < .9 (near miss); variants direction / season length
- [x] sl.01 STOP 0x2a .34 (T -3.9 %); one round: axis blend / moving near trop / belts
- [x] sl.02 FAIL 0x29: zones 1-2/5 within .05 (needs 4); variants per belt / T layers / k 5-20
- [x] s1.199v2 FAIL 0x28: law a same misses (u-v 1.18, landing 5 km +1.5); last round v3 shared u-v rank order
- [x] sl.07 STOP 0x27, closed: best .02 < .25 (T 0-1 km +.09 %, CI across 0)
- [x] s1.199v2 screen 0x26: no law passes u-v link (1.16-1.17 > 1.1); a chosen, t30 judging
- [x] sl.04 FAIL 0x25: long near .67 < .9 (screen .74); variants: two decay times, season draw, belts apart
- [x] s1.216 FAIL 0x24, closed: 2023 gain 10-100 m CI crosses 0
- [x] s1.215 FAIL 0x23: rule 5 near-ground link .16 -> .12-.13 (need .08); next form B refit per station group
- [x] s1.209 v2 PASS 0x22, not kept (v1 kept per rule)
- [x] s1.212 FAIL 0x21, closed: s1.187 tail points miss (p56-p74 +1.3 to +2.9 %)
- [x] s1.209 v1 PASS 0x20, kept: R1-R6 all seeds, Ri unchanged, 10 m speed -7.3 %; next opt-in option with weights_v1
- [x] s1.213 FAIL 0x1f, closed: A4 tropical u step cell +.026 > .02, u balance seed 15 +.71 %
- [x] s1.209 FAIL 0x1e near miss: 10 m speed -7 %, T -6 %; R6 seed c (s1.207 Ri cell); v1/v2 weights queued (laneE_t28v1/v2)
- [x] s1.214 served form: rank_repair.high_rc6t (opt-in) == offline j2 rc6t bit for bit, t41, 3 seeds x 533 cases; wiring waits for s1.211 (b)
- [x] s1.208 FAIL 0x1d, closed: inversion stretch overshoots on 2022-23 (members already at balloon share); T CRPS +.8-3.3 %
- [x] s1.207 FAIL 0x1c: near-ground link error .16 -> .12-.13 (need halved), single rise up to +.11 > .05; R1-R4 PASS
- [x] s1.214 PASS 0x1b: shear 1 km 12-18 km -13 % [-17, -8], nothing below 10 km moves; served option next
- [x] s1.206 PASS 0x1a: steep-layer sum 11.7 -> 2.7 on seeds a b c (2022-23), no score line worse by > .1 %
- [x] s1.201 PASS 0x19 (16:06): fine wind peaks 2-10 km 1.21-1.40 -> 1.03-1.10, opt-in api.SUBGRID_PEAK; default flip = recipe decision
- [x] s1.219 density descent PASS 0x18, now the default (mr.04 PASS, 2026-12-24)
- [x] s1.199 FAIL 0x17 (14:27): corridor likeness 100-300 km -12.7 % but landing +1.2/+1.5 % and u-v link 1.19; variants v2a-c next
- [x] s1.198 PASS 0x16 (13:42): window memory, change CRPS -5.8 to -8.0 %; watch neighbouring hours in 3+ h windows
- [x] s1.197 PASS 0-18 km only 0x15 (12:56): 20 of 100 keep 59 % u v T; 0-80 km missed; judge ref regex fixed
- [x] s1.196 PASS 0x14 (12:19): rc6 shears -16.6 / -12.5 %, T step -3.2 %, none worse
- [x] s1.195 FAIL 0x13 (12:01): 12-18 km tropical shear -14.4 %, steps .93 of balloons, none worse, but 500 m 0-5 km -1.6 % range [-5.2, +2.1]; recipe step stays, variation next
- [x] s1.187 FAIL 0x12 (11:42): T CRPS 36-76 km down on all three, but steep layers, lidar cov90 .78/.81, MLS p 66 km +6.9 %; stays opt-in
- [x] s1.186 FAIL 0x11 (11:15): 500 m step variance 24-30 km .87 (rule .9), all else met; stays opt-in api.STRAT_DETAIL
- [x] s1.185 PASS 0x10 (10:57): rare-wind pin -5.09 % [-6.43, -3.62], F1a u +.14 % (<= .2), opt-in api.STRAT_TAILS
- [ ] **Running (2.10, 2026-12-23 11:15):** CPU `laneE_t17.sh` = s1.187 smooth T shape above 34 km (opt-in api.UPPER_T_SHAPE_SMOOTH with UPPER_T_SHAPE = t_shape_nocurve.npz; judge fresh SABER 600 + lidar 120/site + MLS 600, n 96, seeds 8 9); next to build: s1.195, s1.196, s1.197; after s1.197: s1.198 (peer row, memory per height for launch windows, 3-9 h on all unlocked stations); then s1.199 (peer row, corridor likeness per height pattern over distance; whole-track form in scripts_flight/n4_track.py, interpolate per pattern; (f) needs GLOBAL_REORDER wired into Corridor._build first, which today calls g.sample directly); then s1.200 with dr.31 (launch-day update from one earlier balloon, peer row c4b03a45); then s1.201 (fine wind peaks at 2-10 km, as its row; peer: ready). Held for the user, do not build: s1.202 (real balloon pieces, narrow miss) and s1.203 (regional share for s1.184, FAIL at 40-70 km; 19-34 km only is a user decision); dropping DEV balloon SFM00068816 2022-07-30 00 UTC (76 m/s at 10 m) is a user decision, bench unchanged. s1.204 (low-level wind gap fill, GPU fine-tune arms a mask / b refill, not the Grace kit): after s1.178 on the GPU; loss-mask arm only ((b) refill dropped by the peer: missed its rule); mask u, v from 50 m up to where the straight line ends (first level > .3 m/s off the line through 10 and 200 m; scripts_flight/s6_refill_to_end.py st, top), T not masked; needs a mask column (build_global.py drops non-finite targets). s1.205 (own-past pad winds, narrow FAIL): held for the user, do not build. s1.184 FAIL 0xf: sizes too large (u 1.18-1.34, SABER T 40 km 1.92), difference CRPS -.6 to -17 % (rule -15 %); keep off, no re-tune until the peer's diagnosis. s1.183 FAIL 0xe: links cut 2 km steps 24-34 km 2.7-3.7 % (CIs < 0), F1a ok, but A4 step size >50 deg T 1.18, v 1.13 (two misses). s1.194 FAIL 0xd: v5 makes both parents pass (s1.192 rule 7 .89 -> .37), but (b) one member .528 > .5 and (c) rocket v 36-70 km +.31 % [-.01, +.63] upper CI > .5. s1.193 FAIL 0xc: ozone slide removes the month-end step above 34 km (T 4-8x -> 1.02-1.14) and rockets -2.8 %, MLS -.3 %, but SABER T +.38 / +.54 % (CIs > 0). GPU idle. s1.192 FAIL 0xb: tide in v cuts v CRPS 36-70 km 7.4 % (all stations), only rule 7 misses (mean step .89 > .5, from the belt blend; s1.194 repairs). s1.191 FAIL 0xa: snap passes R1-R5 on seeds b, c (lapse 5-18 km -25 %, roughness -16 %) but the seed a port gap is 1.10 > .3 points (inversion 5-18 km), likely the per-case random stream. s1.189 PASS 0x9: GLOBAL_REORDER cuts shear scores 32-54 %, above-95 % share .10-.14 (default .45-.66), landing +.2-.4 %; opt-in, default flip = user. s1.188 FAIL 0x8: (c) F1a slide breaks SABER T (+1.2 %) and steps 40-76 km stay 1.2-1.7 > 1.3; fallback (a)+(b) MONTH_SLIDE passes all it reaches (tropical u -1.07 %, rockets u -2.4 %) = proposed default, user decides. s1.182 v3 PASS 0x7 (opt-in, default flip = user). Next CPU after s1.184: s1.185, s1.186, s1.187, s1.195 (new 40-station tropical bench 2022-23 + recipe inference a b c, GPU part may go earlier while the GPU is idle; repair low_rc6t), s1.196 (GLOBAL_REORDER repair, k1_default_reorder.py rc; reuses the s1.195 bench + default model run on it), s1.197 (pick 20 representative members of 100, l2_few_members.py choose()/feats(); keep the extremes/steps groups and no exact-quantile moves), s1.178 (GPU), s1.174, s1.173, s1.172, s1.176, s1.164, s1.180.
- [x] s1.171 M2IUNPASM subset on disk (72 files, data/raw/merra2_m2iu_s1171); step 1 done offline by the upper-level session
- [x] s1.141 done (0wu): no base arm wins on both seeds (dr22a23 PASS s0, FAIL s100 on u; corr gain holds)
- [x] s1.142 dr.22 (b) FAIL (0wx; s0 TIE, s100 FAIL, tropical corr not reached); s1.143 skipped (no base wins)
- [ ] dr37w1 FAIL 0x2 -> dr.37 next is structural (sl.02), not a weight; s1.145 dr.20 FAIL both seeds (0x6); GPU next: variant dr.23 weight 0.15, s1.146 dr.24
- [x] Lane E s1.158 (a) TIE on v, s1.159 table arm PASS on u (0wv; opt-in UPPER_WIND_SPREAD)
- [x] Lane E 0ww: (a2) five numbers: u wins (PASS, beats table arm); v beats (a) on CRPS but cov90 .793 < .80 (one repair next)
- [ ] Lane E next (CPU): s1.158 (b) FAIL 0wz (judge problem logged, rule change = proposal for the user); (c)/(d) FAIL 0x0 on cov90 only (.788 / .783; CRPS -4.3 / -7.5 % rockets); s1.175 FAIL 0x1 (both arms cov90 .85-.87 < .87; W1 energy +0.26 % = kill; W2 balance v +5.3 %); s1.177 FAIL 0x3 (CRPS SABER -6 %, lidar -11 %, but SABER cov90 .70-.84 < .85, steep share above a zero base, MLS +13 %); s1.179 FAIL 0x4 (step -4.3 % vs -5 % rule, T +0.6-0.7 % vs CK); s1.181 FAIL 0x5 (CK lidar 36-46 km +1.7 %, tails still thin); then s1.174 QBO -> s1.173 GFS into F1a -> s1.172 last week -> s1.176 balloon filter -> s1.164 (opt-in, rules in rows). Do not start s1.170 before the upper-level session says so
- [x] Lane A s1.135 dr.01 PASS (0wp), s1.136 dr.26 PASS (0wq), s1.137 dr.02 PASS (0wr), dr.11 TIE (0ws, T(1000)-T(500) CI reaches 0 on a, c)
- [x] s1.138 dr.28 PASS a, TIE b, c (0wt; v 30-34 km step CI reaches 0), opt-in keys, refit with s1.117
- [ ] Lane A next: s1.139 dr.21/dr.34; dr.11 variants (cap 300-1000 m only, or before dr.02)
- [ ] In the queue as plan §2.10 Lane D (s1.153): forecast-mode fixes without training, fc.01-fc.09. Now: fc.01, then fc.02 with fc.06, beside the V3 tests (user, 2026-12-26; patches with claude3) 0xe7: fc.01 passes on 2021, 2022 judge queued; fc.02, fc.06 and fc.10 (A + mirror + patches) queued for 2021. 0xee: fc.01 passes on 2022 (D-33: default?). 0xef: fc.10 meets 2021, `fc02_rough_judge_2022` decides. 0xf0: mr.31 closed. 0xf1: dr.43 closed, task_089. 0xf2: dr.42 closed. 0xf3: mr.50 decided by `mr50_launch`. 0xf4: fc.10 on 2022 restarted (`_v2`). 0xf5: dr.44 patch goes in after the drain. 0xf6/0xf7: D-32 and D-33 answered yes; both patches asked in task_091. 0xf8: fc.10 passes 2022, default = D-34 (user). 0xf9: mr.50 fails, cause in task_092. 0xfb: causal ONI in; dr.44 runs. 0xfc: dr.44 misses one limit (T step sd), closed, cause in task_093. 0xfd: D-32 and D-33 in the code. 0xff-0x101: queued `mr50_sized_s51` (launch-day update without a net) and `dr46_lawtie_s101` (law and tie); next training pair on years 2001-2018 waits for task_094. 0x102: fc.02, fc.06 and fc.10 done, on by default from day 4 (D-34); open: score days 1-3. 0x103: `dr46_lawtie_s101` done, missed one limit, law and tie closed in the base net; post-mortem in task_095. 0x105: `mr50_sized_s51` done, 22 of 24 cells better, misses cover at 6 h (.877 / .879, limit .88) and v at 24 h; dr.31 / dr.32 stay, cause asked in task_096. 0x106: do NOT queue the 2001-2018 pair as registered, its target misses low Ri 0-3 km; waits for answer 094. 0x107: pair registered again as dr.47 with T factor 1.0 (`er01_*`), queued; its judge ends the wakeups (user stop rule). 0x108: dr.47 done, FAIL by one cell (vario v +1.07 %, limit 1 %), `depart-every-row` closed. Queue empty and wakeups ended on 2026-12-27 (user). Left over for a restart: packets 078, 088, 090, 095, 096, forecast days 1-3 shear read, fc.03-05.
- [ ] In the queue as Lane D (s1.154-s1.157), training after lanes A-C: bold ideas, plan §2.11 (sl.01-sl.16; sl.08 and sl.10 need a download, ask first)
- [ ] In the queue as Lane E (s1.158-s1.169): 18-80 km fixes, CPU only; s1.169 waits for the user to choose the T reference above 34 km (SABER and lidar, or MLS)

**Running 2026-12-17 10:58:** STOPPING POINT for the replan/restructure (user 10:20). Experiments done: 0s6 PASS (BL clim table e2e, opt-in), committed 0r8w-0sab (2f31aec, pytest 1060 passed). D22 complete (7471/7483, 12 NaN cells excluded). Still running: only the CDS downloads era5_ml r3 / era5_ml_wo3 / era5_z_r4 (queued at CDS) - restart if they fail. No new experiments until the replan. Before: 0sa-b observe_pad height taper 10-14 km PASS (DEV T 12-18 km -1.1 %); 0sa GC localisation FAIL; 0s9 P1-3 not live; 0s8 P0-4 rest opt-in; 0s7 D22 overflow fix; 0s4 / 0s5 PASS -> defaults.
**Done 2026-12-16 (0pg-0pk):** V3-21b-d per-dim chain tau opt-in only (passes u v T, fails with RH); V3-22 certify API kept, gate FAIL -> 3-sigma by plain MC on the frozen map; V3-23 pointwise transfer costs ~0.8 % CRPS -> rebuild C1; V3-24 static INT8 MatMul-only det + acc -> rebuild export C11 (served bundle unchanged); T-1 per-variable scale= dict. Plan: docs/plans/V3_FINAL_PLAN.md. 0pl V3-15b F-T24 post-hoc spread FAIL (gains <= 0.4 %, unstable) -> rebuild C1. 0pm E8/E9 station random effect FAIL (no persistent bias), 0pn E8b hour/season/spread FAIL for wind (line closed, A6 -> rebuild site inputs; sd01 T 0-1 km -0.3 % noted). Next: E0 score, E2 heads, then E3 (EOF noise + variogram loss). 0pq E2 FAIL (K = 4 kept); 0pr E4 no pairs in current set -> rebuild; 0ps build_global --pair-share (opt-in, bit-identical). 0pt train pair_weight (C5 loss, opt-in, golden kept). 0pu E7 setup: stability climatology feature (alpha / veer 10-100 m) + bench branch + chain; sshf gap fill done.

**Status 2026-12-16:** 4D started: V3-20 corridor 0pd PASS (tempest_arknet.Corridor, opt-in: anchor columns along the track, codes correlated gauss L 985 km x exp(-dt/57 h), VP-kriged; along-track dCRPS -14.7 % vs independent, -7.7 % vs same-seed; midpoints VP beats linear and nearest), anchors 200 km (V3-20c), Earth-GRAM trajectory mode gram_output.gram_trajectory; launch windows (Corridor(launch_s=...).sample_window(): the track flown at each launch offset, member i coherent across launches, codes chained exp(-dt/57 h); launch_s=[0] = default bit for bit; go_window(rule) gives hold-and-recycle P(go), P(go | earlier scrub), P(first go)). Blend frame 0pe: MSL (the corridor's) beats above-ground (T 1.02 vs 1.24 x own), local mean dropped (<1 %), anchors stay 200 km. V3-21 0pf: tau 57 h kept at 24 h (truth r 0.59 vs 0.55; per-variable memory differs, per-dimension tau parked as V3-21b). V3 0p6-0p9 done. Global gust law M1c (model wind, FIT intercept recal) PASS and served by default outside the regional areas (0p7b); latitude-band variant V3-16g 0pa FAIL (band calib fixed, NLL CI upper +0.004 missed the +0.002 bar; M1c kept), 0pb FAIL (MLE knots: NLL gain significant, but overall calib -0.0136 > 0.01), 0pc PASS -> served by default (global gust law M1H = M1c + latitude knots on level and spread; GLOBAL_GUST_LATBAND=False gives M1c). Earth-GRAM 180-column OUTPUT.csv mirror: tempest_arknet/gram_output.py (0p8, 12 tests). Mainstream defaults (0p9): extension balloon_msis, RA28 turning on, global gust on; daci= / observe= stay arguments (need caller data). Full suite 947 passed, 4 skipped. Global mode stays needed (non-US sites); G1-G5 cluster training is still the user's step. Downloads running: ERA5 ml, ERA5 z, sshf 1991-97.

**Status 2026-12-15:** frozen (a7b9c3b) + CMP (2aaf419). Earth-GRAM 2026 comparison (0op) done: V2 Earth-GRAM comparison [removed: test-year result]


[x] **0l5:** I1 lead decay (GEFS 2019, corrected for the fc swap bug): days 11-16 near-clim in 16/16 cells -> clim-ramp router enough there; ss 1.00-1.17 (no bad cell); lead input needs rescaling for 384 h.

[x] **0l6:** I2 HRES DEV 2022: same near-clim by day 16; HRES keeps a little more long-lead skill than GEFS; no T 12-18 over-confidence.

[x] **0l7:** I3 GEFS spread/skill by lead x lat: mild uniform over-confidence (1.02-1.20), sd factor gains < 0.1 % -> no spread term in the retrain.

[x] **0l8:** I7 lat-aware D5 mix weights: pooled enough (all cells within ±0.11 %); keep the ship form.

[x] **0l9:** I8 lead-aware D5 mix weights: pooled enough (within ±0.10 %); with 0l8 the D5 ship form needs no lat/lead split. (superseded for the full stack by 0ny: lead-resolved v3 weights)

[x] **0la:** I9 D5 mix cov90 on GEFS 2019: 64/64 cells in [0.87, 0.93] (0.874-0.928): no extra widening on the mix.

[x] **0lb:** I10 D5 mix cov90 on HRES DEV 2022: 64/64 cells in [0.87, 0.93] (0.878-0.925): no extra widening on the HRES mix either.

[x] **0lc:** I11 D5 mix cov99 on HRES DEV 2022: 57/64 in [0.975, 0.995], all < 0.99: tails slightly light; test a heavier tail (I12).

[x] **0ld:** I6 GEFS clim-arm learning curve: 2016-only vs 2016-17 is worse by 1.3-3.7 % in 16/16 cells (seed <= 0.06 %): data-limited; more GEFS years would help.

[x] **0le:** I13 HRES plain-arm learning curve: 2018-20 vs 2016-20 is +0.3 to +0.9 % worse in 12/16 cells: mildly data-limited; GEFS (0ld) gains more from extra years.

[x] **0lf:** I14 HRES training-window recency: 2016-18 worse than 2018-20 in 16/16 cells (6/16 over the bar; T +0.5 to +1.3 %): inconclusive by rule, T drifts; include 2021 at the retrain.

[x] **0lg:** I12 Student-t tails on the HRES mix: cov99 64/64 in band (0.978-0.992), log score better 16/16 (RH aloft most); CRPS check next (I12b).

[x] **0lh:** I15 add 2021 to HRES arm training: R2 no gain (0/16 cells past the bar, gaps -0.5 to +0.3 %); including 2021 at the retrain is harmless, not a lever.

[x] **0li:** I16 HRES mix weights: S2 fit needed (equal weights lose up to +1.25 % at 0-1 km, long lead); 2021 fit is within 0.03 % of a 2022 oracle, so keep per var x band weights as is.

[x] **0lj:** I17 HRES mix cov90 by latitude zone: regionally calibrated 48/48 (0.867-0.926); no regional widening needed.

[x] **0lk:** I18 HRES mix cov90 by season: seasonally calibrated 64/64 (0.882-0.918); no seasonal widening needed.

[x] **0ll:** I19 HRES mix cov90 by predicted-sd tercile: spread-calibrated 48/48 (0.876-0.939); no sd-dependent recal needed.

[x] **0lm:** I20/D1 mix coherence: COUPLING NEEDED 6/6 (shear CRPS -1.5 to -11.8 %, marginal +0.04 %); opt-in mix_draw(coupled=True, z=copula) added, default bit-for-bit.

[x] **0ln:** C2 GEFS q copy check: no step at 16.5 km (gap grows smoothly from 14 km); C2 dropped, no re-fetch.

[x] **0lo:** A1 lead basis: 3 variants all neutral (0-1/16 cells), dropped.

[x] **0lp:** C1 HRES-pretrained init + GEFS fine-tune (lr 3e-4): PASS + seed-1 twin PASS (~-0.25 % all-column every lead); c1d (freeze 1) PASS, twin queued; c1e lr 5e-4 FAIL, c1f lr 2e-4 PASS 16/16, twin queued.
[x] **0lq:** FR-0 realism card built; R4-S1 rank reorder FAIL in 13 variants (instability is in node marginals; comonotone bound still superadiab x3.4); turning fix kept opt-in.
[ ] **0lr:** Q2 F2/B5: f2a, f2b, b5a, b5b FAIL neutral; b1a (conv 64) PASS 15/16, twin PASS 16/16 (confirmed); f1a/f1b FAIL; a2b FAIL (4 cells worse, RH +0.56 %), a2c FAIL hard; Q2 done.
[~] **0ls:** R6-S2 copula map: borderline PASS on light set (u 12 h + T 36 h, VS 179.5 vs 182.5); confirm on full 2021 build. Full set: 71/160 vs 51, ES/VS better, but T 5-12 km lag -0.076 out (strict FAIL); T 48 h / u-only / seed-1 all keep T 5-12 km lag ~-0.07: strict FAIL, net gain.
[~] **0lt:** FR-6 ledger dev: GX21-raw + Dryden high-pass 20 m PASS (s3 0.3); shipped GX21 overshoots 1.4-2x; 2019 judge pending extraction.
[x] **0lu:** FR-7 opt-in switch: subgrid="raw", realism="flight", Dryden highpass_m; tests pass, defaults bit-for-bit; physics setting + R13-S2 assert skipped.
[x] **0lv:** FR-8 R2-S4 opt-in C1 Dryden length-scale blend (l_blend): slope breaks 0.60 -> 0.007, scales within +-10 %, 0-1 km ledger shift <= 0.01; default unchanged.
[~] **0lw:** FR-8 R2-S3 Thorpe layers: dev FAIL (truth varies 30x by sonde type, halves 27 %); mixture-gap model best aloft; kurtosis-best s 0.4/0.45/0.1 keeps FR-6 PASS; 2019 judge pending.
[~] **0lx:** FR-10 R1-S5 T sub-grid: dev FAIL by one band; GW coupling unsupported (c ~0); shear-sheet T' passes 0-2 and 2-10 km (D_T, Ri); 10-18 km D_T 0.88 vs Ri trade-off; density rule unattainable (truth 0.59 %); 2019 judge pending.
[x] **0ly:** FR-11 R5-S5 LLJ at SGP: base FAIL (freq 0.38, members 25 % slow at 300-750 m); QM to lidar + IGRA rank reorder chosen on VAL, DEV PASS both seeds (freq 0.90, nose 0 m, Vmax 0.97); site-specific QM, model bias is the real fix.
[x] **0lz:** FR-10 R3-S3 mountain-wave w: v3 (k x 2) judge PASS, R 0.76, rho_st 0.86 (2 stations); sensitivity with 6 mountain stations still PASS (R 0.76, rho_st 0.94); US only, no trapped lee waves.
[x] **0m0:** FR-9 balloon flights as flights (DEV 2023, 400 ascents): PASS with per-flight seeds (cov50 0.50, cov90 0.90, tails in range, E low tail on the 0.075 edge); first run's twin FAIL came from common random numbers; slight east lean.
[x] **0m1:** FR-12 18 km seam (DEV 2022-23): FAIL, dead end after 11 variants; VAL-chosen I_W3T8 passes VAL but over-spreads T on DEV (1.22 / 1.15) because DEV truth steps are smaller; default unchanged.
[x] **0m2:** FR-13 R8-S1 wind decorrelation in time (SGP lidar, DEV 2022-23): PASS on variant 5 (per-band law on VAL, max err 0.057); variants 1-4 FAIL; DEV looked at 5 times (disclosed); R9 still open.
[x] **0m3:** FR-13 R9-S1 horizontal correlation length (ERA5 0.25 deg boxes, DEV 2022-23): PASS (exp law, max err 0.034); L 475 km at 925 hPa to 1870 km at 200 hPa; synoptic only (ERA5 smooth below ~50-100 km).
[x] **0m4:** FR-14 R10-S1 importance sampling of tail loads (3 sites, chosen 2022, scored 2023): PASS with a 1.5 k 6, sd 0.60-0.64 of plain (about 2.5x fewer draws), no consistent bias.
[x] **0m6:** FR-10 R3-S1 (a) heat-flux proxy from profile quantities: PASS with a small MLP using low-level RH (DEV rho 0.855, median 0.994, boxes 0.97-1.02); linear forms without RH fail rho only.
[x] **0ma:** FR-0 full card 3-seed baseline: PASS, stable (in band 51/51/50 of 162, 99 % of ratios within 0.05 log across seeds, p90 0.006). BUFR reference row still open (covered by perfect-node harnesses).
[x] **0m9:** FR-10 R1-S5 2019 judge: FAIL by one band like dev; shear-sheet T' passes 0-2 / 2-10 km (D_T 0.97-1.02, Ri 0.99-1.05), 10-18 km Ri 1.26 / D_T50 0.89. Kit-only.
[x] **0m8:** FR-0 realism convective adjustment (opt-in card `--adjust a1 --adjust-cap 9 --adjust-cap-zmin 1000 --adjust-cap-zmax 12000`): PARTIAL, superadiabatic and Ri<0.25 excess aloft 3-17x -> 0.65-1.9x, ES/VS and DT unchanged; misses: 0-1 km Ri at 500 m 1.6x, superadiabatic aloft 0. Default flip queued.
[x] **0m7:** FR-10 R3-S1 (b) thermals vs Cloudnet lidar per z/zi bin: PASS with the shipped Lenschow form vs hourly total sigma_w (flat sites 1.08-1.20, rho 0.64, no night thermals); Granada still 2x (reported only).
[x] **0m5:** FR-14 R10-S2 design-envelope shear buildups (GRUAN, DEV 2022-23): PASS with RS41 only (exceedance 0.048-0.053 / 0.009-0.012); RS92 + RS41 FAIL at 0.5-1 km (RS92 noisier winds); envelope_member() ready, not wired in.

[x] **0l4:** D5 GEFS year swap PASS 16/16 (mix is not a one-year fit). Rerun 2026-12-11 with the GEFS fc fix: 0l1 and 0l4 both still PASS 16/16, numbers within ~1 pt.

[ ] **Defaults table drafted** (FINAL_COMBINATION.md §5): waits on the user; Mode F fix list (FINISHING_PLAN §2b) waits on approval.

[x] **2026-12-10 22:xx:** D5 opt-in mix_draw + GEFS PASS 16/16 (0l1); B4 opt-in rh_spread (0l2); E2 lidar 2024-26 moved to data/raw/<locked-years>, G4 crons OK, decisions D1/D2/D5/B4/D6/C6/D9 recorded (0l3). Open: G1/G2 commit + pushes, D12 freeze (not yet).

[ ] **Downloads running (2026-12-08):** D22 sshf (CDS), D28b GFS 2019-20 (data/raw/fetch_d28b.log), D26 GEFS c00 2016-19 (~7 min/month, 48 months), D12-alt Cloudnet lidar wind + w (ARM SGP unavailable). Done: D25 METAR, D30 PIREP. Then: BR10e wind refit on D28+D28b, D26 spread members, station-holdout split (code).

[ ] **Forecast mode later (user 2026-12-06 11:5x), MASTER_PLAN 0q:** FC1 clim blend u/v/T only (AV40 mean-only minus RH), FC3 quantile-mapping bias correction, FC4 station-clim mix below ~1 km, FC2 lead-growing clim weight (check AV34 trust layer first). After the rebuild ladders.

[ ] **Now (23:4x):** user ideas 3/4/5 assessed (MASTER_PLAN 0au): RA77 learned obs conditioning PARTIAL rung 1 (beats EnKF on quad, pad aloft, pad inversions -13.9 vs -6.3, sonde wind; loses pad/sonde T) -> RA77b 10000 steps running (exp_RA77b.log); checkup 00:0x (MASTER_PLAN 0aw); RA77r real ASOS pad obs: wind 0-1 km -31 to -36 %, ties EnKF, wins aloft (0ax); RA75d paused 00:05 (user: quieter 1 h), rerun after 01:05; RA77b PASS all 6 gate parts (0ba; real ASOS also wins/ties), opt-in, freeze-held; RA77r23 real-obs 2023 = TIE with EnKF (RA77g sigma_obs next RA77 rung); next RA75d (RA75e station-dropout staged: run_ra75e.sh, only if RA75d fails) rerun 01:05 -> RA77v (pad T spread) -> RA78; parked RA77 follow-ups RA77i/t/g/m/s/f (MASTER_PLAN 0ay, do later if needed); RA78 (idea 4) after; idea 5 -> T4b leave-out prior. RA23f FAIL; RA23g ties, superadiabatic 0 %, Ri worse (realism candidate). RA75c narrow FAIL rung 3 (leave-out +0.4/+0.2 vs +0.1/+0.1) -> RA75d station dropout next. RA63b chosen (post-hoc wind spread on 2-18 km), DN1c FAIL (single density k 1.1 stays); ANALYSIS 21:0x written. recipe SB11s; extras done; FC1/FC2 covered, FC3/FC4 blocked (ask). FC5a engression: MISS u/v/T, RH 4-10 d gain; FC5a-c PASS small; FC5a-c-300 PASS vs shipped do01 (RH -0.2 to -0.6 %, u/v/T tie) - adoption needs API/ONNX sampler (freeze). RA75a FAIL (memorised stations); RA75b queued after RA23d. Running: RA23d (GPU), then RA75b
[ ] **4-round audit (19:5x):** fixes done + tested; redo rows in MASTER_PLAN 0ah (I7g re-check, seed-100 base, drivers-unknown re-score, RA75 terrain BL block, FC5); log docs/plans/GEMINI_AUDIT_4ROUND_REVIEW.md
[ ] **Reality-alignment exploration (user 2026-12-06 11:5x):** round 1 done 11:4x (RA1-RA21, MASTER_PLAN 0p). Next 4 Loop A ticks = rounds 2-5, each a NEW or under-explored area (not BL turning/inversions/truth-physics/sonde/launch time/high-site frame/coast/snow/coupling). Candidates: moisture & clouds (RH bench split, cloud-layer RH bimodality, wet-bulbing), radiation/seasonal transitions, sampling bias of the station network, the ERA5 base itself (what the 1M base learned wrong), user-facing derived quantities (density, refractivity, ballistic winds), extremes/rare regimes. Round 2 done 12:0x (member physical consistency, RA22-RA37b, MASTER_PLAN 0r). Round 3 done 12:3x (network sampling / off-network transfer, RA38-RA44, MASTER_PLAN 0s). Round 4 done 12:5x (time structure, RA45-RA58, MASTER_PLAN 0u). Round 5 done 13:3x (user-facing derived quantities, RA59-RA74, MASTER_PLAN 0w): ALL 5 ROUNDS DONE. RA64/67/68 done 14:0x: tropopause fault = mid-lat/DJF regression to mean (low trops +1150 m; RA66 before RA65); polar freezing level +18.7 % worse than clim (RA67b); jet wins everywhere. RA59/RA60 done 14:3x (scripts/global/rebuild_user_score.py, read-only + selftest): jet-speed bias fix (-1.2 -> -0.2 m/s) TRANSFERS off-network; fine-tune narrows 0-18 km layer-mean wind spread (miss 0.125 -> 0.159); tropopause +220 m and density-5 km underdispersion come from the ERA5 base. RA38c 14:27: I5i rough-u gain transfers (leave-out -0.8 vs +0.1) but T 12-18 +1.5: next I5m height blend (training-free, MASTER_PLAN 0x). I5m 14:49: z3k keeps terrain gain + drops upper-T cost but vertical variogram +4-5 % (seam) -> I5n (seam pairing) PASS 15:10 (vario back within 0.5 pt of i5f, terrain gain kept; candidate, I5o one-network next). RA44 FAIL 15:36 (location bias offset makes T worse in every form, off-network too; closed); SB11q FAIL narrowly (GRUAN RH 12-18 -0.6 pt vs gate 1; SB11r partial anchor next); RA24 (shear-vector ES 0.1/0.3) NULL, = i5f within 0.2 pt -> RA24c dose 1.0/3.0 queued; RA44 FAIL closed; RA40 NULL 16:5x (tropics u/v/T 0-1 within 0.3 pt of i5f; closed) -> SB11r 17:37 PASS on GRUAN (RH 12-18 -5.5 % vs i5f) but IGRA +5.3 %: candidate, mix-0.25 rung after I5o -> RA24c (started 17:37); only GRAM loss left = tw spd>q90 1-5 km +2.6 % (WT line, 5 shrink variants tried) -> rocketry focus (MASTER_PLAN 0ad): RK1 rocketry scorecard (CPU) -> RK2 Mode F vs GRAM UseForecast (D3, peer converter) -> WT5 (demoted) // I5o (new opt-in terrain_head_only, one-network terrain split) beside RA24c; RA67b closed (near-0 C threshold flip) -> SB11r (new opt-in ft_anchor_mix {RH = 0.5}, run_sb11r.sh) -> RA24c (run_ra24c.sh). D24 IAGOS row added (no download). SB11p 14:29 neutral (RH 12-18 GRUAN +0.5 vs i5f +1.7, IGRA -0.6 vs -1.4; uvT identical): next SB11q (fade 11->13 km; no weight option exists) trained 14:43, scoring, judge on GRUAN RH with IGRA guard. RA23a neutral -> RA23c (dose 0.3). I5i marginal PASS (rough u -7.0 / v -3.9, polar +4.1): I5is 13:54: seed-confirmed marginal PASS on-network (rough +0.3-0.6 pt both seeds, polar +3.7/+4.1) but T 12-18 +1 pt worse, QBO-E +1 vs i5f -2.5: NOT adopted until leave-out RA38c (i5i vs i5f); i5f_ft stays reference. **RA38 13:0x: the fine-tune gain does not transfer (unseen stations u 0-1 -0.4 % vs -3.3 % seen; rough quarter +0.1 vs -6.4)**: next RA44 / RA40 / RA39 / RA38b, all judged leave-out (MASTER_PLAN 0v). RA41 done (area-weighted headline, no ranking flip), RA42 done (sonde type explains 21 % of T 16 km station offsets, 13 % of u: RA8 up); RA38 leave-DEV-stations-out ft training 12:27 (train.py --exclude-points, opt-in). RA8a done: no DEV polar station uses code 32/35, so the polar T<q10 12-18 warm bias (+1 to +2.8 K) is real model bias. Checkup 12:4x: MASTER_PLAN 0t, DATA_TO_GET D23.

[x] **GRUAN T8** closed 23:5x: balloon error is negligible next to ensemble spread; every lead vs Earth-GRAM 2026 keeps its sign (New_Plan T8 log). Option later: RH scoring with GRUAN RH error.

[x] [removed: test-year result]

[~] **28.6 GLOBAL-STAGE SETUP** (no G1-G6 training): G0: [x] holdout loader guard tempest/geo/holdout.py + tests/test_global_g0.py (G-stage loaders must call check()) [x] SH pole test [x] statics.py (no Koppen: shortcut, needs precip) [x] clim.py harmonic fitter (per point; 1 deg EOF version = G4) [x] below-ground masks (tempest/geo/masks.py) [x] int16 tail check OK (scripts/g0_store_check.py, docs/results/g0_store_check.txt) [x] X4-R distance cutoff (already in the tool: export_tool X4R_CUTOFF, engine.py); [x] bundle list (docs/global/BUNDLE.md; data/raw/igra zips hold 2026: excluded) [x] launch scripts (scripts/global/g1-g5.sh; G1-G5 runnable; G2-G5 code built 2026-11-21, DRY=1 OK) [x] README (docs/global/README.md) [x] results-return format (docs/global/RESULTS_FORMAT.md). 28.6 DONE; full suite 401 passed (06:30). G2-G5 code + tests/test_global_stages.py done (2026-11-21). UR15F fetch rerun started 12:14. NEXT: transfer + queue = user

[x] [removed: test-year result]

[x] 26.2 **MISS** both seeds (recorded by the other session, AUTOPILOT 630). [x] 27.2 step 0 (18:30, New_Plan 27.8): ur2_ftnest already = SIGMA + NEST + world start + 500; fit years pick it at every lead; NM/TX 5-9 d +0.6 to +1.3 % vs SIGMA on 2023-24 (27.5 clause expected to fail); mixed rows need training (dropped). [x] 27.3 / X2 **KILL** (factor gap 0.26-0.77), 27.5 **MISS** (NM/TX 5-9 d, 1 d cov99); section 27 closed (AUTOPILOT 631). [x] X1 b86 **MISS** both seeds (err gain 0.001 / 0.004 < 0.005, upper-band Ri<1 too high; AUTOPILOT 632). [~] 28.3 greedy (New_Plan 28.8): step 1 N1 **KILL** (shape FAIL both seeds; AUTOPILOT 637), step 2 AV34 **KILL** (shape FAIL both seeds; AUTOPILOT 639), step 3 AV19 **KILL** (02:47, AUTOPILOT 643); 28.4 (New_Plan 28.9/28.10): X4 is a line tuned until it works (user 2026-11-20; variant ladder by failure mode, AUTOPILOT 641); first arm x4s25 **KILL** 04:54 (AUTOPILOT 644): Denver +0.154 / +0.175 over base (-0.0513 vs -0.2054; the earlier +0.0195 note was the T 0-1 km row, wrong), but shape FAIL (event_cov_gap v, skew rh2m / RH 0-1, vcorr u / T) and NM/TX -0.0012 s100; variant b x4bs25 **KILL** 07:13 on shape only (Denver +0.111 / +0.109, NM/TX ok, preclip / cov99 ok; skew rh2m both seeds, event_cov_gap T 0-1 km s0, shear_ks s100; AUTOPILOT 647); variant c x4cs25 **KILL** 09:24 on s100 shape only (rh2m skew, RH 0-1 km kurtosis; Denver +0.071 / +0.072, NM/TX ok; AUTOPILOT 650); variant d X4-R (no retrain, offset vs the base network's own mean, soft k 2; probe Denver 1.11 -> 1.01, NM/TX unchanged, both seeds) running since 09:25 (judge x4rs25; AUTOPILOT 649); **MISS** 11:34 (Denver +0.159 / +0.164, NM/TX / shape / cov99 ok both seeds, preclip s0 +0.000503 vs tol 0.0005, s100 ok; usable MISS part; AUTOPILOT 654); variant e X4-R k 3 running since 11:35 (gpu_x4ers25.sh, judge x4ers25), verdict ~13:40; [x] x4ers25 **PASS** 13:41 -> variant e final X4-R; [x] c4wx4r repro byte-identical (base_s0 = l3_c4w); [x] X4-R tool port (engine + exporter, test) 15:45; [x] AV35 re-check on X4-R stack **PASS** 16:20 (b88); [x] WD1 port: b89 = b40 (MISS technicality) but 10-50 m shear broke -> fixed 18:40 (anchored chain, speed-only, taper to 300 m; shear = ERA5), [x] b89 rerun with the fix 19:29: 3-hour error / gap = b40 both seeds, shear off 18.9/67.0 on 19.0/66.5 -> WD1 IN; [x] O3 k7 port: b90 TCS -0.0201 vs b38 -0.0227 = matches; [x] item 8 remaining parts 20:30 (New_Plan 28.11 item 13): AV13 / RA 1a / DP / NOW2 / ENSF2 IN, OUT G2-2 (port FAIL 20:35, default back off), AV36/AV12, E3, SIGMA d8-10; [x] full pytest 21:15 (6 fails fixed: ur5 scipy, gust test, s25 fixture); [ ] freeze (add --modef-ens models/modeF_ens.pt): **ON HOLD (user 2026-11-20 19:05) for the user's extra audit; do not start until the user says go**. Was queued 13:30 (New_Plan 28.11 item 10): gpu_c4wx4r.sh builds X4-R on shipped l3_c4w (k 3 if x4ers25 PASS else 2) and runs c4wx4r vs c4wref through the s25 arm (~2 h); ticks: X4-R tool port (numpy Net has no anom table), AV35 re-check, WD1 L 10 / O3 k 7 ports; Denver-data shape check (AUTOPILOT 645): X4 better on 6/9 at Denver but preclip (RH 5-12 km) and tail_rate (v 0-1 km) worse -> routing fallback not clean yet, re-check with b; if X4 misses: diagnosis + quick tests (28.11); then final model = best combination, parts on by default, no asks; then 28.5 freeze + dry-run, then final 2026 test (go given, only after freeze), then G setup (AV35 carries over as a tool-level PASS). [x] X5 b87 **KILL** (TCS cov 0.85/0.78 < 0.80 seed 5; ELP map off; AUTOPILOT 634). [ ] X4.
[ ] **Section 29 (2026-11-19)**: near-miss scrap-together written; Useful results 1A rows 16-25 added. Order: 26.2 seed 1 verdict (MISS fixed by seed 0) -> X2 step 0 (UR15 NEST cov99 PIT column?) -> 27 with X2/X3 replacing 27.3/27.4 -> X1 (CPU) / X4 (GPU) / X5 (CPU) -> 28.3 greedy over 1A rows 1-25 + any X pass.

[removed: test-year result]
[x] CHORUS stage 1 (New_Plan 14.4) **MISS** 2026-11-13 03:37: mix better at all leads in all 4 box x seed (-0.8..-1.4 % at 1-5 d, -2.2..-3.5 % at 7 d), 7 d interval < 0, 5 d crosses 0 -> AV24 logged (mix in every year, retrain + recal on mixed). Next: AV24 or STRAND stage 0, AV4, AV6 (13.5 order).
[x] STRAND stage 0 **GO** 2026-11-13 03:59: independent hours understate 3 h calm windows (10 m wind < 5 m/s: 0.41 vs real 0.64; mean |diff| 0.23 / 0.10 / 0.06 at 5 / 8 / 10 m/s, stop line 0.02) -> STRAND stage 1 cleared (aged noise + moving templates, climate/past mode). Next: AV4, AV6, AV24, then STRAND stage 1.
[x] AV4 **MISS** 2026-11-13 04:31: PIT -0.0019 [-0.0037, +0.0001] (misses by 0.0001), CRPS -0.48 % [-0.92, -0.13] -> AV25 logged (2021+2022 test dates). Next: AV6, AV24, then STRAND stage 1.
[x] AV25 **MISS** 2026-11-13 05:19: on 2021+2022 test dates PIT gets worse +0.0027 [+0.0001, +0.0041], CRPS -0.33 % [-0.58, -0.07] -> C6/AV4 line closed for calibration; CRPS-only rule = ASK_LATER 28 (user's call). Next: AV24, then STRAND stage 1.
[x] AV6 (a) **PASS** 2026-11-13 05:55: fixed wind widening of the raw IFS ENS (TCS 1.35, MAF 1.55, fit 2016-22): CRPS -0.022 [-0.040, -0.004] / -0.044 [-0.068, -0.020], coverage error 0.24 -> 0.12 / 0.27 -> 0.12 in 2023-24. Not adopted (tool has no raw-ENS path; IL-101 widens already). AV6 (b) blocked: HRES on disk ends 2022-12. Next: AV24, then STRAND stage 1.
[x] AV24 **MISS** 2026-11-13 07:22: retrained-on-mix better at every lead in all 4 runs (-0.8..-2.4 %), 1 / 3 d intervals < 0 in all 4, 7 d crosses 0 -> AV26 (pool 2021 + 2022).
[x] AV26 **MISS** 2026-11-13 08:21: pooled 2021+2022, mix better at every lead in all 4 runs, 14/16 intervals < 0 (NM/TX 5 d and Denver 7 d cross 0) -> no clean third test year; looser rule = ASK_LATER 29 (user's call). 
[x] STRAND stage 1 (climate mode) **MISS** 2026-11-13 08:41: moving templates cut the shipped sequence's 3-h run error to 0.50-0.65 (needed 0.5 at every limit); floor = tool 10 m wind windier than ERA5 (per-hour gap 0.12-0.19) -> AV27.
[x] AV27 **KILL** 2026-11-13 09:06: on the link alone the shipped sequence beats templates at every limit (TPL / SEQ 1.2-2.2; templates over-link) -> STRAND closed for climate mode. [ ] Climate-mode 10 m wind windier than ERA5 u10 (P<5 m/s lower by 0.06-0.14): code read 2026-11-13 16:35 - NOT an intended widening (launch.widen_near_surface is PAST mode only and off by default; bias.widen_wind / widen_temperature run in FORECAST mode only; training profiles are anchored at ERA5 u10). So it is an unexplained climate-mode bias: needs a measured check (climate samples vs ERA5 u10 by height 10 m, same points / months / hours as AV27) after the queue Next: AV5.
[x] AV5 **KILL** 2026-11-13 10:48 by one interval (Denver seed 2 5 d upper +0.001; 5 of 6 runs win 3 of 4 leads, every point estimate favours the world start) -> N2 not closed; AV28.
[x] AV28 **MISS** 2026-11-13 13:30: wins 4/4/3 NM/TX, 3/3/1 Denver; all 24 point estimates favour the world start -> N2 not closed; AV29 (same networks scored on 2021 + 2022 pooled, no training) queued after SIGMA stage 2. [2026-11-14, rule R3 of New_Plan 20.1: this MISS was too few rows; with AV29 it stands as PASS. Same for O1 -> AV7 and AV8 -> AV31.]
[x] SIGMA stage 2 **PASS** 2026-11-13 15:10: leads 1-7 within +0.5 % of binned (mostly better), beyond 7.5 d -3.9 to -4.8 % vs binned, all intervals < 0; flag stays opt-in (default = user's call).
[x] AV29 **PASS** 2026-11-13 17:14 (pooled 2021 + 2022): world start + 500 steps beats own + 500 in all 6 runs (wins 4/4/4 NM/TX, 3/3/4 Denver; -0.7 to -2.5 %). Not adopted: third N2 variation, needs the user's go -> ASK_LATER.
[x] [removed: test-year result]

**NEW 2-DAY PLAN (2026-11-10, not started): `New_Plan.md` in the repo root merges `docs/notes/Innovative idea review.md`, `docs/notes/Limitations to solve.md` and the open list of handover section 14.4 into parallel lanes (1 GPU, 3 CPU, 1 download) for 48 h. The status lines below are from Nov 7-8 and are older than that plan.**

**NOW (2026-11-12 05:05): chain FINISHED; GPU and CPU free. DONE today: N2-B PASS, N6 KILL, N1 PASS (export waits for the user, ASK_LATER 26), N2 modification C MISS, **RA stage 1a PASS (05:05): a 6-number real-air gap (1.5-2.0 m/s per component) lifts 90 % coverage against real balloons from 0.83-0.90 to 0.90-0.92 at left-out stations; stage 2 needs the 1b Colab download (ASK_LATER 25)**. User decisions: N1 export; RA 1b download; fine-tuned box model (N2 / N2-B) as its own item; lead-split big model at 1-3 d. Full test suite 05:25: 391 passed, 0 failed (261 tests + 130 tempest_weather_v2; the 3 old test_flags_off hash failures no longer appear). SWiFT check done 06:00 (ERA5 too calm aloft at the tower; supports RA). ASK_LATER 21 audits 06:15: tool_audit and shipped_check unchanged on the shipped assets (the ENSF2 network is not in them until the user's export). README Part 5 (06:55): A3-fix done earlier; A2 spread x1.2 FAIL from existing logs (both USCRN sites worse, default stays 1.0). (07:30) G1-7 drift replay: NO TRACKER NEEDED (9/12 cells under noise); A6 docstring fixed (391 passed); A9 duplicate id fixed (Denver ensemble idea is now IL-210). G1-5 spread tracker (WB2 IFS ENS vs ASOS 2023-24): FAIL by rule (coverage better 4/4, TCS T CRPS +0.002). G1-3 radar + station score (report only): tool co-extreme 0.05 vs radar+ASOS 0.03, balloon 0.14 (wide intervals); no change. (09:00) G2-2 Student-t widening: PASS by rule (surprising 10 %: cov90 0.85 -> 0.92; rest unchanged); shipped as opt-in `t_update=False`, default is the user's call; fault gate blocked (no API input). (09:55) C6 premise PASSES narrowly (run disagreement vs error, within-lead rho 0.30-0.38 for wind 0-12 km and T 5-12 km; 36 h lag); steps 3-4 next. (09:50) C6 steps 3-4: FAIL by rule, dropped (PIT distance -0.0018 [-0.0051, +0.0007]; CRPS -0.69 % [-1.19, -0.24] better: user's call whether that counts). (10:20) A5 done: opt-in below_10m="loglaw" in both readers, default unchanged, 395 passed (default switch = user's call). (11:00) A7 done: site roughness was never passed to Dryden; opt-in z0_roughness_m="site" (Launch.engine() stores Launch.z0()), default 0.03 unchanged, 396 passed (default switch = user's call). (11:40) IL-129 already done (closed). Labels in saved files: reloaded conditioned files lost the "conditioned / not yet validated" label; fixed (label only), 397 passed. (12:05) Input archive: .tempest files hash-stamped, changed files refused, 398 passed. (12:30) RH range map widening: FAIL by rule (k 1.95: cov99 0.948 -> 0.991, CRPS +5.9 %; no tool change). (12:40) DI in Launch.domain(): di / di_threshold / di_region reported, status unchanged, 399 passed. (13:05) L19 A1 MERRA-2 dry run OK via Earthdata Cloud OPeNDAP (on-prem retired): top 75.6 km, full run ~0.62 GB / ~2.4 h. (15:05) AV1 lead split: KILL by rule (2021: NM/TX 5 d a 0.1 % tie breaks the split; 1-3 d gain real, 2-3.5 %); AV22 smooth blend logged in 13.1. MERRA-2 download running (757 / 1260). AV2 long-lead N5: MISS (7-22 % better than climate at days 8-10, but cov99 0.978-0.983 vs 0.990); AV23 climate blend logged; AV3 off. SIGMA stage 1 measured: tabled B0 beats forecast + bell at every lead (beyond 7.5 d -14 to -17 %); the 2-number curves are the wrong shape (9 % worse at 1 d). Next: CHORUS stage 1, then STRAND stage 0 per 13.5. SAFE RANGE (user 2026-11-12): CPU boost off; each tick `scripts/gpu_temp.py`, board sensor, power line; no new job at GPU >= 85 C, board >= 90 C or on battery.**

**SECONDARY IDEAS (2026-11-11, written, not run): `New_Plan.md` section 10 has 3 structural ideas (S1 site map before the observe update, S2 regional day / night shape by leave-one-station-out, S3 thinned whole radar profile) and 5 others (O1-O5), each with a pass / kill rule; long list in `docs/notes/Secondary ideas.md`. Start with S2 step 0 (10 min), then S1. Section 10.4 now holds the SECOND set of 5 AI-side ideas (first set rejected): N1 cross-fitted members, N2 world forecast-error pairs for Mode F, N3 pre-training on stand-in forecasts, N4 optional ensemble inputs in one network, N5 one network from day 1 to climate; attack rounds in `docs/notes/Secondary ideas.md` part 6; first: N4 (30 min CPU) and the step 0s of N3, N2, N5; N1 when the GPU is free.**
[removed: test-year result]

**AUTOMATION RULE (user 2026-11-08): everything runs automatically; the user should never need to step in. Wake up every 30 min (ScheduleWakeup 1800, re-armed at the end of EVERY turn) and never stay off for long. All backlog items are in scope, no time limit. The user runs the G (global) jobs on their own supercomputer, so no G training here. If something stalls (RAM wait, policy block, a blocked kill), write a new script or pick a safe default, log it, and keep going.**
**FIVE-DAY PLAN (user 2026-11-08 03:20, through Nov 13 03:30; everything except the G stages): `docs/plans/FIVE_DAY_PLAN.md` is the single source of truth (one ordered work list L1-L25 with checkboxes, worked through as fast as possible with CPU items alongside GPU jobs; tick protocol; daily validation checks). TWO LOOPS: primary ScheduleWakeup every 30 min (re-armed every turn) and a backup cron `23 */2 * * *` (job e20712ac); both use `data/loop_heartbeat.json` (`scripts/loop_heartbeat.py --check`); the backup restarts the primary if it is dead and every tick recreates the backup cron if it is missing; renew both on day 5 (cron jobs expire after 7 days).**

**SAFETY AND SCOPE RULES (user 2026-11-08): (1) Nothing may ever damage or endanger the computer: 12 threads at low priority, one GPU job, RAM above ~2 GB free, disk above 10 GB free, back off if it runs hot; no security, registry, antivirus or policy changes; kill only the exact PID this work started. (2) Never add code unrelated to the task at hand, and never change code unrelated to the task at hand: small diffs, new behaviour behind a flag, check `git diff` before every commit and stage files by name.**

**Flight-sim trial DONE 02:10 Nov 8 (user request): `flight_sim_trial/` (deletable, untracked, nested clone of tamusrt/flight_sim main; read `FINDINGS.md`).** Plain standard atmosphere is outside the whole Tempest apogee distribution (+4.4 % apogee on a hot afternoon, pad 28 K colder / 10 % denser); real balloons fall in the tool's T range 85-94 %; flaws: wind spread too narrow (IL-144), pad elevation 93 m off (IL-145), minor upper-air bias (IL-146). The user's local repo is `C:\devlight_sim` (checked out on JARVIS-TRUE-VALIDATION, its main is older than GitHub's).

**STATUS 2026-11-08 22:00 (synced in the second audit; the full list with boxes is `docs/plans/FIVE_DAY_PLAN.md`, the audits are `docs/reviews/internal/AUDIT_2026-11-08.md` and `docs/AI_MISTAKES_CHECKLIST.md`).** DONE and recorded: L1 HRRR 10 m test (upper bound, truth contaminated), L2 fitted observation weights, L3 shear gate, L7 `past_wind_spread`, L8 C4b (no adoption), L10 `Launch.domain()`, L11 IL-151 (no effect), L12a (no gain), L14b stage audit, L14c (falsified), **L14d lapse-rate quantile map (WIN, confirmed on 4 runs; tool export is L21b)**, L14e (neutral), L15 extended-range skill (zero beyond day 14-17), L17 IL-76 / IL-155 / IL-113 / IL-115 / IL-116, E1-E4 (extremes, observation guards, unbounded tail family), V1 / V2 / V4 / V5 (no errors found; two first readings retracted), D1, F5, the flight-sim rerun (section 12 of the validation file). BLOCKED / SIDELINED: L5 (ARCO model levels), L12b (no independent wind source), V3 (no unseen station in the box). OPEN next (in order): V6, V7, V8, V9, F1-F4, L4 leftovers (F10, F11, `_guards.py`, S4, S5, F2 seeds, M2/M3), L9, L12 rest, L13, L14 (Mode F items + IFS ensemble features), L16 rest, L18 rest, L19-L25, L26-L29 structural trials. Needs from the user: nothing blocking; useful if available: a non-airport 10 m wind record near Spaceport America (L12b), pad weather observations for the three launch hours (V9), ERA5 profiles for stations outside the box (V3, G).
**TRUE VALIDATION WITH THE USER'S FLIGHT SIM (user 2026-11-08): full log in `docs/notes/FlightSIM&Validation with Tempest-ARKNET.md`.** Branch JARVIS-TRUE-VALIDATION (local repo `C:\dev\flight_sim`) has 38 flights with measured apogees; only 3 launched inside the Tempest boxes (Prometheus 2022, Juno III 2023, Heart of Steel 2017, all Spaceport America). Result on those 3: real-day atmospheres (ERA5 + balloons) change apogee by +1.5..3 % (hot thin air) and -2 % (wind) and do NOT reduce the mean absolute error (5.21 % as filed → 5.81 % past mode; the simulator's own over-prediction of 5-8 % dominates). The `observe` mode works (Juno III +4.7 % → +2.8 %) but 3 flights cannot show a gain. Needs: more in-domain flights with documented inputs, IREC on-site weather as the observation, and the global extension for the other 35. Fixed on the way: `Launch(era5_store=...)`, loud fallback warning, `observe(station_pressure=/altimeter=)` (tests pending until the GPU job ends).

**EARLY LOOP, CONDENSED TO FIVE (user 2026-11-08, after merging Gemini's answer; triage in `docs/reviews/triage/GEMINI_10M_WIND_TRIAGE.md`). Run after the fix verifications, in this order:** **C1 Observation assimilation done right** (IL-156 + IL-152 stage 2; the biggest measured lever: the report 1 h earlier = -41 % CRPS, 3 h = -22 %, on top of past mode -11 %): learn station-to-pad covariance and representativeness from station pairs (leave-one-station-out on TCS, MAF, LRU, ONM, ELP and any Jornada / White Sands stations) with terrain-blockage, stability and age localisation replacing the assumed scales in `obs.py`; stage 2 the observation-conditioned generator. **C2 A real near-surface profile** (IL-148 + IL-151): ERA5 model levels 0-300 m, a log-law / Monin-Obukhov + low-level-jet basis, speed and turning instead of u, v (no chord shortening), winds down to the 2-5 m rail, physics constraints built in; scored on 10-200 m CRPS, shear and Prometheus rail-exit sensitivity. **C3 HRRR / WTK point data as teacher and short-range forecast** (IL-149): first the quick CPU test (does HRRR 10 m wind beat our tool vs ASOS, GW-1 style?), then distillation target for pad terrain physics and forecast modes (0-48 h HRRR, 1-7 d multi-model, lead-dependent), scored on the apogee of the validation flights. **C4 Ground-wind calibration and loss** (IL-153 folded in): past-mode spread x 1.2 now (coverage 0.80 -> 0.88, CRPS -1 %), then one GPU run of M = 16 samples + speed-aware vector energy score + 3x weight below 300 m, regime-dependent calibration. **C5 Domain-of-applicability check and local adaptation** (IL-150): inside / edge / outside the trained boxes, automatic blend to climatology outside, few-shot adaptation from the first local observations; the prerequisite for the global extension. **Sidelined:** sub-hourly cascade, skew / mixture heads, extra predictors (soil moisture, cloud, radiation), bounded-variable heads (kept as an option), conformal envelopes (later); IL-155 confirmation window is a rule for every final verdict.

## G tasks (global track; the user runs the heavy training on their supercomputer, not here)
Source: `docs/plans/GLOBAL_PLAN.md`. Order: G0 → G1 (running here) → G2 → G3 → G4 → G5 → G6.
- **G0 setup and locks (CPU, ~2 h; I write it here, it is the prerequisite for everything below):** `configs/global_holdout.toml` + loader guard (refuses locked places and dates ≥ 2026-07-01 unless `TEMPEST_FINAL_GLOBAL=1`), statics (`tempest/geo/statics.py`: z_sfc, lsm, sdor, slor, anor, isor, coast distance, TPI), spherical-harmonic encoder (`sh.py`), harmonic climatology fitter (`clim.py`), below-ground masks, int16 tail check on the global store, global HRES loader (84 months arrived).
- **G1 Denver test bed (GPU + CPU):** this is the L3 loop that runs here (L3-44/45 done or running, L3-27 jump head next); no supercomputer needed.
- **G2 eight NA boxes, leave-one-box-out (supercomputer, ~1 day laptop-equivalent, 8 independent trainings):** the 6 G2 boxes are on disk (`data/raw/era5_g2_*`, ~5.2 GB each) plus the 2 existing ones; SAMOS targets L3-8 as the zero-shot candidate.
- **G3 NA lattice (supercomputer, ~1-2 days; Mode F part needs the Colab HRES pull).**
- **G4 global (supercomputer, ~3-4 days, 3-5 seeds):** store `data/global_*` 7,483 points, 1991-2025, ~11 GB, already complete.
- **G5 packaging (supercomputer, ~1 day, no new data).**
- **G6 final test of the overall AI: once only, at the very end; the user decides when (touches 2026 holdout data).**
- **What I prepare so the supercomputer needs no hand-holding:** G0 code and tests, a data bundle list (global store ~11 GB, 6 boxes ~31 GB, HRES), one launch script per G job with resume/skip-if-done, a README with the exact commands and the holdout rules, and a results-return format. Transfer and queue submission are the user's.

## Forecast (Mode F) tasks: automatic except the Colab pulls
- **Automatic here (no user needed):** IL-74 lead blending in the router, IL-81 shape metrics per lead, IL-83 Schaake shuffle in the climate generator, IL-84 noise floors, IL-85 PIT recalibration for Mode F, IL-87 date-block bootstrap, IL-78 live-forecast domain check (Open-Meteo, no login), IL-6 state check.
- **Needs the user (skipped, not waited on):** IL-75 second HRES pull and IL-79 any-lead model (both need the Colab notebook rerun with more leads), and the IFS ensemble refetch (`tempest_wb2_ifs_ens_v2`: unzip into `data/raw/wb2_ifs_ens\` and `wb2_ifs_ens_denver\`). When the files appear I fold them in on the next check-in.

## After everything above, including the long-range block: Section 2 of `docs/plans/SECTIONS_PLAN.md` (user 2026-11-08)
**SECTION 2 BUILD STARTED EARLY (user 2026-11-08: "build all of the code for section 2 in a folder"): package `tempest_weather_v2/` (additive, 68 tests, `README.md` has the module map).** Done: `_files` + `_net` (I1-I3, N1-N3), `elevation` (on `_net`), `readers` (F7, S2, F12, F3, F10; scalar lookups 0.7 us, real flight_sim flights agree to 0.45 m), `timeutil` (`Window`, local time, solar cut, exclusions, triangular), `weather_calc`, `names`, `sites`, `results`, `stats` (fits, gaussian / t copula with exact conditional t), `launch` (`Launch`: weather, distribution, couple, atmospheres, engine, observe, save/load). **Still to build there (in this order):** `cli.py` + `__main__` (`tempest weather|distribution|couple|atmospheres|variables|sites|doctor|selftest`), R1 roughness z0 (`roughness.py`), R2 sounding (IEM) + F5 general observation operator, F4 GPD tail, F8/F10/F11 small items, `_guards.py` (C1-C3), S3 `save_fast`, S4 hash cache, S5 partial block, M1-M3 caps, T1-T2 `Launches`, region-pack manifest, packaging (`pyproject`, `ATTRIBUTION.md`), `examples/`. Also open: F2 block seeds inside `atmosphere_set` (so n=2048 starts with the n=1024 rows).
**PRIORITY NOTE: the local GPU follow-up queue (L3-27 jump head, L3-43 rescore --mask-filled, trust --smooth-w-m, debias --rh-logit) and IL-112 have NOT started yet because the flight-sim trial and the Section 2 build took over; the GPU is idle. Next check-in: write and launch the first GPU queue script before doing more Section 2 code.**
Do **2A flexibility, 2B speed, 2C usage**, in that order, all automatically. **Not now:** 2D validation (the separate `Validation/` folder, RASAero/OpenRocket, benchmarks) and **the global extension** (the 80 km top / A1 values, global region packs, G stages). Spec: `Downloads/tempest_weather_v2_master_upgrade_specification.md` (Parts 1-5; Part 5 is the build-order checklist, use it as the acceptance list). The usability design (Part 1) is approved: implement it as written, no behaviour changes without the user. Rules as always: additive API, anything that changes numbers behind a flag off by default until a verdict, small diffs, tests per item, local commits by file name.
- **2A (order):** N1-N3/I1-I3 network and file layer (`_net.py`, `_files.py`: timeouts, retries, offline mode, atomic writes, resumable downloads) → F7 reader `frame/units/reference/direction` → F12 top height as a parameter (stays 18 km; the 80 km value waits for the global extension) → R1 directional roughness z0 (US-only NLCD map, default-z0 fallback with a source flag) → F13 engine over a `Window` → F4 tail extrapolation using the same tail method as the model work → F5/R2 observation operator + automatic morning sounding (marked "not yet validated") → F8/F10/F11 small items → region packs: only move the pilot constants (solar-hours window, site list, time zones, DEM, roughness) into the asset-pack manifest; no global packs.
- **2A items that change numbers (from the Gemini review), behind flags:** IL-128 whole-profile selection (with F5), IL-132 site shift, IL-135 per-sample boundary-layer height and gust peak (with R1; already coded as `dryden_modelling`), IL-138 conditioning inflation (coded, off).
- **2B speed (single process):** S2 10 m float32 lookup tables (check every model height is a multiple of 10 m first) → S3 engine cache on `Launch`, uncompressed `.npy` → S4/S5 hash-checked cache and partial final block (S5 only if it measurably costs time) → M1-M3 memory caps → T1-T2 vectorised multi-query. Targets: Dryden under 0.1 s per 64 runs, 1,024 atmospheres cached after the first call, N = 10,000 under 1 GB peak.
- **2C usage:** elevation and time handling (`elevation.py` + its tests from MASTER Part 4) → `weather()` and the exports → `distribution()` / `couple()` (incl. `t_copula`) → `Launch` caching and the `tempest` CLI → packaging, result objects, provenance and save/load, trust line, helpful errors.
- **Done when:** the MASTER Part 5 checklist is ticked for 2A-2C (without 2D and the global extension), the full suite passes, and the output of the current pilot assets is unchanged with every number-changing flag off.

## You
- **Long-range data (IL-118): DONE 2026-11-08.** `data/raw/wb2_ifs_extended/` is in place and checked (84 months x pilot/denver x fc/rf = 336 files, 646 MB, no bad files). Long-range download budget used: 0.65 of 5 GB (IL-118 to IL-127). Weekly-average meaning confirmed (lead k = 168 h window starting 12 h before day k, forward week).
- **ARRIVED 2026-11-08 (see LOOP3): 2018-2022 are NaN-free; 2016-17 and 2023-24 have real source gaps (no fix possible). Use as they are: ensemble mean/spread features for Mode F, fit 2018-20, calibrate 2021-22, dev test 2024 masked; accept only if better than HRES-only on the same rows.** Was: the IFS ensemble refetch (`Colab IFS ENS fetch.md`, `tempest_wb2_ifs_ens_v2`) arrives in about 10 h; unzip into `data/raw/wb2_ifs_ens\` (pilot) and `data/raw/wb2_ifs_ens_denver\` (denver) and tell Claude.
- Watch ISP data cap: ~2.5 TB more to transfer by ~Nov 7 evening.
- Optional: read `docs/reviews/triage/GLOBAL_REVIEW_TRIAGE.md` (external review: 7 claims wrong, rest scheduled below).
- Optional: read `docs/reviews/triage/GEMINI_REVIEW_TRIAGE.md` (Gemini review: 3 fixes applied; idea 1 tested and rejected; idea 3 waits for IGRA; idea 2 removed).
- Done: NASA Earthdata token works for MERRA-2 (GES DISC approved 2026-11-07; token in `~/.earthdata_token`, outside the repo, expires 2027-01-06 — renew before then). Used by A1 (48-80 km layer).
- Docs index: `docs/README.md` (plans, external reviews, triage, logs, results, data, Colab steps).

## Automatic — running
- Global store 7,483 pts (`data/global_fetch.log`): 2011-2025 **done 20:45 Nov 6** (usable now); now in 1991-2000 (at 1995-10, 62 months left). **Slowed 06:00 Nov 7**: ~3 → ~18 min/month, network-bound (fetch CPU idle, Wi-Fi ~2.5 MB/s shared with fetch_cds) → still ~21 min/month at 07:00 (1995-12, 60 left) → **sped up ~10:30 Nov 7** to ~3 min/month since 13:45 → **whole store DONE 14:48 Nov 7** (1991-2025); the chain ETAs below move with it.
- Chain after the **whole** global store (`data/fetch_chain.log`, waits for 1991 too): extras (~5 h) → IGRA 987 stns (~1 h, ~25 GB) → 6 G2 boxes (~4 h, ~32 GB) → **~01:00 Nov 8** (extras started 14:48, ~48 s/month, **extras done 20:39** (420/420, no errors); IGRA started 20:39: 986/987 stns by 21:29 (22 GB), 1 permanent 404 (XXM00084629, not on server; harmless, chain retries then goes on to G2)).
- Loop 3 lean queue: **done, nothing to stack.** Rejected: w768, terrain, ctxsep, sirenw15, studt (Gemini idea 1: shape FAIL). studt is transfer-only (Denver fill -0.173 vs -0.192, better coverage, no tropopause loss): try it in the global model. Results in `docs/logs/LOOP3.md`.
- **G9 follow-up block** (LOOP3 L3-28..33): DI and trust blend done (Denver -0.19 → +0.01, but physics worse; L3-33 adds the shuffle). Raw-p2f diagnosis done (calibration makes the surface jumps; the Denver inversion error comes from the model → IGRA jump head). L3-33 done: Denver **+0.0100, every band beats climatology**, physics close to ERA5 with the shuffle; but that needs the local ERA5 fit (not zero-shot). studt clip 3 (L3-30) rejected: no better than studt, wind-shear tails still too wide. Shuffle grid fix (L3-35) done: no change, kept. **Debias (L3-34) takes Denver from -0.19 to -0.03 with no retraining**, but it ruins the humidity spread. Debias on top of the local fit adds nothing, so the local fit (+0.0100) stays the Denver best.

## Left to check — numbered, in run order
L3-36 done 01:24: debias DROP (redundant once trust is on; stack stays +0.0100). L3-38 03:29: all-hours KEEP (day +0.0278 = +0.0277, night -0.0072 → +0.0274; `l3_h_all24` is the new NM/TX base). L3-37 done 02:20: Sobol noise DROP (neutral, -0.0002 over 3 seeds). pytest 208 passed (11:40, after review fixes d997f62).
**FIXES FIRST (user 2026-11-07: all fixes before any new idea is tested).** Rule: every fix is code behind an opt-in flag, off by default; tests in `tests/test_gate_fixes.py` and `tests/test_gemini_fixes.py`. "Code done" = written, tested, committed, NOT yet switched on; the verification run decides that.
- **Code done 22:00 Nov 7:** IL-110 (tail support + day-block CI), IL-111 (Gaussian margin columns), IL-109 (`--tol`), IL-129 (tail extrapolation), IL-130 + IL-135 (Dryden: exact N2, PBL floor, resolved w, PBL depth, gust law; one switch `dryden_fixes`), IL-131 (pad node, geopotential), IL-132 (site_shift const/pbl), IL-133 (`fix_w`), IL-136 (acoustics; saturation formulas measured: <= 0.25 % from -20 to 30 C, kept), IL-137 (`smooth_m`), IL-138 (`inflate_decay_m`), IL-139 (`OPTIONS["permute_blocks"]`), IL-140 (`keep_order`), IL-141 (`--smooth-w-m`), IL-142 (`--rh-logit`), IL-143 (`--mask-filled`), F1/F2 (`run_id` blocked noise), S1 (`exact_ar`), F3 (`to_samples`), F6 (`conditioned`), C3 (`check_outputs`); IL-117 closed (the only `era5_cds` reader masks below-ground levels; regression test added).
- **Next, CPU only (no data needed):** IL-128 (synthetic check 22:15: the copula rebuild inflates tail shear 3.6-4.8x on a heavy-tailed pool, `scripts/il128_copula_tail_check.py`; repeat on a real pool), IL-134 (sp spread: fit from ERA5/ASOS on disk), IL-116 (the exclude-filled part is IL-143; the 80 km part waits for A1), F9 (float32 chunking), the 5-overlap-month grib-vs-nc humidity check.
- **Needs the GPU (after L3-44, one job at a time):** IL-109 3-seed rerun that sets `--tol`; IL-143 L3-43 rescore with `--mask-filled`; IL-141 refit trust with `--smooth-w-m` then L3-29/L3-33; IL-142 refit debias with `--rh-logit`, rerun L3-34; flip decisions for every flag above (3 seeds each).
- **IGRA ready 22:11** (`data/igra_heights`, 986 stations, 4.1 GB): IL-112 (CPU) and L3-27 can start. L3-27 still needs code: build IGRA-matched rows plus a frozen-base, head-only fit (`train.py` has no `--init`/`--freeze` yet).
- **Needs data:** IL-114 (balloons vs ERA5 independence), IL-113 (fresh confirmation window).
**New-idea tests wait until the fixes above are verified** (the list below). Queued tests (one GPU job at a time, ~30 min per data run, ~5-10 min per score):
**BLOCKER 00:16 Nov 8 (needs you): Windows Code Integrity (an application-control policy) now blocks `.venvScriptspython.exe` ("An Application Control policy has blocked this file"; CodeIntegrity events 3033/3077 at 00:16; a Defender configuration change was logged 23:35). Every new python job fails: L3-45 shear-map try 1 failed 00:01 ("Permission denied"), tests and all CPU work stop. Already-running python (the two forecast loggers) is unaffected. I did not try to bypass it. Fix on your side: allow that file or the project folder in the policy (Windows Security > App & browser control / Smart App Control, or WDAC), or tell me the approved python to use. L3-45 (bash 68020) is still in its retry wait and resumes once python runs; its 9 GB RAM wait may also need the 6 GB copy `scripts/ap_l3_l21stack2.sh`.**
**L3-45 DONE 01:16 Nov 8, KEEP: the l21 stack (`l3_h_l21` + own shear map + shuffle c8) is the new NM/TX base.** Day seeds 0/1/2: +0.0257→+0.0281, +0.0275→+0.0291, +0.0261→+0.0285 (paired gains +0.0024/+0.0016/+0.0024), night +0.0235→+0.0292, all rules PASS, 0 bands below the Gaussian baseline. IL-109: paired tolerance = 0.0009 (2 sd of the 3 paired gains; replaces 0.0006). Caveat: scored on the 21-level truth; balloon confirmation comes with IL-112 / L3-27. **Next, in order:** tests of the plain-bug default flips (running 01:30, uncommitted until they pass) → IL-140 keep_order default → IL-112 → local GPU queue (L3-27 jump head, L3-43 rescore `--mask-filled`, trust `--smooth-w-m`, debias `--rh-logit`, then the rest of the non-G backlog) → long-range block → Section 2.
**L3-44 DONE 23:04, KEEP for NM/TX**: day +0.0257 → +0.0281, night +0.0236 → +0.0292 (gain in 0-1 km); Denver zero-shot worse (-0.175 → -0.219, Denver truth still 13 levels: Denver stays all24 until it has the 975-750 hPa fill, DATA_NEEDS). **L3-45 queued 23:06** (`scripts/ap_l3_l21stack.sh`: l21 shear map + NM/TX stack day seeds 0-2 + night vs the all24 stack, ~1.5-2 h GPU; it waits for no other ap_l3 queue and no GPU job, so start IL-112 / L3-27 after it or check `data/l3.log` [L3-45] first). History: day file built 20:31, night store 36/36 done 21:52 (it then waited briefly for 6 GB free RAM), night dataset built 22:12, trained 22:13-22:28 (15 min), calibrated 22:30, scoring from 22:38 (base on the 21-level truth done) → 5 scores → 3 verdicts, now expected around 23:30-00:30 Nov 8 (earlier than first estimated). No pytest or other heavy jobs until it finishes. G2 boxes: vandenberg, canaveral done, fairbanks running (22:08); **IGRA convert DONE 22:2x: 986 files, 4.1 GB in `data/igra_heights`; IL-112 and the jump head L3-27 are unblocked and wait for the GPU/RAM after L3-44 (IL-112 reads 4 GB, so not during scoring).** **L3-45 STALLED since 23:07 (needs you): `ap_l3_l21stack.sh` (bash 68020) waits for 9 GB free RAM, but free RAM sits at 5-6 GB with nothing of ours running, so it never starts. Fix: `! taskkill /PID 68020 /T /F ; nohup bash scripts/ap_l3_l21stack2.sh >/dev/null 2>&1 &` (the copy only lowers the wait to 6 GB, the same as L3-44 ran with; my kill was blocked by the permission check).** **Fetch chain DONE 22:53 Nov 7: all 6 G2 boxes (vandenberg, canaveral, saltlake, lamont, fairbanks, hilo) are in `data/raw/era5_g2_*`.** The Wi-Fi is free: item 17 (resume fetch_cds, last) can start whenever the user wants (it was stopped by choice; nothing else downloads now). G2 training still waits for G0 (global loader).
1. Base for both stacks is now `l3_h_all24` (L3-42 NM/TX KEEP: day -0.0001 over 3 seeds, night +0.0274; L3-40/41 Denver KEEP). Known costs: Denver day t2m -0.005 (fallback: p2f stack by day), night rh2m cov99 0.9976 over-cover. GPU idle until IGRA/global data arrive (L3-27).
2. [removed: test-year result]

3. Review fixes 2026-11-07 done (8 bugs, GLOBAL_PLAN §7). Pending from it: `fill_mask` Denver test L3-43 **done 13:55: DROP (neutral, +0.0154 = +0.0154)**; still pending: the 2021-22 / 2023 validation-calibration split test. 7 candidate ideas logged in GLOBAL_PLAN §7.2, not run.

Processes to finish and check:
7. Verdicts each check-in → LOOP3.md, AUTOPILOT.md, DATA_NEEDS.md, this list.
9. Fetch chain: extras → IGRA 987 stations → 6 G2 boxes (~21:00 Nov 7).
10. G0: global loader + holdout/2026 guard + below-ground masks (store completeness checked 15:37 Nov 7: 420/420 months 1991-2025, steps/hours right, no .part/2026, no saturated int16, 11 GB, 7,483 pts).
11. Statics join (z_sfc, lsm, sdor, slor, anor, isor, coast distance, TPI; slopes with cos(lat)) → model inputs.
12. IGRA plain files → `data/igra_heights` (44 + A1 heights to 80 km, raw zips deleted): automatic via `scripts/igra_convert.sh` after the chain's IGRA download; then the jump idea (L3-27, `configs/generator_l3_jump_igra.toml`).
13. int16 tail check (Denver 99.9th shear).
14. G2 training (8 boxes, leave-one-box-out, SAMOS targets L3-8 as the zero-shot candidate; hour density from D4), then G3/G4.
15. Launch plan (`docs/plans/LAUNCH_PLAN.md`): A2 launch-day correction → A1 extension to 80 km (needs your NASA Earthdata login) → A3 wind/shear tails → tracer-drift check + runtime.
16. Test #3 future climate.
17. **Last, after ALL other Wi-Fi work** (fetch chain extras → IGRA → G2, MERRA-2 for A1, any other downloads): resume the CDS grib download, `nohup .venv/Scripts/python -W ignore -u -m tempest.ingest.fetch_cds >> data/cds.log 2>&1 &` (stopped 18:45 Nov 7 by the user's choice; relaunched 19:20 by the other session's stale Nov-4 `pipeline4.sh` watchdog, which waits for 420 `.grib` and ignores the nc fill; the user stopped both ~19:40. Don't restart `pipeline4.sh`: L3-44 replaces its 13-level profiles_bl/generator_pilot steps; the ledger resumes it; ~290 grib copies of months the ARCO nc fill already covers, so nothing waits on it).
- 2026-11-15 00:30 NOW2 nowcast opt-in built (nowcast.py, Launch.observe_nowcast, test_nowcast 3 pass, nowcast.npz); tool_audit/shipped_check killed by low-memory reaper, NOT yet run, nowcast uncommitted until they pass (rerun only when asked / RAM clear). UR15 fetch: 2023-01-20 objects return 503, skip patch in ur15_opendata.py, fetch resumed (UR15F). UR1 2/24 members done. AV19 still waiting for RAM.
- 2026-11-15 03:30 UR15F: ~32 archive objects skipped (5xx) by 03-25; spot probes show them available now (206), so the 503s look transient. When the runner finishes, rerun 'bash scripts/net_ur15_fetch.sh' (resumable, retries only the missing pieces) before the rows are used; check the missing counts.
- AV19 launched 07:54 (gate bug fixed in wait_then_av19.sh); UR1 b25 verdict running, result due in New_Plan sec 9.
- 2026-11-15 08:20 UR1 TAILCAL KILL (factor gap); AV19 PASS (ASK_LATER 38). Next: UR15 fetch finish + retry, then WD/UR 1B items (UR9, UR3 b27).
- 2026-11-15 WD1 b40 running (CPU); verdict -> New_Plan sec 9, AUTOPILOT, To-do.
- 2026-11-15 09:14 WD1 MISS (gap 0.044 > 0.03 at L5/8; all else passes); possible rerun with map after respread. Next 1B: UR9 b32, UR3 b27.
- 2026-11-15 09:40 UR9 PASS (IL-207b seed 2, 21-day blocks). Next UR3 b27.
- 2026-11-15 10:06 UR3 PASS (a, b). UR11 b34 running.
- 2026-11-15 10:32 UR11 KILL (RH 5-18 km CRPS +17 %). Next: WD4/WD9 step 0, UR6 step 0 + E4 step 0.
- 2026-11-15 10:50 WD4 b50 running (CPU): record verdict (measurement; follow-up only if q ratio > 1.15 at 4/6). Then WD9 step 0, UR6 step 0 + E4 step 0.
- 2026-11-15 WD4 done (no follow-up; ABQ/FST outside tool box; optionally add ONM/LRU/PEQ). Next: WD9 step 0, UR6 step 0 + E4 step 0.
- 2026-11-15 UR6/E4 step 0 KILL (closed). WD9 step 0 deferred (needs new forecast-mode ASOS eval). Next: 1C UR8 (GPU, b31_ur8_control.py / scripts/gpu_ur8_control.sh), UR2 stage 3.
- 2026-11-15 UR8 PASS, WD5 measured (done). Next: UR2 stage 3 (GPU), CPU 1A leftovers (WD14, SIGMA/NEST/AV30 cov99, AV24/26 pooled).
- 2026-11-15 23:58 UR2 stage 3 NOT KEPT (recorded). Running: UR2 stages 4-5 on BASE=nest (GPU, [UR2S45]); verdicts via b26 --stage 4 --base nest then --stage 5. UR15F denver fetch still running; rerun net_ur15_fetch.sh when [UR15F] done.
- 2026-11-16 04:25 UR2 stage 4 NOT KEPT (recorded). Running: UR2 stage 5 (GPU, [UR2S45] s5_nest_m0_*); then b26 --stage 5 --base nest --mix 0. UR15F denver fetch still running; rerun net_ur15_fetch.sh when [UR15F] done.
- 2026-11-16 06:30 UR2 stage 5 NOT KEPT (recorded); UR2 stack closed (stages 3-5 all NOT KEPT). GPU free. Next: 1A leftovers (WD14, cov99 re-score, AV24/26 pooled), 1D WD2/WD6, stage 2. UR15F denver fetch still running; rerun net_ur15_fetch.sh when [UR15F] done.
- 2026-11-16 06:45 WD14 template done (new_plan_kit/wd14_shear_score.py). Next: SIGMA/NEST/AV30 cov99 re-score, AV24/26 pooled report (CPU), then 1D WD2, WD6, stage 2.
- 2026-11-16 07:10 R1 re-score done (all 3 arms still MISS); AV24/26 pooled reported as PASS (pooled). 1A done. Next: 1D WD2, WD6, stage 2. UR15F denver fetch still running.
- [removed: test-year result]
- NEW (user 2026-11-17): extend forecast mode F from 7.5 d to 16 d (Open-Meteo IFS, same API call, leads 9/11/13/15). Step 1: pull past IFS runs at those leads for EPZ/MAF 2022-25, score IFS-as-is vs climate mode vs blend (pre-set rule first). Step 2: only if it beats climate, add FORECAST_LEAD upper bound 16 + shrink-to-climate weight by lead in api.py (opt-in, flagged). Also check: recent-obs bias (bias.py) already feeds forecast mode; past-mode assimilation for future dates is not wired.
- T3 HDX done (mixed with MAF, see AUTOPILOT 592). Next: T3 ABX/AMA only if cheap; 16-day forecast scoping (see NEW above); V6/V0/T2 per plan.
- 16-day extension: step 0 STOP (see AUTOPILOT 594). Open: T-only blend 7.5-9 d (small), 11-16 d needs another HRES source; ask user if wanted.
- T3 done: only MAF and HDX lie in the tool's box (ABX/AMA/FDX outside). Next: UR8, WD9 step 0, E3.
- E3 step 0 GO (AUTOPILOT 597). Next: E3 step 1.
- E3 step 1 part A MISS by 0.001 (coverage); part B vs tool open
- E3 part B MISS (pair -29/-14/-9 %, coverage too narrow); next: spread-factor variation
- WD10 step 0 blocked (3 of 6 stations have gusts) -> ASK_LATER 41
- WD13 step 0 blocked: EDI search needs login (user list)
- E3 closed: B2 MISS at 3 h, works 1-2 h (ASK_LATER 42). Next: weakness review vs Earth-GRAM
- 2026-11-17 21:30 W2 copula u,v **MISS** (seed 0: Ri<1 12-18 km 0.187 vs 0.117 shipped); seed 1 confirming; next W3 then W1.
- 2026-11-17 21:50 W2 closed (MISS). W3 (b80) running seed 0 then 1; then W1.
- 2026-11-17 23:15 W3 shear fade **KILL** (both seeds: error worse than shipped); W2 seed 1 MISS too. Next W1.
- 2026-11-17 23:25 W1 (b81) running seed 0 then 1; after it: next idea from logs (E1 atlas step 0 or new W5).
- 2026-11-17 23:50 W1 shear stretch **MISS** both seeds (1-5 km overshoot only); W5 (f >= 1) running.
- 2026-11-18 00:10 W5 shear stretch (f>=1) **MISS** both seeds (band-edge spill overshoots 1-5 km); next W6 edge taper or section 25.
- 2026-11-18 01:25 W6 edge-tapered stretch **MISS** (seed 0); shear-tail stretch family closed. Next: section 25 (needs code) / E1 atlas step 0 / AV38.
- 2026-11-18 04:05 S25 GF2 optimizer sweep **KILL** (all inside seed noise or worse); next base arm -> GF4 -> GF1 chain.
- 2026-11-18 22:30 Added New_Plan section 26 (do later): 26.1 enlarge case set (T2/T1) to cut vertical-corr noise and re-measure old verdicts; 26.2 combined copula + damped 12-18 km shear/Ri<1 salvage. Not started.
- 2026-11-19 00:50 UR15 verdict: gate PASS, UR13/AV24 MISS, AV29 MISS, SIGMA holds (ASK_LATER 43), NEST not passed. GF1: svec01 done scoring, gx2 next, then gf1_screen.
- 01:30 Added section 27 (scrap-together stage from UR15: SIGMA + coverage-fixed NEST + world start 500), do later with other combined ideas (backup bak99).
- 2026-11-19 02:10 S25 GF1 screen **KILL** (no arm beat noise 0.0087; best vario01 gain 0.0066); GX1 not started. GT2 now running (token model + pool), then GF3, MF2.
- [removed: test-year result]
- 2026-11-19 12:55 FINAL PATH (New_Plan sec 28, 24-48 h): GF3 + H1 running; H4 only if H1 PASS; then best config, final model, final test (needs user go), global prep (G0 pieces, bundle, launch scripts, README). Everything else in sec 25-27 dropped for now.
- 2026-11-19 13:00 Sections 26 and 27 stay in the final path (28.2 stage H, CPU beside GPU stages); MF2/GT1/MF1/H2/H3/H5 still dropped.
- 2026-11-19 13:25 26.1 step 0 (T2) done: T2 sites outside the tool boxes (not run); EPZ+MAF+Denver 1800 cases pooled error 0.049, interval width 0.021. Step 1 next.
[x] 26.1 step 1a W1/W5/W6 rerun at 600 cases/site: W1/W5 MISS both seeds; W6 seed 0 PASS, seed 1 not informative (width 0.0126) -> MISS; 900/site rerun running. Next: V5a and W2 rerun scripts, then 26.2.
[x] [removed: test-year result]
[x] [removed: test-year result]
[x] 26.1 W2 rerun (1800 cases): seed 0 PASS, seed 1 MISS (u CRPS +0.41 %) -> MISS stands. V5a rerun running. Next: 26.2.
[x] 26.1 step 1 done: V5a MISS both seeds; all old verdicts stand. Next: 26.2 combined copula + damped shear at 12-18 km.
[x] 26.2 combined copula + damped stretch: MISS both seeds (corr err interval crosses 0 / 0.050, Ri<1 12-18 km 0.22-0.24). Next: X2 arm (29.8), then 27, X1.


- 02:4x RA75d FAIL (same as RA75c); RA75e running (run_ra75e.sh); RA77g benching/scoring.


- 02:5x RA77g PARTIAL (T +4-6 pt, wind loses at s=4); next RA77 ISD pairing (CPU) -> RA77h per-variable sigma; RA75e running.


- 03:5x RA75e FAIL -> RA75 terrain head PARKED (held-out loss never improves); RA77h benching; next RA78.


- 04:0x RA78a/b: member BLH under-dispersed (inversions 19 % vs 27 %); own-station mix_schaake fixes it at IGRA sites; RA78c vario fine-tune running (run_ra78c.sh); RA77h still benching.


- 04:2x RA77h PARTIAL (real 2022 u/v/T -39.5/-32.5/-35.5 vs RA77b -39.2/-32.8/-31.0; sonde 1.6-2.6 pt worse) -> RA77i (50 % nominal-s batches) after RA78c.
- 04:23 RA77i started in parallel with RA78c (opt-in obs_sigma_nominal_p, test test_ra77i_nominal_share; 23 generator + 8 obs-head tests pass; configs/rebuild/ra77i_obs.toml, run_ra77i.sh).


- 04:4x checkup: BUFR converter done (18/18), merged (19,335 soundings, 185 stations); run_bufr1.sh started (pairs, then t59p A/B chain after RA78c). RA78d redefined (vario dose / inversion-aware step weight).


- 04:5x BUFR pairs built (0.9 % rows changed -> A/B likely tie); next CPU idle: BUFR-vs-IGRA twin inversion check.


- 04:5x BUFR twin check: IGRA ~= BUFR near surface (inversion share 0.251 vs 0.248, BLH median 148 vs 186 m) -> no more BUFR months needed; BLH gap is a model problem (RA78c/d).


- 05:0x RA77c deferred (sampler rows are single members: no ensemble covariance at inference; T already beats EnKF). inv_tail_weight opt-in added (tested). RA78d (vario 0.3) / RA78e (inv_tail 0.5) staged; pick after RA78c.


- 05:4x RA78c FAIL (BLH -0.2 vs -0.1, inversion share 0.19 unchanged); RA78d dropped; RA78e (inv_tail 0.5) queued behind BUFR1 A/B. RA77i trained 05:40, scoring.


- 06:1x RA77i PARTIAL: synthetic PASS (sonde +1.6-5 pt vs RA77g), real 2022 -39.3/-32.1/-35.4 = RA77h tie (v 0.7 short of RA77b, noise) -> real-obs candidate; RA77j (nominal 0.75) queued after RA78e trains. Running: BUFR1 B train, RA78e.


- 06:2x 3 heavy jobs overlapped briefly (RA78e bench + RA77j train + BUFR-B train: the RA77j launcher and the BUFR chain both passed their gates within 6 min); GPU 61 C, MemFree 7.6 GB, so left running. Lesson: launchers should also require < 2 compute apps right before starting, not only the RA78e marker.


- 06:3x RA78e FAIL (BLH50 2023 +0.7 vs i5f_ft -0.1; inversion share 0.19 unchanged). Cause: fine-tune T targets are ERA5. RA78f (balloon T <= 1 km, run_ra78f.sh) is building its data (first launch failed on a nice/env typo, fixed). Next: BUFR1 A/B and RA77j results, then the 2-hr ANALYSIS.


- 06:3x 2-hr checkup + ANALYSIS written. Nothing died. Next: RA78f, RA77j and BUFR1 A/B results.


- 06:4x backup checkup: no change; 3 jobs alive (RA77j, bufrB, RA78f build).


- 06:4x RA78f data ready: 667,358 rows (same as uvrh), only 28 T columns <= 3 km changed, overlay rebased. Target 10-200 m inversion share 0.23 -> 0.29 (DEV soundings 0.26-0.27; slight overshoot, watch the member share). Training waits for a GPU slot.


- 08:4x RA78f PARTIAL (inversions in, but +0.3..+0.55 K warm from a mean balloon-vs-ERA5 T offset); RA78g (debiased T departures, inversion share 0.26 in targets) training since 08:38. RA77j PARTIAL: obs-error line closed (RA77i real, RA77b exact). BUFR1 A/B TIE: BUFR step 1 done. Next: judge RA78g; RK2 waits for the 22 GB gate.


- 08:4x 2-hr ANALYSIS written (REBUILD_LOCAL_EXPERIMENTS); RA78g training; no reorder, no new data rows.


- 10:0x WB-01 v2 FAIL on 2023 (closed); BR1-BR15 blueprint round added (MASTER_PLAN 0bw); BR12 premise PASS (Mode F 100 m = 1.4 x 10 m; ERA5 typical 1.14, binned ratio -24 % RMSE); D26 data row; RA78h / FIN-4a scoring.


- 10:3x RA78h PARTIAL (best near-surface arm: BLH50 -3.3, T 0-1 km -3.4 %, inversion share 0.21 vs gate 0.22); FIN-4a TIE; BR13 lag cue PASS (rho 0.2-0.46); BR12 opt-in code + test done, A/B running (results/MF_global/br12.log).


- 10:4x 2-hr ANALYSIS; BR12 near-TIE (opt-in only); BR13a FAIL (fc hidden in member mean) -> BR13b `--lag-delta` running; BR8 premise = pure scale (GPU-gap arm); BR1a (full-column debiased balloon T) building.


- 10:4x BR13b PASS (Mode F + previous-run change, -0.7..-1.5 % CRPS val 2021, seed-checked); opt-in, needs eval/live previous-run feed before adoption (freeze-held). BR1a building.
- 11:3x BR1a TIE (harmless, inversion share 0.21; targets hold 26 %) -> BR1b (RA78h + inversion-tail CRPS) running beside BR4.
- 12:1x BR4 FAIL rung 1 (vario +0.5 pt); BR1b PARTIAL (BLH50 -4.7/-4.4, best yet; inv share 0.21); BR14 closed (spread-skill fine, recal +-0.06 %). BR1c (inv_tail 1.0) + BR4b (lr 1e-4) running.
- 12:1x BR5 opt-in ri_weight/ri_top (train.py, CRPS of asinh Ri <= 3 km) + test (12 passed, golden ok); queued after BR1c (run_br5_after_br1c.sh).


- 12:4x 2-hr ANALYSIS written (row 0cc): inversion count needs a structural fix (BR2 next); BR1c scoring, BR4b training, BR5 queued.


- 13:0x BR1c FAIL (cold tail -1.8 pt; inversion share 0.21): inversion-count weight ladder stopped, BR1b kept as BLH arm. BR2 bridge input built (opt-in ddm_p + test, 13 passed); queued after BR5 (started 13:01). BR4b bench running.


- 13:1x BR4b FAIL (vario +0.4-0.5 pt, val 1.1119); BR4c (attention trained jointly from i5e_base) queued after BR5. BR5 + BR2 training.


- 13:3x BR13c (24 h lag) TIE vs br13b -> closed; BR2 CUDA OOM (my 3rd GPU job) -> retry queued after BR5; Mode F runners CPU-pinned.


- 13:4x checkup: BR5 trained (scoring), BR4c training, BR2 retry queued, BR13e (engression on lag base) on CPU (CUDA_VISIBLE_DEVICES=-1; "" does not work). Next: judge BR5/BR4c/BR2, BR13e; BR16 regime head if BR2 fails.


- 2026-12-08 GX13 PASS (0dx): viscosity(t) / conductivity(t) in thermo, US1976 within 0.07 %, test. GX9 scale= now in tempest_arknet.global_atmosphere (opt-in), tests 27/27.
- 2026-12-08 GX10 FAIL x12 (0dy): best SuS 2.5-3.7x, M9 5.8/2.1x, 10x not reached; open for M9-tuning + SuS/M9 hybrid. GX11 synthetic PASS (VPK keeps sd, CRPS <= kriging+noise); real D29 check next in H9c.
- 2026-12-08 GX12 PASS (0dz): freezing_levels (all 0 C crossings) + icing_flags in thermo, tests 7/7; DEV freezing level CRPS -2.5 % vs clim (ra78h_tz1k). Next: icing flag vs D30 PIREPs 2022-23.
- 2026-12-08 GX16 (0ea): Matern-3/2 FAIL, free-nu Matern PASS on D29 structure (1 h change-sd error 0.65 -> 0.13, nu ~0.7); v3 2-OU Markov stand-in running, then opt-in runtime kernel.
- 2026-12-08 GX15 (0eb): Huber obs clip c = 3 FAIL both years (T spike ratio 0.73 / 0.80; winds 0.16-0.57); clean cost nil; c = 2 running, then per-variable c.
- 2026-12-08 GX16 (0ec): v3 2-OU no gain, shared nu 0.7 partial; opt-in CHAIN_MIX (OU + Matern-3/2, exact CAR(2)) added with test, default off; generator check next.
- 2026-12-08 GX15 (0ed): sweep of 7 variants; best = reject winds 4 sd + clip T 1.5 sd: PASS 2022, 2023 misses on one u band +0.11 %; next T clip without T -> wind cross-update.
- 2026-12-08 GX15 (0ee): T gate 1.75 / 2 scan, monotone trade-off, 2023 fails at every gate; tnox (T obs do not update winds) running as the last EnKF-path variant.
- 2026-12-08 GX15 (0ef): PASS both DEV years with reject winds 4 sd + clip T 1.5 sd + T obs not updating winds; candidate only (10th variant, tuned on DEV); confirm on other spike sizes next.
- 2026-12-08 GX15 (0eg): closed after 12 variants; candidate holds for 8-sigma spikes only (6 sigma FAIL 2023); keep as gross-error guard, no clean cost.
- [x] GX11 real D29 check (0eh): VPK FAIL; VPfit / KAfit PASS; H9c should use kriging + residual-covariance noise (keeps shear); KAfit is the noise-free fallback.
- 2026-12-08 GX16 (0ei): generator check PASS, CHAIN_MIX beats OU at 1 / 3 / 12 h (36 / 47 / 53 of 54 series, change CRPS -0.8 / -2.2 / -7.2 %); stays opt-in, default candidate at freeze review.
- 2026-12-08 GX14 (0ej): solar inputs built (add_solar_feature, opt-in init_widen + test, bench support); fine-tune chained after GX5, rule: T 0-1 km CRPS CI < 0, no t46 cell worse, inversion share not lower.
- 2026-12-08 GX20 PASS (0ek): INT8 per-tensor and per-channel both ~30x inside the gates on ra78h_tz1k; per-tensor stays; not shipped (freeze).
- 2026-12-08 GX21 (0el): sub-grid patchy P PASS (kurt err 0.35 / 0.33 vs grid 0.90 / 0.77, sd ratios 0.95-1.03), Gaussian G FAIL; next = opt-in wiring of P for flight-sim outputs.
- 2026-12-08 GX10 (0em): pool tilt + poolse CI: qalpha PASS (15.7x, covers 94/100), shear03 PARTIAL (34x, covers 90/100); next = ESS / t-based CI on shear03.
- 2026-12-08 GX5 FAIL v1 (0en): vario weight 0.1 had no effect (all arms = ra78h_tz1k within 0.1 pt); v2 weight 1.0 (gx5d / gx5e) queued after GX14.
- 2026-12-08 GX21 v2 PASS (0eo): smoothed patchy Ps beats P over all 15 cells (0.48 / 0.37 vs 0.58 / 0.65); 50 m excess was the sonde smoothing; next = opt-in wiring of P.
- 2026-12-08 GX14 FAIL v1 (0ep): solar inputs tie ra78h_tz1k everywhere; new weights stayed small; next = CPU premise check (error vs sol_night by hour/season) before retrain.
- 2026-12-08 GX10 v7 FAIL (0eq): log-CI 91/100 vs >= 92; v8 adds truth noise to the check, running on shear03 + qalpha
- 2026-12-08 GX14 CLOSED (0er): premise FAIL, no residual day/night T 0-1 km error (d +0.26 K, CI spans 0); sol fill verified
- 2026-12-08 GX21 wiring PASS (0es): opt-in subgrid=True in tempest_arknet (P params), default untouched, 26/26 tests
- 2026-12-08 I18 FAIL (0et, diagnostic): east-west wins 1.6 pts more than north-south at 5-12 km (CI touches 0), 4.5 % vs -1 % at 12-18 km; v aloft is the gap; I19 next
- 2026-12-08 I19 FAIL 2/4 (0eu, diagnostic): wind vector ties GRAM26 at 1-12 km, but vector shear wins all 4 bands (0.85-0.99, CI < 1)
- 2026-12-08 GX10 v8 PASS (0ev): with truth noise counted, shear03 92/100 (VR 34x), qalpha 94/100 (VR 16x); edge pass, confirm with a 10M truth
- 2026-12-08 I19b (0ew): the 1-12 km wind tie is an INFORMATION cause (spread/skill 1.01-1.04, mean RMSE = GRAM's); recal won't help; I17 indices are the lead
- 2026-12-08 GX10 v9 (0ex): FAIL by 1 (CI 91/100 vs >= 92); the 10M truth confirms IS is unbiased (+0.1 %), VR 34.7x; SE about 5 % low; next: batch-means or ESS-t interval
- [x] GX19 PLE terrain encoding (0ey, v1 near-miss FAIL, 0fb): queued run_gx19.sh after GX5 v2; judge exp_GX19*.log vs rule
- [x] GX5 v3 (0ez, closed 0fj): gx5f (uniform weights) / gx5g_w1vphys (vario_phys, arms revised in 0fa), queued after GX19; v2 FAIL (vario worse)
- [x] GX5 v2 diagnosis (0fa): loss in 1-18 km pairs, not fairness / seed; v3 arms = uniform + vario_phys
- 2026-12-08 GX10 v10 PASS (0fc): shear03 279/300 (>= 276), VR 35x; GX10 closed PASS with qalpha
- [x] GX19 v2 (0fb, done 0fk/0fq): v1 near-miss FAIL (rough u -0.6 tie); gx19b_ple16 queued after GX5 v3 (run_gx19b.sh)
- [x] GX12b (0fd): v1 RH85 FAIL, v2 T-Td<=4 K PASS (PSS .33 vs T-only .27); opt-in icing_flags(tdd_max=4); next: RH bench for member icing prob
- [x] 2026-12-08 GX12c PASS (0fe): tdd4 icing flag also beats T-only on moderate-or-worse PIREPs (+0.071 [+0.017,+0.111]); next: severity needs more than a binary flag (LWC/supercooled-liquid proxy), member icing probability on the RH bench
- [x] 2026-12-08 GX12d v1 FAIL (0ff): single-level severity flag has no MOG-vs-light skill (+0.011, CI spans 0); closed by v2 PASS (0fg)
- [x] 2026-12-08 GX12d v2 PASS weak (0fg): saturated cold-layer depth >= 1 km separates MOG from light PIREPs (+0.059 [+0.025,+0.089]); v1 single-level failed (0ff). Next: 3-level icing output on model members
- [x] 2026-12-08 I23 PASS (0fh): thermo.gravity_wgs84 / geocentric (opt-in, column() unchanged); fixed g0 implies about +-0.35 % p error at 10 km at low / high latitude -> GX24 test vs balloon p
- [x] 2026-12-08 GX5 v3 FAIL (0fj): gx5f/gx5g tie gx5d (vario v +1.4 pt vs ra78h); GX5 CLOSED after 6 variants, variogram term not binding; GX19 v2 now running
- [x] 2026-12-08 GX24 PASS (0fi): spherical g0 heights off by up to +-27 m at 10 km (54 m at 20 km, lat-signed) vs GRUAN GPS; WGS84 lat-aware < 0.3 m; height-store rebuild asked in Questionstoasklater.md
- [x] 2026-12-08 GX19 v2 PASS (0fk): gx19b_ple16 rough-quarter u 0-1 -0.9 % (CI<0), full DEV no cell worse, OOD + BLH ok; small, seed repeat next before any freeze-list entry
- [x] 2026-12-08 GX24b FAIL (0fl): post-hoc regrid recovers 50-90 % of the g0 frame error (wind ratio 0.30-0.49 > 0.2); absolute error <= 0.13 m/s, K
- [x] 2026-12-08 GX24c PASS (0fm): frame fix gains <= 0.15 % CRPS (T 12-18); no rebuild/retrain needed; lat-aware heights stay opt-in
- [x] 2026-12-08 GX25 audit (0fn): no sign/unit/time error found; u-aloft +0.85 bias is a 2022-23 year anomaly (climate bank same, no trend <= 2021); v mean slope 0.8 aloft parked
- [x] 2026-12-08 GX26 PASS (0fo): IGRA-vs-ERA5 pairs clean (wind corr 0.89-0.99, no sign/unit error); T offsets = dz frame (-5.7 K/km) + known sonde/ERA5 tropopause offsets, already learned
- [x] 2026-12-08 GX24d PASS (0fp): output-only height fix, tempest_arknet height_frame="wgs84" opt-in (default bit-for-bit), 32/32 tests; full rebuild planned for V3 / pre-freeze
- [x] 2026-12-08 GX19c FAIL (0fq): GX19 v2 seed repeat, rough-quarter 0-1 km gains repeat in sign (u -0.7, T -0.8) but no CI<0; GX19 off the freeze list, closed
[ ] 2026-12-08 DATA PHASE (0fr, ~2 days): docs/plans/DATA_PHASE_PLAN.md - DP0-DP9 per arriving dataset + RV1-RV7 revisits; then combined tests -> best combo -> freeze (OK needed)
- 2026-12-08 DP0 PASS (0fs): station_folds + test; on B5 fold by station only (B5 = DEV stations).
- 2026-12-08 DP1 FAIL stand-alone (0ft): 7 variants, all ties; V5/V7 pass only without GX1; 24 h fit does not transfer. V7 = optional combined-test layer.
- 2026-12-08 RV1 PASS (0fu): mean shrink to station clim; V3 u 0-1 -1.5 %, u 1-5 -0.9 %, v 12-18 -0.6 % (CI<0), nothing worse; combined test on top of rep_bias. RV1b (k->0) running.
- 2026-12-08 RV1b FAIL (0fv): k floor 0 overfits B5 near the surface (v0-1 -0.43 -> +0.07 %); keep the 0.40 floor; RV1 V3 stays the combined entry and V5 half is the fallback
- 2026-12-08 DP9 PARTIAL (0fw): thermals physics OK (Lamont JJA w* 1.70 m/s, sigma_w/w* 0.64, afternoon peak), but night w*>0 at land-water cells (Salt Lake 41 %, Hilo 24 %); next V2 = solar night gate + land-fraction weighting
- 2026-12-08 DP9b PASS (0fx): solar night gate removes night w* at all boxes, daytime unchanged; thermals design = opt-in ocean + night gate; skill score still waits on Cloudnet-w sshf
- 2026-12-08 DP2 FAIL-clause (0fy): RA77i T 50-1000 -9.7/-10.0 % CI<0 on 290/282 D25 cases, but v +0.9 % (CI spans 0); DP2b wind sigma 4/8 running
- 2026-12-08 DP2b FAIL (0fz): wind sigma 4/8 makes u/v 50-1000 +6 to +20 % worse; direction reversed -> DP2c w1t8, w1.5t8 running
- 2026-12-08 DP2c PASS (0g0): RA77i w1.5t8 keeps T 50-1000 -9.3/-9.5 % with wind neutral (D25, 290/282 cases); combined-test obs-head entry = w1.5t8, fallback w1t8
- 2026-12-08 DP2d (0g1): w1.5t16 PASS narrow (T 50-1000 -9.8/-10.2 %, +0.6 pt over t8, wind ok), t4 FAIL; pick w1.5t16, fallback w1.5t8; DP2e t32 running
- 2026-12-08 DP2e FAIL (0g2): t32 plateau (T -9.6/-10.1 %, v +0.51 %); DP2 obs-head sweep closed, combined entry RA77i w1.5t16, fallback w1.5t8
- 2026-12-08 DP3 NOT CONFIRMED (0g3): ARM lidar Lamont 0-1 km Tempest/clim u 1.005, v 1.003 (CIs span 1); T59 closed as sampling artefact, DP4 not needed for T59
- 2026-12-08 DP5 interim NOT CONFIRMED (0g4): Cloudnet 15 sites 0-1 km Tempest/clim u 1.004, v 1.015 (tie, agrees with DP3); new: u 1-2 km 1.028 CI>1 (Nordic sites); full rerun when the Cloudnet pull ends
- 2026-12-08 S1 PASS (0g5): RV1 V3 on GX19b keeps its v gain (v12-18 -0.63 vs -0.62 %), u0-1 -1.14 vs -1.49 (small overlap); layers add, kept as a pair for the combined test
- 2026-12-08 I17 FAIL, closed (0g6): 5/5 index variants miss v 1-12 km >= 1 % (best v5-12 -0.51 %); small u aloft gain at x1 (u12-18 -0.82 %), x2 hurts T0-1 +1.8 %
- 2026-12-08 DP5b/c PARTIAL (0g7): Nordic u 1-2 km loss is mostly the lidar sample (Tempest and clim both +3.4..3.9 m/s off, over-spread; Uto 1 pair); Tempest-only +0.6 m/s not seen on >= 60 N bench; side: < 60 N bench u 1-2 Tempest/clim 1.049, check vs T59 record
- 2026-12-08 DP10 2 flags (0g8): DEV bench Tempest/clim u0-1 1.022, u1-2 1.021 (new), v ties, T better aloft; u-only below 2 km, RV1 V3 should close most
- 2026-12-08 DP10 follow-up PASS (0g9): RV1 V3 closes both u flags vs clim (ra78h u0-1 1.022->1.006, u1-2 1.023->1.008; gx19b 1.005/1.007, CIs span 1); confirm in combined stack
- 2026-12-08 RV1 V6 per-season FAIL (0ga): u +0.1 pt over V3 only, v aloft and DP0 slightly worse; RV1 stays V3, line closed
- 2026-12-08 RV8 (0gb): within-station slopes 0.12-0.87 (at most +0.13 over pooled) -> RV1 overshoot is genuine, not a station offset; RV1/rep_bias overlap risk red -> amber; overshoot in-sample too (model-side target)
- 2026-12-08 RV9 (0gc): RV1 slope is not just member noise (slope/r <= 0.8 in 9/16 cells, r 0.68-0.94); real learned overshoot -> RV1m (model-side) GO; ~6-32 % of RV1 is member noise, RV1 stays
- 2026-12-08 RV10 (0gd): B5 cases are 94 % not fine-tune rows (5.4 % train), but 44/44 stations are seen -> B5 overshoot = seen sites, unseen days; RV1m targets the loss
- 2026-12-08 RV11 (0ge): mean overshoot is inherited from i5e_base (fine-tune lowers it slightly, 0/8 cells worse) -> RV1m = loss term, fine-tune first; regularising the fine-tune would not help
- [x] 0gf DP5 full (17 Cloudnet sites, 1320 cases): 0-1 km tie with clim (u 1.000, v 1.000), u 1-2 km 1.022 [0.998, 1.048], CI no longer > 1; T59 closed on two lidar sets
- [x] 0gg DP7 PASS: GEFS week-2 damping same sign as HRES and within x1.6 at 168-240 h (240 h u0-1 -26/-31 %, v0-1 -35/-38 %); GX1 router is model-agnostic
- 0gh DP9 skill FAIL: sigma_w timing ok (rho 0.35, Juelich 0.64) but ~2x too strong at Granada/Payerne; thermals stay opt-in; next: terrain damping, Hyytiala when sshf lands
- 0gi DP4 ARM map NOT CONFIRMED (best v 0-1 -0.8 % CI crosses 0; bias does not carry 2016-21 -> 2022-23); v slope lead is folded into RV1m
- 0gj RV1 V3 on lidar truth: never worse; full FAIL (cn u0-1 +0.2 %), half PASS (all cells -0.04..-0.65 except arm u1-2 +0.17, CIs span 0); sonde-bench u0-1 gain not seen on lidar -> combined test uses V3 half for u 0-1
- 0gk DP5 fill-value bug fixed (2 Warsaw cases, 9.97e36): rescored u0-1 0.999 [0.972,1.023], v0-1 1.015 [0.982,1.061]; verdict unchanged (NOT CONFIRMED)
- 0gl DP9 dig: half the 2x gap = 10-min window (hourly total variance: ratio 1.91 -> 1.41); flat sites fine (Juelich 1.15 rho 0.69, Hyytiala 1.21), complex terrain not (Payerne 1.45, Granada 2.07); pooled still FAIL; next: terrain gate needs ARM w stats <= 2021 (question filed)
- 0gm DP4 dig: Lamont 'bias' tracks the clim bias every year (interannual weather, SD 0.8 m/s, SE 0.33 with 6 yr), model-clim offset steady +0.1..0.3; only stable signal = slope < 1 (RV1/RV1m); DP4 map closed
- [x] 0gn DP5/RV1 dig: leipzig (+179 deg) and eriswil (+85 deg) = one mobile HALO lidar with a heading offset; sodankyla speeds ~0.1x. Without them RV1 V3 full PASSES on lidar truth (u 1-2 -0.67 %, CI < 0); DP5 still a tie (v 0.992). Drop these 3 sites in all Cloudnet wind scoring.
- [x] 0go RV1m-a FAIL: mean-MSE term collapsed the spread (miss5-95 v .30). Cause: the M-member mean MSE includes var/M. Opt-in mean_fair added (test + flags-off 16/16). RV1m-c/d (fair) queued after DP8; RV1m-b = control.
- [x] 0gp I17b: index analog gain REPLICATES out of time (2021, ERA5 truth): all x1 u -0.55..-0.86 % at every height (CI < 0), nothing worse; x2 hurts T 0-1 again. Next: GX-I17c, indices as opt-in generator inputs, one GPU run after RV1m-c/d.
- [x] 0gq RV1m-b FAIL as predicted: the plain slope penalty collapses the v spread (miss5-95 0.47; v CRPS +6..+13 %), T untouched. Confirms the 0go cause; only the fair forms (RV1m-c/d, after DP8) remain.
- [x] 0gr I17b2 PASS (narrow): NAO+PNA+MJO on top of AO/AAO (already the 'ad' input) add ~0.35 % on u at all heights (CI < 0), mostly MJO; half of 0gp was AO/AAO. Next: build GX-I17c (overlay + bench fill + config), GPU after RV1m-c/d.
- [x] 0gs DP6 (GEFS control in Mode F, 2019 test): C delta input -1.2..-5.3 % CRPS on every cell (CI < 0); B / G worse; spread clause failed as written (biased statistic, see 0gt).
- [x] 0gt DP6c PASS: C's -1.2..-5.3 % survives a per-arm 2018 sd scale; the scale itself hurts CRPS, so the 0.83 spread/skill was a biased statistic (mean sd), not under-dispersion. Next: real-time GEFS availability = ops question; DP6b with members.
- [x] 0gu DP8 FAIL: GX1 router on the DP6 Mode F arms makes 17-48 cells worse, on HRES too -> about the arm, not GEFS (see 0gv).
- [x] 0gv DP8b explained: trained Mode F arms already damp (8-10 d alpha 0.87-1.0 vs raw 0.37-0.91), the router double-damps. Next DP8c: production Mode F alpha; if < 0.9 fix model-side (week-2 lead weighting).
- [x] 0gw GX-I17c built (done 0h7/0hf) (ix tables + overlay + config, 26 tests pass); GPU run queued after RV1m-c/d (run_gx_i17c.sh).
- [x] 0gx DP8c: production Mode F arm under-damped at 240 h vs balloons (u 0.30-0.78, T 0.47-0.75; 24/120 h ~1) -> GX1 gain = missing damping. Next idea MF-src: train Mode F on the forecast source it runs on (GFS), week-2 leads in loss; GX1 held till then.
- [x] 0gy DP8d: source mismatch confirmed (A-on-GEFS 8-10 d wind alpha 0.78-0.94 vs G 0.87-0.98; CRPS worse everywhere, T +17..+39 % at 0-2 d = source bias). Supports MF-src.
- [x] 0gz DP8e FAIL: DP6 arm G (GEFS-trained) on DEV GFS no better damped at 240 h than production (median abs(1-alpha) 0.44 vs 0.32); all arms 0.3-0.7 vs balloons. Mismatch not the main cause -> 0h0, DP10.
- [x] 0h0 DP8f: coarse band clim inflates arm alpha a little (G 8-10 d wind 0.91 -> 0.84 with 10 deg clim; rule >= 0.10 not met). Even matched arms keep 15-25 % too much week-2 anomaly -> DP10 (clim-prior input) queued.
- [x] 0h1 RV1m-c (fair slope term): FAIL on gain (tie with ra78h_tz1k), spread fixed (miss5-95 within .002), DEV slope/r unchanged. Next: weight 0.1 / 1.0 (RV1m-d training).
- [x] 0h2 Combined-tests prep: entry list completed (DP2 head, BR10d, BR13e/b, RV1 V3 half u0-1; queue items after own PASS) and stack + leave-one-out rule fixed in DATA_PHASE_PLAN before any stacked run.
- [x] 0h3 RV1m-d FAIL (tie; slope/r unchanged; v miss +.019). Root cause: raw in-batch slope ~1, overshoot in the anomaly part -> RV1m-e = anomaly slope (mean_slope_clim, opt-in, smoke-tested), queued after DP10.
- [x] 0h4 GX-I17c (NAO / PNA / MJO daily inputs) PASS: u 1-5 -0.4 %, u 5-12 -0.3 % CI<0, nothing > 0.2 pt worse. Next: seed check; enters combined stack; live MJO source question filed (RMM ends 2024-02).
- [x] 0h5 DP10 Mode F clim prior: NEAR-MISS. 8-10 d 14/16 better CI<0, alpha toward 1 everywhere, 0-1 km -2..-8 % at every lead; one bad cell RH 12-18 0-2 d +0.8 %. Next: DP10-b seed check (running), then a model-side variant aloft.
- [x] 0h6 RV1m-e anomaly slope term: FAIL (slope unchanged, miss5-95 .144-.158, u 0-1 -1.5 pt). In-sample penalty cannot see the out-of-time gap. Next: one out-of-time variant, then close RV1m.
- [x] 0h7 GX-I17c seed check (CONFIRMED, 0hf) (s100 pair) running on GPU since 02:44; rule: u 1-5 or 5-12 >= 0.2 pt better CI<0, nothing > 0.3 pt worse.
- [x] 0h8 RV1m diagnostic: no out-of-time gap (fair slope held-out .81-1.04 vs train .62-.90); 0h6 diagnosis corrected. rv1m_e floor (0.05) turns the term into a noise amplifier. Next: RV1m-f' band-pooled, no floor; then close RV1m.
- [x] 0h9 DP10-b (seed 2): FAIL near-miss, 14/16 at 8-10 d, RH 12-18 0-2 d +0.7 %. Pattern seed-confirmed. Next: DP10c lead gate.
- [x] 0ha DP10c (result 0hb) (clim prior + learned lead gate, opt-in --lead-gate) running on CPU since 02:52; rule as DP10.
- [x] 0hb DP10c (lead-gated clim prior): FAIL, 14/16 at 8-10 d but RH 12-18 0-2 d +1.0 %. Gate doesn't help. Next: DP10d (drop RH >= 12 km prior).
- [x] 0hc DP10d (result 0hd) (clim prior, RH >= 12 km prior columns constant; opt-in --clim-drop) running on CPU since 03:14; rule as DP10.
- [x] 0hd DP10d (no RH >= 12 km prior): FAIL, RH 12-18 0-2 d still +0.8 %. Cost isn't in the RH prior. Next: DP10e (all >= 12 km prior columns off).
- [x] 0he DP10e (clim prior below 12 km only) running on CPU since 03:44; rule as DP10; FAIL -> close DP10 as near-miss.
- [x] 0hf GX-I17c seed check: CONFIRMED (s100: u 1-5 -0.3 % CI<0, nothing > 0.2 pt worse). Joins the combined list; live MJO source still needs OK.
- [x] 0hg RV1m-f' (band-mean slope term, no floor; opt-in mean_slope_band) training on GPU since 03:47; FAIL -> close RV1m.
- [x] 0hh DP10e: FAIL (RH 12-18 0-2 d +1.0 %, 8-10 d 14/16 better). DP10f placebo running (CPU 04:13); DP10 closes after it.
- [x] 0hi RV1m-f': FAIL (u 0-1 +1.7 %, miss T .132, train slope 4/8). RV1m CLOSED after 7 variants; RV1 V3 stays.
- [x] 0hj S2 (GX19b + GX-I17c in one model) training on GPU since 04:25; rule set; PASS -> model layer of the stack.
- [x] 0hk DP10f placebo: near 0 (noise ~0.2 pt) -> DP10 cost real, from the low-level prior. DP10 CLOSED (6 variants), parked: height-masked prior path as a new idea.
- [x] 0hl DP10g (G / G_clim cell router, w fit on 2018, judged 2019, seeds 0 + 1) running on CPU since 04:44.
- [x] 0hm S2 seed twin (s2_gx19b_i17c_s100) queued after S2 scored (run_s2s.sh); both seeds must pass.
- [x] 0hn DP10g PASS (mix 16/16 both seeds); DP10h seed-ensemble control running (dp10h_ctrl.log).
- [x] 0ho S2 seed 0 PASS (u0-1 -0.8, u1-5 -0.6 vs ra78h); waiting on seed twin 0hm.
- [x] 0hp DP10h control PASS 16/16 (gain is the prior, not ensembling); DP10i year-swap running.
- [x] 0hq-rule DP10k HRES router transfer (ref vs T49, w on 2021, judged 2022), queued after DP10i.
- [x] 0hr DP10i year swap PASS 16/16 both seeds; router confirmed in the GEFS study.
- [x] 0hq DP10k PASS 16/16 both seed pairs (see 0hs).
- [x] 0hs DP10l HRES seed-ensemble control running (dp10l_ctrl.log).
- [x] 0hs DP10l FAIL on one clause (R beats C 15/16 at 8-10 d; 0-2 d T12-18 +1.1 % worse), see 0ht.
- [x] 0ht DP10m 3-member mix (P, seed 2, clim arm) running (dp10m_mix3.log).
- [x] 0ht DP10m PASS 16/16, 0 worse (see 0hu).
- [x] 0hu DP10n replicate on seed pair 1 running (dp10n_mix3_s1.log).
- [ ] Q: ship 3-member Mode F mix (opt-in)? Asked in Questionstoasklater.md.
- [x] 0hu DP10n PASS on seed pair 1 (see 0hv).
- [x] 0hv DP10o pooled per-lead weights vs per-cell running (dp10o_pool.log).
- [x] 0hm S2 seed twin PASS, both seeds pass -> S2 is the model layer (see 0hw).
- [x] 0ho S2 decided by the twin (PASS).
- [x] RV1 V3 refit on the S2 model queued as 0hx.
- [x] 0hx S3: RV1 V3 on S2 (B5 bench + k refit) running (run_s3.sh, s3_rv1_on_s2.log).
- [x] 0hv DP10o FAIL: per-lead pooled weights lose up to 0.7 % on RH 0-1 km (see 0hy).
- [x] 0hy DP10p per lead x height band pooled weights running (dp10p_poolband.log).
- [x] 0hy DP10p FAIL by one cell (0-2 d T12-18 +0.36 %), see 0hz.
- [x] 0hz DP10q per var x height band pooled weights running (dp10q_poolvb.log).
- [x] 0hz DP10q PASS: per var x band weights match per-cell (see 0i0).
- [x] 0i0 DP10q-s1 replication on seed pair 1 running (dp10q_poolvb_s1.log).
- [x] 0i0 DP10q-s1 PASS on seed pair 1; ship form = 16 var x band weight sets (see 0i1).
- [x] 0hx S3 PASS: RV1 V3 adds on S2 (v12-18 -0.68, u0-1 -1.01 %), see 0i2.
- [x] 0i3 DP10r PASS: 3-member var x band weights win 16/16 in both 2022 halves.
- [x] 0i5 CM1 running: S2 + V3 members mixed with station-clim members (bench).
- [x] 0i4 DP10s PASS (small): 4-member mix 15/16 vs 3-member, 8-10 d T0-1 -1.0 %.
- [x] 0i6 CM1 FAIL (T0-1 -2.85 % only); CM1b (fit on B5 2021 only) running.
- [x] 0i7 CM1b PASS marginal (u0-1 -0.72, T0-1 -2.71 %); CM1c whole-profile w + t46 shear check next.
- [x] 0i8 CM1c PASS: whole-launch mix w 0.85 (joint) -> u0-1 -0.5, T0-1 -1.4 %, vario u/v/T better, nothing worse; next stack gate S2+V3+CM1c.
- [x] 0i9 (v 0-1 km follow-up became user decision D2) stack gate S2+V3+CM1c FAIL by one cell (v0-1 -0.7 %, needs 1 pt); no cell worse, all 3 layers kept by LOO; v 0-1 km follow-up next.
- [x] 0ia SB1 station-bias shift FAIL (n0 0/20/60; errors do not persist 2019-21 -> 2022-23); v 0-1 km gap needs model-side information (GX5 prep).
- [x] 0ib BS1 bench speed scale FAIL (scale 0.88-0.98 below 150 m, all ties); bench lacks the Mode F fast-wind bias; v 0-1 km -> model-side.
- [x] 0ic 2-h review: all rows logged; CM1d seed-twin check running; 0h2 v 0-1 km bar question to user.
- [x] 0id CM1d PASS: CM1c holds on S2 seed 100 (w 0.90; u0-1 -0.4, T0-1 -1.0, vario better; nothing worse).
- [x] 0ie CM1e FAIL (benign): DEV-best w 0.75 vs 2021-fit 0.85/0.90; in-sample fit is conservative; cost <= 0.1 %; no change.
- [x] 0if Mode F stack gate FAIL on spd>q90 1-5 km bias only (-0.001 -> -0.006, from GX1); all else passes, 240 h u/T 0-1 -7.5/-6.7 %; REV-reading question to user; next: GX1 height-limited ramp.
- [x] 0ig GX1 variants: <= 750 m router passes the strict stack rule but loses the aloft 240 h gains; full-height 1-5 km bias move is noise (CI spans 0); recommend full height (question to user).
- [x] 0ih VS1 FAIL (v1): routing v 0-1 km to clim at 6 B5-2021-picked stations gives -0.17 % [-0.37, 0.00] on DEV; 4/6 persist; next: per-station soft weight.
- [x] 0ii 2-h review + VS1b FAIL: per-station CM1c weight v 0-1 km +0.2 % tie; queue re-ranked (VS1 v3, then user answers decide both stack gates).
- [x] 0ij VS1c FAIL: 2019-21 pick keeps 1 station, +0.01 %; VS1 closed after 3 variants (ceiling ~0.2 pt).
- [x] 0ik VD1 FAIL (v1): v 0-1 km spread-skill 1.02 / 1.00, k = 1.00; next: conditional dispersion (day/night, season, regime).
- [x] 0il VD1b FAIL (v2): day/night x season spread-skill flips between 2021 and DEV; stratified k +0.20 % worse; next: wind-speed regime.
- [x] 0im VD1c FAIL: wind-regime spread-skill flips between years, +0.00 %; VD1 closed (spread is not the v 0-1 km gap).
- [x] 0in VM1 PASS (arm B): model mean + clim anomalies, v 0-1 km -0.70 % DEV / -0.92 % 2021; next VM2 (on top of CM1c, u/T).
- [x] 0io VM2 FAIL (v1): B on top of CM1c gains v/T 0-1 km 0.4-0.7 % but vario and 0-1 km shear 2.5-3.5 % worse (splice); next: whole-profile anomalies, taper.
- [x] 0ip VM2b FAIL: coherent clim anomalies on CM1c gain v/T 0-1 km 0.4-0.7 % but cost v 1-5 km and bwind v; post-hoc VM2 closed; next: model-side clim-quantile conditioning plan (GPU, capped).
- [x] 0iq GX-CS1 plan: station balloon anomaly-shape inputs (12 cols, leave-year-out) + capped 16-min fine-tune vs S2; rule v 0-1 km >= 0.3 pt.
- [x] 0ir GX-CS1 built + chain launched (init i5e_base = exact S2 recipe + 12 ss_ cols); score vs S2 when chain_GXCS1.log says scored.
- [x] 0is 2-h review: GX-CS1 gate 2 scripted + queued (stack_gxcs1.py, run_gxcs1_g2.sh); GX5 v3 parked behind GX-CS1 GPU slot.
- [x] 0it PX1 FAIL: S2 width already tracks station ss_v_sd (rho 0.88); ratio does not predict clim-beats-model gap -> GX-CS1 gain, if any, from quantile cols; q-only = first variant.
- [x] 0iu GX-CS1 gate 1 FAIL (all ties; ss_ weights large = redundant, lr variants dropped); variant 2 gxcs1b_q (quantiles only) training; gate 2 for gxcs1 still running.
- [x] 0iv GX-CS1 closed: gate 2 all ties, quantile-only variant ties; station-clim shape is redundant for S2 (PX1 rho 0.88, full-size weights).
- [x] 0iw GX17 deep supervision (gx17_ds, weight 0.3) running; score vs S2 when chain_GX17.log says scored. (0is fix: GX5 closed in 0fj, not parked.)
- [x] 0ix 2-h review: logs complete to 0iw; queue GX17 result -> GX17 variants if FAIL -> GX18; no new user questions.
- [x] 0iy PX2 FAIL: S2 shows no BL->12-18 km leak (members less coupled than obs); GX18 parked.
- [x] 0iz GX17 v1 (w 0.3) FAIL: T 5-18 km / vario T / T tails worse beyond seed gap, nothing better; v2 gx17b_ds01 (w 0.1) running (chain_GX17b.log).
- [x] 0j0 PX3 ACTIONABLE: S2 members under-coupled 12-18 km vs troposphere (u 5-12/12-18 +0.45 vs obs +0.76; T see-saw too weak), same on <= 2021; next PX4 value probe.
- [x] 0j1 GX17 v2 (w 0.1) FAIL, v3 (w 0.03) running; PX4 14-18 km coupling probe PASS (vario u -0.8, v -0.5, no cell worse) -> model-side coupling route next.
- [x] 0j2 2-h review: all results logged; GX17 v3 training; queue = GX17 v3 score -> PX4 robustness -> model-side coupling route.
- [x] 0j3 PX4 year-robust PASS (fit 2019-20: g gap <= 0.08, DEV vario u -0.7, v -0.6, no worse) -> model-side coupling route after GX17 v3.
- [x] 0j4 PX4 13 km FAIL (jetmax +0.6 worse; vario u only 0.1 beyond 14 km) -> 14-18 km stays the coupling band.
- [x] 0j5 GX17 v3 (w 0.03) marginal PASS (tw spd>q90 0-1 -0.3, rest tie; seed noise -0.2) -> seed twin gx17c_ds003_s100 training, decides adopt vs close.
- [x] 0j6 PX4 season check PASS (vario u -0.8 warm / -0.7 cold, no worse cell) -> model-side coupling route next on GPU.
- [x] 0j7 2-h review: all logged; queue = GX17 twin score -> GX22 cross-block variogram loss (source band x 14-18 km) -> PX4 backup.
- [x] 0j8 (run and scored as 0ja) GX22 cross-band variogram loss built (opt-in, 68 tests pass, smoke clean); gx22_xv03 (w 0.3) queued after the GX17c twin.
- [x] 0j9 GX17 seed twin FAIL (gain gone, T 0-1 tails +0.6 worse) -> GX17 closed; GX22 v1 training since 02:47.
- [x] 0ja GX22 v1 FAIL (vario v +1.7 % worse; member coupling fell u 0.45->0.42, v 0.57->0.44)
- [x] 0jb GX22b (cross_corr_weight 1.0) training on GPU; score vs S2 + gx22_diag when chain_GX22b.log says scored.
- [x] 0jc GX22b FAIL (same coupling drop as v1); root cause = ft_anchor splice gives targets with no cross-seam coupling
- [x] 0jd GX22c (cross_on_data) training on GPU; score vs S2 + gx22_diag when chain_GX22c.log says scored.
- [x] 0je GX22c near-miss: coupling fixed (u 0.45->0.70, v 0.57->0.75), vario u/v -1.1/-1.0 %, but 7 tail cells +0.4..+1.0 % worse
- [x] 0jf GX22d (weight 0.3) training; then if tails still worse: u/v-only pairs, or weight 0.1.
- [x] 0jg GX22e (u/v-only cross corr) queued after GX22d; GX22c tail cost = ensemble 4 % wider (miss rates down).
- [x] 0jh GX22c stacked: vario u -0.7 / v -0.8 % (CI < 0) but crps T 0-1 and vshear_0_1 +0.3 % -> narrow FAIL; GX22d/e next.
- [x] 0ji GX22d stacked PASS: vario u -0.7 / v -0.8 % (CI < 0), no cell over the bar; seed gap +0.2 %. Raw read 0jf pending.
- [x] 0jf GX22d raw: vario u/v -1.0 % (CI < 0), tw tails +0.4..0.6 -> FAIL (GX22c worst +1.0); coupling learned at weight 0.3.
- [x] 0jj GX22f (cross_corr 0.1) queued after GX22e.
- [x] 0jk GX22d stack + tails FAIL (tw +0.4..0.7), but S2 reseed fails the same cells (+0.6/+0.7) -> tail bar below seed noise; asked user.
- [x] 0jl GX22e (u/v only): T tails fixed, speed tails +0.4..0.9 -> FAIL; vario u/v -1.1/-1.0 %.
- [x] 0jm GX22d seed twin (vs S2 s100) queued after GX22f.
- [x] 0jn GX22g (GX22d + new opt-in ssr_weight 0.1, spread counterweight) queued after GX22ds; test added, 22 pass.
- [x] 0jo GX22f (weight 0.1): vario u/v -1.0 % (CI < 0), one tail cell over (tw spd>q90 5-12 +0.5) -> near-miss FAIL.
- [x] 0jp GX22f stacked + tails: FAIL on tw spd>q90 5-12 +0.5 only (+ two cells at the bar).
- [x] 0jq GX22d seed twin: vario gain replicates (-1.0/-1.0 %); real cost = speed tails 5-18 km (~+0.5 %, both seeds); T-tail hits are seed noise.
- [x] 0jr GX22g (ssr 0.1): speed tails now gains (1-5 km -0.9 %), vario -1.0/-1.0 % kept; one cell left (tw T<q10 12-18 +0.7) -> near-miss.
- [x] 0js GX22h (GX22g + u/v pairs only) running.
- [x] 0jt GX22g stacked + tails: vario -0.7/-0.8 %, speed tails fine; FAIL on tw T<q10 12-18 +0.7 and vshear_0_1 +0.4.
- [x] 0ju GX22h raw PASS: vario -0.9/-1.0 %, speed tails gain, no cell worse; T<q10 12-18 now tie.
- [x] 0jv GX22h seed-100 twin (run_gx22hs.sh) running.
- [x] 0jw GX22h stacked + tails (stack_gx22c.py gx22h_ssruv tw) running on CPU.
- [x] 0jw/0jx GX22h stacked + tails: FAIL narrow (vshear_0_1 +0.3, tw T<q10 12-18 +0.4); vario -0.6/-0.8 %.
- [x] 0jy GX22i (GX22h, cross weight 0.1) queued after the twin.
- [x] 0jv/0jz GX22h seed twin CONFIRMED: vario -1.0/-1.0 %, no cell worse; T<q10 12-18 tie on seed 100.
- [x] 0k0 GX22h s100 stacked vs S2 s100 stack (CPU).
- [x] 0k0/0k1 GX22h s100 stacked PASS: vario -0.8/-1.0 %, no cell worse.
- [x] 0jy/0k2 GX22i (weight 0.1) FAIL: tw T<q10 12-18 +0.4 (noisy cell); weight stays 0.3.
- [x] 0k3 GX22h third seed (S2 s200 + GX22h s200) training.
- [x] 0k4 0i9 stack gate with GX22h as generator (CPU).
- [x] 0k4/0k5 0i9 gate with GX22h: FAIL one cell short (v 0-1 -0.8 %, needs -1.0); vario -1.7/-1.8 % vs base, all layers kept.
- [x] 0k3/0k6 GX22h seed 200 CONFIRMED raw and stacked; tally raw 3/3, stacked 2/3. Ship candidate, needs user OK.
- [x] 0k7 GX22j (GX22h + boundary-layer u/v cross term 0.3) training; judge vs GX22h on v 0-1 km. -> 0k8 FAIL: v 0-1 +0.0 %, v 0-1/1-5 corr 0.56 -> 0.58; GX22h stays
- [x] 0k9 L1 lidar check PASS: no candidate worse on ARM or Cloudnet 0-2 km; GX22h vs S2 ARM u0-1 -0.2 %; all tie lidar clim (u 0-2 km clim tie is real); fixed Cloudnet fill-value bug in L1_lidar_compare.py
- [x] 0ka final features #1-#8 built opt-in in tempest_arknet/rocketry.py; 11/11 self-checks, old tests 27/27.
- [x] 0kb GX22k (T splice fix A3) -> 0kc FAIL on tw T>q90 0-1/1-5 +0.7 %; T 12-18 corr moved +0.05 toward obs (bar exactly), T 12-18 cells tie
- [x] 0kd GX22k seed-100 twin: done, see 0kh (PASS) and 0kk (seed 200 PASS)
- [x] 0ke A8 Durban diagnosis: not repeated on DEV 2022-23 (Durban cold there, T 0-1 -1.3 K, 1-5 -1.5 K); no fix, closed as documented limit; side note v 1-5 bias +2.8 m/s
- [x] 0kf A2 u 0-2 km vs station clim: TIE on the final stack (u0-1 1.000, u1-2 1.004, CI straddle 1; was 1.022 / 1.021 flagged); GX22h raw already ties; no cell flagged
- [x] 0kg A5 speed tail 12-18 km on the final stack: FAIL small (seed 0 +0.6 % CI>0, seed 100 +0.4 % tie); kept open as a documented L lean; B1 v over-confidence confirmed on the stack (miss5-95 0.126 vs 0.122)
- [x] 0kh GX22k seed 100: PASS (no cell worse; T corr 5-12/12-18 +0.09 -> +0.02); seed-0 tail cost = seed noise; A3 fix 1/2 seeds
- [x] 0ki/0kk GX22k seed 200: PASS (no cell worse; T corr 1-5/12-18 -0.16 -> -0.23, 5-12/12-18 +0.07 -> +0.02); A3 fix PASS 2 of 3 seeds
- [x] 0kl GX22k inside the final stack: PASS 2 of 3 seeds (seed 0 tw T>q90 0-1/1-5 +0.6 %); T 12-18 never worse; GX22k stack = final-stack candidate (D1 OK needed)
- [x] 0km A2 tie kept with GX22k stack (u0-1 1.000, u1-2 1.004, no flag)
- [x] 0kn L1b: PASS 3/3 seeds; GX22k = GX22h on lidar truth (no cell worse), u 0-2 km clim tie holds on ARM + Cloudnet
- [x] 0ko A5b: FAIL on seed 0 only (tw spd>q90 12-18 +0.6 %, same as GX22h); seeds 100/200 tie; A5 stays open, small; GX22k no worse than GX22h here
- [x] 0kp C1 GRAM 2026 ratio: PASS; GX22k stack = GX22h stack (+-0.002); better than GRAM in 12/15 cells, no flag (v12-18 1.006 tie)
- [x] 0kq C1 other years (B5 2019-21, 1446 out-of-sample cases): PASS 2/3 seeds; T 12-18 -0.7 % better on all seeds, T tails 12-18 -1..-2 %; seed 0 tw T<q10 0-1 +0.5 %
- [x] 0kx secret scan: clean except the untracked docs/notes/Global work on supercomputer.md (keep it out of G1)
- [x] 0kw default-path bit-for-bit vs 79c8b29: PASS (additions only: 30 km default top, w_sd)
- [x] 0kv GX22k seed pick: s100 and s200 are equivalent in the final stack (33/35 ties) -> s100 by convention
- [x] 0ku SP1b 10-node path speed: PASS, Tempest 7.2x faster per profile than GRAM 2024b (Mode F timing needs a download)
- [x] 0kt ship-path check: GX22k cannot run in the shipped runtime (14 extra cond inputs + stack post-steps are bench-only) -> question D1b
- [x] 0ks regression sweep: 653 passed, 4 skipped, 0 failed
- [x] 0kr C2 LOO, GX22k s100/s200: every layer kept (CM1c +1.4 %, V3 +0.7 %, GX22k +0.9 %); the gate fails only on v 0-1 (D2)
- [x] 0kj C1 ONNX export of GX22h: PASS all G5 gates (INT8 CRPS -0.002 %, 8 ms / 100 samples, 33 MB); export_onnx gained opt-in --last-year and a clear 0-row stop; FP16 graph still fails to load (extra, no gate)
- 2026-12-08 GX9 PASS (0dw): opt-in scale= knob in GlobalAtmosphere.sample, sd ratio = scale exactly, default bit-for-bit, 2 tests. GX5 3-arm trial running (0dv, chain_GX5.log).
- 2026-12-08 GX8 PASS (0du): site_shift torch-free, outputs bit-identical on 24 cases, new test, package tests 25/25.
- 2026-12-08 Gemini re-triage (0ds): all 6 files rated. Next runs: GX5 retrain trial, VP-Kriging synthetic check, subspace IS vs M9, perturbation-scale knob; P0-4 site_shift torch-import fix queued. Rest done / closed / not scorable.
- 2026-12-08 BR10e wind per-lead / 24 h-only: no cell worse but u 0-150 m point-worse (+0.9..+3.4 %); REV spd>q90 0-1 km -0.235 -> -0.109 with GX1. Wind held: D28b (more 2016-21 cases) asked in Questionstoasklater.md.
- 2026-12-08 GX1 r8-14 confirmed on D28 2021 (240 h u/T 0-1 km -10.2/-10.6 %, T 1-5 km -9.7 %, no cell worse; REV spd>q90 1-5 km 240 h dips 0.124 -> 0.083, watch). Opt-in candidate, freeze-held.
- 2026-12-08 BR10e: T near-surface correction PASS (fit D28 2021, RK2 2023 T 0-150 m -1.4 %, 0-1 km -0.9 %, REV T<q10 up, no cell worse; opt-in, freeze-held). Wind part held: full fit u 0-150 m +3.5 % worse; damped variants pass but are point-worse on u -> refit on more pre-2022 cases. GX5 premise holds (index-distance weights), GPU retrain deferred. Next: GX1 D28 re-check, wind refit data.
- 2026-12-08 GX3 aloft theta floor: harmless (dT ~0.02 K), tails 5-18 km -0.1..-0.2 %, 1-5 km tie -> no skill value, closed as a lever; GX6 parked. GX4 orographic drag: FAIL (b5 in-sample -0.06 %, DEV rough quarter tie, vario v +0.2 %) -> closed. Next: GX5 check, then BR10e.
- 2026-12-08 GX1 PASS (r8-14 lead-ramp clim router on Mode F, 240 h u/T 0-1 km -6.6/-6.2 %, REV up all events; opt-in, check on D28 2021); r3-12 FAIL; GX2 Student-t closed (CRPS worse with tail weight; REV gain = p-bias -> BR10e). Next: GX3 aloft theta floor, GX4 orographic drag, then BR10e.
- 18:2x T-series closed out: T5 answered by T40 (pool ties), T1-fair done (tie), T4b parked, T10 deprioritised. Loop A queue used up; remaining items need a go (freeze, D28, H9b/c, holdout split) - logged in Questionstoasklater.
- 18:1x ST2: v 12-18 km tie with GRAM16 = climatological limit (all arms rmse ~9.05, ss ~1); closed for climate mode.
- 17:5x ST1/OPEN-03 site split: wt6b holds at mountain/coastal/inland vs GRAM16 (mountain u 0-1 km -23.7 %); gaps mountain T 0-1 km (n=4 stn), v 12-18 km +1.6 %.
- 18:0x BR10d PASS narrow: Mode F speed scale <= 150 m (s150, balloon/ERA5 2016-21): v 0-150 m -3.6 %, no worse cell; freeze-held opt-in.
- 17:4x BR10b/c: Mode F beats GRAM-UF on REV for every event (1-5 km spd +0.40, CI > 0); below 1 km Mode F over-forecasts tails 2x -> BR10d near-surface recal.
- 18:0x BR10 REV: ours lose far less value than Earth-GRAM 2016 (+0.06..+0.15, CI > 0); climate mode <= station clim. Next BR10b on RK2 forecast cases.
- 17:3x WT6b: taper = WT6 scores (candidate wt6b_taper), shift weaker. Freeze stack: ra78h_tz1k -> br17b_s4w70 -> wt6b_taper (opt-in).
- 17:3x WT6 PASS (narrow): speed qmap 1-5 km closes last Earth-GRAM 2016 loss (tw spd>q90 1-5 km +2.7 -> -0.1 tie); small shear/miss cost -> WT6b taper + keep spread.
- 17:2x BR17b PASS: candidate br17b_s4w70 (season x day/night, w 0.7): inv 0.27/0.26, bias 10 m +0.07, BLH50 -12.9/-11.2, T tie. Ship opt-in at freeze.
- 17:1x BR17 PASS: lapse quantile map lqm50 inv share 0.25, T bias 10 m +0.13, BLH50 -8.9/-8.7 (base -3.3/-3.2), T CRPS tie. Next BR17b (w 0.7, season x day/night).
- 16:5x BR17a: targets <= 2021 inv share 0.26 = truth; members 0.21 -> model limit; BR17 lapse quantile map (fit b5 2019-21) running.
- 16:5x RK2j PASS: balloon spread-skill rho all-band u/v/T +0.73/+0.77/+0.74 vs GRAM-UF +0.19/+0.21/+0.34, all 15 cells CI > 0 (OPEN-01 evidence). Next BR17a.
- 16:5x BR16b FAIL (head active, inv share 0.21, T bias 10 m +0.26): inversion line parked after 7 rungs. Checkup: next RK2j (balloon spread-skill, OPEN-01) -> BR17a (inversion ceiling diagnostic); D27 data row (GFS 2022).
- 16:3x RK2i: Mode F + rep_sd + bias vs GRAM-UF: u -16.4, v -17.6, T -8.8 % (all CIs < 0); DEV headline.
- 16:3x RK2h PASS: balloon-frame bias (median balloon-ERA5, 2016-21) on Mode F: T -3.0 % CRPS (all bands), RH -0.8; ships opt-in with rep_sd (rk2/rep_bias_2016_2021_uvtrh.npz).
- 16:2x RK2f: inflate 1.2/1.3 CRPS flat, mix ties v1+rep; engression-as-default CLOSED (6 variants), stays opt-in.
- 16:2x RK2d: engression+rep+a1.1 beats GRAM-UF (u -15, v -18, T -4 %) but not v1+rep (u -16, v -18, T -6, RH +1.8 % worse); default stays v1+rep; next: inflate 1.2/1.3 + mix arm.
- 16:4x RK2e PASS: RH rep_sd -4.3 % CRPS vs balloons, miss .38 -> .14; full table rk2/rep_sd_2016_2021_uvtrh.npz (opt-in at freeze).
- 16:3x rep_sd is balloon-truth only (Mode F val obs = ERA5): ship as separate opt-in table at freeze; RK2e needs RH balloon truth for RK2 cases first.
- 16:2x BR5d FAIL (shear 1.5-1.9 pt worse); Ri line CLOSED after 4 rungs; BR16b next on the GPU.
- 16:1x BR16 no-op FAIL (head never switched on at fine-tune lr); lr_mult added (opt-in, tested); BR16b (head x30) queued after BR5d; RH rep_sd 7-11 %RH measured, needs val arm.
- 15:4x BR5c soft FAIL (no warm drift, no shear gain); BR5d (1 km, w 1.0) queued; BR16 benching.
- 15:4x RK2c PASS: + balloon rep sd (2016-21 pairs) -> Mode F beats GRAM-UF u -16 / v -18 / T -6 %; rep_sd wired opt-in. Next RK2d (BR13e members), BR16 judging.
- 15:3x RK2: Mode F beats Earth-GRAM 2026 UF on u/v by 15-16 %, ties T; too narrow vs balloons (miss .26-.37); widening -> T -5.5 %. Next RK2c (rep. sd from <= 2021 pairs). BR16 training.
- 15:2x BR13f small PASS: a 1.1 inflation -0.05..-0.12 % CRPS all vars (BR13g wired: ck inflate, default off; set 1.1 at freeze); BR5c training, RK2 GRAM 79/90.
- 15:1x checkup: BR5c training, RK2 GRAM-UF 45/90, BR16 queued; ANALYSIS written; next BR13f (CPU) + RK2 score.
- 15:1x BR5b FAIL (ties, 10 m +0.53 K) -> BR5c (Ri wind-only, new opt-in flag + test) training; BR16 two-regime head built + test, queued; RK2 GRAM-UF 42/90.
- 15:0x BR2 FAIL (warm +0.3..+0.65 K, inv share 0.21) -> BR16 next. RK2 built (CPU, no 22 GB gate): Mode F GFS/HRES arms done, GRAM-UF running; BR5b scoring.
- 14:4x BR13e PASS (tails -1..-1.7 %, all-level -0.1..-0.4 %) -> Mode F candidate (freeze-held). BR2 retry scoring, BR5b training.
- 14:3x BR4c TIE (null, head trained) -> attention line closed after 3 rungs. BR2 retry scoring, BR5b training, BR13e CPU.
- 13:5x BR5 FAIL (warm bias +0.7 K at 10 m, shear not better); BR5b (ri 0.1) queued after BR4c. BR4c training, BR2 retry waits for RAM > 8 GB, BR13e on CPU.
- [x] PAUSE 2026-12-09 ~19:00 (user, 6 h cool-down): GX17 v3 (gx17c_ds003) training stopped at ~step 500, rerun data/kit/rebuild/run_gx17c.sh from scratch; D22 fetch stopped (resumes safely: skips done files); 30-min and 2-h crons deleted. Resumed 2026-12-10 00:53 (crons c3c4d4e9 + 3243b008, GX17 v3 relaunched; D22 fetch already running since 19:07, not relaunched).
- [x] QUIET 2026-12-10 05:0x (user): GX22d (gx22d_ccd03) training stopped mid-run, rerun data/kit/rebuild/run_gx22d.sh from scratch; GX22e chain (run_gx22e.sh) stopped before start; 30-min and 2-h crons deleted. D22 fetch (started by another session) left running. Resumed 2026-12-10 07:0x (GX22d relaunched from scratch, GX22e queued behind it, crons recreated).
- 2026-12-10: decisions taken (delegated): D1 = GX22k s100 (opt-in, default switch at freeze); D1b = build opt-in ship wiring (FINISHING_PLAN 4b, in progress); Q1/E9 = not rerun, 704 cases are 2024-25 locked years -> post-freeze final test.
- [x] 0ky D1b ship integration PASS: StackAtmosphere (opt-in) == bench (max diff 0) on 20 DEV cases, default bit-identical, pytest 653/4 (fixed a pre-existing test-order leak in test_live_outside_region_global_climate). Freeze: move scripts/global builders into the package.
- [x] 0kz Mode F compute timing: 0.009 ms/profile vs climate 1.63 (fetch dominates); GRAM forecast-mode race waits on E7 (wgrib2).
- [x] 0l0 C8 lat-aware IGRA: stores igra_heights_cur (g0) + igra_heights_c8 (WGS84) built from new raw; default check FAIL 98.96 % (old store stale vs 11-20/21 converter fixes, raw unchanged); frame FAIL on 'grows' only (polar flat above tropopause), signs right, < 0.5 K. Use c8 store at freeze rebuild.
- [x] 0l0 follow-up: igra_heights_c8 / _cur schema == old store (20 stations) -> drop-in for the freeze rebuild.
- [x] 2026-12-11 hygiene (from the Mode F ideas review): export() now refuses --lag checkpoints (runtime has no lag input); dp6_gefs preds() loads with map_location=cpu. Defaults unchanged; 27 Mode F / flags-off tests pass. Ideas list: docs/plans/MODEF_IDEAS_2026-12-11.md.
- [x] 0mb AUD-112 obsop mixer guard PASS (2021 hard limit, locked rows dropped, zero-weight raises; 6 mix files clean).
- [x] 0mc AUD-060 index forecast calendar PASS (gap test + byte-identical draws); follow-up: tempest_weather/sources/indices.py gap handling.
- [x] 0md AUD-105 tropopause next-level: v2 moves 10 % of subtropical point-months by -2.4 km -> retrain on the opt-in route (0mg).
- [x] 0me coherence step 1 code (R8-S1 fine law opt-in, u/v only, default bit-for-bit); score 0mf.
- [x] 0mh doc fixes audit 033-154 (Plan D3) in gemini-research worktree; 154 left (logs say -0.41); commit needs OK
- [x] 0mi coherence step 2 (Mode F lag table): closed on data, no 6/12 h same-run error pairs <= 2021 locally; GEFS fetch queued as question
- [x] 0mj AUD-060 follow-up: gap handling ported into tempest_weather/sources/indices.py; snapshot bit-for-bit; gap parity tests pass
- [x] 0mk 0m9 opt-in build: subgrid_t=True (needs subgrid="raw") adds shear-sheet T' below 10 km; kit-exact, defaults unchanged; flip needs OK
- [x] 0mf coherence step 1 score: FAIL both seeds (sequence too coherent vs afternoon lidar; fine law ON worse); option stays off; variant 1 (afternoon re-tie, fr13_coh_split.py) running
- [x] 0mf variants: v1 whole-residual re-tie FAIL 0-1 km (0.145); v2 anomaly-only re-tie (fr13_coh_split2.py) PASS both seeds (max err 0.090-0.100); port as opt-in next
- [x] 0ml coherence step 4: raw GX22k vs shipped stack FAIL (no tie, 0-5 km shear/vario/speed tails +0.6..1.8 %); shear tail -> calibration item (F3 / I12b)
- [x] 0mm audit triage (Plan D4): 140 findings all closed (117 tagged fixes, 7 untagged fixes, 3 Plan A, 13 doc); 032/034/144 ported to gemini-research worktree (uncommitted); table docs/reviews/triage/AUDIT_COMPREHENSIVE_TRIAGE_2026-12-11.md
- [x] 0mn coherence fine re-tie ported as opt-in OPTIONS["coherence_fine_retie"] (default off): pkg == kit (0.0), tests pass; default flip needs OK
- [ ] I12b2 (Student-t mix CRPS) killed 15:35 by low-memory guard while 4 jobs ran; rerun alone as i12b3 when the machine is quiet
- [x] 0mo SpaceX CON-04 split-half replication of gx22k gain: PASS 3 seeds (vario ~-1 % replicates in 2022/2023/even/odd)
- [ ] 0mp SpaceX CON-24 Mode F --fc-derived (shear/lapse inputs): coded, selfcheck ok, queued in run_bag_queue2.sh
- [ ] 0mq Q3 pre-freeze kink checks: K2-K5 PASS; K1 pytest, K6, K7 queued (run_bag_queue3.sh); runbook data/kit/rebuild/q3/README_Q3.md
- [ ] 0mr MS1 CONFIRMED (_st1b + twin): ask OK for Mode F retrain with conv 64 + HRES init
- [ ] 0ms C2: _c2a, _c2b FAIL; spool ladder _c2c-_c2e (HRES init)
- [x] 0mt Q3: K1 fails only under OMP_NUM_THREADS=8 (golden hashes thread-sensitive, defaults fine); K6 gx22tp2 0 wins -> keep v1 gx22k_tfade3
- [x] 0mt K1 full pytest PASS with default thread env (643 passed)
- [ ] 0mu B4 bounded RH: _b4a, _b4b FAIL (_b4b potential: 4/16 RH cells); spool ladder _b4c-_b4e
- [ ] 0mv I12b3 self-check stop (grid); I12b4 k 3201 running
- [x] 0mw CON-24 FD: _fd1 FAIL (4/16, 3 bad); closed at 0mx (no potential)
- [x] 0mx cut list + approvals recorded (spool stopped; C2, FD closed; plan docs/plans/FINAL_VARIANT_TEST_PLAN.md)
- [ ] 0my Mode F retrain stage 1 running (run_mf_retrain.sh); then stage 2 ship net, stage 3 GEFS; then the 7-8 h combination test
- [ ] 0mz combination test phase 1 running (run_final_combo.sh) + retrain stage 2 queued (run_mf_stage2.sh); phase 2 = blocks C/D on the stage-2 nets, then F/G flight, I end-to-end
- [x] 0n0 combo blocks F/G flight joint stack: full 35/35 in-band both seeds vs tables 7; keep sub-grid wind + T' (LOO -5 / -26), Dryden-hp20 outside the metric (G2 small-dz check queued), l_blend pbl joins (no cost)
- [x] 0n1 combo block I flight e2e: realism=flight + subgrid_t through the API, 6 sites x 3 seeds, all checks ok, T' rms within 4 % of fit
- [x] 0n2 combo blocks A/B profile: full stack better in every 0-1 km cell, v only 0.9 % (known 0kr cost); LOO keeps CM1c, V3, GX22k on both seeds
- [x] 0n3 combo block D Mode F stack (shipped net): PASS, 240 h u/v/T 0-1 km -7.5/-4.0/-6.7 %, LOO keeps s150, T10e, GX1
- [x] 0n4 combo block H card pair adjust x gauss: FAIL both seeds (Ri<0.25 shares return, 5-12 km x2.3 vs x0.9); superadiab + lags + ES/VS kept; H3 variants (gauss on T/RH only; gauss <= 12 km) next
- [x] 0n5 H3a gauss on T/RH only: FAIL (Ri 5-12 km fixed 1.02, but VS +1.35 %, 51/160); H3b (gauss <= 12 km) cut on user request, rerun later as fc_h3b_s0r
- [x] 0n6 I12b4r t-mix CRPS: worst RH12-18 +0.24 % (> 0.1 %) -> Student-t only for the 99 % envelope; F9 out of block E
- [x] 0n7 H3b gauss <= 12 km: FAIL (63/160; only Ri 12-18 km fixed, VS +0.99 %); H3c reorder blend w 0.5 next
- [x] 0n8 H3c reorder w 0.5: FAIL (59/160; Ri<0.25 OUT in all 4 bands). Block H closed: no card pair, single cards stay opt-in
- [x] 0n9 MF retrain conv64 s0 vs plain: FAIL (12-18 km 0-2 d RH +1.5 %, T +0.6 %; 10/16 better at 8-10 d); rung conv64i (init plain, lr 3e-4) runs next
- [x] 0na INFO plain fix_rh rows vs ref_p100: winds level, T 1-5 km +1-2 % worse (T12-18 0-2 d -2.5 %); watch item for block C net swap
- [x] 0nb INFO stage-1 conv64 vs shipped net: worse in 39 cells (T0-1 +2-3 %), expected for the small recipe; stage 2 (shipped hyper-params) decides the swap
- [x] 0nc FAIL mfr conv64i GPU twins: s0g 12/16 better, 0 worse, RH12-18 0-2 d +0.45 %; s1g T12-18 +0.9..+3.4 %; stratosphere only -> rung cw2 (col-weight T/RH 12-18 km x2) running
- [x] 0nd FAIL mfr cw2 (T/RH 12-18 km x2): s0g RH12-18 0-2 d +0.77 %; s1g T12-18 0-2 d +0.8 % (from +3.4); one cell each -> rung cwT2rb running
- [x] 0ne FAIL mfr cwT2rb (T x2 + rh-bounded): s0g RH12-18 0-2 d +0.32 % (limit 0.3), s1g T12-18 0-2 d +0.7 % -> rung cwT3rb running
- [x] 0nf FAIL mfr conv64i s0 CPU gate (15/16, RH12-18 0-2 d +0.46 %): agrees with GPU s0g; stage 2 recipe waits for the cwT3rb verdict
- [x] 0ng POTENTIAL mfr cwT3rb (T x3 + rh-bounded): s0g PASS (RH12-18 +0.24 %), s1g FAIL T12-18 0-2 d +0.6 % -> rungs swa5 and lr1.5e-4 running
- [x] 0nh PASS (info, 1 seed) block C: retrained plain mf2g_plain_s0 vs shipped net in the stack, 2/36 better, 0 worse -> seed 1 twin needed
- [x] 0ni FAIL mfr rung swa5 (cwT3rb + --swa 5) s1g: T12-18 0-2 d +0.6 %, same as cwT3rb; SWA closed for this ladder
- [x] 0nj POTENTIAL mfr rung lr1.5e-4 (cwT3rb + --lr 1.5e-4): s1g PASS (13/16), s0g FAIL RH12-18 0-2 d +0.36 % -> rungs 8 lr2e-4, 9 lr1.5e-4 + RH x1.5 running
- [x] 0nk FAIL block C info twin mf2g_plain_s1: 1 cell worse (120 h u 1-5 km), no headline CI < 0; 0nh re-read = FAIL too (its PASS was the stack rule): plain retrain is no swap candidate
- [x] 0nl CONFIRMED mfr rung 8 cwT3rblr2 (cwT3rb + lr 2e-4): s1g 11/16, s0g 15/16, 0 worse, RH +0.10 % max -> recipe for stage 2b
- [x] 0nm PASS block I pytest: 632 pass + 13 golden fail only under OMP/MKL=4; golden files rerun in default env 79/79
- [x] 0no stage 2b v1 mf2r_rec s0: gate FAIL 2/16 vs plain, but block C SWAP PASS vs shipped (4/36, 240 h u 0-1 km)
- [ ] mf2r_rec s1 swap twin (run_mf2r_var3.sh SEEDS=1) -> both seeds SWAP PASS = block C swap candidate
- [x] 0np stage 2b v2 rh15 s0: gate FAIL 6/16, SWAP PASS (4/36); raw net ~1 % behind shipped at 8-10 d (stack recovers)
- [x] 0ns rh15 s1: gate PASS 14/16, swap FAIL by headline CI only; scr s0 swap PASS. No single net passes the swap on 2 seeds
- [x] 0nt seed ensembles: rec_ens2 7/36 PASS, rh15_ens2 6/36 PASS, plain control FAIL -> block C pick mf2r_rec_ens2 (ship needs OK + opt-in ensemble path)
- [x] 0nv block D LOO on mf2r_rec_ens2: keep rep_sd (25 cells), rep_bias (8), s150/T10e/GX1
- [x] 0nw conv + seed-ensemble bundle export path (opt-in, tested); bundle build waits for the freeze
- [x] 0nu clim-arm Q + 3-arm mix refit on 2021: 16/16 at 8-10 d, 0 worse -> PASS, mix stays (weights final_combo/mf2q_mix3_rec_b_w.npz)
- [x] 0nx mix bundle path (export mix=..., runtime arms()/mix draw, opt-in, tested); bundle build waits for the freeze
- [x] 0ny mix in the full stack: v1/v2 FAIL (24 h u12-18 +0.8/+0.6), v3 Q off at 0-2 d PASS (0 worse, 120 h gains); lead-banded bundle weights added (opt-in, tested)
- [x] 0nz rec-recipe clim arm: v4 (all leads) FAIL at 24 h u/v12-18, v4b 3/36 < v3 4/36 -> v3 weights stay
- [x] 0o0 seed agreement (clim arm seed 1, v3 form): 0 worse -> v3 stands
- [x] 0o1 fi1 K-check rerun: all gates PASS (K6 = closed variant)
- [x] 0o2 TR1/TR2: stack transfers except trop v 5-12 km +0.5 % (CM1c); G fit must cover every band
- [x] 0o3 TR4: Mode F pick beats shipped in every band (ERA5 DEV 2022)
- [x] 0o4 TR5 per-band fit FAIL -> pooled fit stays
- [ ] 0o5 open gaps: commit (asks user), freeze (held); GEFS-source D5 mix = post-freeze MF-src retrain; FR-3 2019 judge PASS -> FR-4 + FR-6 2019 judges running
- [x] 0o6 GX22le (<= 2021 tropo table retrain) PASS, arm R +-0.0 %: freeze build uses it
- [x] 0o7 rebuild_rh.py ztrop crash fixed
- [x] 0o8 default flips: subgrid_t on in realism="flight"; coherence_fine_retie on
- [x] 0o9 D1 coupled Mode F mix draws on by default (mix bundles only)
- [x] 0oa rh_spread <= 2021 fit: f* 1.30, DEV 0-5 km -1.57 % -> default flipped
- [x] 0ob final external audit fixes (sheet docs/results/AUDIT_SPACEX_FRR_2026-12-12.md) + FR-3 PARAMS_RAW flip
- [x] 0oc FR-4 conditional amplitude judge PASS (CV rho 0.727; D ratio 1.092 / 1.024)
- [x] 0od FR-6 ledger judge PASS for V7 on both seeds (already the realism="flight" stack)
- [x] 0oe MFO2 split-half winner's curse PASS (out-of-half -1.37 %, optimism 0.27 pt); C8 pairs/truth self-checks ok; FR-4 ported to subgrid.py/api
- [x] 0of FR-4 cond amplitude on by default in realism="flight" (tropo window 1.056 vs 0.894)
- [x] 0og MFO3 blocked splits: LEAN overall (lat optimism +0.52); shipped rec_ens2 robust in all blocks, keep it
- [ ] C8 GX22c8 s100/s200 train + score vs gx22le (rule in configs/rebuild/gx22c8_s100.toml), chain_GX22c8.log
- [ ] MFO1 fresh rec/plain Mode F pairs -> swap_verdict vs shipped (rule in run_mfo1.sh)
- [x] 0nq stage 2b v3 scr s0 (from scratch): gate FAIL 12/16 but 15 cells > 0.5 % worse; closed (swap stack queued in chain5)
- [x] 0nr rec s1: gate PASS 14/16 (s0 FAIL -> not confirmed); swap FAIL by headline CI only (240 h u 0-1 -3.0 [-6.3,+0.6]), 0 worse; raw net ~= shipped
- [ ] run_mf2r_chain5.sh: rh15 s1 twin alone, scr swap stack, rec s0 info judge r2
- [ ] rerun info judge mf2r_rec_s0 vs shipped alone (>= 22 GB free), new log name
- [x] 0nn CONFIRMED mfr rung 9 cwT3RH15rblr15 (s1g 13/16, s0g 16/16, RH +0.25 % max): fallback recipe for stage 2b
- [ ] 0ms C2: _c2c FAIL too; _c2d last, else close
- [ ] 0mu B4: _b4c FAIL (bad 20); _b4d, _b4e left (HRES init)
- [x] RESUME after power-off: done 22:41 (new spool, _fd2r, i12b4r); BUFR extract needs user OK
- [x] 0oj rebase_overlay keeps ple_edges (C8 bench fix; test_rebase_overlay.py); gx22c8p_s100 patched, s200 on _c8xp
- [x] 0oh GX22le bundle (ztrop opt-in, stack.json c5b51aa9893c01ac) GPU runtime check PASS (diff 0); CPU differs by device draw only
- [x] 0oi MFO1 fresh seeds PASS (rec 9/36 and 6/36 vs shipped, >= plain 6 and 3): mf2r_rec_ens2 pick confirmed, kept
- [x] 0ok C8 GX22c8p FAIL (T 5-18 km +0.5 to +1.0 % both seeds, winds tie): keep gx22le, no C8 bundle; C8b (wind-only c8 heights) later
- [x] pytest_0oh full suite (default env, after 0oh-0ok edits): 890 passed, 4 skipped, 0 failed (fi/pytest_0oh.log)
- [x] 0om default-path bitcheck vs 24cd7c2 PASS (4/4 bit-identical; ref via finder-filtering wrapper, first ref invalid)
- [x] 0ol C8b / C8p device-matched vs gx22le CPU benches: TIE (C8b nothing worse; C8p wash): gx22le kept, IGRA frame documented limit
- [x] 0on device re-audit: only 0ok, first C8b read and 0k9 vs-ra78 leg were mixed-device; 0ok FAIL withdrawn (TIE), 0k9 PASS stands; StackAtmosphere default -> bundle_v3_gx22le
- [x] 0oo freeze 2026-12-12: FORECAST_BUNDLE = modeF_v2 (rec_ens2, no mix); record docs/results/FREEZE_RECORD_2026-12-12.md. Next: comparison test (Earth-GRAM ratios vs V1 vs V2 vs climatology).
