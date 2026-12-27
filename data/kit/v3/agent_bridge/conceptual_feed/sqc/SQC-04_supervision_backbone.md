# `SQC-4` — Status Quo Challenger Wave #4: Is ERA5 + Random-Day `depart_bank` + `ft_anchor` Splice Optimal?

Pass 29 (`ATMOS_DYNAMICS` / `INFO_STATS` / `SEAM-1..2`) | Date: 2026-12-25 | Zero compute, read-only repo checks.
Tags: `[VERIFIED_REPO]` | `[VERIFIED_LIT]` | `[DERIVED]` | `[CONCEPTUAL]`.
*Scope note: Zero overlap with `task_013` (arm G/H polar winter T / low-Ri ceiling) or `iss.49`'s upcoming `claude3` test (`depart_zone_scale` vs per-row offset).*

## 1. Steelman Case FOR the Status Quo (`train.py:1578-1650`, `t6a_depart10`)
- Adding `depart_bank` (`t6a_depart10`) gave the single biggest jump in V3 history (`vario u/v/T -9.0/-17.0/-4.2%`, `jetmax -8.3%`, `minT -7.0%`, `miss 5-95` `.181/.194/.223 → .146/.146/.169`; `docs/results/REBUILD_LOCAL_EXPERIMENTS.md:149-155`).
- `ft_anchor_splice` (`SB11`) prevented the sparse balloon fine-tune from drifting away from the base net's broad upper-air climatology (`11–18 km`).

## 2. Attack — Why `SQ-04` Is the #1 Root Cause of Compensating-Patch Cascades (`[VERIFIED_REPO]`)
Nearly **every major failure in `0x63–0x6f` and `iss.45–49`** is a downstream symptom of gluing *random-day* balloon-minus-ERA5 departures onto ERA5 and *splicing* an independent base-net draw above 11 km:

| Fault | Exact Measured Symptom | Root Cause in `SQ-04` |
|---|---|---|
| **`iss.12` / `iss.16` / `0x63`** | 5.5% invented unstable layers aloft (`53–58` per 1000 vs balloons `3–7`) | Random-day `T` departure added to an unrelated ERA5 profile |
| **`0x6a` (`dr.40` arm B)** | Nets lack stability–shear pairing (`low Ri -25%` by spread only) | `T` and `(u, v)` departures decoupled / mismatched against base day |
| **`iss.45` (`0x69`)** | `5 K/km × (oro − station)` frame shift (`40%` of raw T bank variance at 5 km!) | Station-height balloon offsets mixed into grid-height ERA5 targets |
| **`iss.49` (`8e7d0d9e`)** | Removing site offsets stripped **`71%` tropical T bank variance** (`1.33→0.72 K`, mid `29%`, polar `15%`), pushing `outside 5–95%` `.132 → .170`! | Site bias (`b_site`), frame error, and weather noise were conflated inside one scalar `depart_var_scale = 1.4` |
| **`iss.08` / `0x68`–`0x6d`** | `T > 11 km` splice erased tropical T link (`+.145 → -.291` once un-spliced!) | Independent base-net draw grafted onto the balloon's lower column |
| **`0x6d–0x6f` (`task_012`)** | Polar winter fine-tune memorises ~13 stations / training days (`recall gap 28 → 5 pts` when daily indices dropped in arm G) | Two-stage fine-tune fits a 2.8 M-param net to tiny station counts (`3,724` rows >60°S winter) |

*(Notice the exact compensating-patch chain: `depart_bank` → `depart_var_scale` → `depart_scale_anom` → `depart_scale_smooth` → `depart_stab_n2` → `siteT10` → `ft_anchor` → `ft_anchor_taper` → `ft_anchor_fade` → `layer_weight`!)*

## 3. Three Genuinely Different Supervision-Paradigm Alternatives (`[DERIVED][VERIFIED_LIT]`)

