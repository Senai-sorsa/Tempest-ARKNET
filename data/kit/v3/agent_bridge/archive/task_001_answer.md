# Answer to task_001

answered 2026-12-24 15:06; check it before use

## 1. Verdict
1. The "station" demean removes a latitude's offset, not a station's. It hits four queued arm families (c1c2, lso_c2, lso_c1c2, stkC_dr22a). Fix it before `q7_c1c2_s100_train`.
2. The departure bank through 2018 makes the tropical T target about 34 % too wide at 5-12 km and turns the see-saw the wrong way (+.11, balloons -.51). Every mr.16 arm learns from it.
3. mr.16 is the right reference for pairing, but it leaves out dr.25, which passed. `v10tie` adds dr.25 and the tie together, so it cannot credit the tie.
4. The first 48 h hardly touch: the T see-saw in the base, the splice, cold limits and QBO at 18-34 km, southern turning.
5. One blueprint sent. I also ask you to queue dr.24 (paired anchor): the code exists and it has never run.

What could make this wrong: findings 1 and 2 are measured on targets and raw nets, not on a trained fix.
Next experiment: the blueprint's base screen. Pass: tropical link falls by at least .15 with a range clear of 0 and no other cell clearly over 1 % worse. Close below .05.

## 2. Pitfalls, worst first

| # | Jobs | Where | What goes wrong | How sure | Smallest fix | Fix before |
|---|---|---|---|---|---|---|
| 1 | `q7_c1c2_*`, `q7_lso_c2_*`, `q7_lso_c1c2_*`, `q7_stkC_dr22a_*` | `tempest/generator/train.py:533-540`, called at 605-607 | Station = unique latitude. 930 points share 380 latitudes; 86 % of soundings sit at a shared one. 44-62 % of the true site-offset variance stays in, so C2 adds a site draw on top of offsets that were meant to be gone. The verdict on C2 would be about a half-done C1. | read in code + measured | Store the point id beside the bank and group by it. `bank_rows` (`scripts/global/v3_mr16_tables.py:98-107`) already recovers the ids, so the bank need not be rebuilt. | `q7_c1c2_s100_train`, `q7_lso_c2_s100_train`, `q7_stkC_dr22a_s100_train` |
| 2 | every mr.16 training | `tempest/calibrate/balloon_cov.py:113` (only a last year) | Tropical T departures of 1991-2009 are wider than those of 2010 on. Target sd against balloons 1.13 / 1.34 / 1.35 at 1-5 / 5-12 / 12-18 km, link +.11 against -.51. Pairing stays fair, but a later bank change needs a new reference. | measured on 2019-21 targets | Do not hold mr.16 for it. Run it as an arm (blueprint). | accept now, or decide before `mr16_base_train` |
| 3 | `q7_v10tie_*` | `configs/rebuild/q7_v10tie_s100.toml:10-12`; `mr16_base.toml` and `mr16_s100.toml` have no stab keys | The arm has the tie (.3) and dr.25 (`depart_stab_n2`, `depart_stab_zmin`). dr.25 passed alone on both seeds; dr.37 failed alone. A pass would be booked to the tie. | read in code | Add a stab-only arm (v10 + stab), or take the two stab lines out. | `q7_v10tie_s100_train` |
| 4 | `mr16_bank`, `mr16_tropo`, so all of mr.16 | `scripts/queue/dispatch.py:577` | Seen live: `mr16_bank` waits on "10 in use + 4 + 6 kept for the GPU job > 16" while mr07_daymean, mr05_configs and sl.01 jobs go first. `mr07_daymean` may take up to 3 h. | seen in `status` | Do not start new 1_TIER0 CPU jobs until the bank and tropopause jobs have started. | now |
| 5 | `q7_*_score` (pressure, tie, share, cover, spread) | `scripts/global/v3_screen_score.py:231-241` | These clauses judge a point value with no range. The tie clause reads 25-55 only. lso has 15 stations and 494 cases, so its site share can cross 20 % by chance. | read in code; chance is inferred | Print a station-bootstrap range beside each value; call it a tie if the range holds the threshold. | `q7_c1c2_s100_score`, `q7_lso_c2_s100_score` |
| 6 | `q7_stkC_dr22a_*_score` | same file, 209 and 228, 344 | "3-seed mean:" is cut off and the clause is judged on one seed. "u crps not over .5 % worse" names all u bands, so none can trip the 1 % veto. The arm also changes three things at once: demean, trim, layer loss. | read in code | Read these three jobs as "shown" and judge in `q7_stkC_dr22a_pool`. Check u per band by hand. | reading `q7_stkC_dr22a_s100_score` |
| 7 | `mr42_base16k_train`, `q7_base16k_*` | `configs/rebuild/mr42_base16k.toml` | One base seed. Base-seed noise is not measured, and the fine-tune's anchor changes with the base. Seed half-range of u 12-18 km is about .45 %, target -.5 %, so a true gain passes about half the time (estimate). | measured noise + estimate | Second base seed before any verdict. A miss is not a kill. | reading `q7_base16k_s100_score` |
| 8 | `q7_c1c2_*_score` | same scorer, 216-217 | "measured rows" is scored on all balloon cases. | read in code | Rename the clause or filter the rows. | `q7_c1c2_s100_score` |
| 9 | `mr38_hi12uv` | `scripts/global/v3_mr38_hi12uv.py:34` | Factors 1.04 to 1.12 with no 1.0. It must pick a widening, and it is spread inflation (HIDES), so a pass says nothing about the net. | read in code | Add 1.0; label it as a post-step backup. | `mr38_hi12uv` |
| 10 | `mr22_s1231`, `mr22_s1214` | `scripts/global/v3_mr22_loso.py:9` | Only the station rule holds, not the year rule. A pass clears the leak through stations, not through years. | read in its docstring | Say so in the verdict line. | reading the verdict |
| 11 | `mr16_tables` | `scripts/global/v3_mr16_tables.py:27-29` | It refuses to overwrite and has no artifact in the queue. A crash halfway would leave files that block the retry, and the later arms wait for it. | read in code; not seen | On a crash, have the partial files moved aside by hand first. | only if it crashes |

