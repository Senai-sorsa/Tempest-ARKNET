# Decisions for the user

Open questions that only the user can settle. **Nobody waits here:** work goes on with the default given, and the queue skips only the rows named.
Agents add entries at the end of a section with the next free number. The user answers in the "Answer" line. Answered entries stay.
Each entry: **Numbers** / **Trade-off** / **Recommended**, then the default until answered. Ids `mr.NN`, `s1.NNN`: `V3_SPRINT_PLAN.md`; `iss.NN`: `docs/ideas/issues.jsonl`.
Sizes and licences marked "claim" come from a source text and are checked before any download. Earth-GRAM only as ratios or win / tie / loss.

**D-01 to D-23 were answered by the user on 2026-12-25** (see each "Answer").

## A. Rules and repairs

### D-01 Verdict rule: 3-seed mean in place of the single-seed veto (I-00b)
- **Numbers:** in 15 pairs that differ only by seed, today's rule calls 47 % different and 33 % a FAIL, though nothing changed. A simulation gave 8 / 15 / 22 % false FAILs with 1 / 2 / 3 seeds.
- **Trade-off:** the seed mean stops good ideas being lost to noise; it could let through a small fault that shows in one seed only.
- **Recommended:** yes: the 3-seed mean decides, with a veto only if 2 of 3 seeds are clearly worse in the same cell. Not applied to old verdicts by itself.
- Default until answered: today's rule decides, the seed-mean verdict is written beside it (mr.70-mr.75). Answer: **Yes, extended.** The 3-seed mean decides, with a veto only when 2 of 3 seeds are clearly worse in the same cell. It is aligned with rules S2 / J2: tail thresholds q10 / q90 frozen from the fit years only, m = 1000 members in scoring where feasible, futility stop after seed 1. Old verdicts are not re-judged by it. (User, 2026-12-25.)

### D-02 May latitude and longitude steer the model more directly? (dr.27, also I-04 and C-1v2)
- **Numbers:** southern members turn the wrong way with height (-.08, balloons +.28). The same split shows near the ground: v 1-5 km with T 0-1 km is +.15 in the north (balloons +.22) and -.03 in the south (balloons +.44). The sign input gave u 12-18 km -.36 % against a bar of -.40 %.
- **Trade-off:** it can fix a real physical fault; position inputs can also learn single places and hurt at unseen sites.
- **Recommended:** allow the smooth hemisphere sign tanh(lat / 10) only, judged at left-out stations. Keep longitude and spherical harmonics out.
- Default until answered: no new position input; mr.43 tries the wind law without it. Answer: As recommended: the smooth sign tanh(lat / 10) only, judged at left-out stations; no longitude, no harmonics. (User, 2026-12-25.)

### D-03 Real fine T structure in the lowest 18 km (s1.191)
- **Numbers:** steepest lapse 5-18 km -25.6 %, T roughness -16.9 %, 10-50 m step -7.3 %. It misses only one rule: the port must match the offline scores within .3 points.
- **Trade-off:** a clear gain in realism; the miss is about reproducing a number, not about quality, but accepting it bends a rule set beforehand.
- **Recommended:** accept as a candidate, with a new port rule written first and one fresh judge inside mr.24.
- Default until answered: off, listed as a candidate in mr.24. Answer: As recommended: candidate in mr.24, port rule written first, one fresh judge. (User, 2026-12-25.)

### D-04 No jump when the month changes, 19-90 km (s1.188 / s1.193)
- **Numbers:** month-end change 7.1-4.2 times a normal day, 1.02-1.14 with the slide; rockets -2.8 %. SABER T gets .38 / .54 % worse, the limit is .5 %.
- **Trade-off:** removes a visible fault against a very small T loss. The fallback `MONTH_SLIDE` (parts a and b) meets every rule it reaches.
- **Recommended:** the fallback now, the full version only if mr.57 (smooth table, refitted) has no T loss.
- Default until answered: off; mr.57 goes on. Answer: As recommended: the `MONTH_SLIDE` fallback (parts a and b) now; the full version only if mr.57 has no T loss. (User, 2026-12-25.)

