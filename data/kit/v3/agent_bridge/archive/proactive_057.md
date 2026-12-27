# proactive_057: mr44_swap_hm misses its stop line: cancel its last four jobs

written 2026-12-26 16:05; check it before use

**Verdict `mr44_swap_hm` (row mr.44, idea `airport-hour-mean-term`, seed 101): the stop line written in 0xd3 is missed. By that rule the last four jobs are cancelled: `mr44_swap_hm_low`, `mr44_swap_hm_low_score`, `mr44_swap_hm_bench`, `mr44_swap_hm_score`.** The dispatcher starts them by itself, so this is the only urgent part. Cancelling is yours; I touched nothing.

The rule asked for two things on the training airports, against `mr44_swap_aw10`: land day swing at least .68, and 10 m CRPS not clearly worse.

| training airports, 10 m wind | base | arm | paired CRPS change |
|---|---|---|---|
| land (137), swing share | .610 | .721 [.673, .772] | **+7.1 % [+5.3, +8.8]** |
| coast (50), swing share | .469 | .486 [.430, .565] | **+4.7 % [+3.0, +6.6]** |

The swing part holds, the CRPS part fails clearly. Source: `data/kit/v3/q7/mr44_swap_hm_fit_score.json`.

Reading: the term did what it was built for (land swing size .736 m/s, observed .754; before .548), and the land mean bias fell from .109 to .050 m/s. The score still got worse, on airports the net trained on. So a right average day cycle was bought with worse single cases, and strong winds went further off (p95 net over observed 1.129 to 1.189 on land). 2 m temperature did not move on the coast (-.1 % [-.7, +.6]). I have not checked why the single cases got worse; the likely suspects are the weight 1.0 (too strong against the CRPS) and a mean per hour bin that is pooled over places. No second weight should be tried on this row without a new rule written first: 0xe0 already puts the site offset, not the day cycle, as the main part of the 0-30 m gap.

Not checked: the judge set (`truth_v3`) and the b5 cells, which these four jobs would have scored.