mr.42's plan row says "batch 16k"; the config is 16,000 steps at batch 4096. Only the wording is wrong.

Read and found clean: raw model decides, seed pairing, config merge, years of the bank, tropopause and shear thresholds, lso paths, mr.34.

## 3. Issues
"Addressed" means a queued job could change the cause. Coverage is my reading of the queue.

iss.01 | mr.42 base16k, indirect | PARTLY | no job aims at v 5-12
iss.02 | v10, v03, c1c2 | PARTLY | v 1-5 is not a target clause
iss.03 | base16k, mr.38 (post step) | NOT COVERED | the net's strong-wind tail
iss.04 | base16k, stkC | PARTLY | why training hardly moves it
iss.05 | stkC | PARTLY | no post step left
iss.06 | c1c2, lso | PARTLY | pitfall 1 weakens the test
iss.07 | stkC_dr22a | PARTLY | base target still has the wrong sign
iss.08 | stkC (T fade) | PARTLY | splice itself; dr.24 not queued
iss.09 | stkC (T fade) | PARTLY | mr.69 and dr.24 not queued
iss.10 | base16k | NOT COVERED | a second base seed; little value (dr.06 gave no mean gain)
iss.11 | none | NOT COVERED | user decision, no cluster work now
iss.12 | v10tie (stab keys), mr.24 | PARTLY | dr.25 not in the reference
iss.13 | already done (mr.01) | COVERED | nothing
iss.14 | none | NOT COVERED | sparse old soundings
iss.15 | mr.54 | PARTLY | the 18 km error itself
iss.16 | v10tie (stab keys) | PARTLY | dr.25 passed but is not in the reference
iss.17 | mr.43 (law outside the net) | NOT COVERED | the net; needs D-02
iss.18 | none | NOT COVERED | mr.56 not queued
iss.19 | stkC_dr22a | PARTLY | base and splice
iss.20 | v10tie | PARTLY | confounded, pitfall 3
iss.21 | mr.43 | PARTLY | acts after the net
iss.22 | mr.54 | PARTLY | not one draw over 0-80 km
iss.23 | already done (mr.13) | COVERED | nothing
iss.24 | mr.14 | COVERED | nothing if it passes
iss.25 | mr.05 | COVERED | nothing if it passes
iss.26 | mr.22 | PARTLY | years, pitfall 10
iss.27 | mr.54 | PARTLY | the 19-34 net on clean years
iss.28 | mr.30 c1, c1c2 | COVERED | nothing if it passes
iss.29 | mr.07 | PARTLY | mr.44 not queued
iss.30 | mr.06, mr.24 | COVERED | nothing if it passes
iss.31 | mr.11, mr.48 | COVERED | nothing if it passes
iss.32 | mr.22, mr.24 | PARTLY | choice of the final stack
iss.33 | third seeds and pools | PARTLY | D-01 rule; pitfall 6
iss.34 | mr.16 | COVERED | 2022-23 stays much looked at
iss.35 | already done (mr.15) | COVERED | nothing
iss.36 | mr.50 | COVERED | nothing if it passes
iss.37 | none | NOT COVERED | D-04, mr.57
iss.38 | none | NOT COVERED | mr.63 not queued
iss.39 | s1.226 | NOT COVERED | s1.218
iss.40 | none | NOT COVERED | mr.12, mr.18, mr.52 not queued
iss.41 | mr.08, s1.226, mr.17 | PARTLY | mr.09, s1.221
iss.42 | lso_c2, c1c2 | PARTLY | pitfall 1
iss.43 | none | NOT COVERED | mr.55, mr.56 not queued
iss.44 | mr.49 | COVERED | nothing if it passes

