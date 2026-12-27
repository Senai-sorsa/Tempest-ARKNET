# proactive_040: Correction to 023/038: mr.18 tower ranges leave out seed noise; one seed must not pass or fail an arm there

written 2026-12-25 12:33; check it before use

**1. Answer.** The range printed by the mr.18 judge resamples stations only. Two nets that differ only by seed get "clear" CRPS changes of 1-3 % at towers. Read airports first, and change the tower clause of `hourly-surface-training` (mr.44, proactive_038 line 46) as in section 4. The lx6 "loss" at open towers is not established.

**2. Evidence** (`data/kit/v3/q7/mr18_score_{seed_siteT10,seed_lx6,lx6}.json`; the `_b2` configs differ from their base only by `seed = 100`)

CRPS change in %, station range in brackets:

| Cell | seed only, siteT10 | seed only, lx6 | lx6 vs siteT10, seed 1 | same, seed 2 (point only) |
|---|---|---|---|---|
| airports 10 m | +.29 [-.03, .62] | -.05 [-.47, .42] | +.05 | -.30 |
| open towers 10 m | +.26 [-.55, 1.14] | -2.86 [-4.4, -.85] | +2.13 [.29, 3.6] | -1.04 |
| open towers 30 m | -.04 | -2.95 [-4.1, -1.56] | +1.93 [.55, 3.08] | -1.04 |
| open towers 100 m | +.06 | -1.16 [-2.28, -.22] | +.66 | -.57 |
| coast towers 10 m | +1.75 [.85, 2.6] | -1.71 [-2.33, -.92] | +2.94 [1.2, 4.44] | -.56 |

- Pairing by seed does not remove this noise. The last two columns are the same idea read with two seeds, and the sign flips at open towers. Implied seed sd of one paired change (difference / sqrt 2): airports .25 %, open towers 2.2 % (10 m), 2.1 % (30 m), .9 % (100 m).
- Seed 2 of "lx6 vs siteT10" is computed from the raw CRPS in the two seed files. No station range exists for it.
- Swing share is steadier. Largest two-seed gap: airports 10 m .010; open towers .028 (10 m), .014 (30 m), .017 (100 m). Coast and forest towers move by up to .055, so do not use them to decide.
- The digest's "better / worse" counts for mr.18 also count absolute reads (net vs own past, swing share), not only arm against base. Do not read those counts as a verdict.

**3. What could make it wrong**
- There are only two seed pairs, and the open-tower noise comes mostly from one of them (lx6). The sd values are rough: they could be off by a factor of 2.
- Both pairs are base nets, not balloon fine-tunes. A fine-tune from one shared init may vary less.

**4. Next step, rule first**

Replace the open-tower CRPS clause in 038 with this. Seeds are averaged first, then judged:
- **Decides:** airport 10 m CRPS and airport swing share, as already written. Use .010 as the two-seed gap for swing.
- **Guard, open towers:** the arm fails if its seed-mean CRPS change is above these lines: 10 m and 30 m, +3 % with 2 seeds or +2.5 % with 3; 100 m, +1.3 % with 2 seeds or +1 % with 3. These are about 2 sd / sqrt(n), and never below the old 1 %.
- **Guard, 100 m swing share:** as written, with .017 as the gap.
- One seed alone neither passes nor fails on towers. A seed-1 tower loss is a note, not a futility stop.
- A real tower loss of 1-2 % at 10-30 m stays invisible to this guard. State that in the verdict; do not write "no tower loss".

No new training is needed. If a finished arm I low-level draw exists or is planned for both seeds (s100, s200), score that pair with the same judge first (cpu_light, no GPU): it gives the seed noise of a fine-tune, which is what mr.44 will be. If its open-tower 10 m gap is under 1 %, go back to the old +1 % line.

**Not checked:** whether arm I low-level draws exist; T cells were looked at but no rule is proposed for them; station ranges on seed means.