### D-05 Real balloon pieces for fine detail (s1.202)
- **Numbers:** much better shape of sharp layers; over-steep share .0013 against a limit of .0010. Needs a 16 MB library.
- **Trade-off:** more real small-scale structure; there is no room in the 75 MB bundle before the INT8 fix, and pieces along a corridor are unsolved.
- **Recommended:** wait for mr.13 and mr.14, then a variant with a smaller library.
- Default until answered: parked. Answer: **No.** Real balloon pieces are not used at inference in the raw-first path. The variant carries the tag `NON_RAW_ABLATION_ONLY` and may serve only as a comparator. Looked at again after mr.13 and mr.14. (User, 2026-12-25.)

### D-06 Rule for linked noise above 18 km (s1.203)
- **Numbers:** difference score -7.9 %; the old rule asks for -15 %. All 18 size cells at 20-30 km are in range.
- **Trade-off:** -15 % looks out of reach on this data; loosening a rule after the result is known is weak evidence.
- **Recommended:** new rule "better, range clear of 0, sizes .85-1.15" on 2019-21 with refitted factors, as part of mr.48. 2022-23 was looked at 4 times, so it does not count there.
- Default until answered: off. Answer: As recommended: new rule on 2019-21 with refitted factors, in mr.48. (User, 2026-12-25.)

### D-07 Leave MLS out as a judge of the mean T curve above 34 km (s1.190)
- **Numbers:** SABER, lidar and rockets (two sensor types) agree with each other and against MLS. At 48 km the bend differs by about 5 to 6 K.
- **Trade-off:** allows a better mean curve; the F1a net learned from MLS, so one judge that favours it is dropped.
- **Recommended:** yes, for the mean only. MLS is still printed, and still judges spread and links.
- Default until answered: MLS stays a judge, the curve stays off. Answer: As recommended: MLS does not judge the mean T curve above 34 km; it is still printed and still judges spread and links. (User, 2026-12-25.)

### D-08 Pad winds from the station's own balloons (s1.205)
- **Numbers:** 10-100 m wind gain -6.0 / -9.0 %, 10 m speed -5.4 / -4.4 % (2022 / 2023). Missed one rule: tail shares .025 and .072, limits .03-.07. The rerun s1.216 missed too.
- **Trade-off:** helps only stations with 2015-21 records, and the cause is mast exposure, so it covers up iss.42.
- **Recommended:** no as a default. Use the finding in the site-offset work (mr.31).
- Default until answered: off. Answer: As recommended: not a default; the finding goes into mr.31. (User, 2026-12-25.)

### D-09 Compare with Earth-GRAM 2026 above 18 km, and over the whole 0-80 km
- **Numbers:** no such comparison exists, so line G1-c of the scoreboard cannot be filled.
- **Trade-off:** needed to claim Goal 1 against both versions; it needs a new Earth-GRAM run on the user's side, kept outside the repo.
- **Recommended:** yes, once, after mr.74, so that it judges the finished column.
- Default until answered: Goal 1 is claimed for 2016 only above 18 km. Answer: As recommended: once, after mr.74, on the user's side. (User, 2026-12-25.)

### D-10 New freeze of the Grace kit (s1.86)
- **Numbers:** the frozen kit (s1.64) holds an old recipe: 3000 steps, 2 seeds; today's is 4000 steps, 3 seeds. Budget at 146 SU per GPU hour. Its `code.tar.gz` has Windows line ends and must not be uploaded.
- **Trade-off:** freezing now starts Grace sooner; the recipe, layout, bank and INT8 export are still changing, so it would probably be paid twice.
- **Recommended:** wait for mr.76 and the five locks in mr.78, then one clean freeze.
- Default until answered: kit untouched. Answer: As recommended: wait for mr.76 and the five locks in mr.78, then one freeze. (User, 2026-12-25.)

## B. Data over 2 GB (about 55 GB free on 2026-12-24; 15 GB must stay free after every download)

### D-11 Hourly surface reports for training (I-05, mr.44)
- **Numbers:** a cut of ISD / HadISD is 2-4 GB (claim); GHCNh is CC0 and 15-40 GB (claim); all of ISD is about 600 GB. Years through 2021 only.
- **Trade-off:** the best source for the daily cycle near the ground (iss.29) and for Goal 3; the HadISD licence must be read first.
- **Recommended:** yes to a 2-4 GB cut, GHCNh by station if the licence of the other is not free.
- Default until answered: mr.44 is skipped, mr.45 runs without it. Answer: As recommended: a 2-4 GB cut of ISD / HadISD, years through 2021, licence read first; GHCNh by station if that licence is not free. (User, 2026-12-25.) **Done 2026-12-25:** HadISD ruled out (non-commercial licence); GHCNh taken (CC0 1.0), 617 stations, 2006-21, 3.6 GB.

