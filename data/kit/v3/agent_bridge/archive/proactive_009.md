# proactive_009: Same-balloon T and RH in the fine-tune target

written 2026-12-24 22:30; check it before use

# Proposal: one balloon per training row for T and RH

## 1. id_and_title
- id: same-balloon-t-rh
- title: Give the fine-tune the T of the same balloon as its RH, and stop adding a random other balloon's T

## 2. target_bottleneck
- target: The tie between temperature steps and humidity steps from 1 to 8 km (dry air inside and above inversions). No open issue names it; found in this hunt.
- gap: corr(dT/dz, dRH/dz) at 1-3 km on b5 2019-21, 171 cases: balloons -.62, mr16_s100 -.18. At 0-1 km -.59 against -.31, at 3-8 km -.32 against -.10.

## 3. thinking_move
- move: CONFOUNDED_RESCUER

## 4. exact_math_and_mechanism
- equation: today, above 1 km: T_target = T_ERA5(row) + b*d_T(balloon j), RH_target = RH_balloon(row), with b = 1 in 70 % of draws and j a random balloon of the same zone and month. New: T_target = T_ERA5(row) + [d_T(row) - station-month mean of d_T], RH_target unchanged, no random d_T. The random u and v departures stay as they are.
- shapes: target (batch, 179) unchanged; T block (batch, 44), RH block (batch, 44) in ln(T - Td + 1).
- fixes: FIXES. The row holds the T of one day and the RH of another; the net learns the weak tie it is shown. Nothing is corrected after sampling.

## 5. code_insertion_point_and_shipping
- insertion: No change to the trainer. Config: `depart_vars` without T, read at tempest/generator/train.py:577 (`depart_tables`) and used at tempest/generator/train.py:1712. Data: an overlay with the same cond as today's `..._uvrhT1kdb_..._tle2018.npz`, whose `base_npz` names the full-column file `rebuild_balloon_ft_uvrhTdb.npz` (same 667,358 rows in the same order, checked on point and hour), rebuilt first as said under "Not checked".
- flag: depart_vars = ["u", "v"] in a new config on top of mr16_s100; T must also leave depart_var_scale, depart_scale_zmin, depart_scale_zmax and depart_scale_smooth, or the asserts stop the run. Defaults stay bit for bit.
- onnx: 0 added (training only)
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: unchanged (training only); member 0 stays the same for M = 1 and M = 100

## 6. graveyard_clearance
- nearest: BR1a (own T over the full column: TIE on T, not adopted) and T59s (random RH departure from the shared bank: FAIL, cost u, v and T .5-1.5 points)
- difference: BR1a kept the random T departure on top, which leaves the 1-3 km tie of the target at -.43 instead of -.53; I found no T-RH score of it. T59s added random departures; this one removes one. The slop graveyard has no entry on this.

## 7. falsifiable_prediction
- metric: corr(dT/dz, dRH/dz) at 1-3 km, raw model, from -.18 to -.40 or stronger; at 3-8 km from -.10 to -.22 or stronger
- flight: b5 cases 2019-21, all heights 1-8 km; largest effect in layers where T rises with height
- why: mr16_s100 reproduces the tie of its own target (-.18 against -.20 at 1-3 km), so the target is the limit

## 8. discriminating_screen_2019_21
- data: b5 cases 2019-21, seed 100, fit through 2018, paired with mr16_s100; T and RH of the same members (the stored member files hold no RH, so it must be saved or sampled again)
- hours: 0.8
- pass: 1-3 km tie -.40 or stronger with the paired 95 % range clear of mr16_s100, and no u, v or T cell more than 1 % worse with its range clear of 0
- fail: 1-3 km tie weaker than -.40, or any u, v or T cell more than 1 % worse with its range clear of 0

## Cause
Measured on 20,000 fine-tune rows of 2005-18 through the repo's own `depart_tables` (50,000 bank rows), 95 % ranges by point:

| target | tie 0-1 km | tie 1-3 km | tie 3-8 km |
|---|---|---|---|
| today | -.34 | -.20 [-.21, -.19] | -.09 |
| today without the random T | -.45 | -.29 | -.15 |
| BR1a (own T + random T) | -.34 | -.43 | -.27 |
| **new (own T, no random T)** | **-.45** | **-.53 [-.55, -.52]** | **-.35** |
| members of mr16_s100 (2019-21) | -.31 | -.18 | -.10 |
| balloons (2019-21) | -.59 | -.62 | -.32 |

The members sit on the "today" line in all three layers. This points to the data, not to the loss (unlike the wind-T tie of task 007). The rows and years of the two halves of the table differ, so compare sizes, not second decimals.

## Test after the cheap screen
Seeds 200 and 300 under rule S, then the RH score on b5.

## Ceiling, cost, risks
- **Small in the gates.** b5 scores u, v and T only, so expect about 0 there; BR1a was a tie. The gain is in joint T-RH.
- **No fault found in refractivity.** Share of 1-3 km layers with dN/dz below -100 per km: balloons 2.7 %, members 2.2 %, and the range of the difference includes 0. Do not sell this as a radar-ducting fix. I rank it below dr.25, dr.14 and layer-cross-score.
- **Main risk: T spread.** The random T departure was also there to widen T. Without it the target sd within zone and month falls from 6.24 to 6.16 K at 5 km and from 5.75 to 5.64 K at 9 km. The spread of T within a case could fall more.
- Base training keeps its own weaker tie (ERA5 RH, random T). I leave it alone because T59s shows that touching the shared bank is costly.
- Cost: one fine-tune (mr16_s100 trained in 21.8 min) plus one bench.

## Toy check
The table above is the check: the real target builder on real rows, no training.

## Not checked
- **Possible leak, also in mr.16 today:** the station-month T means in both files come from rows up to 2021 (`debias_departure.py`: "Only rows <= 2021 exist in these files"), so 2019-21 enters a fit meant to stop at 2018. In today's file it touches T at the lowest heights (balloon T up to 1 km, then faded out over 2 km); in the new file all heights. Rebuild the means on rows up to 2018 before this screen. I did not measure the size of the effect.
- No training was run, so the prediction rests on the net following its new target as closely as it follows today's.
- The hours are an estimate.