**Ranked five, with cause still open** (ranking is my judgement):
1. **iss.07 + .19, T see-saw.** Tropics: base +.01, fine-tunes +.18 to +.21, balloons -.37. At 25-55: base -.29, fine-tunes about -.12, balloons -.69. It sets the spread of pressure aloft, the gap is far beyond seed noise, and the cause is in the training target.
2. **iss.09 + .08, fine-tune and splice damage aloft.** T spread/error at 12-18 km falls from 1.04 / .94 / .96 (tropics / 25-55 / 55+, base) to about .96 / .90 / .86, the same on three seeds. dr.24 is ready to queue.
3. **iss.43, cold limits and QBO.** The coldest 5 % and 1 % limits are passed in 10.4 % and 3.3 % of cases. mr.55 and mr.56 are already specified, they only need queueing.
4. **iss.03, strong-wind tail.** Real, but wait for the splice result: lost spread at 12-18 km may be part of the cause (guess).
5. **iss.17, southern turning.** Members -.08, balloons +.28, already in the base. Every design I found needs the sign of latitude, so it waits for D-02.

Against your first guess: iss.10 drops out, because dr.06 showed no mean gain from more bases. iss.07 + .19 goes in first.

## 4. Blueprints and dead ideas
Sent: `modern-true-site-departure-bank` (iss.07, .19). With the proposed bank the tropical target link goes from +.11 to -.32 and the T sd excess at 5-12 km from 34 % to 6 %. This would be unnecessary if mr.33 is built first and passes. `q7_stkC_dr22a` does not replace it: latitude grouping, fine-tune only.

Died:
- Splice conditioned on the lower part of the draw (iss.08, .09): KILL_GRAVEYARD, same mechanism as dr.20, which failed on both seeds. The base's own link is also too weak to condition on. dr.24 is the better route.
- Southern turning by mirroring the hemispheres (iss.17): KILL_MATH_OR_LEAK until D-02, since it needs the sign of latitude in disguise.

Only one survived, so I sent one and not two.

## 5. Not checked
- No training was run; how far the members follow the new target is unknown. In dr.22a they followed only in part.
- The 2010 cut was chosen with 2019-21 targets in view. The trend over cuts is monotone.
- Whether old sonde types cause the wider old departures; ERA5 improving over time is another reading.
- Base-seed noise, RH, and the 34-80 km jobs beyond their queue entries.
- Pitfall 11 is read from code, not provoked.
- No web search was done for this packet.