### D-12 Radio-occultation T, 12-38 km (CP-BT-3, mr.64)
- **Numbers:** COSMIC-2 / GRAS, 10-20 GB (claim), licence to be checked.
- **Trade-off:** an independent T anchor where the instruments disagree; large, and s1.177, the nearest idea, failed.
- **Recommended:** not yet. First one month (under 2 GB) to see whether the mean error is visible at all.
- Default until answered: mr.64 waits. Answer: **Yes in two steps.** First a smoke test with one month. Then slim COSMIC-2 GNSS-RO (`wetPf2` / `atmPrf`, through 2021, 4-8 GB) is approved, to rescue the censored upper air in V4. (User, 2026-12-25.) **Narrowed (0xb1):** COSMIC-2 only for DEV up to 2021, never in screens with fit up to 2018.

### D-13 More forecast data (sl.08, sl.10)
- **Numbers:** sl.08, a second forecast model: -4 to -5 % measured with a weak one, ceiling -19 to -29 % by formula; size not known. sl.10, members along one path: one month about 2 GB, all about 25 GB.
- **Trade-off:** sl.08 is the largest gain left in forecast mode; neither helps Goals 1 to 3 directly.
- **Recommended:** sl.08 yes after a size and licence note, sl.10 one month only.
- Default until answered: both stay on the sideline. Answer: As recommended: sl.08 after a size and licence note; sl.10 one month only. (User, 2026-12-25.)

### D-14 Ground roughness by wind sector (GM-BP10, in mr.47)
- **Numbers:** WorldCover and a canopy-height map; may exceed 2 GB (claim), licence to be checked. The table the code expects is missing.
- **Trade-off:** a physical cause for site offsets that also works at new pads; much preparation for a gain near the ground only.
- **Recommended:** cut-outs around stations and pads only, under 2 GB; then no approval is needed.
- Default until answered: only the small cut-out may be prepared. Answer: **Changed:** global Copernicus CGLS-LC100 v3.0.1 (1.7 GB, CC BY 4.0) with ERA5 `fsr`, under 2 GB together, in place of small cut-outs, because it also covers launch sites never seen. (User, 2026-12-25.) **Done 2026-12-25:** both files in, 1.71 GB together (CC BY 4.0; Copernicus licence).

### D-15 High-resolution teachers for Grace (GM-BP9: CERRA, HRRR)
- **Numbers:** 20-50 GB (claim), two regions only, licences to be checked.
- **Trade-off:** real detail at 15-500 m; tied to Europe and the USA, and only useful on Grace.
- **Recommended:** no local download. Decide together with D-10.
- Default until answered: not downloaded. Answer: As recommended: no local download, decided together with D-10. (User, 2026-12-25.)

## C. Smaller items

### D-16 IAGOS account (s1.35)
- **Numbers:** aircraft profiles 0-12 km, under 2 GB. The portal asks for a personal account.
- **Trade-off:** independent truth more than 150 km from balloon stations; the user has to sign up.
- **Recommended:** yes if it takes a few minutes; it feeds line SH-7.
- Default until answered: s1.35 stays blocked. Answer: **Deferred.** No IAGOS account for now: the sign-up is not worth it beside IGRA2, COSMIC-2 and ISD / SYNOP. (User, 2026-12-25.)

### D-17 May wind and T use ERA5 of the days t-9 to t-5? (dr.33, dr.38)
- **Numbers:** CRPS u 5-12 km -1.9 %, u 12-18 km -2.6 %, T 12-18 km -2.4 % on 3 seeds (80 patterns, a second look at 2022-23). The warm T tail 5-12 km is +1.5 %, range includes 0. No gain for dates far ahead.
- **Trade-off:** a real gain for launches in the next days; the tool then needs fresh ERA5, and a plain climate call gets nothing.
- **Recommended:** yes as an opt-in for launch-day and forecast mode, no for the default climate call. Judge again with the thresholds of mr.01.
- Default until answered: both rows stay parked. Answer: As recommended: opt-in for launch-day and forecast mode, not for the default climate call; judged again with the thresholds of mr.01. (User, 2026-12-25.)