| Alternative | Core Replacement Mechanism | Prior-Art Clearance | Target Seams / Issues Killed |
|---|---|---|---|
| **A1. Unified Multi-Fidelity `H(x)` + `mr.31` Random-Effect Site Term** *(deletes BOTH `depart_bank` & `ft_anchor`!)* | One unified generator trained jointly on: **(i)** ERA5 rows scored through differentiable smoother `obs_op_matrix` (`train.py:238`), **(ii)** raw balloons scored through `op_mask` (`mr.30`) with **zero `depart_bank`**, and **(iii)** explicit hierarchical site random effect `α_site ~ N(0, Σ_site)` (`mr.31` `site_effect` — **never** baked into weather spread!). *(Literature: differentiable observation operators + Empirical Bayes random effects for site bias.)* | Distinct from closed **`balloon-in-base`** (`0wb/0wc`, `ideas.jsonl:20`: mixed raw un-separated balloons *without* `obs_op`, `op_mask`, or `mr.31`!). Honors `retire-departure-bank` (`ideas.jsonl:168`): **`"never without mr.31"`**. | `SEAM-1` (`iss.12`, `iss.16`, `iss.28`, `iss.42`, `iss.49`) + `SEAM-2` (`iss.08`) + `task_012` two-stage memorization! |
| **A2. Conditional Paired `(T, u, v)` Residual Decomposition (`b_site + r_weather`)** *(replaces random-day `depart_bank`!)* | Decompose `<= 2018` grid-frame residuals (`frame_departure.py`, `iss.45`) into **`δ = b_site + r_weather(ERA5_state)`**: fit low-variance site offset `b_site` (random effect, drawn **once per unseen site** as epistemic uncertainty) separately from **joint `(T, u, v)`** residual `r_weather` matched by `(N², |S|, RH, band)` — **never** adding an independent random-day T profile to an unrelated ERA5 wind/lapse state! | Distinct from linear `dr.14` (`depart_cond`) and scalar `dr.25` (`0x63`, which lacked `(u, v)` pairing & site-offset split). Zero overlap with `iss.49`'s upcoming `depart_zone_scale` vs per-row offset test. | `iss.12`, `iss.16`, `iss.45`, `iss.49`, `0x6a` stability–shear pairing! |
| **A3. Marginal-Only Base Anchor *(deletes destructive `ft_anchor_splice`!)*** | Keep the 2-stage fine-tune (`y_balloon` **un-spliced** across ALL `0–18 km` heights so real trop–strat coupling stays intact!) while anchoring **ONLY `14–18 km` band marginals** `(μ_ft − μ_base)² + (σ_ft − σ_base)²` (or marginal 1-D CRPS/energy distance per height band) to the frozen base net! Zero cross-height overwrite, zero data masking above 11 km! | Distinct from **`dr.24` (`ft_anchor_pair`)**, which matched *member-to-member* above the seam and masked data targets above 11 km (`V3_SPRINT_PLAN:1056`). Also orthogonal to `task_013` (arm G/H polar winter T / `ss_link_weight` / `layer_cross_weight`). | `SEAM-2` (`iss.08`, `iss.07`, `iss.19`, `0x68` tropical T-link wipeout) without starving data above 11 km! |

## 4. Horizon B Clean-Sheet Implication & Strategic Ranking
- **`A1` (Unified `H(x)` + `mr.31` Random Effects)** is the **flagship Horizon B (`V4`) supervision architecture** — it deletes the entire 10-knob patch chain (`depart_bank` + `ft_anchor`) in one principled statistical model. *(Needs `mr.30` `op_mask` + `mr.31` `site_effect` + `iss.45` `frame_departure.py` + `iss.46` bad-lon fix first — exact post-V3 clean-sheet blueprint!)*
- **`A3` (Marginal-Only Upper Base Anchor)** is a crisp **Horizon A** test once `task_013` / `arm G/H` settle — zero runtime cost, zero extra bundle bytes, directly eliminates the `SEAM-2` splice contradiction!
- **Status update:** **`SQ-04`** marked **`cracked`** (systematically exposed by `0x63–0x6f` + `iss.45–49`!).
- **Next:** Pass 30 = **`META_SYNTHESIS #5`** (refresh `EXECUTIVE_BRIEF.md` v5 with `proactive_018` live kill, `DATASETS.md` v2, `PUZZLES.md`, `SQC-04`, and `M9` status; sync ALL docs to `conceptual_feed/`!). Pass 31 = **`CRUCIBLE #4b`** on repaired `dossiers/last-block-state-noise-m9.md` (`outbox/` unread `proposed = 0`, ready to hand off immediately if `PASS`!).