### D-18 Prompt-audit findings 6 and 8 (instruction files of the coding agent)
- **Numbers:** findings 1 to 4 were applied on 2026-12-21. The text of 6 and 8 was not found in the repo or in the saved sessions searched on 2026-12-24.
- **Trade-off:** no effect on the model; without the text there is nothing to decide on.
- **Recommended:** drop both. A new audit can find them again if they matter.
- Default until answered: unchanged. Answer: As recommended: both dropped. (User, 2026-12-25.)

### D-19 One line in `ALL_EXPERIMENTS.md` breaks the Earth-GRAM lock
- **Numbers:** line 358 shows raw model scores beside Earth-GRAM values. The values are not repeated here.
- **Trade-off:** the repo is public. Replacing them with ratios fixes the file now, but the pushed branch still holds them in older commits.
- **Recommended:** replace with ratios in the next commit. Rewriting git history is a separate choice and is not advised without a check of the licence.
- Default until answered: untouched. Answer: As recommended: replaced by ratios and win / tie / loss; git history stays as it is. (User, 2026-12-25.)

### D-20 Tall Tower data for judging (s1.210, mr.18)
- **Numbers:** licence CC BY-NC.
- **Trade-off:** best truth at 2-200 m; no commercial use, so it may judge but not train a model that is released.
- **Recommended:** judge only, no fitted number from it in the bundle. mr.43 then fits on balloons and free towers.
- Default until answered: as recommended, if under 2 GB. Answer: As recommended: judge only. (User, 2026-12-25.)

### D-21 Old arms and the new tail thresholds (dr.12, mr.01)
- **Numbers:** 14 arms were closed while the tail rule rewarded a too narrow spread.
- **Trade-off:** some may be false losses; re-judging all costs time and more looks at 2022-23.
- **Recommended:** reopen only the ones named in §2.12 (mr.37 to mr.42), on 2019-21.
- Default until answered: as recommended. Answer: As recommended: only mr.37 to mr.42, on 2019-21. D-23 is the later ruling, so the jobs it cut stay cut. (User, 2026-12-25.)

### D-22 ERA5 depth table as the default boundary-layer depth (s1.226)
- **Numbers:** median error on afternoon balloons 2010-21, table against today's 1500 m cap: tropics -65 %, desert summer -42 % (rule -50), desert all year -41 %, middle -14 %, polar +2 % [-11, +15].
- **Trade-off:** the rule was missed, and it cannot be met by any climatology (a station's own balloons: 605 m, target 549 m). A new default changes the served depth and adds one table file.
- **Recommended:** make it the default after a check on years outside the table (2012-21); the old rule stays recorded as FAIL.
- Default until answered: stays opt-in. Answer: **No permanent default.** An ERA5 table is not the raw default. It is allowed only as the split-clean comparator `RAW-1` (years through 2018 for a screen, through 2021 for DEV), until the uncapped V4 boundary-layer head replaces it. (User, 2026-12-25.)

### D-23 191 queued jobs cancelled by the brief-integration session (2026-12-25 00:50)
- **Numbers:** mr.84 dose map 116 jobs, mr.37, mr.39, mr.40 and mr.35 16 each, mr.42 11. No running or finished job was touched; 81 stay queued. Backup: `scripts/queue/queue.jsonl.bak_pre_pc2`.
- **Trade-off:** mr.84 (2 seeds cannot see effects under .41 %), mr.37 (old recipe) and mr.42 are well supported. mr.35, mr.39 and mr.40 were cut on an expected small effect, not on a measured one, and D-21 had reopened mr.37 to mr.42.
- **Checked 2026-12-25 (task_010):** claude3 supports leaving mr.35, mr.39 and mr.40 cancelled. mr.35 v03 returns only if the queued 3-seed v10 pool passes.
- **Own decision, 2026-12-25 05:55:** one run comes back, `mr84_nd64_v2` (base net, 64 noise numbers), about one GPU training. Reason: the cut said 32 noise numbers are not binding; task_016 found the bank part of the target needs 55 to 62 directions. Rule in row mr.84. The other 190 stay cancelled.
- **Recommended:** keep the cut. claude3 checks mr.35, mr.39 and mr.40 (task_010); what is not a near-certain dead end comes back on the current recipe.
- Default until answered: as recommended. Answer: As recommended: the cut stays. (User, 2026-12-25.)

### D-24 Merge the branch `pc2-integration` (2026-12-25)
- **Numbers:** 5 commits, 32 files, +1,677 / -19 lines, HEAD `718497c1`. A trial merge has no conflicts; its six own test files pass here (73 tests). Its author reports the full suite at 56 failed or errored in a worktree without data, the same 56 as before the branch. New training code is off by default. It brings the fix for iss.48 (opt-in `member_lapse`) and 49 staged jobs. Not checked: the full suite in the main tree, GPU memory and speed of its new losses.
- **Trade-off:** gains the iss.48 fix, scoring with drivers drawn at a stated lead, and bug-fix reads. Cost: a drain, a full test run, and more core code.
- **Recommended:** merge during a drain, keep it only if the full suite passes. First its jobs a1, a3, a4 and b2. a2 is refused (a second read of 2022-23 on a judged arm). b1, c1, c2 and c3 wait for a blueprint and a Crucible.
- Default until answered: not merged. Answer: **approved by the user, 2026-12-25:** merge while no job runs, full pytest before and after, then only a1, a3, a4 and b2 (12 jobs); no a2, b1, c1, c2, c3; no push. Done: Full tests in the main tree: before 1,648 passed, 4 skipped, 2 failed (timing and paging file, both pass alone); after the merge 1,728 passed, 4 skipped, 1 failed (out of memory while three parts ran together; passes alone). No new failure from the merge.

### D-25 Merge the branch `v4v5-pass1` (V4 pass 1) and queue its 59 jobs (2026-12-25)
- **Numbers:** HEAD `00861071`, 24 files, +1,380 / -21 lines; a trial merge has no conflicts. 59 jobs, orders 401-459, 39 of them on the GPU: at most 109 h of GPU by their time limits. About 15 GB of new files (41 GB free on C:). No job id clashes, none names 2022-26 data. Its author reports 1,403 tests passed, 58 failed and 9 errors in a worktree without data, and says the same 67 fail without the branch. Not checked here: the full suite in the main tree, GPU memory and speed.
- **What it brings:** four opt-in parts (anchored lapse-rate chart, joint profile and flight loss, wind steps that know the stability, a U-Net sampler with heavy-tailed noise) and one net that stacks them.
- **Concerns:** (1) all 59 jobs are marked `0_NOW`, so they would compete with the V3 jobs now queued. (2) The parts B1-01 and B4-01 are close to PC2 c1-c3, which wait for a blueprint and a Crucible; the handover shows neither for its own parts. (3) One default changes: `clim_global` and `tropo_clim` fit to 2018 instead of 2023 when no last year is given. That is safer for screens, but old scripts that relied on the default would build another table.
- **Recommended:** merge during a drain, with the full test suite before and after, and keep it only without a new failure. Do not queue the 59 jobs with it: each part first gets a blueprint and a Crucible, then its seed 1 only, behind the V3 stack.
- Default until answered: not merged, nothing queued. Answer: **approved by the user, 2026-12-25**, replacing any earlier message about this branch: merge with full pytest before and after, keep only with zero new failures, no push; the 59 staged jobs are NOT added; each part (B1-01, B4-01, B6-01, B2-01, then the stack) goes through an 8-field blueprint and a Crucible by claude3; B1-01 is one candidate with PC2 c1, B4-01 one candidate with PC2 c2 / c3; what survives runs seed 1 only first, behind the V3 stack.
- **Done:** merge commit `675baaa8`, no job running. Full pytest before (`77c016d5`): 1,735 passed, 4 skipped, 1 failed (`test_v3_s2_05.py::test_s205_ship_gate_passes`, a 250 ms latency limit read 261.7 ms while other tests ran; alone it passes). After: 1,767 passed, 4 skipped, 0 failed. **No new failure, merge kept.** 0 `v4_` jobs in the queue; the staged files stay in `data/kit/v3/agent_bridge/outbox/v4/`.
- **Canonical ideas:** `joint-profile-loss` (B1-01 + c1, waits for a recipe without the splice), `ashl-chart` (B4-01 + c2 + c3), `film-ri-shear` (B6-01), `cno-haar-student-t` (B2-01), `v4-stack-core`. Blueprints by Main, Crucible packet to claude3 on 2026-12-25 with every check the user listed.
- **Crucible outcome (0x87):** claude3 Crucible (task_022, proactive_039), accepted by Main. **Runs, seed 1 only, behind the V3 stack, in this order:** (1) `ftK`, arm I without the splice at 11 km (`ft_anchor_zmin = 0`, `fill_mask`), in place of the PC2 `b1`, whose premise was already tested (0x6c); (2) the flight term of B1-01 alone (`b101_weight = 1`, `w_tf = .25`, other parts 0), only if `ftK` passes; (3) own-T reference + the B4-01 chart (`ashl_clamp = 7.5`, `chart_loss_weight = .25`, `nshear = false`). **Closed:** B6-01 (FiLM; the shear gate harms the mean wind, +2.62 % u CRPS at 11-18 km, and an honest gate reaches -10 % low Ri at 3-6 km where -15 % is asked); B2-01 (39 network calls, 5.2 s against the 250 ms limit). The tie arms become unit tests. No V4 job is queued yet.
- **Found on the way:** the 2018 climatology table is not wired into the bench (`rebuild_bench.py model` reads the bundle's 1991-2023 table), so an opt-in `--clim` is needed before any V4 S2 screen.

### D-26 The branch `v4v5-pass2` (low-level parts of V4) and its 38 jobs (2026-12-25)
- **Numbers:** HEAD `1a0295f6`, 3 commits, 31 files, +2,200 / -33 lines, made by another agent session. Its brief `v4v5_pass2_integration_brief.md` lies untracked in the repo root; the user has not sent it to Main. 38 staged jobs, all marked `0_NOW`, orders from 501; kept in `data/kit/v3/agent_bridge/outbox/v4_pass2/`.
- **What it brings:** a local head for the lowest layer with surface-layer physics (B5-01), observation tokens (B3-01), and three low-level pieces (B5-02: day cycle by terrain, night calm gate, wind turning at low shear), with a 613-line test file.
- **Concerns:** (1) no Crucible by claude3 of B5-01 or B3-01 yet, and the user's order asks for one before anything is queued; (2) all jobs at `0_NOW` would compete with the mr.44 arms and `stack_base`; (3) mr.47 found that land cover adds +.00 [-.11, +.18] on the airport test (0x84), so that part needs a new reason. Not checked: the full suite, a trial merge, GPU memory and speed.
- **Recommended:** merge in a drain with the full test suite before and after, keep only without a new failure; do not queue the 38 jobs. Each part gets a blueprint and a Crucible, then its seed 1 only, behind mr.44 and `stack_base`.
- Default until answered: not merged, nothing queued. Answer: **Yes, merge; leave all V4 rows out of the queue.** (User, 2026-12-25.) **Done:** `v4v5-pass2` (dd97c902) merged as `8ad17a31` in a queue pause; full pytest before: 1825 passed, 4 skipped, after: 1880 passed, 11 skipped; no new failure. All options off by default. No row of `outbox/v4` or `outbox/v4_pass2` is queued; Blueprint and Crucible with claude3 (task_047, task_048).
- **Rulings with it (0xb1):** (1) User, 2026-12-25, amends 0x87 (accuracy first): the 250 ms inference limit is retired for the V4/V5 accuracy tracks; inference of several seconds (B2-01, about 5.2 s) and bundles of 200 MB to 2 GB are allowed, training stays within 10 GiB of GPU memory. B2-01, B6-01 and Stacks A/B/C are open again. (2) B3-01 and radio occultation: COSMIC-2 was launched in June 2019, so it never enters a screen with fit up to 2018 (that needs COSMIC-1 or MetOp GRAS) and serves only DEV work up to 2021. Full B3-01 stays blocked until data up to 2018 exist; its raw-mode training fixes (`--no-splice`, release minute, dequantising, Frank copula) are judged apart from the launch-day tokens. (3) B5-01 and 0x84: land cover added +.00 [-.11, +.18] on the airport test, so B5-01 is screened first with `era5_fsr`, no download (clamped 0-50 m surface layer, Solar-Clock, uncapped boundary-layer height, Sobolev SH); disk for CGLS-LC100 only after that.

### D-27 Score 100-300 m wind on reported balloon levels only (2026-12-26)
- **What:** 84 % of the gap fill's strong-wind cost sits on truth values that are straight lines between reports (0xd6). Scoring reported levels only changes the judge for later runs.
- Default until answered: the registered cell stays. A relayed ruling (proactive_056) says yes, for future runs only, old score beside it, gap fill stays parked. It came through another session, so it waits for the user's own confirmation, like its two other points: take the 8 Earth-GRAM flight files out of git tracking (no push, no history rewrite), and use the causal ONI in future clean scoring. Answer: **Yes, for future runs only; old all-levels score printed beside it; gap fill stays parked.** (User, 2026-12-26, confirmed directly.) Runs queued before the patch keep their registered cell. Patch and fixed rule: task_079.

- **Done (0xed):** option `--reported` in the screen scorer, off by default; both scores are printed.

### D-28 Earth-GRAM 2026 on the benchmark cases (2026-12-26)
- Answer: **Yes, run it as needed.** (User, 2026-12-26.) First run stopped for disk space, second queued (0xd8). Results as ratios or win / tie / loss only.

### D-29 Earth-GRAM flight files out of git tracking (2026-12-26)
- Answer: **Yes.** (User, 2026-12-26, confirmed directly.) **Done:** the 8 files `flight_sim_trial/results/gram_flights_0..3.csv` and `.log` are untracked and in `.gitignore`; they stay on disk. No push and no history rewrite until the user has checked the Earth-GRAM licence. Old commits, also the public ones, still hold them.

### D-30 ONI without the future month (2026-12-26)
- Answer: **Yes, ON for future clean and V4 scoring and for live release.** (User, 2026-12-26, confirmed directly; overrides item 7 of `Questionstoasklater.md`, items 1-6 keep their defaults.) The old centred ONI is kept side by side only where a comparison with older V3 cards needs it. Every card names the ONI form it used. Patch: task_080; until it lands, cards use the centred form.

### D-31 Forecast mode beside the V3 tests (2026-12-26)
- User, 2026-12-26: **forecast-mode improvements may run alongside the current tests if there is room, starting with fc.01, fc.02 and fc.06; claude3 may get more forecast tasks when needed.** Pass rules unchanged; new switches off by default; a new default stays the user's decision.

### D-32 Fair height reading for two Earth-GRAM guards (2026-12-26)
- Question: may the guards on 250 m wind steps and on low Ri compare members and balloons only at heights with a balloon report? Between reports a balloon profile is a straight line, so it hides small steps.
- Numbers (arm I, 2019-21): steps 1.13 -> 1.05 [.99, 1.10] (would be met), low Ri 5.26 -> 4.56 (still missed). It is not only looser: base nets would then miss the step guard (.80).
- Trade-off: fairer, but the change comes after the result was seen. Recommendation: yes for future tables only; 0xde stays as written. Default until answered: print both, the old one decides.
- Answer: **yes** (user, 2026-12-26). In goal-2 tables made from now on, the guards on 250 m wind steps and on low Ri compare members and balloons at the same reported heights, and that reading decides; the old one is printed beside it. The table 0xde stays as written (goal 2 not met, three guards missed). In the code since 0xfd.

### D-33 Forecast members for several places: on by default? (2026-12-26)
- Question: when a forecast run asks for several places at once, should the members of nearby places be tied (fc.01)? One place alone stays exactly as now.
- Numbers (2022, blind; same signs on 2021): difference between two places up to 600 km apart, days 7-10, 6-16 % better than separate seeds and 18-22 % better than one shared seed.
- Trade-off: at 1000-1500 km wind differences are about .5 % worse than with separate seeds. Recommendation: yes. Default until answered: stays an option, off.
- Answer: **yes** (user, 2026-12-26). Forecast runs for several places tie the members of nearby places by default (fc.01); one place alone stays bit for bit as now. State of the code: `sample_places` already ties by default, but the public API takes one place per call; the call for several places, `global_atmosphere_places`, is in since 0xfd.

### D-34 Rougher forecast members: on by default? (2026-12-26)
- Question: should forecast members carry balloon-like small-scale variation, the north/south mirror and the random size per height block (fc.10)?
- Numbers (2022, blind, days 4-10; same signs on 2021): wind shear error 0-12 km -18 %, 0-18 km -38 %; soundings above the 95 % limit from 35-51 % down to 8 %; tie between poleward wind and temperature from about 0 to near the balloons.
- Trade-off: mean wind 2-6 km .3 % worse. In the south one lead group misses the balloon tie by .055; the registered limit for one group is .10, a stricter reading would ask .05. That reading was fixed after a 2021 trial and before 2022.
- Recommendation: yes. Default until answered: option, off.
- Answer: **Yes** (user, 2026-12-26). In the code since 0x102, for the judged lead days 4-10; days 0-3 stay as served until they are scored.

### D-35 Retest of the turned departure with a low-Ri line per height band? (2026-12-28)
- Question: may `depart-turn-nofade` (dr.48) be tried again on seeds 202 and 303, with low Ri judged per height band instead of as one pooled share?
- Numbers (seed 101, 2019-21): wind tie below 1 km .811 -> .776 (balloons .720), CRPS not worse, 10 m above 8 m/s 1.18 -> 1.28 (limit 1.35); pooled low-Ri share .225 -> .253 (limit .229), missed. claude3: most of the rise is at 100-500 m and goes towards the balloons (227 -> 266 per 1,000, balloons 344); 500-1000 m is 3.5 % worse.
- Trade-off: the pooled line may be a poor measure here, but the new line comes after the result, seed 101 would meet it, and the cases are the same. Two more seeds test training chance only. Cost about 2 hours GPU (four trainings).
- Option A: the retest above. Option B (claude3, task_103 and proactive_077, added 2026-12-28 03:15): the same comparison on 1995-2000 (`b5e`), fit 2001-2018, seed 101, two new trainings (reference and arm, T factor 1.0), about 1 hour GPU. This idea was never scored on those years. Rule in task_103 section 4, fixed before any score.
- Limits of B: the height-band line was still chosen after seed 101; one seed; no real-sounding rows in the base; the background climatology includes 1995-2000 in both arms.
- Recommendation: **B instead of A.** Seed 101 stays FAIL either way; a pass makes the idea a candidate for the stack, a miss closes it. Default until answered: not run.
- Answer: yes, option B (user, 2026-12-28). Queued as 0x10e. Result 0x110: FAIL on low Ri at 3-6 km (+8.8 %, limit 5 %); the idea is closed.

### D-36 Start Wave 3, the retrain with data up to 2021? (2026-12-28)
- **Numbers:** step 2.3 passes on three seeds (0x115). Against its controls the wind error at 0-1 km falls by .71 % (u) and .42 % (v); over all heights the u gain of .17 % is not confirmed. T unchanged.
- **Trade-off:** three more years of training data, but 2019-21 can then no longer choose settings, and the result is judged on DEV 2022-23, which costs a look at those years. The gain carried in is small.
- **Recommended:** yes, in two steps: first merge the 2.3 settings into the three Wave 3 configs (they do not hold them yet) and write the DEV rule; then train seed 101, and seeds 202 and 303 only if it passes.
- Default until answered: Wave 3 stays off. Answer:

## Four extra items (user, 2026-12-25)

1. **Faulty 10 m wind (SFM00068816, 2022-07-30).** Done as one filter for all splits, not by row: library 1,043 of 11,593,833 (to 2018), 229 of 1,283,829 (2019-21), 264 of 864,464 (2022-23); training pairs 93 of 677,132 and 19 of 79,680; case sets 0 on b5, b5n, sel, arm, armfit, cn, gru and t40, 1 on dev (SFM00068816, 2022-07-30 00Z), 2 on t41. Off by default in old code, on for new judges. In the training build the wind at 10-200 m of a dropped sounding goes too, because those levels are interpolated from the faulty report.
2. **Personal paths.** Docs and logs done (08609b66), 297 scripts done (f61ded45, every script checked for syntax and folder). Left on purpose: name in `LICENSE`, the public repo address, 3 path lines in `flight_sim_trial/`, the scrub patterns in `scripts/chat_results.py`, one external review PDF.
3. **Push.** Not done. Grep check 2026-12-25: 0 personal paths outside `flight_sim_trial/`, 0 absolute Earth-GRAM values in docs, logs and evidence files. **Open:** `flight_sim_trial/results/gram_flights_0..3.csv` and `.log` hold absolute per-flight values and are already public (pushed before); old commits keep the old texts. Waiting for the user's word.
4. **`Questionstoasklater.md`.** Done: 7 open questions left, full old text in `archive/docs/Questionstoasklater_2026-12-01_to_12-12.md`.
