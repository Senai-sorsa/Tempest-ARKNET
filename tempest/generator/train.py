"""Train the generator.

    python -m tempest.generator.train --data data/train/pilot.npz --out models/generator_pilot.pt [--max-year 2014]

The .npz holds `cond` (N, F) from features.features, `target` (N, D) = station-corrected profiles in
difference space (profiles.diff.to_diff per variable, flattened) followed by the surface fields, and `year`
(N,). Optional `cond_names`, `target_names`. Building it from the profile store is phase 6A work.
Validation = the last `val_years` years kept; `--max-year` drops later years for a walk-forward fold.
With `val_block_frac` > 0 it is instead that share of 14-day blocks drawn from every year (rows within 3 days
of a validation block are left out of training, weather remembers a few days), so training keeps the recent years.
Loss (training and validation) is scored on rebuilt profiles (differences summed back up, standardised), so
errors that pile up with height count: per-value almost-fair CRPS (as ECMWF AIFS-CRPS) + es_weight x energy score
/ sqrt(D), the second term keeping heights jointly consistent.
`members` (config) trains that many seeds side by side (one loop, each its own batches, noise and early stop) and
saves them in one file; Sampler splits samples evenly across them. On a GPU the normalised training rows live on the
GPU (float16, ~2 bytes x 192 columns per row) and the forward pass runs in bfloat16; validation stays float32.
`linear_features` (year and the ENSO/QBO indices) enter as straight-line effects, see model.Generator.
"""
import argparse
import copy
import hashlib
import json
import math
import ntpath
import os
import re
import signal
import struct
import threading
import time
import tomllib
import zipfile

import numpy as np
import torch

from tempest.generator.model import ANOM_COLS, Generator, afcrps, anom_basis, energy_score, fit_anom_table, make_generator, set_pair_mask
from tempest.generator.s25_losses import cross_corr_loss, energy_distance, energy_score_beta
from tempest.generator.sample import standard_pressure
from tempest.profiles.thermo import CP
from tempest.profiles.to_heights import HEIGHTS, PROFILE

DEFAULTS = dict(noise_dim=32, width=512, depth=4, m=4, crps_alpha=0.95, es_weight=0.1, step_weight=0.0, batch=4096, lr=1e-3, weight_decay=1e-4,
                arch="mlp",              # "tokens": attention along the 44 heights (IL-8); "mlp" is the adopted generator
                steps=20000, eval_every=500, patience=10, val_years=3, val_block_frac=0.0, val_rows=50000, seed=0,
                linear_features=["year", "oni", "wwv", "qbo30", "qbo50"],
                # Phase 2 keys, all off by default (see docs/plans/PHASED_PLAN.md):
                step_strides=None,          # e.g. [1, 2, 4, 8, 16]: CRPS on sums of that many height steps; weights share step_weight
                ema_decay=0.0,              # e.g. 0.999: evaluate and save an exponential moving average of the weights
                ema_warmup=False,           # audit D1-004: decay min(ema_decay, (1+step)/(10+step)) so early evaluations are not mostly the step-0 weights; off = constant decay
                superadiabatic_weight=0.0,  # e.g. 0.01: penalty on lapse rates above 9.8 K/km above 2 km
                superadiabatic_zmin=2000.0,  # RA23d, opt-in: the penalty's lower height (m); 2000 = as before
                superadiabatic_on="member",  # RA23f, opt-in: "mean" = hinge on the ensemble-mean lapse (member spread left alone)
                shear_tail_weight=0.0,      # e.g. 0.3: tail-weighted CRPS of the vector wind shear (strong-shear layers)
                product_pairs=None,         # IL-97: e.g. [["oni", "qbo30"], ["oni", "qbo50"]]: products of two linear features as extra straight-line effects
                interactions=False,         # F-14: slope network sees the driver columns too (driver x driver effects); mlp arch only
                antithetic=False,   # FIN-4 (blueprint, opt-in): training noise in +/- pairs [e1, -e1, e2, -e2] and the loss spread terms over cross-seed pairs only
                m_final=0, final_steps=0,   # F-15: draw m_final samples per row (instead of m) for the last final_steps steps: less noisy pairwise-spread gradients where the shape is finished
                low_weight=1.0,             # C4b: weight of the per-value CRPS at heights <= low_top_m (1.0 = off). It adds (w-1) x the MEAN over those columns, so their real boost is 1 + (w-1) x all columns / low columns: 1.2 at 10 m = x10, not x1.2
                wind_vec_weight=0.0,        # C4b: weight of an extra energy score on the (u, v) vector plus CRPS of the wind speed, both at heights <= low_top_m (0 = off)
                low_top_m=300.0,
                rh_loss_weight=0.0,         # F-19: extra CRPS on relative humidity in per cent (rebuilt from T and the dpd coordinate); only for dpd-target datasets
                rh_censor=False,            # I4 (INNOVATIVE_IDEAS F6): score the dpd coordinate censored at saturation (members below 0 = RH 100 % count as 0); only for dpd-target datasets
                train_rows=0,               # F-29: use a random subset of this many training rows (0 = all); lets the float32-storage comparison fit in GPU memory
                store_dtype="float16",      # F-29: "float32" keeps the GPU training rows at full precision (reference mode); "cpu" / "cpu_fp16" keep them in host RAM (float32 / float16) and move each batch to the GPU
                fill_mask=False,            # review 2026-11-07: heights that build_dataset --fill-top filled (above fill_top_idx) count 0 in the loss; needs a dataset built with --fill-top after 2026-11-07
                shear_tail_q=0.9,           # shear above this quantile of the training rows (per layer) counts in that term
                inv_tail_weight=0.0,        # RA78d, opt-in: threshold-weighted CRPS of the inversion strength (positive T step, K/km) in layers whose top is <= inv_tail_top; 0 = off
                inv_tail_top=500.0,         # RA78d: top height (m) of the layers that term covers
                inv_tail_scale=10.0,        # RA78d: K/km per loss unit
                ri_weight=0.0,              # BR5, opt-in: fair CRPS of asinh(Ri) per layer (Ri = N^2 / (S^2 + 1e-6 s^-2), a smooth signed log-Ri) in layers whose top is <= ri_top; 0 = off
                ri_top=3000.0,              # BR5: top height (m) of the layers that term covers
                ri_wind_only=False,         # BR5c, opt-in: the Ri term's gradient reaches only u / v (T detached), so it shapes shear without shifting near-surface T (BR5 / BR5b ran +0.5..+0.7 K warm at 10 m)
                ss_link_weight=0.0,         # dr.40, opt-in: cross_corr loss on (shear, N2) of the same layer, 1-12 km, against the clean balloon target; a within-case correlation, so shrinking either one earns nothing; 0 = off
                ddm_p=0.0,                  # BR2, opt-in: share of training rows given a bridge state of the target, s ~ U(0, 1); the rest get s = 1 (state 0, as at inference); 0 = off
                ignore_inputs=[],           # L3: input columns the network must not see (e.g. ["lat", "lon"]); they stay in the data for scoring
                holdout_fold=None,          # N1 (New_Plan 10.4): 0..3 = validation rows are this fold's 4 held-out years (holdout_years) and the network after the last step is kept (fixed step count). None = as before
                lr_mult={},                 # BR16b, opt-in: {"name prefix": factor} multiplies the lr of matching parameters (first match wins); {} = one group (as before)
                train_only=[],              # H1: with init, only parameters whose names start with one of these prefixes train (the rest frozen); [] = all train (as before)
                init=None,                  # N2 (New_Plan 10.4): path of a saved network to start from (fine-tune); its normalisation is kept. None = fresh start (as before)
                geo_sh=0, geo_siren=0,      # L3: spherical harmonics of degree geo_sh replace raw lat/lon inside the network (siren > 0: through a sine network)
                context_inputs=[],          # L3: input names routed to the context FiLM instead of the input layer (model.Generator context_cols)
                context_film_sep=False,     # L3: the context gets its own FiLM per block instead of being added to the noise embedding (model ctx_sep)
                geo_siren_w0=1.0,           # L3: SIREN first-layer frequency (1 = the scored L3-4 siren)
                terrain_head_inputs=[],     # L3: input names for the altitude-decayed terrain head
                terrain_head_cumulative=False,   # audit S5-001, opt-in: the terrain head's offset decays in profile space (cumulative), not per height difference
                terrain_head_true_site=False,   # H1b, opt-in: the trunk sees elev_site := elev_grid (as trained), only the head sees the true elev_site
                terrain_head_flow=False,    # RA75, opt-in: the terrain head also sees the trunk state and the noise (per-member offset)
                terrain_head_flow_state=True,   # RA75c, opt-in False: the flow head sees terrain + noise only, no trunk state
                obs_cond=False,             # RA77, opt-in: an observation head (model obs_head) trained on random partial profiles of the target (pad / 0-400 m / old sonde)
                obs_cond_p=[0.25, 0.25, 0.25, 0.25],   # RA77: share of rows with no obs / 10 m pad / 0-400 m profile / old full sonde
                obs_sigma_range=None,       # RA77g, opt-in: [lo, hi] -> per-row log-uniform multiplier on OBS_SD / OBS_AGE_SD; the head also sees log(multiplier)
                obs_sigma_per_var=False,    # RA77h, opt-in with obs_sigma_range: one independent multiplier per profile variable (head sees one log s per variable)
                obs_sigma_nominal_p=0.0,    # RA77i, opt-in with obs_sigma_range: share of rows drawn at s = 1 (nominal obs error); 0 = RA77g/h draw bit-for-bit
                terrain_head_only=False,    # I5o, opt-in: the terrain head's inputs are hidden from the trunk (seen as 0), so they shape only low levels
                noise_t_dims=0, noise_t_nu=4.0,   # Gemini idea 1: this many noise numbers are Student-t (model noise_t)
                noise_t_head=0, noise_t_clip=8.0,                   # Gemini idea 1b: the first K t numbers also scale a zero-init output head (past the layer norms)
                noise_local=False,          # V3 dr.43, opt-in: one free noise number per u and v step of the layers with a base at or above 1 km, sized by the inputs only (model noise_local); False = off (as before)
                jump_k=0, jump_top=3000.0,
                conv_c=0, conv_layers=3, conv_k=5, conv_attn=0,   # BR4: conv_attn heads > 0 = attention over the height tokens instead of convolutions
                lowrank_k=0, lowrank_l=12, lowrank_inv_ts=False,  # REBUILD T3: K extra noise numbers each scaling a smooth (L cosine modes) vertical pattern; 0 = off
                anom_clim=False,            # AV21: learn standardised anomalies from a per-point harmonic climatology (model anom); False = off
                anom_mean_only=False,       # AV40: with anom_clim, use the climatology mean only (anomaly spread = training sd); False = AV21 mean + spread
                anom_skip=[],               # X4: target-name prefixes kept as plain outputs (no climatology), e.g. ["RH_"]; [] = all anomaly
                anom_blend=1.0,             # X4 line (28.10): scale on the climatology offset of the non-skipped outputs; 1.0 = unchanged
                nest_widths=None,
                # New_Plan section 25 keys, all off by default (tempest/generator/s25_losses.py, s25_models.py):
                es_beta=1.0,                # GF1b: energy-score exponent; 1 = the shipped energy_score
                vario_weight=0.0, vario_p=0.5, vario_fair=False,   # GF1c: vertical variogram score, pair weight 1 / separation
                vario_phys=False,           # GX5 v3, opt-in: variogram on physical-unit differences (per-variable mean level sd = 1); False = standardised (shipped)
                vario_var_weight=None,      # V3 E3b, opt-in: {var: weight} per profile variable in the variogram term (unnamed = 1); None = equal (shipped)
                vario_eps=1e-8,             # V3 s1.17, opt-in: smoothing in the variogram |d|^p terms; 1e-4 for fp16 / bf16 runs; 1e-8 = shipped
                vario_floor_km=0.0,         # GX5: > 0 = pair weight 1 / max(physical separation km, floor); 0 = 1 / index separation (shipped)
                bwind_weight=0.0,           # REBUILD T18: CRPS of the ballistic (exp(-z/1.5 km) and exp(-z/6 km) height-weighted mean) u and v, each over its training-row sd; 0 = off
                spd_tail_weight=0.0, spd_tail_q=0.9, spd_tail_top_m=5000.0,   # REBUILD T45: twCRPS of wind speed above its per-height training q (heights <= top), excess over the training sd; 0 = off
                pair_weight=0.0, pair_batch=1024, pair_tau0=57.0, pair_tau_lr=1e-2,   # V3 C5, opt-in: energy score of the joint (t, t + dt) pair with codes eps1 = rho eps0 + sqrt(1 - rho^2) fresh, rho = exp(-|dt| / tau_d), tau_d learned per code dimension (needs train(pairs=...)); 0 = off
                trop_z_weight=0.0, trop_z_tau=1.0,   # V3 E5 / C4, opt-in: CRPS of the cold-point height (soft arg-min of T over 5-18 km, temperature tau K) over its training-row sd; 0 = off
                derived_weight=0.0,         # REBUILD_PLAN T1: CRPS of the cold-point T (min T 5-18 km) and the jet maximum (max speed 5-16 km), each over its training-row sd
                mean_mse_weight=0.0,        # RV1m: squared error of the ensemble mean (standardised); pulls the mean anomaly to the conditional mean (B5 slope < 1); 0 = off
                mean_slope_weight=0.0,      # RV1m-b: (in-batch regression slope of obs on ensemble mean - 1)^2 per column, mean over columns; 0 = off
                mean_slope_band=False,      # RV1m-f', opt-in (with mean_slope_clim): slope on height-band means (u/v/T/RH x 0-1/1-5/5-12/12-18 km) and bands whose fair mean variance is < 10 % of y's are left out, not floored (the 0.05 floor turned the term into a noise amplifier, 0h8); False = as RV1m-e
                mean_slope_clim=False,      # RV1m-e, opt-in: slope term on anomalies vs a harmonic climatology fitted on training rows only (raw in-batch slope ~ 1; the overshoot is in the anomaly part, 0h3); False = raw slope
                mean_fair=False,            # RV1m-c, opt-in: remove the member-noise part (var / M) from both mean terms, so they cannot pay for a smaller spread (RV1m-a collapsed it); False = as RV1m-a/b
                lr_warmup_frac=0.0,         # V3 s1.95d, opt-in: linear lr warmup over this fraction of steps, multiplied into the cosine; 0 = off (as before)
                spec_pow_weight=0.0,        # V3 s1.102c, opt-in: CRPS of the |DCT coefficient| (spectral power, sign-free) per coefficient, same basis / sd as spec_weight; 0 = off (as before)
                patch_es_weight=0.0, patch_es_len=5,   # V3 s1.102c, opt-in: mean energy score over half-overlapping windows of patch_es_len heights (all profile variables jointly); 0 = off (as before)
                spec_weight=0.0,            # REBUILD T1c: CRPS on the orthonormal DCT coefficients of each standardised profile along height, each coefficient over its training-row sd (all vertical scales count equally); 0 = off
                shear_vec_es_weight=0.0,    # GF1d / IL-62: energy score on each layer's (du, dv) shear vector
                twes_weight=0.0, twes_q=0.9, twes_top_m=18000.0, twes_tau=0.1,   # GX2: threshold-weighted ES on the 0-18 km (u, v) profile
                cross_vario_weight=0.0,     # GX22, opt-in: variogram score only on (source band, 14-18 km) pairs (s25_losses.cross_pairs); 0 = off (as before)
                cross_vars=None,            # GX22e, opt-in: variables of the cross_corr pairs, e.g. ["u", "v"]; None = all of s25_losses.CROSS_BANDS (as before)
                cross_on_data=False,        # GX22c, opt-in: the cross terms score against the data target before the ft_anchor splice; False = spliced target (as before)
                cross_corr_weight=0.0,      # GX22b, opt-in: match member-deviation to obs-residual correlation on the cross pairs; 0 = off (as before)
                ssr_weight=0.0,             # GX22g, opt-in: squared log spread-skill ratio per column (s25_losses.ssr_loss); 0 = off (as before)
                cross_tie_weight=0.0,       # dr.37, opt-in: match the member correlation between wind and temperature band means (v poleward) to the data's (s25_losses.CROSS_TIE); 0 = off (as before)
                cross_low_weight=0.0,       # GX22j, opt-in: cross_corr term on u/v 0-1 km x 1-5 km pairs (s25_losses.CROSS_LOW_BANDS); 0 = off (as before)
                deep_sup_weight=0.0,        # GX17, opt-in: weight of the training loss on extra (LayerNorm + Linear) heads after blocks 1..depth-1; the heads live outside the model (never saved); 0 = off (as before)
                sig_weight=0.0, sig_stride=1,     # GX1: energy score on depth-2 height-path signatures
                model_kw_extra=None,        # GT2 / s25 archs: extra keyword arguments for the network (e.g. {d = 96} for the token model)
                s25=None,                   # s25 arch options (flow / rml / har / moe / eof / prior / analog / refine), see s25_models.prepare
                distill_teacher=None, distill_m=8, distill_data_weight=0.0,   # MF1: energy distance to this teacher checkpoint's samples
                depart_bank="", depart_scale=1.0, depart_vars=["u", "v", "T"],   # REBUILD T6a: add a whole-profile balloon - ERA5 departure (balloon_cov bank, same 30-deg lat zone x month) to each training target; "" = off
                depart_var_scale={},        # T6a+: per-variable extra factor, e.g. {"T": 0.5}; {} = 1 for all
                depart_prob=1.0,            # T6a+: share of batch rows that get a departure (the rest stay clean ERA5 to keep the mean sharp); 1 = all
                depart_var_zmin={},         # T6e: per-variable height (m) below which departures fade out (linear over the 2 km below it), e.g. {"T": 12000}; {} = all heights
                depart_var_zmax={},         # SB5: per-variable height (m) above which departures fade out (linear over the 2 km above it), e.g. {"T": 12000}; {} = all heights
                depart_scale_anom=False,    # T24: depart_var_scale scales only each departure's difference from its zone x month cell mean; the mean (a real balloon - ERA5 offset, T6c) stays x1. False = whole departure scaled (as before)
                depart_scale_zmax=0.0,      # T26: with depart_scale_anom, the per-variable scale acts only up to this height (m), fading to x1 over the 2 km above it; 0 = all heights; T30: or a per-variable dict, e.g. {u = 16000.0, v = 16000.0} (variables left out: all heights)
                depart_zone_scale={},       # T27: with depart_scale_anom, per-variable anomaly factors by the bank row's zone [tropics |lat| < 30, mid 30-60, polar >= 60; the bank's 30-deg cells], e.g. {"T": [1.0, 1.4, 1.4]}; replaces depart_var_scale for that variable; {} = off
                depart_flow_scale=0.0,      # T47: exponent p; each row's u, v departure x (its ERA5 0-3 km mean speed / the training median)^p, clipped 0.5-2 (calm rows less spread); 0 = off
                depart_scale_zmin={},       # T31: with depart_scale_anom, per-variable heights (m) by zone [tropics, mid, polar] below which the anomaly factor is x1, reaching full over the 2 km above, e.g. {T = [4000.0, 0.0, 0.0]}; 0 = all heights; {} = off
                depart_scale_smooth={},     # T59n: with depart_scale_anom, per-variable Gaussian height sigma (m): only a height-smoothed copy of the anomaly gets the extra (factor - 1) part, so a larger factor adds spread at long vertical wavelengths, not small-scale noise, e.g. {T = 1000.0}; {} = off
                depart_scale_smooth_ramp=[],  # V3 s1.42 (B4): [z0, z1] m; with depart_scale_smooth, the Gaussian sigma ramps from 0 at z0 (no smoothing: plain factor, sharp near-ground structure kept) to full at z1, e.g. [500.0, 1500.0]; [] = constant sigma
                depart_stab_n2=0.0,         # V3 s1.44: > 0 (s^-2): after the departure is added, T level pairs (layer mid-height >= depart_stab_zmin, faded in over the 1 km below) with
                                            # N^2 below this are pushed apart symmetrically to it (pair mean kept, dry T-space form), 5 sweeps. A random-day balloon departure on an
                                            # unrelated ERA5 profile makes 5.5 % of 1.5-16 km layers unstable (ERA5 0.02 %, IGRA 0.23 %); 0 = off
                depart_stab_zmin=1500.0,    # V3 s1.44: lowest layer mid-height (m) that depart_stab_n2 acts on (the boundary layer keeps its real unstable layers)
                depart_demean_zmin={},      # SB7: per-variable height (m) above which each cell's mean departure profile is removed (faded in over 2 km), e.g. {"T": 10000}; {} = off
                depart_demean=False,        # T6c: subtract each zone x month cell's mean departure, so the bank adds spread only and never shifts the mean (bank T is +0.4 K in the troposphere, -1 K at the tropical tropopause)
                depart_by_shear=False,      # T6b: key departures also by the ERA5 1-5 km bulk-shear tercile (bank shear15 vs the row's own target)
                depart_turn=False,          # V3 depart-turn-nofade, opt-in: turn each donor's u, v departure from its own ERA5 300 m wind direction to the row's, and draw it from the same
                                            # third of 300 m ERA5 speed inside the zone x month (216 cells). Bank needs turn_angle, turn_speed (scripts/global/depart_bank_turn.py)
                depart_skip_array=None,     # V3 s1.101b, opt-in: name of a bool dataset array; its True rows (e.g. is_balloon in a mixed base) never get a depart_bank departure (their targets are already balloon); None = off (as before)
                UPPER_V5_TRACK2=False,      # W2 phase 3, opt-in: refuses to start unless the targets reach UPPER_MIN_TOP_M (these end at 18 km)
                solar_inertia=False,        # W2 2.2, opt-in: cos(zenith) 2, 4, 6 h ago and their weighted sum as trunk inputs, worked out from lat, doy, hour; lat itself stays hidden
                ground_swap_array=None,     # V3 mr.44, opt-in: name of an int8 dataset array: heights whose ERA5 value must not teach the row's score (0 none, 1 u, v at 10 m, 2 u, v, T, RH from 100 m up);
                                            # there every member takes the target's value in level space, see ground_swap_apply; None = off (as before)
                airport_low_boost=0.0,      # V3 mr.44, opt-in: extra weight of the CRPS of u, v at 10 m on the airport rows only (ground_swap_array kind 2); 9 = x10 there; 0 = off (as before)
                airport_hour_mean=0.0,      # V3 mr.44, opt-in: weight of the squared error of the mean 10 m speed per 3-hour solar bin, airport rows only (hour_mean_term); training loss only, never in val; 0 = off (as before)
                row_weight_file=None,       # V3 s1.97d, opt-in: .npy of one draw weight per data-file row (OHEM); multiplies the balance / lat-band draw probability; None = off (as before)
                cond_jitter_std=0.0,        # V3 s1.97e, opt-in: Gaussian noise of this sd (standardised units) added to every training batch's conditioning inputs (not validation); 0 = off (as before)
                snapshot_steps=[],          # T15: also save the networks at these eval steps as <out stem>_step<N>.pt (for balloon-scored selection); [] = off
                keep_last=False,            # T6a: save the network after the last step, not the best on ERA5 validation (which penalises balloon-scale spread)
                amp=True,                   # V3 s1.63: bf16 autocast on GPU; False (train --no-amp) = fp32 throughout; CPU is always fp32
                balance_groups=False,       # G2 (GLOBAL_PLAN 3.2): draw each batch row from a uniformly chosen group (dataset row_group: box / point / climate zone), then a row inside it; False = plain uniform rows
                lat_band_weight=None,       # RA40: [tropics |lat| < 23.5, mid 23.5-60, polar >= 60] factors on each row's draw probability (on top of balance_groups); None = off
                obs_op=False,               # I7 (INNOVATIVE_IDEAS F1): rows flagged in the dataset array obs_era5 (ERA5 rows mixed into a balloon fine-tune) are scored after a learned
                                            # height smoothing of the samples (local-linear Gaussian, one width per obs_op_vars variable); their depart-bank columns of those variables are off;
                                            # validation uses unflagged (balloon) rows only; the operator is dropped at inference. False = off
                obs_op_vars=["u", "v", "RH"],   # I7: variables the operator smooths (T in the uvrh fine-tune is ERA5 on every row)
                obs_op_sigma0=300.0,        # I7: start width (m) of each variable's smoothing
                obs_op_zmin=0.0,            # I7g: with obs_op, ERA5 rows are scored only at heights >= this (m); below it, and in the surface columns, their samples take the target (no loss); 0 = off
                ft_anchor_taper=0.0,        # SB11f: > 0 (m): anchored levels are shifted to meet the data at the seam, the shift fading to 0 over this depth; 0 = off
                ft_anchor_frac=1.0,         # SB11e: share of rows that take the anchor targets (the rest keep the data, so the model still sees real correlation across the seam); 1 = all
                ft_anchor_fade={},          # SB11p: per anchored variable, a depth (m): its spliced levels blend back to the data's, anchor weight 1 at the seam -> 0 at seam + depth and above, e.g. {RH = 3000.0}; {} = off
                ft_anchor_mix={},           # SB11r: per anchored variable, a probability p in (0, 1): each row takes that variable's anchor levels with prob. p, else the data
                                            # (a mixture of the two distributions; averaging two draws would shrink the spread). {} = off
                ft_anchor_vars=None,        # SB11d: profile variables the anchor replaces (e.g. ["u", "v", "T"]: RH stays on the data); None = all
                depart_station_demean=[],   # dr.22, opt-in: variables (e.g. ["T"]) whose bank departures lose each station's own mean profile (station = unique bank latitude); the 30-degree zone mean is put back; [] = off (as before)
                depart_col_trim=0.0,        # dr.22, opt-in: with depart_station_demean, a quantile (e.g. 0.99): rows whose |column-mean anomaly| is above their zone's quantile take the zone x month mean profile of that variable; 0 = off
                depart_lowmode_gain={},     # dr.22, opt-in: per variable [tropics, mid, polar] factor on the height mean of the departure's anomaly (after every scale factor; cell mean kept), e.g. {T = [0.5, 1.0, 1.0]}; {} = off
                depart_stab_on_only=False,  # dr.25, opt-in: depart_stab_n2 changes only the rows that took a departure this step (the others keep their real layers); False = every row (as before)
                depart_pick=0,              # dr.25, opt-in: K >= 2: of K departures drawn for a row keep the one whose sum with the row has as many low-Ri layers at 1-12 km as the donor's own balloon had; needs depart_pick_count; 0 = off
                depart_pick_count="",       # file of scripts/global/depart_pick_count.py for this depart_bank
                depart_swap=0,              # dr.42, opt-in: sweeps in which rows of one batch, cell and size class exchange donors when both sums get nearer to the donors' own low-Ri counts; needs depart_pick_count; 0 = off
                depart_swap_classes=5,      # dr.42: classes of departure size inside a cell; an exchange stays inside a class, so the spread by place holds; 1 = plain exchange
                depart_retie=0.0,           # dr.44, opt-in: power p (0 < p <= 1): wind steps of the added departure x (N2 of row + departure / N2 of the row)^p at 1-12 km, size per layer and sums over 1-3, 3-6, 6-9, 9-12 km kept; T untouched; 0 = off
                depart_cond="",             # dr.14, opt-in: table of scripts/fit_depart_cond.py; rows that take a departure also get its regression on their own ERA5 profile. Needs the residual bank of the same fit as depart_bank; "" = off
                tie_pair_weight=0.0,        # dr.44, opt-in: weight of the CRPS on the sum and the difference of the T step and the wind step size, each over its spread, per layer at 1-12 km; 0 = off
                layer_weight=0.0,           # dr.23, opt-in: weight of the CRPS on layer means of the standardised profile (1-5, 5-10, 12.5-17 km, column) and on sums and differences of 5-10 / 1-5 with 12.5-17 km; 0 = off
                layer_vars=["T"],           # dr.23: profile variables of layer_weight
                layer_cross_weight=0.0,     # mr.33, opt-in: weight of the CRPS on sums and differences of layer means of two variables (LAYER_CROSS: v-T near the ground, v 1-5 km with T 0-1 km, u 5-12 km with T 1-5 km); 0 = off
                layer_cross_turn=False,     # mr.33, opt-in: layer_cross_weight also scores the pairs of LAYER_CROSS_TURN (u 0-0.3 km with v 0.5-1.5 km and v with u). The score is the mean over all rows: 10 rows at weight 1.0 give the first 6 what .6 gives them alone
                ft_anchor_gain="",          # dr.20, opt-in: table of scripts/fit_splice_gain.py; the spliced levels follow the row's data below the seam by regression (replaces ft_anchor_taper); "" = off
                ft_anchor_gain_draws=8,     # dr.20: init-model draws per row for the base mean of ft_anchor_gain
                ft_anchor_pair=0.0,         # dr.24, opt-in: weight of |member - same-noise init member| from the seam up; replaces the splice (no data score there). ft_anchor_taper, if set, fades the member's own offset at the seam out above it; 0 = off
                init_widen_lr=1.0,          # GX19, opt-in: with init_widen, each optimizer step on the appended input columns' weights is multiplied by this (GX14: zero-init columns barely moved at a fine-tune lr); 1.0 = off (as before)
                init_widen=False,           # GX14: with init, this dataset may append input columns after the init's cond_names; their weights start at 0 (the start model is unchanged) and their normalisation comes from this run. False = exact match required (as before)
                op_mask=False,              # mr.30 (C1), opt-in: straight filled stretches of a row's own report (fill_flags) are scored through that report: members and target are both
                                            # drawn as a line between the measured heights around the gap, so real layers a member puts there cost nothing. Heights above fill_top_idx leave the score
                site_effect=0,              # mr.31 (C2), opt-in: K noise numbers (after the Student-t ones) carry a learned code per training station (row_point), unit variance over stations.
                                            # The table lives outside the model, so it is not in the checkpoint: a served or left-out place draws these numbers from N(0, 1) like the others
                site_effect_sd=0.3,         # mr.31: spread of a row's draw around its station's code (the share of variance the code does not fix is sd^2)
                site_effect_lr=0.01,        # mr.31: learning rate of the codes (same schedule as the net)
                ema_lag_steps=0,            # PC2, opt-in: K = take the share of the average as it stood K steps before the end out of the final EMA: (E_T - d^K E_{T-K}) / (1 - d^K).
                                            # With d = .999 and a 4,000-step fine-tune the plain EMA still holds early, under-spread weights. Needs keep_last and a constant decay
                ashl=False,                 # PC2 T3, opt-in: the T outputs pass an ASH-L chart (static energy at 9 anchors + asinh of its layer steps, closed exactly between anchors; ashl.py).
                                            # Zero-init corrections: a warm start from a plain checkpoint gives the same samples
                chart_loss_weight=0.0,      # PC2 T3: weight of the CRPS on asinh(layer static-energy step / 0.2 K); 0 = tie mode (chart on, losses unchanged). Needs ashl
                chart_dequant=0.05,         # PC2 T3: half-width (K) of the uniform noise on the 0.1 K lattice of the observed T, in that CRPS only
                nshear=False,               # PC2 T3, opt-in: wind steps above nshear_zmin times sqrt(1 + a (n - 1)), n = N^2 / its training mean (detached), a learned per layer from 0
                nshear_zmin=1000.0,         # PC2 T3: lowest layer base (m) that is scaled
                nshear_floor=0.2,           # PC2 T3: smallest share of the shear variance that does not depend on N^2 (0..1, exclusive)
                nshear_cap=9.0,             # PC2 T3: largest n
                stable_law=False,           # dr.25 closed-stable-output-law, opt-in: last layer bends T margins below neutral above 1 km, block thickness kept (ashl.stable_law)
                joint_es_weight=0.0,        # PC2 T2, opt-in: energy score of (u, v, T) per level and of (du, dv, dT) per layer (ashl.JointLoss)
                joint_slice_weight=0.0,     # PC2 T2: CRPS of fixed sums and differences (two variables, two neighbouring steps, two band means)
                joint_vs_weight=0.0,        # PC2 T2: variogram score p = 0.5 across variables, member-count bias removed
                b101_weight=0.0,            # V4 B1-01, opt-in: weight of the joint loss of b101_loss.py (added to the shipped loss); it needs m >= 2
                w_alpha0=1.0, w_tf=0.25, w_gvs=0.5, w_csig=0.25,   # B1-01: shares of fES_1, fES_1 of the flight quantities, fair graph variogram, signature MMD
                gvs_k=16,                   # B1-01: vertical lags of the graph (log-spaced, repeats dropped)
                b101_csig_rows=1024,        # B1-01: batch rows that enter the signature MMD (memory)
                data_weight=1.0,            # V4 stack: factor on every loss term except b101_weight and chart_loss_weight
                ashl_clamp=15.0,            # V4 B4-01: bound of |s| in the ASH-L chart (7.5 = largest step 90.4 K); 15 = PC2 T3
                film_sa07=False,            # V4 B6-01 / B2-01, opt-in: zero-init scale and shift of the output by the seven slow drivers
                ri_shear=False,             # V4 B6-01, opt-in: wind steps times ((a N^2 + b) / (a N_ref^2 + b))^(alpha / 2), N^2 detached, alpha per layer from 0
                simformer_dropout=0.0,      # V4 B6-01, opt-in: chance that a row loses one group of conditions (set to the training mean) in training
                simformer_ramp=0,           # B6-01: steps over which that chance grows from 0
                at_sm_crps_gw=0.0,          # V4 B4-01: weight of the AT-SM-CRPS; refused unless the targets cover 35-80.5 km (the balloon targets end at 18 km)
                ft_anchor_zmin=0.0,         # SB11: with init, profile heights >= this (m) are scored against a draw from the frozen init model instead of the data (the fine-tune stays local below it); 0 = off
                loc_head_l=0,               # V4 B5-01, opt-in: degree (24-40) of the zero-init local head (tempest/generator/loc_head.py); 0 = off
                roughness="",               # B5-01: ln z0 input of that head: "" none, "era5_fsr" (on disk) or "cgls_lc100"
                satclip="none",             # B5-01: "l10" = its precomputed SatCLIP-ViT16-L10 grid
                raw_mode="",                # B5-01: "raw0" = every climatology input off (clim_*, ztrop_clim); "raw1" = they must come from a table no later than --max-year
                decoupled_sobolev_lambda=0.0,   # B5-01: strength of the per-degree shrink of the harmonic weights, applied after each optimiser step, never in the loss
                sobolev_s=1.5,              # B5-01: its exponent
                sh_proj_weight_decay_in_adamw=0.0,   # B5-01: AdamW must not decay the harmonic weights as well; anything but 0 is refused
                b5_abl_data=0.0,            # B5-01: weight of ln boundary-layer depth (head) against the bulk-Ri depth of the row's own profile
                obs_tokens="",              # V4 B3-01, opt-in: observation token store (obs_tokens.write_store; one entry per dataset row). Training only: a raw sample has no tokens
                obs_modalities=["igra2", "gnss_ro", "limb_akm", "synop"],
                obs_drop=0.5,               # B3-01: chance that a row gets no token
                obs_max_tok=48,             # B3-01: tokens per row at most
                dequant_igra=0.0,           # B3-01: half width (K, m/s) of the uniform noise on the u, v, T levels of the sonde targets (the reports are rounded)
                no_splice=False,            # B3-01: main() turned the anchor off (--no-splice)
                lso=False,                  # B5-01: main() held out 10 % of the stations (--lso)
                allow_missing_assets=False)   # smoke checks and tests only: go on without a file that is not on disk
           # NEST (SIGMA stage 3): 10 hidden widths, one per lead day (cond column lead_days); None = off (model nest)        # L26: conv_c channels > 0 adds the 1-D height-convolution refinement (model conv)        # Gemini idea 3: K learned tanh jumps below jump_top metres (model jump)
N_PROF = len(HEIGHTS) * len(PROFILE)  # leading target columns that are profile differences (real data only)


OBS_SD = dict(u=0.5, v=0.5, T=0.3, RH=3.0)        # RA77: instrument error per level (m/s, K, %)
OBS_AGE_SD = dict(u=2.0, v=2.0, T=1.0, RH=10.0)   # RA77: extra whole-profile error of a sonde at age 1 (~3 h)


def obs_draw(t, ts, p, heights=HEIGHTS, profile=PROFILE, z_low=400.0, sigma_range=None, per_var=False, nominal_p=0.0):
    """RA77: t (B, >= n) normalised targets (profile height differences first), ts (n,) their scales -> obs (B, 2n + 1) =
    [noisy observed differences (0 where unobserved), mask, age]. Pattern per row with shares p: none / the lowest level
    (10 m pad) / every level <= z_low (quadcopter) / every level with an age-scaled whole-profile error (old sonde).
    Errors are drawn on profile values and differenced, so the observed differences carry the right error structure.
    RA77g (sigma_range = [lo, hi]): errors x s, s log-uniform per row, and log(s) is appended (B, 2n + 2); None draws nothing extra.
    RA77h (per_var, with sigma_range): one s per profile variable, all log(s) appended (B, 2n + 1 + len(profile)).
    RA77i (nominal_p > 0, with sigma_range): that share of rows gets s = 1 (all variables); 0 draws nothing extra."""
    nh, nv = len(heights), len(profile)
    n, B, dev = nh * nv, len(t), t.device
    pat = torch.multinomial(torch.tensor(p, dtype=torch.float32, device=dev), B, replacement=True)
    lev = torch.full((B,), -1, device=dev)
    lev = torch.where(pat == 1, 0, lev)
    lev = torch.where(pat == 2, int((torch.as_tensor(heights) <= z_low).sum()) - 1, lev)
    lev = torch.where(pat == 3, nh - 1, lev)
    age = torch.where(pat == 3, torch.rand(B, device=dev), torch.zeros(B, device=dev))
    sd = torch.tensor([OBS_SD[v] for v in profile], device=dev)
    sa = torch.tensor([OBS_AGE_SD[v] for v in profile], device=dev)
    e = torch.randn(B, nv, nh, device=dev) * sd[:, None] + (age[:, None] * torch.randn(B, nv, device=dev) * sa)[..., None]
    if sigma_range is not None:
        ls = math.log(sigma_range[0]) + torch.rand(B, *((nv,) if per_var else ()), device=dev) * (math.log(sigma_range[1]) - math.log(sigma_range[0]))
        if nominal_p > 0:
            nom = torch.rand(B, device=dev) < nominal_p
            ls = torch.where(nom.view(B, *([1] * (ls.dim() - 1))), torch.zeros_like(ls), ls)
        e = e * (ls.exp()[:, :, None] if per_var else ls.exp()[:, None, None])
    e = torch.cat([e[..., :1], e.diff(dim=-1)], -1).reshape(B, n)
    msk = (torch.arange(nh, device=dev)[None] <= lev[:, None]).float().repeat(1, nv)
    out = torch.cat([(t[:, :n] + e / ts) * msk, msk, age[:, None]], 1)
    return out if sigma_range is None else torch.cat([out, ls if per_var else ls[:, None]], 1)


def obs_op_matrix(sigma, heights=HEIGHTS, ridge=1.0):
    """I7: (n_h, n_h) map on one variable's height differences: cumsum -> local-linear Gaussian smoother over the heights
    (width sigma m, differentiable; keeps constant and linear profiles exactly, so no boundary bias) -> differences.
    ridge (m^2) on the slope term keeps the hat matrix finite where the kernel sees no neighbour (then it is the identity)."""
    z = torch.as_tensor(np.asarray(heights, np.float64), device=sigma.device)
    dz = z[None, :] - z[:, None]                                 # (i, j): z_j - z_i
    k = torch.exp(-0.5 * (dz / sigma.double().clamp_min(20.0)) ** 2)
    s0, s1, s2 = k.sum(1, keepdim=True), (k * dz).sum(1, keepdim=True), (k * dz ** 2).sum(1, keepdim=True) + ridge
    h = k * (s2 - dz * s1) / (s0 * s2 - s1 ** 2)
    n = len(z)
    c = torch.tril(torch.ones(n, n, dtype=h.dtype, device=h.device))
    d = torch.eye(n, dtype=h.dtype, device=h.device) - torch.diag(torch.ones(n - 1, dtype=h.dtype, device=h.device), -1)
    return (d @ h @ c).float()


def load_npz(path):
    """Dataset file -> dict of arrays (see _load). Also activates what the dataset says about itself: its input
    columns (features.FEATURES) and its humidity target (sample.RH_TARGET); old files without those keys reset both
    to the original behaviour."""
    out = _load(path)
    from tempest.generator import features, sample
    features.set_active(out["cond_names"] if "cond_names" in out else features.BASE_FEATURES)
    sample.set_rh_target(str(out["rh_target"]) if "rh_target" in out else "rh")
    return out


def widen_state(old, new, at, at_slope=None):
    """GX14: the init's weights for a model with more input columns. Only the first input layer (inp.weight) and the
    slope network's first layer (slope.0.weight) may differ, by extra input columns inserted at position `at` (after the
    old kept columns, before the noise); those columns get weight 0, so the widened model's output equals the init's."""
    out = {}
    for k, v in old.items():
        w = new[k]
        if v.shape == w.shape:
            out[k] = v
            continue
        if k not in ("inp.weight", "slope.0.weight") or v.ndim != 2 or v.shape[0] != w.shape[0] or v.shape[1] > w.shape[1]:
            raise ValueError(f"init_widen: {k} {tuple(v.shape)} -> {tuple(w.shape)} cannot be widened")
        d = w.shape[1] - v.shape[1]
        a = at if k == "inp.weight" or at_slope is None else at_slope   # audit AUD-004: interactions slope sees the full cond
        out[k] = torch.cat([v[:, :a], v.new_zeros(v.shape[0], d), v[:, a:]], 1)
    return out


def _load(path):
    """Uncompressed .npz (np.savez) -> dict of read-only memory maps. np.load ignores mmap_mode for .npz and
    would read all 6 GB into RAM; here rows are read from disk when indexed. Compressed files fall back to np.load.
    An overlay file (loop 3) holds `base_npz` = the path of a full dataset plus the arrays it replaces (e.g. a wider
    `cond` and its `cond_names`); the result is the base dataset with those arrays swapped in."""
    out = _load_one(path)
    if "base_npz" in out:
        base = _load_one(_base_path(str(np.asarray(out.pop("base_npz"))), path))
        if "base_npz" in base:   # V3 s1.20: one level only; every add_*_feature chain keeps the root base, so depth 2 is a build error
            raise ValueError(f"overlay {path} points at another overlay: rebuild it on the root dataset (add_*_feature keep the root base)")
        if len(base["year"]) != len(out.get("cond", base["cond"])):
            raise ValueError(f"overlay {path} does not match its base dataset (row counts differ)")
        base.update(out)
        out = base
    return out


def _base_path(stored, overlay):
    """V3 s1.62: an overlay's base_npz is the absolute path where it was built (a Windows path for local builds). If
    that path is gone (another machine, e.g. Grace), use the same file name next to the overlay; else fail naming both."""
    if os.path.exists(stored):
        return stored
    alt = os.path.join(os.path.dirname(os.path.abspath(overlay)), ntpath.basename(stored))   # ntpath splits both / and \
    if os.path.exists(alt):
        return alt
    raise FileNotFoundError(f"overlay {overlay}: base dataset {stored} not found, nor {alt}")


def _load_one(path):
    out = {}
    with zipfile.ZipFile(path) as z, open(path, "rb") as f:
        for i in z.infolist():
            if i.compress_type != zipfile.ZIP_STORED:
                return dict(np.load(path))
            f.seek(i.header_offset)
            n, m = struct.unpack("<HH", f.read(30)[26:30])  # local header: file name and extra field lengths
            f.seek(i.header_offset + 30 + n + m)
            v = np.lib.format.read_magic(f)
            shape, fortran, dtype = (np.lib.format.read_array_header_1_0 if v == (1, 0) else np.lib.format.read_array_header_2_0)(f)
            out[i.filename.removesuffix(".npy")] = np.memmap(path, dtype, "r", offset=f.tell(), shape=shape,
                                                             order="F" if fortran else "C")
    if os.environ.get("TEMPEST_LOAD_RAM") == "1":   # V3 s1.66: GPFS (2026-11 cluster run) lost ~25 h to scattered memmap row reads; same values, read once
        out = {k: np.array(v) for k, v in out.items()}
    return out


def mean_slope_penalty(s, y, fair=False, rel_floor=0.0, groups=None, min_share=0.0):
    """RV1m-b: s (B, M, D), y (B, D) -> mean over columns of (slope of y on the ensemble mean, within the batch, - 1)^2.
    Slope < 1 is the B5 overshoot (mean anomaly too large); 0 when y = mean + independent noise.
    fair (RV1m-c): take the member-noise variance of the M-member mean (var / M) out of the slope's denominator.
    rel_floor (RV1m-e): floor the denominator at this share of y's in-batch variance (anomaly columns can have ~0 mean variance).
    groups (RV1m-f'): list of column-index lists; s and y are first averaged within each group (height bands).
    min_share (RV1m-f'): leave out columns whose denominator is below this share of y's variance (no gradient through them)."""
    if groups is not None:
        s = torch.stack([s[..., g].mean(-1) for g in groups], -1)
        y = torch.stack([y[..., g].mean(-1) for g in groups], -1)
    m = s.mean(1)
    mc, yc = m - m.mean(0), y - y.mean(0)
    den = (mc * mc).mean(0)
    if fair:
        den = den - (s.var(1) / s.shape[1]).mean(0)
    if rel_floor:
        den = torch.maximum(den, rel_floor * (yc * yc).mean(0))
    if min_share:
        keep = (den > min_share * (yc * yc).mean(0)).float()
        slope = (mc * yc).mean(0) / den.clamp_min(1e-6)
        return ((slope - 1) ** 2 * keep).sum() / keep.sum().clamp_min(1.0)
    slope = (mc * yc).mean(0) / den.clamp_min(1e-6)
    return ((slope - 1) ** 2).mean()


def soft_coldpoint_z(T, z, tau=1.0):
    """V3 E5 / C4: differentiable cold-point height. T (..., L) physical temperature on heights z (L,), softmax(-T / tau)
    weights over the levels; tau -> 0 gives the arg-min height. Returns (..., 1) in the units of z."""
    w = torch.softmax(-(T - T.amin(-1, keepdim=True)) / tau, -1)
    return (w * z).sum(-1, keepdim=True)


def mean_mse(s, y, fair=False):
    """RV1m: squared error of the M-member mean. E = (mu - y)^2 + var / M, so the plain form pays for a smaller spread;
    fair (RV1m-c) subtracts the unbiased var / M, leaving an estimate of (mu - y)^2 only."""
    e = (s.mean(1) - y) ** 2
    if fair:
        e = e - s.var(1) / s.shape[1]
    return e.mean()


def holdout_years(last, fold):
    """N1: fold k of 4 -> its 4 held-out years: the last 16 years up to `last` in 2-year blocks, blocks k and k + 4."""
    return [last - 15 + 2 * b + i for b in (fold, fold + 4) for i in (0, 1)]


def split(year, cond, names, cfg):
    """-> (train, validation) row masks. Tail years by default; with val_block_frac, 14-day blocks from every year
    (the same blocks for every member and seed) with a 3-day gap dropped on each side."""
    if cfg.get("holdout_fold") is not None:
        val = np.isin(year, holdout_years(int(np.max(year)), cfg["holdout_fold"]))
        return ~val & (year > 0), val                # year 0 = rows the caller masked out (scripts/n1_crossfit.py: no RAM copy of the kept years)
    if not cfg.get("val_block_frac"):
        val = year > year.max() - cfg["val_years"]
        return ~val, val
    doy = np.arctan2(cond[:, names.index("doy_sin")], cond[:, names.index("doy_cos")]) % (2 * np.pi) / (2 * np.pi) * 365.25
    day = (np.asarray(year, np.int64) - 1970).astype("datetime64[Y]").astype("datetime64[D]").astype(np.int64) + np.minimum(doy.astype(np.int64), 364)   # true day number (leap years included), review 1.4
    vb = np.random.default_rng(12345).random(int(day.max()) // 14 + 2) < cfg["val_block_frac"]
    val = vb[day // 14]
    tr = ~(val | vb[(day - 3) // 14] | vb[(day + 3) // 14])
    yrs, cnt_v, cnt_t = np.unique(year), [(val & (year == y)).sum() for y in np.unique(year)], [(tr & (year == y)).sum() for y in np.unique(year)]
    if val.sum() < 0.02 * len(year) or min(cnt_t) == 0:                                          # review 1.5: minimum support on both sides
        raise ValueError(f"block validation split has too little support: {int(val.sum())} validation rows, training rows per year min {min(cnt_t)}")
    print(f"block validation: {int(val.sum()):,} validation rows ({100 * val.mean():.1f} %), years without validation rows: {[int(y) for y, c in zip(yrs, cnt_v) if c == 0]}", flush=True)
    if int(np.max(year)) >= 2023:                                                                   # Gemini bug 10: block validation draws validation rows from every year, so with data from 2023 on the calibration / test years are partly seen in training
        import warnings
        warnings.warn("val_block_frac > 0 with training data up to year %d: validation blocks come from every year, so the calibration year 2023 (and later test years) would be partly inside training; cut the data with --max-year 2022 first (the documented use, which does not warn)." % int(np.max(year)), stacklevel=2)
    return tr, val


def apply_val_only(tr, val, val_only):
    """RA75e, opt-in: rows of held-out stations (val_only) never train and are the whole validation set (early stopping on unseen stations)."""
    if val_only is None:
        return tr, val
    val_only = np.asarray(val_only, bool)
    if not val_only.any() or val_only.all():
        raise ValueError("val_only must mark some but not all rows")
    return tr & ~val_only, val_only.copy()


def anchor_splice(t, ta, seam, tm, ts, n_var, nh, var_idx=None, w=None):
    """SB11b: (B, n) normalised height-difference targets t, ta -> t with each profile variable's *levels* from `seam` up
    taken from ta (columns above the seam are ta's differences; the seam difference bridges data level seam-1 to ta's
    level seam). Splicing the differences alone would stack ta's increments on the data's level below and drop their
    anti-correlation with it (SB11: u sd 12-18 km 8 -> 12 m/s). var_idx (SB11d): only these profile variables; None = all.
    w (SB11f, (nh,) weights, 1 at the seam fading to 0): levels from the seam up are ta's levels + w x (data - ta) at the level
    below the seam, so the spliced profile is continuous there and the cross-seam shear comes from the data; None = SB11b."""
    out = t.clone()
    for i in (range(n_var) if var_idx is None else var_idx):
        a, s = i * nh, i * nh + seam
        if w is not None:
            x = lambda y: y[:, a:a + nh] * ts[a:a + nh] + tm[a:a + nh]
            ld, la = x(t).cumsum(1), x(ta).cumsum(1)
            lev = torch.cat([ld[:, :seam], la[:, seam:] + w[seam:] * (ld[:, seam - 1:seam] - la[:, seam - 1:seam])], 1)
            out[:, s:a + nh] = ((lev[:, seam:] - lev[:, seam - 1:-1]) - tm[s:a + nh]) / ts[s:a + nh]
            continue
        if seam:
            x = lambda y: y[:, a:s + 1] * ts[a:s + 1] + tm[a:s + 1]   # physical differences up to the seam
            gap = x(ta).sum(1) - x(t)[:, :-1].sum(1)                  # ta level at seam - data level below it
            out[:, s] = (gap - tm[s]) / ts[s]
        out[:, s + 1:a + nh] = ta[:, s + 1:a + nh]
    return out


def anchor_splice_gain(t, A, j, zone, seam, tm, ts, nh, tab):
    """dr.20: regression splice. t (B, n) normalised data targets, A (B, M, n) init-model draws, j (B,) the draw used, zone (B,) latitude zone.
    Levels from `seam` up: m_up + lam (a_up - m_up - Gb x(a - m)) + Go x(d - m), m = mean of the M draws, x = P-weighted means of the levels
    below the seam. tab: P (nh, p), Gb / Go (zone, var, nh - seam, p), lam (zone, var, nh - seam), vars (profile indices).
    Gb = Go = the taper weight on the level below the seam and lam = 1 give anchor_splice with that taper."""
    out, r = t.clone(), torch.arange(len(t), device=t.device)
    for i, v in enumerate(tab["vars"]):
        c = slice(v * nh, v * nh + nh)
        lev = lambda y: (y[..., c] * ts[c] + tm[c]).cumsum(-1)
        d, L = lev(t), lev(A.to(t.dtype))
        a, m = L[r, j], L.mean(1)
        g = lambda G, x: torch.einsum("bhp,bp->bh", G[zone, i], x @ tab["P"])
        up = m[:, seam:] + tab["lam"][zone, i] * (a[:, seam:] - m[:, seam:] - g(tab["Gb"], a - m)) + g(tab["Go"], d - m)
        dz = torch.diff(torch.cat([d[:, seam - 1:seam], up], 1), dim=1)
        s = slice(v * nh + seam, v * nh + nh)
        out[:, s] = (dz - tm[s]) / ts[s]
    return out


def file_sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def load_splice_gain(path, init, seam, var_idx, device):
    """dr.20: gain table -> (tensors for anchor_splice_gain, |lat| zone edges). Refuses a table fitted for another init file, seam, height grid,
    variable list, or on rows after 2021."""
    with np.load(path) as f:
        g = {k: np.asarray(f[k]) for k in f.files}
    want = list(range(len(PROFILE))) if var_idx is None else list(var_idx)
    bad = [m for ok, m in ((str(g["base_sha256"]) == file_sha256(init), "fitted for another init checkpoint"), (int(g["seam"]) == seam, "another seam"),
                           (np.array_equal(g["heights"], np.asarray(HEIGHTS)), "another height grid"),
                           ([str(v) for v in g["vars"]] == [PROFILE[i] for i in want], "variables differ from ft_anchor_vars"),
                           (int(g["year_max"]) <= 2021, "fitted on rows after 2021"), (all(np.isfinite(g[k]).all() for k in ("P", "Gb", "Go", "lam")), "non-finite values")) if not ok]
    if bad:
        raise ValueError(f"ft_anchor_gain {path}: {'; '.join(bad)}")
    return dict({k: torch.as_tensor(g[k], dtype=torch.float32, device=device) for k in ("P", "Gb", "Go", "lam")}, vars=want), np.asarray(g["zone_edges"], np.float64)


def pair_anchor_loss(s, b, seam, n_h, var_idx, w=None):
    """dr.24: s, b (B, m, D) profile levels of the fine-tuned and the frozen init net on the same noise -> mean |s - b - w x offset| over the
    levels from `seam` up of var_idx; offset = s - b at the level below the seam (no gradient through it), w (n_h,) = the ft_anchor_taper
    weights (None = 0). 0 while the two nets agree. s, b must be in one unit per variable (train() gives levels / the variable's mean sd),
    or the offset would change size with height."""
    e = torch.stack([s[..., i * n_h:(i + 1) * n_h] - b[..., i * n_h:(i + 1) * n_h] for i in var_idx], -2)   # (B, m, V, n_h)
    r = e[..., seam:]
    if w is not None:
        r = r - w[seam:] * e[..., seam - 1:seam].detach()
    return r.abs().mean()


def shear_n2(p, heights=HEIGHTS, z=(1000.0, 12000.0)):
    """dr.40: physical profiles p (..., var, height) -> (..., 2 K): shear (1e-2 /s) then N2 (1e-4 /s2) of the K layers whose middle lies in z."""
    h = torch.as_tensor(heights, dtype=p.dtype, device=p.device)
    dz, k = h.diff(), ((h[1:] + h[:-1]) / 2 >= z[0]) & ((h[1:] + h[:-1]) / 2 < z[1])
    T, du, dv = p[..., PROFILE.index("T"), :], *(p[..., PROFILE.index(c), :].diff(dim=-1) / dz for c in ("u", "v"))
    n2 = 9.80665 / (0.5 * (T[..., 1:] + T[..., :-1])) * (T.diff(dim=-1) / dz + 9.80665 / CP)
    return torch.cat([1e2 * (du * du + dv * dv + 1e-6).sqrt()[..., k], 1e4 * n2[..., k]], -1)   # 1e-6: finite gradient at zero shear


def layer_matrix(heights=HEIGHTS):
    """dr.23: (8, n_h) rows acting on one variable's standardised levels: means of 1-5, 5-10, 12.5-17 km and of the whole column, then
    (5-10) + (12.5-17), (5-10) - (12.5-17), (1-5) + (12.5-17), (1-5) - (12.5-17). Both a sum and a difference per pair: their two
    variances together fix the correlation of the two layers."""
    h = np.asarray(heights, np.float64)
    b = [(h >= lo) & (h <= hi) for lo, hi in ((1000, 5000), (5000, 10000), (12500, 17000), (-np.inf, np.inf))]
    assert all(x.any() for x in b), "layer_weight: a layer holds no height"
    lo, mid, top, col = (x / x.sum() for x in b)
    return np.stack([lo, mid, top, col, mid + top, mid - top, lo + top, lo - top])


UPPER_MIN_TOP_M = 34_000.0
CALM_MS = 1.543   # 3 kt: a weaker 10 m wind is reported as calm; kind 5 rows know only "below this"


def ground_swap_levels(kind):
    """V3 mr.44 + Integrated Track 1/5A: kind (B,) -> {variable: (B, n_h) bool, True where the row's level is the target's
    (0 none, 1 u,v at 10 m, 2 all from 100 m up, 3 surface-only all from 100 m up + T/RH keep 10 m, 4 buoy/tower wind > 100 m)}."""
    z = torch.as_tensor(np.asarray(HEIGHTS), device=kind.device)
    hit = {v: ((kind[:, None] == 2) | (kind[:, None] == 3) | (kind[:, None] == 5)) & (z >= 100) for v in PROFILE}
    for v in ("u", "v"):
        hit[v] = hit[v] | ((kind[:, None] == 1) & (z <= 10)) | ((kind[:, None] == 4) & (z > 100))
    return hit


def ground_swap_mixed(kind):
    """(B, n_h - 1) bool: wind layers with one swapped and one own end. Their shear is |own - true|, a nonlinear mix that a narrow ensemble wins (0xa1)."""
    h = ground_swap_levels(kind)["u"]
    x = h[:, 1:] != h[:, :-1]
    x[:, 0] |= kind == 5       # its 10 m wind may be swapped member by member
    return x


def ground_swap_apply(s, t, kind, tm, ts):
    """V3 mr.44: members s (B, m, D) and target t (B, D), both standardised height steps -> members whose LEVELS at the row kind's swapped heights
    are the target's (kind (B,): 0 none, 1 u, v at 10 m, 2 u, v, T, RH from 100 m up). Every loss term that sees only the result gives those
    levels no error and no gradient; the other levels keep the member's own values. Variables without a swapped height come back bit for bit.
    Only terms LINEAR in the profile stay fair to the own levels: a nonlinear one must leave out what mixes both kinds (ground_swap_mixed)."""
    n = len(HEIGHTS)
    hit = ground_swap_levels(kind)
    out = s.clone()
    ui, vi = (PROFILE.index(v) * n for v in ("u", "v"))
    calm = lambda x: torch.hypot(x[..., ui] * ts[ui] + tm[ui], x[..., vi] * ts[vi] + tm[vi]) < CALM_MS   # the first step is the 10 m level
    dead = (kind == 5)[:, None] & calm(t)[:, None] & calm(s)     # kind 5: a member that is calm too has no error, a windier one pays in full
    for i, v in enumerate(PROFILE):
        sl, h = slice(i * n, (i + 1) * n), hit[v][:, None]
        if v in ("u", "v"):
            h = h.expand(-1, s.shape[1], -1).clone()
            h[..., 0] |= dead
        ls = torch.cumsum(s[..., sl] * ts[sl] + tm[sl], -1)
        lt = torch.cumsum(t[:, None, sl] * ts[sl] + tm[sl], -1).expand_as(ls)
        lv = torch.where(h, lt, ls)
        new = (torch.cat([lv[..., :1], torch.diff(lv, dim=-1)], -1) - tm[sl]) / ts[sl]
        out[..., sl] = torch.where(h.any(-1, keepdim=True), new, s[..., sl])
    return out


def layer_score(s, y, A, sd, var_idx, n_h, alpha):
    """dr.23: CRPS (as the level CRPS: afcrps with crps_alpha) of the layer_matrix rows A (F, n_h), each / sd (V, F); s (B, m, D), y (B, D) standardised."""
    f = lambda x: torch.cat([(x[..., i * n_h:(i + 1) * n_h] @ A.T) / sd[k] for k, i in enumerate(var_idx)], -1)
    return afcrps(f(s), f(y), alpha)


# mr.33, opt-in layer_cross_weight: layer pairs whose tie the net must learn
LAYER_CROSS = (("v", 0, 1000, "T", 0, 1000), ("v", 1000, 5000, "T", 0, 1000), ("u", 5000, 12000, "T", 1000, 5000))
LAYER_CROSS_TURN = (("u", 0, 300, "v", 500, 1500), ("v", 0, 300, "u", 500, 1500))   # opt-in layer_cross_turn: turning of the wind anomaly with height


def layer_cross_matrix(z, heights=HEIGHTS, pairs=LAYER_CROSS):
    """(2 len(pairs), n_prof) rows on standardised profiles: per pair a + b and a - b, each layer mean / its std in z (N, n_prof).
    The variances of sum and difference together fix the covariance, so no latitude or sign is needed."""
    h, n = np.asarray(heights, np.float64), len(heights)
    rows = []
    for va, a0, a1, vb, b0, b1 in pairs:
        r = np.zeros((2, z.shape[1]))
        for k, (v, lo, hi) in enumerate(((va, a0, a1), (vb, b0, b1))):
            w = (h >= lo) & (h <= hi)
            i = PROFILE.index(v) * n
            r[k, i:i + n] = w / w.sum()
            r[k] /= (z @ r[k]).std()
        rows += [r[0] + r[1], r[0] - r[1]]
    return np.stack(rows)


def anchor_fade(t, out, tm, ts, nh, fades):
    """SB11p: t data targets, out = anchor_splice(t, ...); fades = [(profile variable index, (nh,) anchor weight b)]: that
    variable's levels become data + b x (spliced - data), so b = 1 keeps the splice and b = 0 the data (a smooth return to
    the data above the seam, no jump)."""
    out = out.clone()
    for i, b in fades:
        a = i * nh
        x = lambda y: y[:, a:a + nh] * ts[a:a + nh] + tm[a:a + nh]
        ld = x(t).cumsum(1)
        lev = ld + b * (x(out).cumsum(1) - ld)
        out[:, a:a + nh] = (torch.cat([lev[:, :1], lev[:, 1:] - lev[:, :-1]], 1) - tm[a:a + nh]) / ts[a:a + nh]
    return out


def depart_key(lat, doy):
    """30-degree latitude zone x calendar month (0..71); doy in days 0-365."""
    return (np.clip((np.asarray(lat) + 90) // 30, 0, 5).astype(np.int64) * 12 + np.clip(np.asarray(doy) // 30.44, 0, 11).astype(np.int64))


def shear15_of_target(target):
    """(n, D) raw profile-difference targets -> ERA5 bulk shear |V(5 km) - V(1 km)| (m/s), the T6b row key."""
    nh = len(HEIGHTS)
    k1, k5 = (int(np.flatnonzero(np.asarray(HEIGHTS) == h)[0]) for h in (1000, 5000))
    iu, iv = PROFILE.index("u") * nh, PROFILE.index("v") * nh
    return np.hypot(target[:, iu + k1 + 1:iu + k5 + 1].sum(1, dtype=np.float64), target[:, iv + k1 + 1:iv + k5 + 1].sum(1, dtype=np.float64))


def turn_of_target(target):
    """(n, D) raw profile-difference targets -> direction (rad, atan2(v, u)) and speed (m/s) of the ERA5 wind at 300 m, for depart_turn."""
    nh, k = len(HEIGHTS), int(np.flatnonzero(np.asarray(HEIGHTS) == 300)[0]) + 1
    u, v = (target[:, PROFILE.index(x) * nh:PROFILE.index(x) * nh + k].sum(1, dtype=np.float64) for x in ("u", "v"))
    return np.arctan2(v, u), np.hypot(u, v)


def turn_wind(d, angle, ts, nh):
    """Rotate the u, v columns of (b, D) normalised departure differences by (b,) angles; one angle per row, so it holds for differences too."""
    a, b = (slice(PROFILE.index(x) * nh, (PROFILE.index(x) + 1) * nh) for x in ("u", "v"))
    c, s = torch.cos(angle)[:, None], torch.sin(angle)[:, None]
    u, v, out = d[:, a] * ts[a], d[:, b] * ts[b], d.clone()
    out[:, a], out[:, b] = (c * u - s * v) / ts[a], (s * u + c * v) / ts[b]
    return out


def cell_mean(x, key, n):
    """(rows, k) values and an integer cell per row -> each row's cell mean."""
    c = np.maximum(np.bincount(key, minlength=n), 1)[:, None]
    return (np.stack([np.bincount(key, x[:, j], n) for j in range(x.shape[1])], 1) / c)[key]


def clean_departures(x, lat, month, trim=0.0):
    """dr.22: one variable's bank departures (n, 44) -> the same with each station's own mean profile replaced by its 30-degree zone's mean
    (the bank has no station id: station = unique latitude). Then, with trim = q > 0, rows whose |column-mean anomaly| from the zone mean is
    above the zone's q quantile take the mean profile of the kept rows of their zone x month cell."""
    zone = depart_key(lat, np.zeros(len(lat))) // 12
    _, st = np.unique(lat, return_inverse=True)
    zm = cell_mean(x, zone, 6)
    x = x - cell_mean(x, st, int(st.max()) + 1) + zm
    if trim:
        k = np.abs((x - zm).mean(1))
        th = np.array([np.quantile(k[zone == z], trim) if (zone == z).any() else np.inf for z in range(6)])
        cut, key = k > th[zone], zone * 12 + np.asarray(month).astype(np.int64) - 1
        keep = np.flatnonzero(~cut)
        n = np.bincount(key[keep], minlength=72)
        m = np.stack([np.bincount(key[keep], x[keep, j], 72) for j in range(x.shape[1])], 1) / np.maximum(n, 1)[:, None]
        x = np.where((cut & (n[key] > 0))[:, None], m[key], x)
    return x


def load_depart_cond(path, bank_path):
    """dr.14: table of scripts/fit_depart_cond.py; refuses another bank, height grid or rows after 2021."""
    with np.load(path) as f:
        g = {k: np.asarray(f[k]) for k in f.files}
    bad = [m for ok, m in ((str(g["bank_sha256"]) == file_sha256(bank_path), "depart_bank is not the residual bank of this fit"),
                           (np.array_equal(g["heights"], np.asarray(HEIGHTS)), "another height grid"), (int(g["year_max"]) <= 2021, "fitted on rows after 2021")) if not ok]
    if bad:
        raise ValueError(f"depart_cond {path}: {'; '.join(bad)}")
    return g


def depart_cond_shift(t, key, tab, tm, ts, nh):
    """dr.14: normalised targets t (B, D) before any departure and their zone x month cell (B,) -> (B, D) normalised departure explained by the row's
    own u, v, T profile: x = P (levels - mu) / sd - cell mean, shift = W[zone] x (levels), zero in every other column.
    tab: mu, sd (3 nh,), P (p, 3 nh), cmean (72, p), W (6, p, 3 nh)."""
    vi = [PROFILE.index(v) for v in ("u", "v", "T")]
    lev = torch.cat([(t[:, i * nh:(i + 1) * nh] * ts[i * nh:(i + 1) * nh] + tm[i * nh:(i + 1) * nh]).cumsum(1) for i in vi], 1)
    x = ((lev - tab["mu"]) / tab["sd"]) @ tab["P"].T - tab["cmean"][key]
    d = torch.einsum("bp,bph->bh", x, tab["W"][key // 12])
    out = torch.zeros_like(t)
    for k, i in enumerate(vi):
        c = slice(i * nh, (i + 1) * nh)
        out[:, c] = torch.diff(d[:, k * nh:(k + 1) * nh], dim=1, prepend=d.new_zeros(len(d), 1)) / ts[c]
    return out


def depart_tables(path, variables, ts, lat, doy, n_target, var_scale=None, row_shear=None, demean=False, var_zmin=None, scale_anom=False, scale_zmax=0.0, zone_scale=None, scale_zmin=None, scale_smooth=None, var_zmax=None, demean_zmin=None, smooth_ramp=None, station_demean=None, col_trim=0.0, lowmode_gain=None, row_turn=None):
    """T6a: balloon_cov bank file (depart (n, 4, 44) balloon - ERA5, lat, month 1-12) -> per-row key, per-key start / count into
    the bank sorted by key, and the bank as normalised target vectors (height differences / ts; untouched variables 0).
    row_shear (T6b): per-row 1-5 km bulk shear; the key gains its tercile (edges from the bank's shear15), 216 cells.
    row_turn (depart_turn): per-row (angle, speed) of the 300 m wind; the bank's u, v are turned to angle 0 before every fade, mean and factor (turn the drawn
    row back with turn_wind), and the key gains the third of 300 m speed, edges from the bank inside each zone x month, 216 cells."""
    if row_turn is not None and (row_shear is not None or station_demean or not {"u", "v"} <= set(variables)
                                 or any((o or {}).get("u") != (o or {}).get("v") for o in (var_scale, var_zmin, var_zmax, zone_scale, scale_zmin, scale_smooth, demean_zmin, lowmode_gain))):
        raise ValueError("depart_turn: needs u and v in depart_vars with the same settings; not together with depart_by_shear or depart_station_demean")
    assert set(var_scale or {}) <= set(variables), f"depart_var_scale keys {set(var_scale)} not in depart_vars {variables}"
    assert set(var_zmin or {}) <= set(variables), f"depart_var_zmin keys {set(var_zmin)} not in depart_vars {variables}"
    assert set(var_zmax or {}) <= set(variables), f"depart_var_zmax keys {set(var_zmax)} not in depart_vars {variables}"
    assert all(np.ndim(z) == 0 or len(z) == 3 for z in (var_zmax or {}).values()), f"depart_var_zmax: a height or 3 (tropics, mid, polar); got {var_zmax}"
    assert set(demean_zmin or {}) <= set(variables), f"depart_demean_zmin keys {set(demean_zmin)} not in depart_vars {variables}"
    assert not scale_zmax or scale_anom, "depart_scale_zmax needs depart_scale_anom = true"
    assert not isinstance(scale_zmax, dict) or set(scale_zmax) <= set(variables), f"depart_scale_zmax keys {set(scale_zmax)} not in depart_vars {variables}"
    assert not zone_scale or scale_anom, "depart_zone_scale needs depart_scale_anom = true"
    assert not scale_zmin or scale_anom, "depart_scale_zmin needs depart_scale_anom = true"
    assert set(scale_zmin or {}) <= set(variables) and all(len(z) == 3 for z in (scale_zmin or {}).values()),         f"depart_scale_zmin: keys in depart_vars, 3 heights each (tropics, mid, polar); got {scale_zmin}"
    assert not scale_smooth or scale_anom, "depart_scale_smooth needs depart_scale_anom = true"
    assert set(scale_smooth or {}) <= set(variables) and all(s > 0 for s in (scale_smooth or {}).values()), f"depart_scale_smooth: keys in depart_vars, sigma > 0 m; got {scale_smooth}"
    assert not smooth_ramp or (scale_smooth and len(smooth_ramp) == 2 and 0 <= smooth_ramp[0] < smooth_ramp[1]), \
        f"depart_scale_smooth_ramp: [z0, z1] with 0 <= z0 < z1, needs depart_scale_smooth; got {smooth_ramp}"
    assert set(zone_scale or {}) <= set(variables) and all(len(z) == 3 for z in (zone_scale or {}).values()), \
        f"depart_zone_scale: keys in depart_vars, 3 factors each (tropics, mid, polar); got {zone_scale}"
    assert set(station_demean or []) <= set(variables), f"depart_station_demean {station_demean} not in depart_vars {variables}"
    assert not col_trim or (station_demean and 0.5 < col_trim < 1), f"depart_col_trim: a quantile in (0.5, 1), needs depart_station_demean; got {col_trim}"
    assert set(lowmode_gain or {}) <= set(variables) and all(len(g) == 3 and min(g) >= 0 for g in (lowmode_gain or {}).values()), \
        f"depart_lowmode_gain: keys in depart_vars, 3 factors >= 0 each (tropics, mid, polar); got {lowmode_gain}"
    with np.load(path) as d:
        dp, blat, bmon = np.asarray(d["depart"], np.float64), np.asarray(d["lat"]), np.asarray(d["month"])
        bsh = np.asarray(d["shear15"], np.float64) if row_shear is not None else None
        if row_turn is not None:
            if "turn_angle" not in d.files:
                raise ValueError(f"depart_turn: {path} has no turn_angle / turn_speed; build it with scripts/global/depart_bank_turn.py")
            bang, bspd = np.asarray(d["turn_angle"], np.float64), np.asarray(d["turn_speed"], np.float64)
    nh = len(HEIGHTS)
    if row_turn is not None:
        iu, iv, c, s = PROFILE.index("u"), PROFILE.index("v"), np.cos(bang)[:, None], np.sin(bang)[:, None]
        dp[:, iu], dp[:, iv] = c * dp[:, iu] + s * dp[:, iv], c * dp[:, iv] - s * dp[:, iu]
    for v in station_demean or []:   # dr.22: before every fade and factor
        dp[:, PROFILE.index(v)] = clean_departures(dp[:, PROFILE.index(v)], blat, bmon, col_trim)
    vec = np.zeros((len(dp), n_target))
    for v in variables:
        i = PROFILE.index(v)
        x = dp[:, i] * (1.0 if scale_anom else float((var_scale or {}).get(v, 1.0)))
        if v in (var_zmin or {}):   # T6e: fade the profile departure in over the 2 km below zmin (no step in the height differences)
            x = x * np.clip((np.asarray(HEIGHTS, np.float64) - var_zmin[v] + 2000.0) / 2000.0, 0.0, 1.0)
        if v in (var_zmax or {}):   # SB5: fade the profile departure out over the 2 km above zmax; SB9: 3 heights = per zone (tropics, mid, polar), 0 = no fade
            zx = np.asarray(var_zmax[v], np.float64)
            if zx.ndim:
                zx = zx[np.array([2, 1, 0, 0, 1, 2])[depart_key(blat, np.zeros(len(blat))) // 12]][:, None]
            x = x * np.where(zx > 0, np.clip((zx + 2000.0 - np.asarray(HEIGHTS, np.float64)) / 2000.0, 0.0, 1.0), 1.0)
        assert np.isfinite(x).all(), f"depart bank {v} has NaN; build it with balloon_cov bank"
        vec[:, i * nh:(i + 1) * nh] = np.concatenate([x[:, :1], np.diff(x, axis=1)], 1) / ts[i * nh:(i + 1) * nh]
    bkey, rkey, nk = depart_key(blat, (bmon - 1) * 30.44 + 15), depart_key(lat, doy), 72
    if row_shear is not None:
        edges = np.quantile(bsh, [1 / 3, 2 / 3])
        bkey, rkey, nk = bkey * 3 + np.searchsorted(edges, bsh), rkey * 3 + np.searchsorted(edges, np.asarray(row_shear)), 216
    if row_turn is not None:
        edges = np.zeros((72, 2))
        for k in np.unique(bkey):
            edges[k] = np.quantile(bspd[bkey == k], [1 / 3, 2 / 3])
        bkey, rkey = (k * 3 + (np.asarray(x)[:, None] > edges[k]).sum(1) for k, x in ((bkey, bspd), (rkey, row_turn[1])))
        nk = 216
    cnt = np.bincount(bkey, minlength=nk)
    if scale_anom:   # T24: mean + scale * (departure - mean) per cell (linear, so the same on the height differences)
        zrow = np.array([2, 1, 0, 0, 1, 2])[depart_key(blat, np.zeros(len(blat))) // 12]   # T27: from the bank's 30-deg cell (cell mean stays exact): 0 tropics |lat| < 30, 1 mid 30-60, 2 polar
        for v, f in {**(var_scale or {}), **(zone_scale or {})}.items():
            if v in (zone_scale or {}):
                f = np.asarray(zone_scale[v], np.float64)[zrow][:, None]   # (n, 1) per-row factor
            sl = slice(PROFILE.index(v) * nh, (PROFILE.index(v) + 1) * nh)
            cm = np.stack([np.bincount(bkey, vec[:, j], nk) for j in range(sl.start, sl.stop)], 1)[bkey] / cnt[bkey, None]
            zmax = float(scale_zmax.get(v, 0.0)) if isinstance(scale_zmax, dict) else scale_zmax   # T30: per-variable cap
            if zmax or v in (scale_zmin or {}) or v in (scale_smooth or {}):   # T26: height-dependent factor on the profile anomaly (back from differences, scale, re-difference)
                h = np.asarray(HEIGHTS, np.float64)
                w = np.clip((zmax + 2000.0 - h) / 2000.0, 0.0, 1.0) if zmax else np.ones_like(h)
                if v in (scale_zmin or {}):   # T31: x1 below the row zone's zmin, full over the 2 km above it (zmin 0: no fade)
                    zm = np.asarray(scale_zmin[v], np.float64)[zrow][:, None]
                    w = w * np.where(zm > 0, np.clip((h - zm) / 2000.0, 0.0, 1.0), 1.0)
                fz = 1.0 + (np.asarray(f, np.float64) - 1.0) * w
                a = np.cumsum((vec[:, sl] - cm) * ts[sl], axis=1)
                if v in (scale_smooth or {}):   # T59n: anomaly + (f - 1) * smooth(anomaly); Gaussian over height, rows normalised
                    sg = float(scale_smooth[v]) * (np.clip((h - smooth_ramp[0]) / (smooth_ramp[1] - smooth_ramp[0]), 0.0, 1.0)[:, None]
                                                   if smooth_ramp else 1.0)   # s1.42: per output height sigma; 0 = identity row
                    with np.errstate(divide="ignore", invalid="ignore"):
                        K = np.where(sg > 0, np.exp(-0.5 * ((h[:, None] - h[None, :]) / np.where(sg > 0, sg, 1.0)) ** 2), np.eye(len(h)))
                    a = a + (fz - 1.0) * (a @ (K / K.sum(1, keepdims=True)).T)
                else:
                    a = a * fz
                vec[:, sl] = cm + np.concatenate([a[:, :1], np.diff(a, axis=1)], 1) / ts[sl]
            else:
                vec[:, sl] = cm + (f if v in (zone_scale or {}) else float(f)) * (vec[:, sl] - cm)
    for v, g3 in (lowmode_gain or {}).items():   # dr.22: factor on the height mean of the anomaly (the same shift at every level: only the first difference changes); cell mean kept
        sl = slice(PROFILE.index(v) * nh, (PROFILE.index(v) + 1) * nh)
        a = np.cumsum((vec[:, sl] - cell_mean(vec[:, sl], bkey, nk)) * ts[sl], axis=1).mean(1)
        gz = np.asarray(g3, np.float64)[np.array([2, 1, 0, 0, 1, 2])[depart_key(blat, np.zeros(len(blat))) // 12]]
        vec[:, sl.start] -= (1.0 - gz) * a / ts[sl.start]
    for v, zm in (demean_zmin or {}).items():   # SB7: remove the cell-mean profile only above zmin (faded in over 2 km), keep the spread
        sl = slice(PROFILE.index(v) * nh, (PROFILE.index(v) + 1) * nh)
        cm = np.stack([np.bincount(bkey, vec[:, j], nk) for j in range(sl.start, sl.stop)], 1)[bkey] / cnt[bkey, None]
        w = np.clip((np.asarray(HEIGHTS, np.float64) - zm) / 2000.0, 0.0, 1.0)
        p = np.cumsum(vec[:, sl] * ts[sl], axis=1) - w * np.cumsum(cm * ts[sl], axis=1)
        vec[:, sl] = np.concatenate([p[:, :1], np.diff(p, axis=1)], 1) / ts[sl]
    if demean:   # T6c: zero-mean departures per cell (the change is linear, so the height differences are de-meaned too)
        vec -= np.stack([np.bincount(bkey, vec[:, j], nk) for j in range(n_target)], 1)[bkey] / cnt[bkey, None]
    o = np.argsort(bkey, kind="stable")
    start = np.concatenate([[0], np.cumsum(cnt)[:-1]])
    return dict(key=rkey, start=start.astype(np.int64), cnt=cnt.astype(np.int64), bank=vec[o].astype(np.float16), order=o)


def load_pick_count(path, bank_path):
    """dr.25: low-Ri layer counts of the donors' own balloons, in bank row order; refuses another bank, height grid or rows after 2021."""
    with np.load(path) as f:
        g = {k: np.asarray(f[k]) for k in f.files}
    bad = [m for ok, m in ((str(g["bank_sha256"]) == file_sha256(bank_path), "counts of another depart_bank"),
                           (np.array_equal(g["heights"], np.asarray(HEIGHTS)), "another height grid"), (int(g["year_max"]) <= 2021, "rows after 2021")) if not ok]
    if bad:
        raise ValueError(f"depart_pick_count {path}: {'; '.join(bad)}")
    return g["nlow"].astype(np.float32)


def low_ri_count(t, tm, ts, nh):
    """dr.25: normalised targets (..., D) -> number of layers with mid-height 1-12 km that have N^2 < .25 shear^2 or N^2 <= 0 (dry), as v3_layerstab_read.layers."""
    z = torch.as_tensor(np.asarray(HEIGHTS, np.float32), device=t.device)
    u, v, T = ((t[..., i * nh:(i + 1) * nh] * ts[i * nh:(i + 1) * nh] + tm[i * nh:(i + 1) * nh]).cumsum(-1) for i in (PROFILE.index(k) for k in ("u", "v", "T")))
    dz, mid = z[1:] - z[:-1], 0.5 * (z[1:] + z[:-1])
    s2 = (u.diff(dim=-1) ** 2 + v.diff(dim=-1) ** 2) / dz ** 2
    n2 = 9.80665 / (0.5 * (T[..., 1:] + T[..., :-1])) * (T.diff(dim=-1) / dz + 9.80665 / 1004.7)
    return (((n2 < 0.25 * s2) | (n2 <= 0)) & (mid >= 1000) & (mid < 12000)).sum(-1)


def depart_size_class(tab, ts, n):
    """dr.42: depart_tables output -> class 0..n-1 of each bank row by the size of its departure in its own cell: squared level anomalies
    (cell mean out) summed over 1-12 km, T over its cell mean plus wind over its cell mean; equal counts per class."""
    h, nh, cnt = np.asarray(HEIGHTS), len(HEIGHTS), tab["cnt"]
    ck, e = np.repeat(np.arange(len(cnt)), cnt), 0.0
    mean = lambda x: (np.bincount(ck, x, len(cnt)) / np.maximum(cnt, 1))[ck]
    for vs in (("T",), ("u", "v")):
        q = 0.0
        for sl in (slice(PROFILE.index(v) * nh, (PROFILE.index(v) + 1) * nh) for v in vs):
            for y in (tab["bank"][:, sl].astype(np.float64) * ts[sl]).cumsum(1)[:, (h >= 1000) & (h <= 12000)].T:
                q = q + (y - mean(y)) ** 2
        e = e + q / np.maximum(mean(q), 1e-12)
    o, rank = np.lexsort((e, ck)), np.empty(len(ck), np.int64)
    rank[o] = np.arange(len(ck)) - tab["start"][ck[o]]
    return rank * n // cnt[ck]


def swap_donors(t, j, group, dep, sweeps, scale, tm, ts, g):
    """dr.42: rows t with donors j -> the same donors in another order: per sweep, random pairs inside a group exchange donors when that
    lowers the summed |low-Ri count of row + departure - the donor's own count|. Group: cell and size class."""
    miss = lambda q: (low_ri_count(t + scale * dep["bank"][q].float(), tm, ts, len(HEIGHTS)) - dep["nlow"][q]).abs()
    out = j.to(t.device).clone()
    cost = miss(out)
    for _ in range(sweeps):
        o = torch.rand(len(j), device=group.device, generator=g).argsort()
        o = o[group[o].argsort(stable=True)]
        a, b = o[:len(o) // 2 * 2:2], o[1::2]
        same = group[a] == group[b]
        a, b = a[same].to(t.device), b[same].to(t.device)
        q = out.clone()
        q[a], q[b] = out[b], out[a]
        cq = miss(q)
        win = cq[a] + cq[b] < cost[a] + cost[b]
        x = torch.cat((a[win], b[win]))
        out[x], cost[x] = q[x], cq[x]
    return out.to(j.device)


RETIE_KM = ((1000.0, 3000.0), (3000.0, 6000.0), (6000.0, 9000.0), (9000.0, 12000.0))


def retie(t, d, on, tm, ts, p):
    """dr.44: normalised targets t and departures d (rows, D; scale already in d), on = rows that take one -> d with its wind steps x
    (N2 of t + d over N2 of t, kept in .1-4)^p per layer at 1-12 km. Then each layer gets its rms over the `on` rows back and each block of RETIE_KM its wind change."""
    nh, z, d = len(HEIGHTS), torch.as_tensor(np.asarray(HEIGHTS, np.float32), device=t.device), d.float()
    dz, mid = z[1:] - z[:-1], 0.5 * (z[1:] + z[:-1])
    cut = lambda v: slice(PROFILE.index(v) * nh, (PROFILE.index(v) + 1) * nh)

    def n2(x):
        T = (x[:, cut("T")] * ts[cut("T")] + tm[cut("T")]).cumsum(-1)
        return 9.80665 / (0.5 * (T[:, 1:] + T[:, :-1])) * (T.diff(dim=-1) / dz + 9.80665 / 1004.7)
    r = (n2(t + d) / n2(t).clamp_min(2e-5)).clamp(0.1, 4.0) ** p
    out, w = d.clone(), on.to(d.dtype).unsqueeze(1)
    for v in ("u", "v"):
        sd = ts[cut(v)][1:]
        s = d[:, cut(v)][:, 1:] * sd
        q = s * r
        q = q * ((s * s * w).sum(0) / (q * q * w).sum(0).clamp_min(1e-12)).sqrt()
        new = s.clone()
        for lo, hi in RETIE_KM:
            k = (mid >= lo) & (mid < hi)
            new[:, k] = q[:, k] + (s[:, k] - q[:, k]).sum(1, keepdim=True) * dz[k] / dz[k].sum()
        out[:, cut(v)] = torch.cat([d[:, cut(v)][:, :1], new / sd], 1)
    return out


def tie_pair_steps(p, heights=HEIGHTS, z=(1000.0, 12000.0)):
    """dr.44: physical profiles p (..., var, height) -> T step and wind step size (..., K) of the K layers whose middle lies in z."""
    h = torch.as_tensor(heights, dtype=p.dtype, device=p.device)
    k = ((h[1:] + h[:-1]) / 2 >= z[0]) & ((h[1:] + h[:-1]) / 2 < z[1])
    T, u, v = (p[..., PROFILE.index(c), :].diff(dim=-1)[..., k] for c in ("T", "u", "v"))
    return T, (u * u + v * v + 1e-6).sqrt()      # 1e-6: finite gradient at zero shear


def stab_adjust(t, tm, ts, ti, nh, n2min, zmin, sweeps=5):
    """V3 s1.44: normalised targets t (rows, D), profile variable index ti (T, K) -> t with T level pairs whose layer
    (mid-height >= zmin, linear fade over the 1 km below) has N^2 = g / T (dT/dz + g / cp) < n2min moved apart symmetrically
    to n2min (the pair mean kept). Gauss-Seidel sweeps upward; other columns untouched."""
    a, g, cp = ti * nh, 9.80665, CP
    z = torch.as_tensor(np.asarray(HEIGHTS, np.float64), device=t.device)
    lev = (t[:, a:a + nh].double() * ts[a:a + nh].double() + tm[a:a + nh].double()).cumsum(1)
    dz, zm = z[1:] - z[:-1], 0.5 * (z[1:] + z[:-1])
    w = ((zm - (zmin - 1000.0)) / 1000.0).clamp(0, 1)
    for _ in range(sweeps):
        for k in torch.nonzero(w > 0).flatten().tolist():
            lo, hi = lev[:, k], lev[:, k + 1]
            m = 0.5 * (lo + hi)
            need = (n2min * m / g - g / cp) * dz[k]
            d = hi - lo
            nd = torch.where(d < need, d + w[k] * (need - d), d)
            lev[:, k], lev[:, k + 1] = m - 0.5 * nd, m + 0.5 * nd
    out = t.clone()
    out[:, a:a + nh] = ((torch.cat([lev[:, :1], lev[:, 1:] - lev[:, :-1]], 1) - tm[a:a + nh].double()) / ts[a:a + nh].double()).to(t.dtype)
    return out


def lat_band_probs(lat, groups, w):
    """RA40: per-row draw probabilities = the plain (or balance_groups) probability x the row's |lat| band factor w = [tropics, mid, polar], normalised."""
    if groups is None:
        p = np.full(len(lat), 1.0 / len(lat))
    else:
        ug, gi, gc = np.unique(np.asarray(groups), return_inverse=True, return_counts=True)
        p = 1.0 / (len(ug) * gc[gi])
    band = np.digitize(np.abs(np.asarray(lat, np.float64)), [23.5, 60.0])
    p = p * np.asarray(w, np.float64)[band]
    return p / p.sum()


def pair_index(tr_idx, pairs, pair_dt):
    """V3 C5: partner links over all rows (pairs[i] = partner row, -1 none; pair_dt hours) -> (a, b, dt) as positions in
    tr_idx, each pair once (a < b), both rows training rows."""
    pos = np.full(len(pairs), -1, np.int64)
    pos[tr_idx] = np.arange(len(tr_idx))
    pr = np.asarray(pairs, np.int64)[tr_idx]
    j = np.where(pr >= 0, pos[np.clip(pr, 0, None)], -1)
    i = np.arange(len(tr_idx))
    ok = (j >= 0) & (j > i)
    return i[ok], j[ok], np.abs(np.asarray(pair_dt, np.float64)[tr_idx][ok])


def pair_codes(e0, fresh, dt, log_tau):
    """eps1 = rho eps0 + sqrt(1 - rho^2) fresh, rho = exp(-dt / tau) per code dimension; e0 / fresh (B, m, d), dt (B,)."""
    rho = torch.exp(-dt[:, None, None] / torch.exp(log_tau)[None, None, :])
    return rho * e0 + torch.sqrt((1 - rho * rho).clamp_min(1e-8)) * fresh


def kept_pairs(d, m):
    """V3 C5: the data file's row_pair / pair_dt_h (build_global --pair-share) restricted to the kept rows m (bool, all rows),
    partner indices renumbered to the kept order; a partner outside m -> -1."""
    assert "row_pair" in d and "pair_dt_h" in d, "pair_weight needs a data file built with build_global --pair-share"
    rp = np.asarray(d["row_pair"], np.int64)
    new = np.cumsum(m) - 1
    ok = (rp >= 0) & m[np.clip(rp, 0, None)]
    return np.where(ok, new[np.clip(rp, 0, None)], -1)[m], np.asarray(d["pair_dt_h"])[m]


SAVE_NOW = threading.Event()   # V3 s1.13: set by SIGUSR1 (Slurm --signal=USR1@300); the loop writes a resume checkpoint at the end of the step


def resume_path(out, resume):
    """V3 s1.12: where the resume checkpoint lives. "auto" = <out>.resume (an extension no model glob picks up)."""
    return None if not resume else (f"{out}.resume" if resume == "auto" else resume)


def _member_state(M):
    st = dict(model=M["model"].state_dict(), opt=M["opt"].state_dict(), sched=M["sched"].state_dict(), g=M["g"].get_state(),
              best=M["best"], best_state=M["best_state"], bad=M["bad"], history=list(M["history"]), done=M["done"], snaps=M["snaps"])
    for k in ("ema", "aux"):
        if M.get(k) is not None:
            st[k] = M[k].state_dict()
    if M["logsig"] is not None:
        st["logsig"] = M["logsig"].detach().cpu().clone()
    if M.get("site") is not None:
        st["site"] = M["site"].detach().cpu().clone()
    if M.get("ema_lag") is not None:
        st["ema_lag"] = [p.detach().cpu().clone() for p in M["ema_lag"]]
    if "log_tau" in M:
        st["log_tau"], st["tau_opt"] = M["log_tau"].detach().cpu().clone(), M["tau_opt"].state_dict()
    return st


def _member_load(M, st):
    M["model"].load_state_dict(st["model"])          # in place: the optimiser keeps its parameter references
    M["opt"].load_state_dict(st["opt"])
    M["sched"].load_state_dict(st["sched"])
    M["g"].set_state(st["g"])
    M.update(best=st["best"], best_state=st["best_state"], bad=st["bad"], history=list(st["history"]), done=st["done"], snaps=st["snaps"])
    for k in ("ema", "aux"):
        if M.get(k) is not None:
            M[k].load_state_dict(st[k])
    with torch.no_grad():
        if M["logsig"] is not None:
            M["logsig"].copy_(st["logsig"])
        if M.get("site") is not None:
            M["site"].copy_(st["site"])
        if st.get("ema_lag") is not None:
            M["ema_lag"] = [p.to(next(M["model"].parameters()).device) for p in st["ema_lag"]]
        if "log_tau" in M:
            M["log_tau"].copy_(st["log_tau"])
            M["tau_opt"].load_state_dict(st["tau_opt"])


# mr.05: options that act on profile targets only; without a known profile layout (n_prof = 0) each of them would be skipped silently.
PROFILE_ONLY = ("airport_hour_mean", "airport_low_boost", "bwind_weight", "conv_c", "derived_weight", "inv_tail_weight", "jump_k", "layer_cross_weight", "layer_weight", "low_weight", "lowrank_k", "noise_local", "patch_es_weight",
                "rh_censor", "rh_loss_weight", "ri_weight", "shear_tail_weight", "spd_tail_weight", "spec_pow_weight", "spec_weight", "ss_link_weight", "step_strides",
                "step_weight", "superadiabatic_weight", "tie_pair_weight", "trop_z_weight", "wind_vec_weight", "vario_weight", "cross_tie_weight", "cross_vario_weight",
                "cross_corr_weight", "cross_low_weight", "ssr_weight", "shear_vec_es_weight", "twes_weight", "sig_weight", "op_mask",
                "ashl", "chart_loss_weight", "nshear", "stable_law", "joint_es_weight", "joint_slice_weight", "joint_vs_weight",
                "b101_weight", "film_sa07", "ri_shear", "at_sm_crps_gw", "loc_head_l", "obs_tokens", "dequant_igra")


def solar_bin3(hour_sin, hour_cos):
    """mr.44: raw hour_sin, hour_cos -> 3-hour solar bin 0..7"""
    return np.floor(np.mod(np.arctan2(hour_sin, hour_cos), 2 * np.pi) * 4 / np.pi).astype(np.int64) % 8


def hour_mean_term(uv, uv_t, hbin):
    """mr.44 airport_hour_mean: members uv (B, m, 2) and truth uv_t (B, 2), m/s at 10 m; hbin (B,) 0..7, -1 = row not used -> squared error of the
    mean speed per bin, in units of 3 m/s, averaged over the rows. Products of two different rows only, so day-to-day scatter does not enter it.
    Speeds below 1.5 m/s count as 1.5 (airports report calm there)."""
    k = hbin >= 0
    spd = lambda x: (x.square().sum(-1) + 1e-6).sqrt().clamp_min(1.5)
    d = (spd(uv[k]).mean(1) - spd(uv_t[k])) / 3.0
    n, a, b = (d.new_zeros(8).index_add(0, hbin[k], x) for x in (torch.ones_like(d), d, d * d))
    return ((a * a - b) / (n - 1).clamp_min(1)).sum() / n.sum().clamp_min(1)


def dequantise_levels(t, half, ts, n_prof, n_h, rows=None):
    """B3-01: uniform noise in (-half, half) on every u, v and T level (K, m/s) of normalised height-step targets; RH and the surface columns stay.
    rows (B,) bool: the sonde rows, None = all."""
    e = (2 * torch.rand(len(t), 3, n_h, device=t.device) - 1) * half
    if rows is not None:
        e = e * rows.view(-1, 1, 1)
    d = torch.diff(e, dim=-1, prepend=torch.zeros_like(e[..., :1])).flatten(1) / ts[:3 * n_h]
    return torch.cat([t[:, :3 * n_h] + d, t[:, 3 * n_h:]], 1)


FILL_LOW_TOP, FILL_LOW_TOL, FILL_LOW_OFF = 300.0, 0.16, 0.3   # mr.30, from s1.204: m, m/s, m/s
FILL_TOL = dict(u=0.02, v=0.02, T=0.05, RH=0.05)              # mr.30, C-6: distance from the line between the two neighbour heights


def fill_flags(x, zmax=None):
    """mr.30: x (B, 4, H) physical levels (PROFILE order) of the data as reported -> bool (B, 4, H), True = filled by a straight line, not measured.
    (a) s1.204: u and v at 10-300 m all within FILL_LOW_TOL of a line -> u and v from 50 m up to the first height more than
    FILL_LOW_OFF off the line through 10 and 200 m. T is left alone there: its straight rows are real mixed air.
    (b) C-6: a height where u, v and T all lie on the line between their neighbours; RH joins when it does too.
    The lowest and the highest height always count as measured. zmax: no flag at or above it (the anchor's heights)."""
    z = torch.as_tensor(np.asarray(HEIGHTS), dtype=x.dtype, device=x.device)
    out = torch.zeros(x.shape, dtype=torch.bool, device=x.device)
    w = (z[1:-1] - z[:-2]) / (z[2:] - z[:-2])
    near = (x[..., 1:-1] - (x[..., :-2] * (1 - w) + x[..., 2:] * w)).abs() < torch.tensor([FILL_TOL[v] for v in PROFILE], dtype=x.dtype, device=x.device)[:, None]
    iu, iv, iT, iR = (PROFILE.index(v) for v in ("u", "v", "T", "RH"))
    j = near[:, iu] & near[:, iv] & near[:, iT]
    for i in (iu, iv, iT):
        out[:, i, 1:-1] = j
    out[:, iR, 1:-1] = j & near[:, iR]
    uv, low = x[:, [iu, iv]], z <= FILL_LOW_TOP
    zl = z[low] - z[low].mean()
    d = uv[..., low] - uv[..., low].mean(-1, keepdim=True)
    straight = ((d - (d * zl).sum(-1, keepdim=True) / (zl * zl).sum() * zl).abs() <= FILL_LOW_TOL).all(-1).all(-1)
    k = int((z - 200.0).abs().argmin())
    off = ((uv - (uv[..., :1] + (uv[..., k:k + 1] - uv[..., :1]) * (z - z[0]) / (z[k] - z[0]))).abs() > FILL_LOW_OFF).any(1)
    run = straight[:, None] & (torch.cumsum(off.int(), -1) == 0)
    run[:, 0] = run[:, -1] = False
    out[:, iu] |= run
    out[:, iv] |= run
    return out if zmax is None else out & (z < zmax)


def fill_operator(flags):
    """mr.30: flags (B, 4, H) -> f(levels (B, ..., 4, H)) that puts every flagged height on the line between the nearest measured heights."""
    H_ = flags.shape[-1]
    z = torch.as_tensor(np.asarray(HEIGHTS), dtype=torch.float32, device=flags.device)
    i = torch.arange(H_, device=flags.device).expand(flags.shape)
    lo = torch.where(flags, torch.zeros_like(i), i).cummax(-1).values
    hi = torch.where(flags, torch.full_like(i, H_ - 1), i).flip(-1).cummin(-1).values.flip(-1)
    w = (z[i] - z[lo]) / (z[hi] - z[lo]).clamp_min(1.0)

    def f(x):
        sh = (len(x),) + (1,) * (x.dim() - 3) + flags.shape[1:]
        a, b, w_, fl = (q.view(sh).expand(x.shape) for q in (lo, hi, w, flags))
        xa = x.gather(-1, a)
        return torch.where(fl, xa + w_ * (x.gather(-1, b) - xa), x)
    return f


def fill_apply(t, f, tm_, ts_):
    """fill_operator f on normalised height differences t (B, n_out) or (B, m, n_out); the surface columns pass through."""
    n = N_PROF
    x = (t[..., :n] * ts_[:n] + tm_[:n]).unflatten(-1, (len(PROFILE), len(HEIGHTS))).cumsum(-1)
    y = f(x)
    dx = torch.diff(y - x, dim=-1, prepend=torch.zeros_like(x[..., :1]))   # only the change is added, so untouched heights keep their bits
    return torch.cat([t[..., :n] + dx.flatten(-2) / ts_[:n], t[..., n:]], -1)


def site_eps(table, k_, m, noise_dim, d0, sd):
    """mr.31: noise (B, m, noise_dim) whose numbers d0 .. d0 + K carry the station codes table[k_], standardised over the stations, so that
    code + spread has mean 0 and variance 1 over the stations: the same first two moments as the N(0, 1) draw that replaces it when serving."""
    z = (table - table.mean(0)) / table.std(0, unbiased=False).clamp_min(1e-6)
    e = torch.randn(len(k_), m, noise_dim, device=table.device)
    K = table.shape[1]
    return torch.cat([e[..., :d0], math.sqrt(1 - sd * sd) * z[k_][:, None] + sd * e[..., d0:d0 + K], e[..., d0 + K:]], -1)


def check_profile_layout(cfg, tnames, n_cols, n_prof):
    """mr.05: raise when the targets are profiles, or the config asks for a profile loss, but the profile layout is not recognised."""
    if n_prof:
        return
    prof = [str(x) for x in tnames if re.fullmatch(r"(u|v|T|RH)_d?\d+", str(x))]
    if prof:
        raise ValueError(f"blueprint item 31: {len(prof)} profile targets ({prof[0]} .. {prof[-1]}) on a {len(tnames)}-column grid, but train.py assumes "
                         f"{N_PROF + 3} (HEIGHTS); this would silently switch off every profile loss. Derive n_prof from the npz heights first (T2 / R1)")
    on = [k for k in PROFILE_ONLY if k in cfg and cfg[k] != DEFAULTS[k]]
    if on:
        raise ValueError(f"profile options {on} are set, but the dataset names {len(tnames)} targets ({n_cols} columns) and they need the "
                         f"{N_PROF + 3} named profile targets; they would be switched off silently (mr.05)")


def pass2_model_kw(cfg, names, norm, cm, cs, n_prof, linear_cols, model_kw, log):
    """V4 Pass 2: model_kw of the local head (B5-01) and the token encoder (B3-01). Sets the scale of lat / lon in cm, cs and norm when the start model
    ignored them (the head reads them, the rest of the model sees 0). -> dict of the grids for LocHead.set_grids."""
    grids, mask = {}, []
    if cfg["loc_head_l"]:
        from tempest.generator.loc_head import CLOCK, LATLON_SD, STATICS
        from tempest.geo import statics as gs
        if not 24 <= int(cfg["loc_head_l"]) <= 40:
            raise ValueError("loc_head_l must be 24-40 (0 = off)")
        lack = [k for k in CLOCK if k not in names]
        if lack:
            raise ValueError(f"loc_head_l needs the input columns {lack}")
        for i in (names.index("lat"), names.index("lon")):
            if cs[i] >= 1e29:
                cm[i], cs[i] = 0.0, LATLON_SD
                norm["cm"][i], norm["cs"][i] = 0.0, LATLON_SD
                mask.append(i)
        kw = dict(L=int(cfg["loc_head_l"]), cols={k: [names.index(k), float(norm["cm"][names.index(k)]), float(norm["cs"][names.index(k)])] for k in CLOCK},
                  statics=[names.index(k) for k in STATICS if k in names], n_prof=n_prof, z=[float(h) for h in HEIGHTS], ts=norm["ts"][:n_prof].tolist(), mask=mask)
        jobs = [("rough", lambda: gs.roughness_grid(cfg["roughness"]))] if cfg["roughness"] else []
        if cfg["satclip"] == "l10":
            jobs.append(("satclip", gs.satclip_grid))
        elif cfg["satclip"] != "none":
            raise ValueError(f"satclip {cfg['satclip']!r}: none or l10")
        for k, get in jobs:
            try:
                g_, *at = get()
            except gs.MissingAsset as e:
                if not cfg["allow_missing_assets"]:
                    raise
                log(f"WARNING: {e}; the local head goes on without {k} (allow_missing_assets)")
                continue
            grids[k], kw[k] = g_, dict(shape=list(g_.shape), at=at)
        model_kw["loc_head"] = kw
        log(f"loc_head L {kw['L']}, ground inputs {[names[i] for i in kw['statics']]}, grids {sorted(grids)}, hidden from the rest {[names[i] for i in mask]}")
    if cfg["obs_tokens"]:
        from tempest.generator.film_sa07 import film_columns
        from tempest.generator.loc_head import CLOCK
        off = {i for i, k in enumerate(names) if k in CLOCK or cs[i] >= 1e29} | set(linear_cols) | set(mask)
        if model_kw.get("film_sa07") or model_kw.get("ri_shear"):
            off |= set(film_columns(names))
        model_kw["obs_tok"] = dict(off=sorted(int(i) for i in off))
    return grids


def train(cond, target, year, cfg=None, out=None, device=None, log=print, meta=None, members=1, fill_top_idx=None, groups=None, obs_era5=None, val_only=None,
          pairs=None, pair_dt=None, resume=None, ckpt_every=0, row_weight=None, depart_skip=None, row_point=None, ground_swap=None,
          store_rows=None):
    """-> one checkpoint, or dict(members=[...]) when members > 1 (member k uses seed + k).
    groups (N,) int: row group ids for cfg balance_groups (dataset array row_group).
    row_point (N,) int: with cfg site_effect, the store point of each row = its station (dataset array of the same name).
    store_rows (N,) int: with cfg obs_tokens, each row's entry in the token store (= its row in the dataset file); None = the same order.
    ground_swap (N,) int8: mr.44, see ground_swap_apply (dataset array named by cfg ground_swap_array).
    fill_top_idx (N, 4) int8: with cfg fill_mask or op_mask, the highest real height per row and variable (dataset array of the same name).
    obs_era5 (N,) bool: with cfg obs_op, the rows that are ERA5 (I7; dataset array of the same name).
    val_only (N,) bool, RA75e opt-in: rows of held-out stations, used only for validation (needs keep_last = false to select anything).
    resume (V3 s1.12, opt-in): "auto" (<out>.resume) or a path. Every ckpt_every steps, and on SIGUSR1, the full training
    state (weights, optimiser, scheduler, batch generators, torch RNG, EMA, history) is written there atomically; a rerun
    with the same arguments continues from it and gives the same weights as an unbroken run. None = off, as before."""
    if ckpt_every and not resume:
        raise ValueError("ckpt_every needs resume ('auto' or a path)")
    if resume and not out and resume == "auto":
        raise ValueError("resume='auto' needs out (the checkpoint goes to <out>.resume)")
    unknown = sorted(set(cfg or {}) - set(DEFAULTS) - {"members"})
    if unknown:                                          # audit D6-001: a typo was silently ignored; warn (not raise: s25 overlays carry extra keys such as 'base')
        log(f"WARNING: config keys not used by train(): {unknown}")
    cfg = {**DEFAULTS, **(cfg or {})}
    if cfg["antithetic"]:
        assert cfg["m"] >= 4 and cfg["m"] % 2 == 0 and not cfg["m_final"] and cfg["arch"] == "mlp", "antithetic needs an even m >= 4, no m_final, arch mlp"
    if cfg["ema_lag_steps"] and not (0 < cfg["ema_lag_steps"] < cfg["steps"] and cfg["ema_decay"] and cfg["keep_last"] and not cfg["ema_warmup"]):
        raise ValueError("ema_lag_steps needs 0 < ema_lag_steps < steps, ema_decay > 0, keep_last = true and no ema_warmup")
    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    rng = np.random.default_rng(cfg["seed"])
    torch.set_float32_matmul_precision("high")

    year = np.asarray(year)
    tr, val = split(year, cond, list((meta or {}).get("cond_names", [])), cfg)
    if val_only is not None:
        assert not cfg["keep_last"], "val_only (--val-points) selects by validation: set keep_last = false"
        tr, val = apply_val_only(tr, val, val_only)
        log(f"val_only: {int(val.sum()):,} held-out-station rows are the validation set, {int(tr.sum()):,} training rows")
    tr_idx, va_idx = np.flatnonzero(tr), np.flatnonzero(val)
    if len(tr_idx) == 0 or len(va_idx) == 0:
        raise ValueError("need both training and validation years; check val_years and the year array")
    if cfg["obs_op"]:                                # I7: early stopping on balloon rows only (the operator is not part of the product)
        if obs_era5 is None:
            raise ValueError("obs_op needs the dataset's obs_era5 array (scripts/global/build_obsop_mix.py)")
        obs_era5 = np.asarray(obs_era5, bool)
        va_idx = va_idx[~obs_era5[va_idx]]
        if len(va_idx) == 0:
            raise ValueError("obs_op: no balloon (unflagged) validation rows")
    if cfg["train_rows"] and len(tr_idx) > cfg["train_rows"]:
        tr_idx = np.sort(np.random.default_rng(777).choice(tr_idx, cfg["train_rows"], replace=False))
    va_idx = rng.choice(va_idx, min(len(va_idx), cfg["val_rows"]), replace=False)

    # Normalisation from training rows only, so validation stays unseen.
    # A constant column gets scale 1, not ~0: otherwise any new value at query time explodes to +-1e6.
    safe = lambda s: np.where(s > 1e-6, s, 1.0)
    names, tnames = list((meta or {}).get("cond_names", [])), list((meta or {}).get("target_names", []))
    # sp is learned as the departure from standard pressure at the grid elevation (Sampler adds it back)
    sp_offset = [tnames.index("sp"), names.index("elev_grid")] if "sp" in tnames and "elev_grid" in names else None

    def targets(idx):  # rows of target (a copy), with the sp offset removed
        t = np.array(target[idx], np.float64)
        if sp_offset:
            t[:, sp_offset[0]] -= standard_pressure(cond[idx, sp_offset[1]])
        return t

    ref = np.sort(rng.choice(tr_idx, min(len(tr_idx), 1_000_000), replace=False))  # stats from 1M rows: avoids copying the full set
    cm, cs = cond[ref].mean(0), safe(cond[ref].std(0))
    for k in cfg["ignore_inputs"]:  # L3: a huge scale makes the normalised column 0 everywhere (training and Sampler alike)
        if not (cfg["solar_inertia"] and k == "lat"):   # W2 2.2: the solar inputs need its real scale; the network hides it itself
            cs[names.index(k)] = 1e30
    tref = targets(ref)
    tm, ts = tref.mean(0), safe(tref.std(0))
    norm = {k: torch.tensor(v, dtype=torch.float32) for k, v in dict(cm=cm, cs=cs, tm=tm, ts=ts).items()}
    init_ck = None
    if cfg["init"]:                                   # N2: the start weights only make sense with the normalisation they were fit with
        init_ck = torch.load(cfg["init"], map_location="cpu", weights_only=True)
        init_ck = init_ck["members"] if "members" in init_ck else [init_ck]
        cm_run, cs_run = cm, cs
        norm = {k: torch.as_tensor(v, dtype=torch.float32) for k, v in init_ck[0]["norm"].items()}
        cm, cs, tm, ts = (norm[k].double().numpy() for k in ("cm", "cs", "tm", "ts"))
        n_old = len(cm)
        if cfg["init_widen"] and n_old < len(names):   # GX14: appended columns keep this run's normalisation
            old_names = [str(x) for x in init_ck[0].get("cond_names", [])]
            if old_names != names[:n_old]:
                raise ValueError(f"init_widen: the init's cond_names are not a prefix of this dataset's")
            cm, cs = np.r_[cm, cm_run[n_old:]], np.r_[cs, cs_run[n_old:]]
            norm["cm"], norm["cs"] = torch.as_tensor(cm, dtype=torch.float32), torch.as_tensor(cs, dtype=torch.float32)
            log(f"init_widen: {len(names) - n_old} new input columns {names[n_old:]} start at weight 0")
        c0 = init_ck[0]   # audit S1-008: the start checkpoint's normalisation wins; say so when it does not match this run (warning only, nothing changes)
        lost = [k for k in cfg["ignore_inputs"] if k in names and names.index(k) < len(cs) and cs[names.index(k)] < 1e29]
        if lost:
            log(f"WARNING: init checkpoint normalisation does not ignore {lost}: those inputs stay live (ignore_inputs is overridden by init)")
        for key, now in (("cond_names", names), ("sp_offset", sp_offset), ("rh_target", (meta or {}).get("rh_target", "rh"))):
            if key in c0 and c0[key] is not None and list(np.atleast_1d(c0[key])) != list(np.atleast_1d(now if now is not None else [])):
                log(f"WARNING: init checkpoint {key} differs from this dataset")
    anc_norm = {k: v.clone() for k, v in norm.items()}   # the init's own normalisation: the frozen anchor is checked against it
    if cfg["raw_mode"] not in ("", "raw0", "raw1"):
        raise ValueError(f"raw_mode {cfg['raw_mode']!r}: raw0 or raw1")
    if cfg["raw_mode"] == "raw0":                     # V4 B5-01: no climatology input; a huge scale makes the normalised column 0
        if cfg["ft_anchor_zmin"] or cfg["distill_teacher"]:
            raise ValueError("raw_mode raw0: the init model behind ft_anchor_zmin / distill_teacher was fitted with the climatology inputs, set those to 0 / off")
        off_ = [i for i, k in enumerate(names) if k.startswith("clim_") or k == "ztrop_clim"]
        cs = np.array(cs, dtype=np.float64)
        cs[off_], norm["cs"] = 1e30, norm["cs"].clone()
        norm["cs"][off_] = 1e30
        log(f"raw0: {len(off_)} climatology inputs off")
    linear_cols = [names.index(k) for k in cfg["linear_features"] if k in names]
    if len(linear_cols) < len(cfg["linear_features"]):   # warning only: AUD-E1 lost vf50's straight-line term to a renamed column, unnoticed
        log(f"WARNING: linear_features not in this dataset, dropped: {[k for k in cfg['linear_features'] if k not in names]}")
    lin_names = [names[i] for i in linear_cols]
    pp = [[lin_names.index(a_), lin_names.index(b_)] for a_, b_ in (cfg["product_pairs"] or [])]
    n_prof = N_PROF if len(tnames) == N_PROF + 3 else 0
    check_profile_layout(cfg, tnames, target.shape[1], n_prof)
    if cfg["UPPER_V5_TRACK2"] and HEIGHTS[-1] < UPPER_MIN_TOP_M:
        raise ValueError(f"UPPER_V5_TRACK2: the targets end at {HEIGHTS[-1] / 1000:.0f} km, the 34-90 km stages need their own dataset")
    model_kw = {}                                     # L3 options; empty = the adopted network
    if cfg["solar_inertia"]:
        bad_ = [k for k in ("init", "geo_sh", "loc_head", "context_inputs", "anom_clim", "own_loss") if cfg.get(k)]
        if bad_ or "lat" not in cfg["ignore_inputs"] or cfg["arch"] != "mlp":
            raise ValueError(f"solar_inertia is built for a fresh plain mlp with lat in ignore_inputs (set: {bad_}, arch {cfg['arch']})")
        sc_ = [names.index(k) for k in ("lat", "doy_sin", "doy_cos", "hour_sin", "hour_cos")]
        model_kw["solar_inertia"] = dict(cols=sc_, mu=[float(cm[i]) for i in sc_], sd=[float(cs[i]) for i in sc_])
    if cfg["geo_sh"]:
        assert not {"lat", "lon"} & set(cfg["ignore_inputs"]), "geo_sh drops lat/lon itself and needs their real scale; do not also ignore them"
        gc = [names.index("lat"), names.index("lon")]
        model_kw["geo"] = dict(cols=gc, mu=[float(cm[i]) for i in gc], sd=[float(cs[i]) for i in gc], L=int(cfg["geo_sh"]), siren=int(cfg["geo_siren"]),
                               **({"w0": float(cfg["geo_siren_w0"])} if cfg["geo_siren_w0"] != 1.0 else {}))
    if cfg["context_inputs"]:
        model_kw["context_cols"] = [names.index(k) for k in cfg["context_inputs"]]
        if cfg["context_film_sep"]:
            model_kw["ctx_sep"] = True
    assert not cfg["terrain_head_only"] or cfg["terrain_head_inputs"], "terrain_head_only needs terrain_head_inputs"
    if cfg["terrain_head_inputs"]:
        hts =np.concatenate([np.tile(np.asarray(HEIGHTS, float), len(PROFILE)), np.zeros(target.shape[1] - N_PROF)]) if n_prof else np.zeros(target.shape[1])
        model_kw["terrain_head"] = dict(cols=[names.index(k) for k in cfg["terrain_head_inputs"]], height=hts.tolist())
        if cfg["terrain_head_cumulative"]:
            assert n_prof, "terrain_head_cumulative needs profile targets"
            model_kw["terrain_head"]["cum"] = dict(n_prof=N_PROF, nh=len(HEIGHTS), ts=[float(x) for x in ts[:N_PROF]])
        if cfg["terrain_head_flow"]:
            model_kw["terrain_head"]["flow"] = True
            if not cfg["terrain_head_flow_state"]:
                model_kw["terrain_head"]["flow_state"] = False
        if cfg["terrain_head_only"]:
            model_kw["terrain_head"]["head_only"] = True
            log(f"terrain_head_only: the trunk sees {cfg['terrain_head_inputs']} as 0; they act only through the height-decayed head")
        if cfg["terrain_head_true_site"]:
            s_, g_ = names.index("elev_site"), names.index("elev_grid")
            assert abs(cm[s_] - cm[g_]) < 1e-3 and abs(cs[s_] - cs[g_]) < 1e-3, "elev_site / elev_grid normalisation differ: the trunk copy would not be exact"
            model_kw["terrain_head"]["trunk_site"] = [s_, g_]

    if cfg["noise_t_dims"]:
        model_kw["noise_t"] = dict(dims=int(cfg["noise_t_dims"]), nu=float(cfg["noise_t_nu"]), clip=float(cfg["noise_t_clip"]), **({"head": int(cfg["noise_t_head"])} if cfg["noise_t_head"] else {}))
    if cfg["noise_local"]:                            # dr.43
        if cfg["arch"] != "mlp":
            raise ValueError("noise_local is built for arch mlp only")
        model_kw["noise_local"] = dict(cols=[PROFILE.index(v_) * len(HEIGHTS) + i for v_ in ("u", "v") for i in range(1, len(HEIGHTS)) if HEIGHTS[i - 1] >= 1000])
        log(f"noise_local: {len(model_kw['noise_local']['cols'])} free noise numbers on the u, v steps from 1 km up")
    if cfg["jump_k"] and n_prof:
        model_kw["jump"] = dict(K=int(cfg["jump_k"]), top=float(cfg["jump_top"]), height=[float(x) for x in HEIGHTS], n_var=len(PROFILE),
                                inv_ts=(1.0 / np.asarray(norm["ts"][:N_PROF], float)).tolist())   # model adds raw-unit jumps in normalised-target space

    if cfg["conv_c"] and n_prof:
        model_kw["conv"] = dict(C=int(cfg["conv_c"]), layers=int(cfg["conv_layers"]), k=int(cfg["conv_k"]), n_var=len(PROFILE), n_h=len(HEIGHTS),
                                 **({"attn": int(cfg["conv_attn"])} if cfg["conv_attn"] else {}))

    if cfg["lowrank_k"] and n_prof:
        model_kw["lowrank"] = dict(K=int(cfg["lowrank_k"]), L=int(cfg["lowrank_l"]), n_var=len(PROFILE), height=[float(x) for x in HEIGHTS],
                                   **({"inv_ts": (1.0 / np.asarray(norm["ts"][:N_PROF], float)).tolist()} if cfg["lowrank_inv_ts"] else {}))   # audit D1-001 opt-in: raw-unit cosine modes, as jump

    if cfg["chart_loss_weight"] and not cfg["ashl"]:
        raise ValueError("chart_loss_weight needs ashl")
    if (cfg["ashl"] or cfg["nshear"] or cfg["stable_law"]) and n_prof:     # PC2 T3
        if cfg["arch"] not in ("mlp", "cno_unet_1d_haart") or cfg["anom_clim"] or cfg["obs_cond"]:
            raise ValueError("ashl / nshear / stable_law need arch mlp or cno_unet_1d_haart without anom_clim and obs_cond (both act after the chart)")
        from tempest.generator import ashl
        _nh = len(HEIGHTS)
        _d = tref[:, PROFILE.index("T") * _nh:(PROFILE.index("T") + 1) * _nh]
        _T = np.cumsum(_d, -1)
        model_kw["chart"] = dict(cols=[PROFILE.index(v) * _nh for v in ("u", "v", "T")], tm=norm["tm"][:N_PROF].tolist(), ts=norm["ts"][:N_PROF].tolist(),
                                 elev=[names.index("elev_site"), float(norm["cm"][names.index("elev_site")]), float(norm["cs"][names.index("elev_site")])]
                                 if "elev_site" in names else None)
        if cfg["stable_law"]:
            model_kw["chart"]["stable"] = True
        if cfg["ashl"]:
            if not 0 < float(cfg["ashl_clamp"]) <= 15:
                raise ValueError("ashl_clamp must lie in (0, 15]")
            model_kw["chart"]["ashl"] = dict(sd=[float(x) for x in safe(_T[:, ashl.anchor_index()].std(0))],
                                             **({"clamp": float(cfg["ashl_clamp"])} if cfg["ashl_clamp"] != 15.0 else {}))
        if cfg["nshear"]:
            if not 0 < float(cfg["nshear_floor"]) < 1:
                raise ValueError("nshear_floor must lie in (0, 1)")
            _n2 = np.maximum(ashl.n2(_T[:, :-1], _T[:, 1:], _d[:, 1:], np.diff(HEIGHTS)), 0).mean(0)
            model_kw["chart"]["nshear"] = dict(ref=[max(float(x), 1e-6) for x in _n2], zmin=float(cfg["nshear_zmin"]), floor=float(cfg["nshear_floor"]),
                                               cap=float(cfg["nshear_cap"]))

    if cfg["at_sm_crps_gw"]:
        raise ValueError(f"at_sm_crps_gw needs targets on uniform heights over 35-80.5 km; these end at {max(HEIGHTS) / 1000:g} km")
    if (cfg["film_sa07"] or cfg["ri_shear"]) and n_prof:     # V4 B6-01
        if cfg["arch"] not in ("mlp", "cno_unet_1d_haart") or cfg["anom_clim"] or cfg["obs_cond"] or (cfg["ri_shear"] and cfg["nshear"]):
            raise ValueError("film_sa07 / ri_shear need arch mlp or cno_unet_1d_haart without anom_clim and obs_cond, and not nshear next to ri_shear")
        from tempest.generator import ashl
        from tempest.generator.film_sa07 import film_columns
        _nh, _fk = len(HEIGHTS), dict(cols=film_columns(names))
        if "lead_days" in names:
            _i = names.index("lead_days")
            _fk["lead"] = [_i, float(norm["cm"][_i]), float(norm["cs"][_i]), 24.0]
        if cfg["film_sa07"]:
            model_kw["film_sa07"] = _fk
        if cfg["ri_shear"]:
            _d = tref[:, PROFILE.index("T") * _nh:(PROFILE.index("T") + 1) * _nh]
            _T = np.cumsum(_d, -1)
            _n2 = np.maximum(ashl.n2(_T[:, :-1], _T[:, 1:], _d[:, 1:], np.diff(HEIGHTS)), 0).mean(0)
            model_kw["ri_shear"] = dict(cols=[PROFILE.index(v) * _nh for v in ("u", "v", "T")], tm=norm["tm"][:N_PROF].tolist(), ts=norm["ts"][:N_PROF].tolist(),
                                        z=[float(h) for h in HEIGHTS], ref=[max(float(x), 1e-6) for x in _n2], fcols=_fk["cols"])
    p2_grids, obs_store = {}, None
    if cfg["loc_head_l"] or cfg["obs_tokens"]:       # V4 Pass 2
        bad_ = [k for k in ("anom_clim", "obs_cond", "geo_sh", "distill_teacher", "cond_jitter_std", "pair_weight", "context_inputs", "deep_sup_weight") if cfg[k]]
        if cfg["arch"] not in ("mlp", "cno_unet_1d_haart") or bad_:
            raise ValueError(f"loc_head_l / obs_tokens need arch mlp or cno_unet_1d_haart and none of {bad_}")
        cm, cs = np.array(cm, dtype=np.float64), np.array(cs, dtype=np.float64)
        norm = {k: v.clone() for k, v in norm.items()}
        p2_grids = pass2_model_kw(cfg, names, norm, cm, cs, n_prof, linear_cols, model_kw, log)
    if cfg["b5_abl_data"] and not cfg["loc_head_l"] or cfg["decoupled_sobolev_lambda"] and not (cfg["loc_head_l"] or cfg["obs_tokens"]):
        raise ValueError("b5_abl_data needs loc_head_l; decoupled_sobolev_lambda needs loc_head_l or obs_tokens")
    if cfg["no_splice"] and cfg["ft_anchor_zmin"]:
        raise ValueError("no_splice: ft_anchor_zmin must be 0")
    if cfg["sh_proj_weight_decay_in_adamw"]:
        raise ValueError("sh_proj_weight_decay_in_adamw must be 0: the harmonic weights shrink through decoupled_sobolev_lambda alone")
    if cfg["obs_tokens"]:
        from tempest.generator import obs_tokens as otk
        if cfg["ft_anchor_pair"]:
            raise ValueError("obs_tokens does not work with ft_anchor_pair (the frozen model would see the tokens' effect)")
        obs_rows = np.arange(len(cond)) if store_rows is None else np.asarray(store_rows)
        if cfg["obs_tokens"] != "self" and os.path.exists(cfg["obs_tokens"]):
            obs_store = otk.Store(cfg["obs_tokens"], tuple(cfg["obs_modalities"]), cfg["obs_max_tok"])
            if len(obs_store) <= obs_rows.max():
                raise ValueError(f"obs_tokens {cfg['obs_tokens']}: {len(obs_store)} rows, the dataset needs row {obs_rows.max()}")
        elif not cfg["allow_missing_assets"]:
            raise FileNotFoundError(f"obs_tokens {cfg['obs_tokens']}: no such store ('self' = the row's own targets, smoke checks only, needs allow_missing_assets)")
        else:
            log("WARNING: obs_tokens: no store on disk, tokens are cut from the row's own targets (allow_missing_assets: smoke check only)")
    sim_drop = None
    if cfg["simformer_dropout"]:
        from tempest.generator.coupled_simformer_sda import SimformerDropoutScheduler
        sim_drop = SimformerDropoutScheduler(names, float(cfg["simformer_dropout"]), int(cfg["simformer_ramp"]))
    if cfg["b101_weight"] and not cfg["data_weight"] > 0 or cfg["data_weight"] <= 0:
        raise ValueError("data_weight must be > 0")

    if cfg["obs_cond"]:
        assert n_prof, "obs_cond needs profile targets"
        assert not cfg["obs_sigma_per_var"] or cfg["obs_sigma_range"], "obs_sigma_per_var needs obs_sigma_range"
        assert not cfg["obs_sigma_nominal_p"] or cfg["obs_sigma_range"], "obs_sigma_nominal_p needs obs_sigma_range"
        model_kw["obs_head"] = dict(n=N_PROF, **({"sigma": len(PROFILE) if cfg["obs_sigma_per_var"] else True} if cfg["obs_sigma_range"] else {}))

    if cfg["ddm_p"]:
        model_kw["ddm"] = dict(n=int(target.shape[1]))

    if cfg["nest_widths"]:
        li = names.index("lead_days")
        model_kw["nest"] = dict(col=li, mu=float(cm[li]), sd=float(cs[li]), widths=[int(w) for w in cfg["nest_widths"]])

    s25_tables = None
    if cfg["arch"] not in ("mlp", "tokens", "track5b_dcleo"):          # New_Plan 25 archs: data-fitted options (EOF basis, prior, analog table) from training rows only
        from tempest.generator import s25_models
        kw25, s25_tables = s25_models.prepare(cfg, dict(cond=cond, ref=ref, tref=tref, tr_idx=tr_idx, targets=targets, cm=cm, cs=cs, tm=tm, ts=ts,
                                                         names=names, n_prof=n_prof, year=year), log)
        model_kw.update(kw25)
    if cfg["arch"] == "track5b_dcleo":                # its shear-stability parts need the steps in physical units
        model_kw.update(step_mean=[float(x) for x in tm], step_sd=[float(x) for x in ts])
    if cfg["model_kw_extra"]:
        model_kw.update(cfg["model_kw_extra"])
    anom_tab = None
    if cfg["anom_clim"]:                              # AV21: climatology fitted on the training-row sample `ref` only (no validation / test years)
        ac = [names.index(k) for k in ANOM_COLS]
        assert not set(ANOM_COLS) & set(cfg["ignore_inputs"]), "anom_clim needs the real lat / lon / doy / hour columns"
        anom_tab = fit_anom_table(np.asarray(cond[ref][:, ac], np.float64), tref, 1e-3 * ts)
        model_kw["anom"] = dict(cols=ac, mu=[float(cm[i]) for i in ac], sd=[float(cs[i]) for i in ac], P=len(anom_tab[0]),
                                tm=[float(x) for x in tm], ts=[float(x) for x in ts])
        if cfg["anom_mean_only"]:
            model_kw["anom"]["mean_only"] = True
        if cfg["anom_skip"] or cfg["anom_blend"] != 1.0:                # the mask scales the offset (mean_only) / mixes anomaly and plain (full)
            assert 0 < cfg["anom_blend"] <= 1, "anom_blend must be in (0, 1]"
            model_kw["anom"]["mask"] = [0.0 if any(t.startswith(p) for p in cfg["anom_skip"]) else float(cfg["anom_blend"]) for t in tnames]
            assert len(model_kw["anom"]["mask"]) == len(tm) and 0 < sum(model_kw["anom"]["mask"]) < len(tm), "anom_skip / anom_blend must leave some, not all, targets at full anomaly"
        log(f"anom_clim: harmonic climatology at {len(anom_tab[0])} points from {len(ref)} training rows")
    clim_std = None
    if cfg["mean_slope_clim"]:                        # RV1m-e: same table as AV21, training rows `ref` only; used by the loss only
        ac_ = [names.index(k) for k in ANOM_COLS]
        if anom_tab is None:   # shortcut: points with < 44 rows (4 x 11 terms) are left out and take the nearest fitted point; fine for a loss reference
            c6 = np.asarray(cond[ref][:, ac_], np.float64)
            _, pid_, cnt_ = np.unique(np.round(c6[:, :2], 3), axis=0, return_inverse=True, return_counts=True)
            ok_ = cnt_[pid_.ravel()] >= 44
            assert ok_.any(), "mean_slope_clim: no point has enough training rows for the climatology"
            ck, cmu_, _ = fit_anom_table(c6[ok_], tref[ok_], 1e-3 * ts)
            log(f"mean_slope_clim: {int((~ok_).sum())} rows at {int((cnt_ < 44).sum())} sparse points use the nearest fitted point")
        else:
            ck, cmu_, _ = anom_tab
        ck, cmu_ = (torch.tensor(np.asarray(x), dtype=torch.float32, device=device) for x in (ck, cmu_))
        t_mu, t_sd = (torch.tensor(np.asarray(v, np.float64), dtype=torch.float32, device=device) for v in (tm, ts))

        def clim_std(raw):   # raw ANOM_COLS (B, 6) -> climatology mean as normalised targets (B, D); mirrors Generator._anom
            with torch.autocast(raw.device.type, enabled=False):   # raw columns, not the cond batch: ignore_inputs zeroes lat / lon there
                raw = raw.float()
                dlon = torch.remainder(raw[:, 1:2] - ck[:, 1] + 180.0, 360.0) - 180.0
                p_ = ((raw[:, :1] - ck[:, 0]) ** 2 + (dlon * torch.cos(torch.deg2rad(raw[:, :1]))) ** 2).argmin(1)
                X = anom_basis(raw[:, 2], raw[:, 3], raw[:, 4], raw[:, 5], torch)
                return (torch.einsum("bk,bkd->bd", X, cmu_[p_]) - t_mu) / t_sd
        _r0 = clim_std(torch.tensor(np.asarray(cond[ref[:256]][:, ac_], np.float32), device=device)) * t_sd + t_mu                # self-check: lookup gives finite (B, D) climatology at training rows
        assert _r0.shape == (min(256, len(ref)), len(tm)) and torch.isfinite(_r0).all(), "mean_slope_clim: bad climatology lookup"
        log(f"mean_slope_clim: slope term on anomalies vs a {len(ck)}-point climatology from {len(ref)} training rows")
    assert not cfg["mean_slope_band"] or (cfg["mean_slope_clim"] and n_prof), "mean_slope_band needs mean_slope_clim and profile targets"
    slope_groups = [[vi * len(HEIGHTS) + j for j in range(len(HEIGHTS)) if lo <= HEIGHTS[j] < hi] for vi in range(len(PROFILE))
                    for lo, hi in ((0, 1000), (1000, 5000), (5000, 12000), (12000, 18001))] if cfg["mean_slope_band"] else None
    assert slope_groups is None or all(slope_groups), "mean_slope_band: empty height band"

    def physical(r):  # raw targets -> profiles rebuilt from the differences; works on numpy and torch
        if not n_prof:
            return r
        p = r[..., :n_prof].reshape(*r.shape[:-1], len(PROFILE), len(HEIGHTS)).cumsum(-1)
        rest = r[..., n_prof:]
        return (np.concatenate if isinstance(r, np.ndarray) else torch.cat)([p.reshape(*r.shape[:-1], n_prof), rest], -1)

    ph = physical(tref)
    pm, ps = (torch.tensor(a, dtype=torch.float32, device=device) for a in (ph.mean(0), safe(ph.std(0))))
    stride_scale = {}  # spread of each window-sum column in the training rows (for cfg step_strides)
    if cfg["step_strides"] and n_prof:
        dref = tref[:, :n_prof].reshape(len(tref), len(PROFILE), len(HEIGHTS))[..., 1:]
        cum = np.pad(np.cumsum(dref, -1), [(0, 0), (0, 0), (1, 0)])
        for st in cfg["step_strides"]:
            stride_scale[st] = torch.tensor(safe((cum[..., st:] - cum[..., :-st]).std(0)), dtype=torch.float32, device=device)
    shear_thr = shear_scale = None  # for cfg shear_tail_weight: per-layer threshold and scale of the excess shear
    if cfg["shear_tail_weight"] and n_prof:
        dref = tref[:, :n_prof].reshape(len(tref), len(PROFILE), len(HEIGHTS))[..., 1:]
        shear_ref = np.hypot(dref[:, PROFILE.index("u")], dref[:, PROFILE.index("v")]) / (np.diff(HEIGHTS) / 1000.0)
        thr = np.quantile(shear_ref, cfg["shear_tail_q"], axis=0)
        shear_thr = torch.tensor(thr, dtype=torch.float32, device=device)
        shear_scale = torch.tensor(safe(np.maximum(shear_ref - thr, 0).std(0)), dtype=torch.float32, device=device)
    s25_cross = None   # dr.24
    s25_terms, x_data = None, {}   # x_data: GX22c pre-splice target for the cross terms (set per training batch only)
    if n_prof and any(cfg[k] for k in ("vario_weight", "cross_tie_weight", "cross_vario_weight", "cross_corr_weight", "cross_low_weight", "ssr_weight", "shear_vec_es_weight", "twes_weight", "sig_weight", "b101_weight")):   # New_Plan 25 GF1 / GX2 / GX1
        from tempest.generator import s25_losses
        if cfg["ft_anchor_pair"]:   # dr.24: the score masks the members above the seam (no spread there: cross_corr_loss would give NaN gradients), so the cross terms get the unmasked members
            xk = ("cross_vario_weight", "cross_corr_weight", "cross_low_weight", "cross_tie_weight")
            s25_cross = s25_losses.make_terms({k: v for k, v in cfg.items() if k in xk or not k.endswith("_weight")}, tref, norm, device, ps=ps, data_ref=x_data)
            s25_terms = s25_losses.make_terms({k: v for k, v in cfg.items() if k not in xk}, tref, norm, device, ps=ps, data_ref=x_data)
        else:
            s25_terms = s25_losses.make_terms(cfg, tref, norm, device, ps=ps, data_ref=x_data)
    if cfg["derived_weight"] and n_prof:   # T1: the two profile extremes the Earth-GRAM comparison found weak
        _H = np.asarray(HEIGHTS)
        trop_np = PROFILE.index("T") * len(HEIGHTS) + np.flatnonzero((_H >= 5000) & (_H <= 18000))
        jet_h = np.flatnonzero((_H >= 5000) & (_H <= 16000))
        ju_np, jv_np = (PROFILE.index(k) * len(HEIGHTS) + jet_h for k in ("u", "v"))
        trop_i, ju_i, jv_i = (torch.tensor(i, device=device) for i in (trop_np, ju_np, jv_np))
        der_sd = [float(safe(np.atleast_1d(ph[:, trop_np].min(-1).std()))[0]), float(safe(np.atleast_1d(np.hypot(ph[:, ju_np], ph[:, jv_np]).max(-1).std()))[0])]

        def derived_loss(samples, t):
            def ext(x):
                p = physical(x * ts_d + tm_d)
                return p[..., trop_i].amin(-1, keepdim=True) / der_sd[0], torch.hypot(p[..., ju_i], p[..., jv_i]).amax(-1, keepdim=True) / der_sd[1]
            return sum(afcrps(a_, b_, cfg["crps_alpha"]) for a_, b_ in zip(ext(samples), ext(t))) / 2

    if cfg["trop_z_weight"] and n_prof:   # V3 E5 / C4: the cold-point height as a target (A3)
        _H = np.asarray(HEIGHTS, float)
        tz_np = PROFILE.index("T") * len(HEIGHTS) + np.flatnonzero((_H >= 5000) & (_H <= 18000))
        tz_h = torch.tensor(_H[(_H >= 5000) & (_H <= 18000)] / 1000.0, dtype=torch.float32, device=device)
        tz_i = torch.tensor(tz_np, device=device)
        tz_sd = float(safe(np.atleast_1d(soft_coldpoint_z(torch.tensor(ph[:, tz_np], dtype=torch.float32), tz_h.cpu(), cfg["trop_z_tau"]).std().numpy()))[0])

        def trop_z_loss(samples, t):
            def cz(x):
                return soft_coldpoint_z(physical(x * ts_d + tm_d)[..., tz_i], tz_h, cfg["trop_z_tau"]) / tz_sd
            return afcrps(cz(samples), cz(t), cfg["crps_alpha"])

    if cfg["bwind_weight"] and n_prof:   # T18: the bench's bwind cells (rebuild_exp.BW) as a training target
        _H = np.asarray(HEIGHTS, float)
        bw_np = np.stack([np.exp(-_H / sc) * np.gradient(_H) for sc in (1500.0, 6000.0)], 1)
        bw_np = bw_np / bw_np.sum(0)                                           # (heights, 2): low / high weights, each summing to 1
        bu_np, bv_np = (np.arange(len(HEIGHTS)) + PROFILE.index(k) * len(HEIGHTS) for k in ("u", "v"))
        bsd = safe(np.concatenate([ph[:, bu_np] @ bw_np, ph[:, bv_np] @ bw_np], 1).std(0))
        bw_t, bu_i, bv_i, bsd_t = (torch.tensor(np.asarray(x), device=device) for x in (bw_np.astype(np.float32), bu_np, bv_np, bsd.astype(np.float32)))

        def bwind_loss(samples, t):
            def bal(x):
                p = physical(x * ts_d + tm_d)
                return torch.cat([p[..., bu_i] @ bw_t, p[..., bv_i] @ bw_t], -1) / bsd_t
            return afcrps(bal(samples), bal(t), cfg["crps_alpha"])

    if cfg["spd_tail_weight"] and n_prof:   # T45: the bench's tw spd>q90 cells (rebuild_exp.tails) as a training target
        _sh = np.flatnonzero(np.asarray(HEIGHTS) <= cfg["spd_tail_top_m"])
        su_np, sv_np = (_sh + PROFILE.index(k) * len(HEIGHTS) for k in ("u", "v"))
        _spd = np.hypot(ph[:, su_np], ph[:, sv_np])
        _thr = np.quantile(_spd, cfg["spd_tail_q"], axis=0)
        spd_thr, spd_sc, su_i, sv_i = (torch.tensor(np.asarray(x), device=device) for x in
                                       (_thr.astype(np.float32), safe(np.maximum(_spd - _thr, 0).std(0)).astype(np.float32), su_np, sv_np))

        def spd_tail_loss(samples, t):
            def f(x):
                p = physical(x * ts_d + tm_d)
                return torch.relu(torch.hypot(p[..., su_i], p[..., sv_i]) - spd_thr) / spd_sc
            return afcrps(f(samples), f(t), cfg["crps_alpha"])

    if (cfg["spec_weight"] or cfg["spec_pow_weight"]) and n_prof:   # T1c: DCT-II basis along the heights, coefficient sd from the standardised training rows
        _nh = len(HEIGHTS)
        _k, _j = np.arange(_nh)[:, None], np.arange(_nh)[None]
        dct_np = np.sqrt(2.0 / _nh) * np.cos(np.pi * (_j + 0.5) * _k / _nh)
        dct_np[0] /= np.sqrt(2.0)
        _z = ((ph[:, :n_prof] - pm[:n_prof].cpu().numpy()) / ps[:n_prof].cpu().numpy()).reshape(len(ph), len(PROFILE), _nh)
        dct_t = torch.tensor(dct_np, dtype=torch.float32, device=device)
        spec_sd = torch.tensor(safe((_z @ dct_np.T).std(0)), dtype=torch.float32, device=device)   # (V, H)

        def spec_loss(s_std, y_std):   # standardised profiles (..., D) -> CRPS of the sd-scaled DCT coefficients
            f = lambda x: ((x[..., :n_prof].reshape(*x.shape[:-1], len(PROFILE), _nh) @ dct_t.T) / spec_sd).flatten(-2)
            return afcrps(f(s_std), f(y_std), cfg["crps_alpha"])

        def spec_pow_loss(s_std, y_std):   # V3 s1.102c: the same coefficients' magnitudes (power per vertical wavenumber, sign-free)
            f = lambda x: ((x[..., :n_prof].reshape(*x.shape[:-1], len(PROFILE), _nh) @ dct_t.T).abs() / spec_sd).flatten(-2)
            return afcrps(f(s_std), f(y_std), cfg["crps_alpha"])

    if cfg["patch_es_weight"] and n_prof:   # V3 s1.102c: local patch energy score along height
        _pl = int(cfg["patch_es_len"]); _pnh = len(HEIGHTS)
        assert 2 <= _pl <= _pnh, "patch_es_len must be 2..n heights"
        _pst = list(range(0, _pnh - _pl + 1, max(1, _pl // 2)))

        def patch_es_loss(s_std, y_std):   # (B, m, D), (B, D) standardised -> mean ES over the windows, each / sqrt(window dims)
            S = s_std[..., :n_prof].reshape(*s_std.shape[:-1], len(PROFILE), _pnh)
            Y = y_std[..., :n_prof].reshape(*y_std.shape[:-1], len(PROFILE), _pnh)
            return sum(energy_score(S[..., a:a + _pl].flatten(-2), Y[..., a:a + _pl].flatten(-2)) for a in _pst) / (len(_pst) * math.sqrt(len(PROFILE) * _pl))

    if cfg["layer_weight"] and n_prof:   # dr.23
        if cfg["ft_anchor_pair"]:
            raise ValueError("layer_weight cannot be used with ft_anchor_pair (the members carry no data score above the seam)")
        ly_v = [PROFILE.index(v) for v in cfg["layer_vars"]]   # ValueError on an unknown name
        assert ly_v, "layer_weight needs layer_vars"
        ly_np = layer_matrix()
        _z = ((ph[:, :n_prof] - pm[:n_prof].cpu().numpy()) / ps[:n_prof].cpu().numpy()).reshape(len(ph), len(PROFILE), len(HEIGHTS))
        ly_sd = torch.tensor(np.stack([safe((_z[:, i] @ ly_np.T).std(0)) for i in ly_v]), dtype=torch.float32, device=device)   # (V, 8)
        ly_A = torch.tensor(ly_np, dtype=torch.float32, device=device)

    if cfg["layer_cross_turn"] and not cfg["layer_cross_weight"]:
        raise ValueError("layer_cross_turn needs layer_cross_weight above 0")
    if cfg["layer_cross_weight"] and n_prof:   # mr.33
        if cfg["ft_anchor_pair"]:
            raise ValueError("layer_cross_weight cannot be used with ft_anchor_pair (the members carry no data score above the seam)")
        lc_A = torch.tensor(layer_cross_matrix((ph[:, :n_prof] - pm[:n_prof].cpu().numpy()) / ps[:n_prof].cpu().numpy(),
                                               pairs=LAYER_CROSS + (LAYER_CROSS_TURN if cfg["layer_cross_turn"] else ())), dtype=torch.float32, device=device)
    if cfg["tie_pair_weight"] and n_prof:   # dr.44
        if cfg["ft_anchor_pair"]:
            raise ValueError("tie_pair_weight cannot be used with ft_anchor_pair (the members carry no data score above the seam)")
        tp_sd = [x.std(0).clamp_min(1e-6).to(device) for x in tie_pair_steps(torch.as_tensor(np.asarray(ph[:, :n_prof], np.float32)).view(len(ph), len(PROFILE), len(HEIGHTS)))]

        def tie_pair_loss(s_std, y_std):   # phys_std values
            def f(x):
                a, b = (q / sd for q, sd in zip(tie_pair_steps((x[..., :n_prof] * ps[:n_prof] + pm[:n_prof]).reshape(*x.shape[:-1], len(PROFILE), len(HEIGHTS))), tp_sd))
                return torch.cat([a + b, a - b], -1)
            return afcrps(f(s_std), f(y_std), cfg["crps_alpha"])
    joint_on = n_prof and (cfg["joint_es_weight"] or cfg["joint_slice_weight"] or cfg["joint_vs_weight"])
    if joint_on:   # PC2 T2
        from tempest.generator.ashl import JointLoss
        if cfg["m"] < 2:
            raise ValueError("joint_* losses need m >= 2")
        _j = slice(0, 200_000)
        _z = ((ph[_j, :n_prof] - pm[:n_prof].cpu().numpy()) / ps[:n_prof].cpu().numpy()).reshape(-1, len(PROFILE), len(HEIGHTS))
        _d = ((tref[_j, :n_prof] - np.asarray(tm)[:n_prof]) / np.asarray(ts)[:n_prof]).reshape(-1, len(PROFILE), len(HEIGHTS))
        joint = JointLoss([PROFILE.index(v) for v in ("u", "v", "T")], _z, _d, device)
    if cfg["chart_loss_weight"] and n_prof:   # PC2 T3
        chart_gz = torch.tensor(ashl.GAMMA_D * np.diff(ashl.geopotential_z(np.asarray(HEIGHTS, float))), dtype=torch.float32, device=device)

    del ph, tref
    tm_d, ts_d = norm["tm"].to(device), norm["ts"].to(device)
    phys_std = lambda x: (physical(x * ts_d + tm_d) - pm) / ps  # normalised diffs -> standardised profiles

    n_h, n_v = len(HEIGHTS), len(PROFILE)
    strides = list(cfg["step_strides"] or []) if n_prof else []
    if strides:  # window sums of s consecutive steps (changes over s heights), scaled by their spread in the training rows
        def windows(d, st):  # (..., V, 43) -> (..., V, 43 - st + 1)
            c = (np.cumsum if isinstance(d, np.ndarray) else torch.cumsum)(d, -1)
            c = np.pad(c, [(0, 0)] * (c.ndim - 1) + [(1, 0)]) if isinstance(c, np.ndarray) else torch.nn.functional.pad(c, (1, 0))
            return c[..., st:] - c[..., :-st]
    t_idx = PROFILE.index("T")
    dz_km = torch.tensor(np.diff(HEIGHTS) / 1000.0, dtype=torch.float32, device=device)
    above2 = torch.tensor(HEIGHTS[1:] > float(cfg["superadiabatic_zmin"]), device=device)   # RA23d: floor opt-in (default 2 km as before)

    def stride_loss(samples, t):
        d_s = (samples[..., :n_prof] * ts_d[:n_prof] + tm_d[:n_prof]).reshape(*samples.shape[:-1], n_v, n_h)[..., 1:]
        d_t = (t[..., :n_prof] * ts_d[:n_prof] + tm_d[:n_prof]).reshape(*t.shape[:-1], n_v, n_h)[..., 1:]
        tot = 0.0
        for st in strides:
            ws, wt = windows(d_s, st) / stride_scale[st], windows(d_t, st) / stride_scale[st]
            tot = tot + afcrps(ws.flatten(-2), wt.flatten(-2), cfg["crps_alpha"])
        return tot / len(strides)

    if cfg["superadiabatic_on"] not in ("member", "mean"):
        raise ValueError(f"superadiabatic_on must be member or mean, got {cfg['superadiabatic_on']!r}")

    def superadiabatic(samples):  # mean squared excess of the lapse rate over dry-adiabatic above 2 km, in K/km
        if cfg["superadiabatic_on"] == "mean":   # RA23f: samples are (B, M, D); keep the member axis for the reshape
            samples = samples.mean(-2, keepdim=True)
        d = (samples[..., :n_prof] * ts_d[:n_prof] + tm_d[:n_prof]).reshape(*samples.shape[:-1], n_v, n_h)
        dT = d[..., t_idx, 1:]                       # temperature change per layer (K)
        lapse = -dT / dz_km
        return torch.relu(lapse[..., above2] - 9.8).pow(2).mean()

    inv_low = torch.tensor(HEIGHTS[1:] <= float(cfg["inv_tail_top"]), device=device)   # RA78d: layers by their top height

    def inv_tail_loss(samples, t):  # RA78d: CRPS of relu(dT/dz) (K/km) near the ground: members had 10-200 m inversions in 19 % of cases vs 26 % in the soundings
        def f(x):
            d = (x[..., :n_prof] * ts_d[:n_prof] + tm_d[:n_prof]).reshape(*x.shape[:-1], n_v, n_h)[..., t_idx, 1:]
            return torch.relu(d / dz_km)[..., inv_low] / cfg["inv_tail_scale"]
        return afcrps(f(samples), f(t), cfg["crps_alpha"])

    ri_low = torch.tensor(HEIGHTS[1:] <= float(cfg["ri_top"]), device=device)   # BR5: layers by their top height
    dz_m = dz_km * 1000.0

    def ri_loss(samples, t):  # BR5: CRPS of asinh(bulk Ri) per layer; FIN-2 found post-hoc Ri fixes tie, so the term trains it in
        def f(x):
            p = physical(x * ts_d + tm_d)[..., :n_prof].reshape(*x.shape[:-1], n_v, n_h)
            T = p[..., t_idx, :].detach() if cfg["ri_wind_only"] else p[..., t_idx, :]
            n2 = 9.80665 / (0.5 * (T[..., 1:] + T[..., :-1])) * ((T[..., 1:] - T[..., :-1]) / dz_m + 9.80665 / CP)
            du, dv = (p[..., PROFILE.index(c), 1:] - p[..., PROFILE.index(c), :-1] for c in ("u", "v"))
            return torch.asinh(n2 / ((du * du + dv * dv) / (dz_m * dz_m) + 1e-6))[..., ri_low]
        return afcrps(f(samples), f(t), cfg["crps_alpha"])

    def ss_link_loss(samples, t):  # dr.40
        s, y = (shear_n2(physical(x * ts_d + tm_d)[..., :n_prof].reshape(*x.shape[:-1], n_v, n_h)) for x in (samples, t))
        k = torch.arange(s.shape[-1] // 2, device=s.device)
        return cross_corr_loss(s, y, k, k + len(k))

    def shear_tail_loss(samples, t, mixed=None):  # threshold-weighted CRPS of |vector shear| (m/s per km): only the excess over the threshold counts; mixed: ground_swap_mixed
        def f(x):
            d = (x[..., :n_prof] * ts_d[:n_prof] + tm_d[:n_prof]).reshape(*x.shape[:-1], n_v, n_h)[..., 1:]
            sh = torch.hypot(d[..., PROFILE.index("u"), :], d[..., PROFILE.index("v"), :]) / dz_km
            return torch.relu(sh - shear_thr) / shear_scale
        if mixed is None:
            return afcrps(f(samples), f(t), cfg["crps_alpha"])
        y = f(t)
        return afcrps(torch.where(mixed[:, None], y[:, None], f(samples)), y, cfg["crps_alpha"])   # a mixed layer: no error, no gradient

    rh_w = cfg["rh_loss_weight"] if (n_prof and (meta or {}).get("rh_target") == "dpd") else 0.0
    iT_, iR_ = PROFILE.index("T") * len(HEIGHTS), PROFILE.index("RH") * len(HEIGHTS)

    rh_floor = None
    if cfg["rh_censor"] and n_prof and (meta or {}).get("rh_target") == "dpd":   # I4: standardised value of dpd = 0 on the RH columns, -inf elsewhere
        _rm = torch.zeros_like(pm, dtype=torch.bool)
        _rm[iR_:iR_ + len(HEIGHTS)] = True
        rh_floor = torch.where(_rm, -pm / ps, torch.full_like(pm, -float("inf")))

    def rh_pct(x):  # normalised differences (..., D) -> relative humidity in per cent from T and the learned coordinate ln(T - Td + 1)
        p = physical(x * ts_d + tm_d)
        T = torch.clamp(p[..., iT_:iT_ + len(HEIGHTS)], 150.0, 350.0)             # early in training the samples can be far off; the formula has a pole at 32 K and overflows
        lnd = p[..., iR_:iR_ + len(HEIGHTS)]
        td = torch.clamp(torch.minimum(T - torch.clamp(torch.expm1(torch.clamp(lnd, max=5.0)), min=0.0), T), min=50.0)   # audit #2: stay above the pole
        f = lambda q: 17.502 * (q - 273.16) / (q - 32.19)
        return 100.0 * torch.exp(torch.clamp(f(td) - f(T), max=0.0))            # ratio of saturation vapour pressures as one exponential, never above 100 %

    low_h = np.flatnonzero(np.asarray(HEIGHTS) <= cfg["low_top_m"])
    low_cols = torch.tensor(np.concatenate([i * n_h + low_h for i in range(n_v)]) if n_prof else [], dtype=torch.long, device=device)
    iu_, iv_ = PROFILE.index("u") * n_h if n_prof else 0, PROFILE.index("v") * n_h if n_prof else 0
    low_idx = torch.tensor(low_h, dtype=torch.long, device=device)

    def low_wind_loss(samples, t, s_std, y_std):   # C4b: vector energy score on (u, v) + CRPS of speed, near the ground, in units of about 3 m/s
        ps_, pt_ = physical(samples * ts_d + tm_d), physical(t * ts_d + tm_d)
        us, vs = ps_[..., iu_ + low_idx], ps_[..., iv_ + low_idx]                  # (B, m, K)
        ut, vt = pt_[..., iu_ + low_idx], pt_[..., iv_ + low_idx]
        es = energy_score(torch.stack([us, vs], -1).flatten(-2) / 3.0, torch.stack([ut, vt], -1).flatten(-2) / 3.0) / math.sqrt(2 * len(low_h))
        sp = afcrps(torch.hypot(us, vs) / 3.0, torch.hypot(ut, vt) / 3.0, cfg["crps_alpha"])
        return es + sp

    ap_cols = torch.tensor([iu_, iv_], dtype=torch.long, device=device)   # u, v at the lowest height (10 m)

    def score(samples, t, top=None, ra=None, mixed=None, airport=None):
        raw = samples
        if top is not None:   # fill_mask: filled heights take the target's value, so every term below sees no error and no gradient there
            mk = (torch.arange(n_h, device=top.device) > top[..., None].long()).flatten(-2)
            mk = torch.cat([mk, mk.new_zeros(len(mk), t.shape[-1] - n_prof)], 1)                                    # surface columns are never filled
            samples = torch.where(mk[:, None], t[:, None], samples)
        s, y = phys_std(samples), phys_std(t)
        if top is not None:
            s = torch.where(mk[:, None], y[:, None], s)
        if rh_floor is not None:   # I4: every member past saturation maps to RH 100 %, so it is scored as exactly saturated
            s, y = torch.maximum(s, rh_floor), torch.maximum(y, rh_floor)
        loss = afcrps(s, y, cfg["crps_alpha"]) + cfg["es_weight"] * (energy_score(s, y) if cfg["es_beta"] == 1.0 else energy_score_beta(s, y, cfg["es_beta"])) / math.sqrt(y.shape[-1])
        if cfg["low_weight"] != 1.0 and n_prof:
            loss = loss + (cfg["low_weight"] - 1.0) * afcrps(s[..., low_cols], y[..., low_cols], cfg["crps_alpha"])
        if airport is not None:   # mr.44 airport_low_boost: the other rows take the target's value, so they add no error and no gradient
            yb = y[..., ap_cols]
            sb = torch.where(airport[:, None, None], s[..., ap_cols], yb[:, None])
            loss = loss + cfg["airport_low_boost"] * len(ap_cols) / y.shape[-1] * afcrps(sb, yb, cfg["crps_alpha"])
        if cfg["wind_vec_weight"] and n_prof:
            loss = loss + cfg["wind_vec_weight"] * low_wind_loss(samples, t, s, y)
        if cfg["step_weight"] and n_prof:  # CRPS on the height-to-height steps too: level CRPS alone leaves shear too smooth
            if strides:
                loss = loss + cfg["step_weight"] * stride_loss(samples, t)
            else:
                loss = loss + cfg["step_weight"] * afcrps(samples[..., :n_prof], t[..., :n_prof], cfg["crps_alpha"])
        if rh_w:
            r_s, r_y = rh_pct(samples), rh_pct(t)
            if top is not None:
                r_s = torch.where(mk[:, None, iR_:iR_ + n_h], r_y[:, None], r_s)
            loss = loss + rh_w * afcrps(r_s / 25.0, r_y / 25.0, cfg["crps_alpha"])
        if cfg["superadiabatic_weight"] and n_prof:
            loss = loss + cfg["superadiabatic_weight"] * superadiabatic(samples)
        if cfg["shear_tail_weight"] and n_prof:
            loss = loss + cfg["shear_tail_weight"] * shear_tail_loss(samples, t, mixed)
        if cfg["inv_tail_weight"] and n_prof:
            loss = loss + cfg["inv_tail_weight"] * inv_tail_loss(samples, t)
        if cfg["ri_weight"] and n_prof:
            loss = loss + cfg["ri_weight"] * ri_loss(samples, t)
        if cfg["ss_link_weight"] and n_prof:
            tc = x_data.get("t_clean")
            loss = loss + cfg["ss_link_weight"] * ss_link_loss(samples, t if tc is None else tc)
        if cfg["derived_weight"] and n_prof:
            loss = loss + cfg["derived_weight"] * derived_loss(samples, t)
        if cfg["trop_z_weight"] and n_prof:
            loss = loss + cfg["trop_z_weight"] * trop_z_loss(samples, t)
        if cfg["bwind_weight"] and n_prof:
            loss = loss + cfg["bwind_weight"] * bwind_loss(samples, t)
        if cfg["spd_tail_weight"] and n_prof:
            loss = loss + cfg["spd_tail_weight"] * spd_tail_loss(samples, t)
        if cfg["spec_weight"] and n_prof:
            loss = loss + cfg["spec_weight"] * spec_loss(s, y)
        if cfg["spec_pow_weight"] and n_prof:
            loss = loss + cfg["spec_pow_weight"] * spec_pow_loss(s, y)
        if cfg["patch_es_weight"] and n_prof:
            loss = loss + cfg["patch_es_weight"] * patch_es_loss(s, y)
        if joint_on:
            f_ = lambda x: x[..., :n_prof].unflatten(-1, (n_v, n_h))
            loss = loss + joint.terms(f_(s), f_(y), f_(samples), f_(t), lambda a, b: afcrps(a, b, cfg["crps_alpha"]), energy_score,
                                      cfg["joint_es_weight"], cfg["joint_slice_weight"], cfg["joint_vs_weight"])
        if cfg["chart_loss_weight"] and n_prof:
            f_ = lambda x: x[..., iT_:iT_ + n_h] * ts_d[iT_:iT_ + n_h] + tm_d[iT_:iT_ + n_h]
            loss = loss + cfg["chart_loss_weight"] / cfg["data_weight"] * ashl.chart_loss(f_(samples), f_(t), chart_gz, lambda a, b: afcrps(a, b, cfg["crps_alpha"]),
                                                                     float(cfg["chart_dequant"]), None if top is None else ~mk[:, iT_ + 1:iT_ + n_h])
        if cfg["mean_mse_weight"]:
            loss = loss + cfg["mean_mse_weight"] * mean_mse(s, y, cfg["mean_fair"])
        if cfg["mean_slope_weight"]:
            if ra is not None:                   # RV1m-e: slope of the anomalies (training and validation pass the raw columns)
                cl = phys_std(clim_std(ra))
                if cfg["mean_slope_band"]:   # RV1m-f': band means, no floor, small-variance bands left out
                    loss = loss + cfg["mean_slope_weight"] * mean_slope_penalty(s - cl[:, None], y - cl, cfg["mean_fair"], 0.0, slope_groups, 0.1)
                else:
                    loss = loss + cfg["mean_slope_weight"] * mean_slope_penalty(s - cl[:, None], y - cl, cfg["mean_fair"], 0.05)
            else:
                loss = loss + cfg["mean_slope_weight"] * mean_slope_penalty(s, y, cfg["mean_fair"])
        if s25_terms is not None:
            loss = loss + s25_terms(samples, t, s, y)
        if s25_cross is not None:            # dr.24
            loss = loss + s25_cross(raw, t, phys_std(raw), y)
        if cfg["layer_weight"] and n_prof:   # dr.23 (y_layer: with an anchor, the data target before the splice)
            yl = x_data.get("y_layer")
            loss = loss + cfg["layer_weight"] * layer_score(s, y if yl is None else yl, ly_A, ly_sd, ly_v, n_h, cfg["crps_alpha"])
        if cfg["layer_cross_weight"] and n_prof:   # mr.33 (same target as dr.23)
            yl = x_data.get("y_layer")
            loss = loss + cfg["layer_cross_weight"] * afcrps(s[..., :n_prof] @ lc_A.T, (y if yl is None else yl)[..., :n_prof] @ lc_A.T, cfg["crps_alpha"])
        if cfg["tie_pair_weight"] and n_prof:   # dr.44 (same target as dr.23)
            yl = x_data.get("y_layer")
            loss = loss + cfg["tie_pair_weight"] * tie_pair_loss(s, y if yl is None else yl)
        return loss if cfg["data_weight"] == 1.0 else loss * cfg["data_weight"]      # V4 stack: b101 and the chart loss were divided by it

    diag_groups = ([(v, slice(i * len(HEIGHTS), (i + 1) * len(HEIGHTS))) for i, v in enumerate(PROFILE)]
              + [("sfc", slice(n_prof, None))]) if n_prof else [("all", slice(None))]

    def diagnose(model, c, t):  # per-variable CRPS and spread/skill on one validation chunk: shows where the loss comes from
        s, y = phys_std(model(c, cfg["m"])), phys_std(t)
        m = s.shape[1]
        sd = (s.var(1, unbiased=True).mean(0) * (m + 1) / m).sqrt()
        rmse = ((s.mean(1) - y) ** 2).mean(0).sqrt()
        bias = (s.mean(1) - y).mean(0)
        return "  ".join(f"{g}: crps {afcrps(s[..., sl], y[..., sl]).item():.4f} ss {(sd[sl].mean() / rmse[sl].mean()).item():.2f}"
                         f" bias {bias[sl].mean().item():+.3f}" for g, sl in diag_groups)

    gpu = str(device).startswith("cuda")
    # shortcut: every training row is normalised and copied to the device once (CPU runs keep a float32 copy in
    # RAM; fine for tests, a GPU-less full run would need ~2x the data in RAM)
    store_mode = str(cfg.get("store_dtype", "float16"))
    cpu_store = store_mode in ("cpu", "cpu_fp16")
    store_dev = "cpu" if cpu_store else device
    dt = torch.float16 if (store_mode == "cpu_fp16" or (gpu and store_mode != "float32" and not cpu_store)) else torch.float32
    Xc = torch.empty(len(tr_idx), cond.shape[1], dtype=dt, device=store_dev)
    Xt = torch.empty(len(tr_idx), target.shape[1], dtype=dt, device=store_dev)
    for i in range(0, len(tr_idx), 1_000_000):
        j = tr_idx[i:i + 1_000_000]
        Xc[i:i + len(j)] = torch.from_numpy(((cond[j] - cm) / cs).astype(np.float32)).to(store_dev)
        Xt[i:i + len(j)] = torch.from_numpy(((targets(j) - tm) / ts).astype(np.float32)).to(store_dev)
    Xbl = None
    if cfg["b5_abl_data"]:                            # V4 B5-01: bulk-Ri depth of each training profile as stored
        from tempest.generator.loc_head import abl_depth_loss
        from tempest.physics.abl import bulk_ri_depth
        Xbl = np.empty(len(tr_idx), np.float32)
        for i in range(0, len(tr_idx), 100_000):
            p_ = np.asarray(targets(tr_idx[i:i + 100_000]), np.float64)[:, :n_prof].reshape(-1, len(PROFILE), len(HEIGHTS)).cumsum(-1)
            Xbl[i:i + len(p_)] = bulk_ri_depth(HEIGHTS, *(p_[:, PROFILE.index(v)] for v in ("u", "v", "T")))
        log(f"b5_abl_data {cfg['b5_abl_data']}: depth on {np.isfinite(Xbl).mean():.1%} of the rows, median {np.nanmedian(Xbl) if np.isfinite(Xbl).any() else np.nan:.0f} m")
        Xbl = torch.from_numpy(Xbl).to(store_dev)
    vc = torch.from_numpy(((cond[va_idx] - cm) / cs).astype(np.float32)).to(device)
    vt = torch.from_numpy(((targets(va_idx) - tm) / ts).astype(np.float32)).to(device)
    Xf = vf = None
    if cfg["fill_mask"]:
        if fill_top_idx is None or not n_prof:
            raise ValueError("fill_mask needs a profile dataset built with build_dataset --fill-top (array fill_top_idx); rebuild it")
        Xf = torch.from_numpy(np.asarray(fill_top_idx[tr_idx], np.int8)).to(store_dev)
        vf = torch.from_numpy(np.asarray(fill_top_idx[va_idx], np.int8)).to(device)
        log(f"fill_mask: {float((Xf < n_h - 1).any(1).float().mean()):.1%} of training rows have filled heights")
    Xm = None
    if cfg["op_mask"]:                                # mr.30: training batches only; validation keeps the plain score, so it stays comparable
        if fill_top_idx is None or not n_prof:
            raise ValueError("op_mask needs a profile dataset with the array fill_top_idx")
        if cfg["fill_mask"] or cfg["obs_op"] or cfg["ft_anchor_pair"] or cfg["distill_teacher"] or cfg["deep_sup_weight"]:
            raise ValueError("op_mask does not combine with fill_mask, obs_op, ft_anchor_pair, distill_teacher or deep_sup_weight")
        Xm = torch.from_numpy(np.asarray(fill_top_idx[tr_idx], np.int8)).to(store_dev)
    Xp = None
    if cfg["site_effect"]:                            # mr.31
        if row_point is None:
            raise ValueError("site_effect needs the dataset array row_point")
        if cfg["antithetic"] or cfg["ft_anchor_pair"] or cfg["pair_weight"] or not 0 <= cfg["site_effect_sd"] < 1:
            raise ValueError("site_effect does not combine with antithetic, ft_anchor_pair or pair_weight, and site_effect_sd must lie in [0, 1)")
        sites_, sc_ = np.unique(np.asarray(row_point)[tr_idx], return_inverse=True)
        if len(sites_) < 2:
            raise ValueError("site_effect needs rows of at least two stations")
        Xp = torch.from_numpy(sc_.reshape(-1).astype(np.int64)).to(store_dev)
        log(f"site_effect: {cfg['site_effect']} noise numbers carry a code for each of {len(sites_):,} training stations (train only, not saved)")
    Xa = va = None
    if clim_std is not None:                          # RV1m-e: raw lat / lon / doy / hour columns per row for the loss's climatology
        Xa = torch.from_numpy(np.asarray(cond[tr_idx][:, ac_], np.float32)).to(store_dev)
        va = torch.from_numpy(np.asarray(cond[va_idx][:, ac_], np.float32)).to(device)
    Xh = None
    if cfg["cross_tie_weight"]:                       # dr.37: hemisphere sign per row, used in the loss only (never an input)
        Xh = torch.from_numpy(np.sign(np.asarray(cond[tr_idx, names.index("lat")], np.float32))).to(store_dev)
    Xs = None
    if depart_skip is not None:                       # V3 s1.101b: rows that never get a departure
        if not cfg["depart_bank"]:
            raise ValueError("depart_skip_array needs depart_bank")
        Xs = torch.from_numpy(np.asarray(depart_skip, bool)[tr_idx]).to(store_dev)
    Xg = vg = None
    if cfg["airport_low_boost"] and ground_swap is None:
        raise ValueError("airport_low_boost needs ground_swap_array (it weights the rows of kind 2)")
    Xhb = vhb = None
    if cfg["airport_hour_mean"]:                      # V3 mr.44: 3-hour solar bin of the airport rows, -1 on every other row
        if ground_swap is None or not {"hour_sin", "hour_cos"} <= set(names):
            raise ValueError("airport_hour_mean needs ground_swap_array (it acts on the rows of kind 2) and the inputs hour_sin, hour_cos")
        Xhb, vhb = (torch.from_numpy(np.where(np.asarray(ground_swap)[i_] == 2, solar_bin3(*(np.asarray(cond[i_, names.index(k_)]) for k_ in ("hour_sin", "hour_cos"))), -1)).to(d_)
                    for i_, d_ in ((tr_idx, store_dev), (va_idx, device)))
    if ground_swap is not None:                       # V3 mr.44
        gs_ = np.asarray(ground_swap)
        if len(gs_) != len(target) or not np.isin(gs_, (0, 1, 2, 3, 4, 5)).all():
            raise ValueError("ground_swap: one value 0, 1, 2, 3, 4 or 5 per row")
        if not n_prof or cfg["obs_op"] or cfg["pair_weight"] or cfg["fill_mask"] or cfg["distill_teacher"] or cfg["ft_anchor_zmin"]:
            raise ValueError("ground_swap_array is built for the plain profile loss only (no obs_op, pair_weight, fill_mask, anchor, teacher or own-loss arch)")
        bad = [k for k in ("ri_weight", "ss_link_weight", "tie_pair_weight", "inv_tail_weight", "spec_pow_weight", "trop_z_weight", "superadiabatic_weight", "chart_loss_weight",
                           "cross_corr_weight", "cross_low_weight", "ssr_weight", "twes_weight", "sig_weight", "b101_weight", "vario_weight", "cross_vario_weight",
                           "cross_tie_weight", "joint_vs_weight") if cfg[k]]
        if bad:   # 0xa1: nonlinear in a pair of heights, and no mask for layers with one swapped end
            raise ValueError(f"ground_swap_array: {', '.join(bad)} would mix swapped and own heights and reward a narrow ensemble")
        Xg, vg = torch.from_numpy(gs_[tr_idx].astype(np.int64)).to(store_dev), torch.from_numpy(gs_[va_idx].astype(np.int64)).to(device)
        gs_tm, gs_ts = (torch.as_tensor(x, dtype=torch.float32, device=device) for x in (tm, ts))
        log("ground_swap: rows by kind (0 none, 1 no 10 m wind, 2 nothing from 100 m up) " + str(np.bincount(gs_[tr_idx], minlength=3).tolist()))
    Xo = None
    if cfg["obs_op"]:                                 # I7: per-row ERA5 flag and the columns the operator acts on
        if not n_prof:
            raise ValueError("obs_op needs a profile dataset (u, v, T, RH at the 44 heights)")
        assert set(cfg["obs_op_vars"]) <= set(PROFILE), f"obs_op_vars {cfg['obs_op_vars']} not in {PROFILE}"
        Xo = torch.from_numpy(obs_era5[tr_idx]).to(store_dev)
        op_vi = [PROFILE.index(v) for v in cfg["obs_op_vars"]]
        op_mask = torch.zeros(target.shape[1], device=device)
        for i in op_vi:
            op_mask[i * n_h:(i + 1) * n_h] = 1.0
        op_ts, op_tm = torch.as_tensor(ts, dtype=torch.float32, device=device), torch.as_tensor(tm, dtype=torch.float32, device=device)
        op_low = None
        if cfg["obs_op_zmin"]:                        # I7g: ERA5 rows supervise only the upper heights (low levels stay balloon-driven)
            op_low = torch.zeros(target.shape[1], dtype=torch.bool, device=device)
            for i in range(len(PROFILE)):
                op_low[i * n_h:(i + 1) * n_h] = torch.as_tensor(np.asarray(HEIGHTS) < cfg["obs_op_zmin"], device=device)
            op_low[n_prof:] = True
            log(f"obs_op_zmin: ERA5 rows unscored below {cfg['obs_op_zmin']:.0f} m ({int(op_low[:n_h].sum())} of {n_h} heights) and in the surface columns")
        log(f"obs_op: {float(Xo.float().mean()):.1%} of training rows are ERA5 (smoothed {cfg['obs_op_vars']}, start {cfg['obs_op_sigma0']:.0f} m); {len(va_idx):,} balloon validation rows")

    def obs_apply(s_, flag, logsig):                  # I7: samples (B, m, n_out) normalised -> ERA5-like on flagged rows
        out = s_.clone()
        for j, i in enumerate(op_vi):
            sl = slice(i * n_h, (i + 1) * n_h)
            raw = s_[..., sl] * op_ts[sl] + op_tm[sl]
            out[..., sl] = (raw @ obs_op_matrix(torch.exp(logsig[j])).T - op_tm[sl]) / op_ts[sl]
        return torch.where(flag[:, None, None], out, s_)

    def low_to_target(so, t, flag):                   # I7g, audit S1-001: swap the low heights in LEVEL space (cumsum), so upper levels keep the sample's own values
        out = so.clone()                              # (was a swap of height differences: every upper level was shifted by target - sample below zmin)
        lo = op_low[:n_h]
        for i in range(len(PROFILE)):
            sl = slice(i * n_h, (i + 1) * n_h)
            ls = torch.cumsum(so[..., sl] * op_ts[sl] + op_tm[sl], -1)
            lt = torch.cumsum(t[:, None, sl] * op_ts[sl] + op_tm[sl], -1).expand_as(ls)
            lv = torch.where(lo, lt, ls)
            out[..., sl] = (torch.cat([lv[..., :1], torch.diff(lv, dim=-1)], -1) - op_tm[sl]) / op_ts[sl]
        out[..., n_prof:] = t[:, None, n_prof:]       # surface columns: plain swap (no height chain)
        return torch.where(flag[:, None, None], out, so)

    mem = []
    assert cfg["init_widen_lr"] > 0, "init_widen_lr must be > 0"
    for k in range(members):
        torch.manual_seed(cfg["seed"] + k)
        widen_amp = []
        model = make_generator(cfg["arch"], cond.shape[1], target.shape[1], cfg["noise_dim"], cfg["width"], cfg["depth"],
                               linear_cols=linear_cols, **({"interactions": True} if cfg["interactions"] else {}),
                               **({"product_pairs": pp} if pp else {}), **model_kw).to(device)
        if anom_tab is not None:
            model.set_anom(*anom_tab)
        if s25_tables:
            model.set_tables(**s25_tables)
        if cfg["loc_head_l"]:
            model.loc_head.set_grids(**p2_grids)
        with_chart = lambda st: {**{n: x for n, x in model.state_dict().items() if n.startswith(("chart.", "film_sa07.", "ri_shear.", "loc_head.", "obs_tok."))}, **st}   # PC2: a plain start checkpoint lacks only the zero chart weights
        if init_ck and (cfg["train_only"] or cfg["init_widen"]):
            st_ = with_chart(init_ck[k % len(init_ck)]["state"])
            if cfg["init_widen"]:                    # V3 s1.19: widen first, so train_only + init_widen load (was: the elif skipped the widen)
                at_ = len(model.keep_cols) - (cond.shape[1] - init_ck[0]["n_cond"])
                # audit AUD-004: with interactions slope.0 takes the full cond, so the new kept columns sit at their full-cond index
                at_s = model.keep_cols[at_] if cfg.get("interactions") and at_ < len(model.keep_cols) else None
                st_ = model.widen_state(st_, init_ck[0]["n_cond"]) if hasattr(model, "widen_state") else widen_state(st_, model.state_dict(), at_, at_s)
            if cfg["train_only"]:                    # H1: new zero-init heads may be missing from the start weights, nothing else
                miss, extra = model.load_state_dict(st_, strict=False)
                bad = [n for n in miss if not n.startswith(tuple(cfg["train_only"]))]
                if bad or extra:
                    raise ValueError(f"train_only: start weights lack {bad} or have unknown keys {list(extra)}")
            else:
                model.load_state_dict(st_)
            if cfg["init_widen"] and cfg["init_widen_lr"] != 1.0:   # GX19: the widened columns of these weights take k x larger steps
                sd_ = dict(model.named_parameters()); d_ = cond.shape[1] - init_ck[0]["n_cond"]
                widen_amp = [(sd_[n_], slice(at_ if n_ == "inp.weight" or at_s is None else at_s, (at_ if n_ == "inp.weight" or at_s is None else at_s) + d_)) for n_ in ("inp.weight", "slope.0.weight")
                             if n_ in sd_ and n_ in init_ck[0]["state"] and init_ck[0]["state"][n_].shape != sd_[n_].shape]
                if k == 0:
                    log(f"init_widen_lr x{cfg['init_widen_lr']:g} on {d_} columns of " + ", ".join(n_ for n_ in ("inp.weight", "slope.0.weight") if any(sd_.get(n_) is q for q, _ in widen_amp)))
        elif init_ck:
            model.load_state_dict(with_chart(init_ck[k % len(init_ck)]["state"]))
        if cfg["train_only"]:
            if not init_ck:
                raise ValueError("train_only freezes the start weights, so it needs init")
            for n_, p_ in model.named_parameters():
                p_.requires_grad_(n_.startswith(tuple(cfg["train_only"])))
            if k == 0:
                log(f"train_only {cfg['train_only']}: {sum(p_.numel() for p_ in model.parameters() if p_.requires_grad):,} of {sum(p_.numel() for p_ in model.parameters()):,} parameters train")
        logsig = None
        if Xo is not None:                            # I7: one learned log width per smoothed variable, no weight decay
            logsig = torch.nn.Parameter(torch.full((len(op_vi),), math.log(cfg["obs_op_sigma0"]), device=device))
        sh_w = [p_ for n_, p_ in model.named_parameters() if n_.startswith(("loc_head.", "obs_tok.")) and n_.endswith("sh_proj.weight") and p_.requires_grad]
        sh_id = {id(p_) for p_ in sh_w}               # V4 B5-01: harmonic weights sit in their own group without weight decay
        if cfg["lr_mult"]:                            # BR16b: per-prefix lr factors, e.g. a zero-init head under a fine-tune lr
            grp = {}
            for n_, p_ in model.named_parameters():
                if p_.requires_grad and id(p_) not in sh_id:
                    f_ = next((float(v) for kk, v in cfg["lr_mult"].items() if n_.startswith(kk)), 1.0)
                    grp.setdefault(f_, []).append(p_)
            opt = torch.optim.AdamW([dict(params=v, lr=cfg["lr"] * f_) for f_, v in grp.items()], lr=cfg["lr"], weight_decay=cfg["weight_decay"], fused=gpu or None)
            if k == 0:
                log(f"lr_mult {cfg['lr_mult']}: " + ", ".join(f"x{f_:g} {sum(q.numel() for q in v):,}" for f_, v in grp.items()))
        else:
            opt = torch.optim.AdamW([p_ for p_ in model.parameters() if p_.requires_grad and id(p_) not in sh_id], lr=cfg["lr"], weight_decay=cfg["weight_decay"], fused=gpu or None)
        if sh_w:
            opt.add_param_group(dict(params=sh_w, weight_decay=0.0))
        if logsig is not None:
            opt.add_param_group(dict(params=[logsig], weight_decay=0.0))
        if Xg is not None and getattr(model, "own_loss", False) and not getattr(model, "handles_kind", False):
            raise ValueError("ground_swap_array needs an arch trained by the plain score")
        if Xm is not None and getattr(model, "own_loss", False):
            raise ValueError(f"op_mask does not work with arch {cfg['arch']} (it has its own training loss)")
        site = None
        if Xp is not None:                            # mr.31: own generator, no weight decay
            d0_ = int(model.noise_t["dims"]) if getattr(model, "noise_t", None) else 0
            if getattr(model, "own_loss", False) or d0_ + int(cfg["site_effect"]) > model.noise_dim:
                raise ValueError(f"site_effect {cfg['site_effect']} does not fit: noise_dim {getattr(model, 'noise_dim', None)}, {d0_} of them Student-t")
            site = torch.nn.Parameter(torch.randn(len(sites_), int(cfg["site_effect"]), generator=torch.Generator().manual_seed(cfg["seed"] + k)).to(device))
            opt.add_param_group(dict(params=[site], lr=cfg["site_effect_lr"], weight_decay=0.0))
        aux = None
        if cfg["deep_sup_weight"]:                   # GX17: heads join the optimizer before LambdaLR (it needs every group); hooks go on after the EMA copy
            nb_, w_, no_ = len(model.blocks), model.head[1].in_features, model.head[1].out_features
            aux = torch.nn.ModuleList(torch.nn.Sequential(torch.nn.LayerNorm(w_), torch.nn.Linear(w_, no_)) for _ in range(nb_ - 1)).to(device)
            opt.add_param_group(dict(params=list(aux.parameters())))
        wu_ = cfg["lr_warmup_frac"] * cfg["steps"]
        sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: 0.5 * (1 + math.cos(math.pi * s / cfg["steps"])) * (min(1.0, (s + 1) / wu_) if wu_ > 0 else 1.0))
        g = torch.Generator(store_dev).manual_seed(cfg["seed"] + k)  # this member's batch rows
        mem.append(dict(model=model, opt=opt, sched=sched, g=g, seed=cfg["seed"] + k, best=float("inf"), widen_amp=widen_amp,
                        best_state=None, bad=0, history=[], done=False, snaps={}, logsig=logsig,
                        ema=copy.deepcopy(model).eval() if cfg["ema_decay"] else None))
        mem[-1]["aux"] = None
        mem[-1]["sh_w"], mem[-1]["sh_g"] = sh_w, next((g_ for g_ in opt.param_groups if sh_w and g_["params"] and g_["params"][0] is sh_w[0]), None)
        mem[-1]["site"] = site
        if aux is not None:                          # GX17: hooks after the EMA copy, so the EMA model carries none
            hs_ = {}
            for i_, blk_ in enumerate(model.blocks[:-1]):
                blk_.register_forward_hook(lambda mod_, inp_, out_, i_=i_, d_=hs_: d_.__setitem__(i_, out_))   # bind this member's dict (late binding would share the last one)
            mem[-1]["aux"], mem[-1]["aux_h"] = aux, hs_
            if k == 0:
                log(f"deep_sup: {nb_ - 1} train-only heads ({sum(q.numel() for q in aux.parameters()):,} parameters), weight {cfg['deep_sup_weight']}")

    pair_ab = None
    if cfg["pair_weight"]:                           # V3 C5 (opt-in): paired-time energy score with learned per-dimension code memory
        assert pairs is not None and pair_dt is not None, "pair_weight needs train(pairs=, pair_dt=) (build_global --pair-share)"
        pa_, pb_, pd_ = pair_index(tr_idx, pairs, pair_dt)
        assert len(pa_), "pair_weight: no pair with both rows in the training set"
        pair_ab = (torch.from_numpy(pa_).to(store_dev), torch.from_numpy(pb_).to(store_dev), torch.from_numpy(pd_.astype(np.float32)).to(device))
        for M in mem:
            M["log_tau"] = torch.nn.Parameter(torch.full((M["model"].noise_dim,), math.log(cfg["pair_tau0"]), device=device))
            M["tau_opt"] = torch.optim.Adam([M["log_tau"]], lr=cfg["pair_tau_lr"])
        log(f"pair_weight {cfg['pair_weight']}: {len(pa_):,} training pairs, dt h {np.unique(pd_)[:6]}, tau0 {cfg['pair_tau0']} h")
    teacher = None
    if cfg["distill_teacher"]:                       # MF1: the student matches the teacher's samples; both must share one normalisation
        from tempest.generator import s25_models
        teacher = s25_models.load_teacher(cfg["distill_teacher"], norm, device)
    anchor, anc_hi = None, None
    if (cfg["ft_anchor_gain"] or cfg["ft_anchor_pair"]) and not cfg["ft_anchor_zmin"]:
        raise ValueError("ft_anchor_gain / ft_anchor_pair need ft_anchor_zmin (the seam)")
    if cfg["ft_anchor_zmin"]:                        # SB11: fine-tune drift above z (QBO-E wind / polar cold tails) pulled back to the base model
        if not cfg["init"] or not n_prof:
            raise ValueError("ft_anchor_zmin needs init and profile targets")
        from tempest.generator import s25_models
        n_anc = int(init_ck[0]["n_cond"])   # GX14: with init_widen the anchor sees only the init's own columns (same normalisation)
        anchor = s25_models.load_teacher(cfg["init"], {k: (v[:n_anc] if k in ("cm", "cs") else v) for k, v in anc_norm.items()}, device)
        anc_hi = int(np.searchsorted(np.asarray(HEIGHTS), cfg["ft_anchor_zmin"]))   # first anchored height index
        assert 0 < anc_hi < len(HEIGHTS), "ft_anchor_zmin must fall inside the profile heights"
        anc_tm, anc_ts = norm["tm"].to(device), norm["ts"].to(device)
        anc_vi = None if cfg["ft_anchor_vars"] is None else [PROFILE.index(v) for v in cfg["ft_anchor_vars"]]   # ValueError on an unknown name
        assert 0 < cfg["ft_anchor_frac"] <= 1, "ft_anchor_frac must be in (0, 1]"
        anc_w = None
        if cfg["ft_anchor_taper"]:
            hz = torch.as_tensor(np.asarray(HEIGHTS, dtype=np.float64), device=device)
            anc_w = (1 - (hz - hz[anc_hi]) / cfg["ft_anchor_taper"]).clamp(0, 1).float()
            log(f"ft_anchor_taper: anchored levels meet the data at the seam, offset fading to 0 over {cfg['ft_anchor_taper']:.0f} m")
        anc_gain = None
        if cfg["ft_anchor_gain"]:                    # dr.20
            if cfg["ft_anchor_taper"] or cfg["ft_anchor_fade"] or cfg["ft_anchor_mix"] or cfg["ft_anchor_pair"]:
                raise ValueError("ft_anchor_gain replaces ft_anchor_taper / _fade / _mix / _pair: set those to 0 / {} / {} / 0")
            assert cfg["ft_anchor_gain_draws"] >= 2, "ft_anchor_gain_draws must be >= 2"
            anc_gain, ed = load_splice_gain(cfg["ft_anchor_gain"], cfg["init"], anc_hi, anc_vi, device)
            anc_zone = torch.from_numpy(np.digitize(np.abs(np.asarray(cond[tr_idx, names.index("lat")], np.float64)), ed)).to(store_dev)
            log(f"ft_anchor_gain: {cfg['ft_anchor_gain']}, |lat| edges {ed.tolist()}, base mean of {cfg['ft_anchor_gain_draws']} draws")
        if cfg["ft_anchor_pair"]:                    # dr.24
            off = [k for k in ("ft_anchor_fade", "ft_anchor_mix", "obs_op", "deep_sup_weight", "distill_teacher", "lowrank_k", "ddm_p", "antithetic", "obs_cond", "m_final") if cfg[k]]
            if off or cfg["ft_anchor_frac"] < 1 or cfg["arch"] != "mlp":
                raise ValueError(f"ft_anchor_pair needs arch mlp, ft_anchor_frac 1 and none of {off or 'ft_anchor_frac < 1'}")
            pair_vi = list(range(len(PROFILE))) if anc_vi is None else anc_vi
            pair_top = torch.full((len(PROFILE),), len(HEIGHTS) - 1, device=device)
            pair_top[pair_vi] = anc_hi - 1           # highest height with a data score, per variable
            g_ = ps[:n_prof].reshape(len(PROFILE), len(HEIGHTS))
            pair_sc = torch.cat([(g_ / g_.mean(1, keepdim=True)).reshape(-1), torch.ones(target.shape[1] - n_prof, device=device)])   # standardised level -> level / the variable's mean sd
            log(f"ft_anchor_pair {cfg['ft_anchor_pair']}: no splice; same-noise pull to the init model from height index {anc_hi} up, taper {cfg['ft_anchor_taper']:.0f} m")
        anc_fade = []
        for v, dz in (cfg["ft_anchor_fade"] or {}).items():   # SB11p
            fi = PROFILE.index(v)
            assert dz > 0 and (anc_vi is None or fi in anc_vi), "ft_anchor_fade: a positive depth (m) for an anchored variable"
            hzf = torch.as_tensor(np.asarray(HEIGHTS, dtype=np.float64), device=device)
            anc_fade.append((fi, (1 - (hzf - hzf[anc_hi]) / dz).clamp(0, 1).float()))
            log(f"ft_anchor_fade: {v} anchor weight fades from 1 at the seam to 0 over {dz:.0f} m (data targets above)")
        anc_mix = []
        for v, p in (cfg["ft_anchor_mix"] or {}).items():   # SB11r
            fi = PROFILE.index(v)
            assert 0 < p < 1 and (anc_vi is None or fi in anc_vi) and v not in (cfg["ft_anchor_fade"] or {}), "ft_anchor_mix: p in (0, 1) for an anchored variable without a fade"
            anc_mix.append((fi, float(p)))
            log(f"ft_anchor_mix: {v} rows take the anchor levels with probability {p} (else the data)")
        if anc_vi is not None:
            log(f"ft_anchor_vars: only {cfg['ft_anchor_vars']} are anchored; the other profile variables keep the data targets")
        log(f"ft_anchor_zmin: {len(PROFILE) * (len(HEIGHTS) - anc_hi)} profile columns (heights >= {cfg['ft_anchor_zmin']:.0f} m) take the init model's sampled levels as targets (spliced in level space, SB11b)")
    gperm = None
    if cfg["balance_groups"]:
        if groups is None:
            raise ValueError("balance_groups needs the dataset's row_group array")
        gtr = np.asarray(groups)[tr_idx]
        o = np.argsort(gtr, kind="stable")
        _, st, ct = np.unique(gtr[o], return_index=True, return_counts=True)
        gperm, gstart, gcnt = (torch.from_numpy(np.asarray(x, np.int64)).to(store_dev) for x in (o, st, ct))
        log(f"balance_groups: {len(ct)} groups, {ct.min():,} to {ct.max():,} training rows each")
    rw = None
    if cfg["lat_band_weight"] or row_weight is not None:   # RA40 / V3 s1.97d: weighted row draws (replace the group / uniform draw below)
        pw = lat_band_probs(cond[tr_idx, names.index("lat")], np.asarray(groups)[tr_idx] if cfg["balance_groups"] else None, cfg["lat_band_weight"] or [1.0, 1.0, 1.0])
        if row_weight is not None:
            w = np.asarray(row_weight, np.float64)[tr_idx]
            assert np.isfinite(w).all() and (w > 0).all(), "row_weight must be finite and > 0"
            pw = pw * w / (pw * w).sum()
            log(f"row_weight: {(w > 1).mean():.3f} of training rows upweighted, their draw share {pw[w > 1].sum():.3f}")
        rw = torch.from_numpy(pw).to(store_dev)
    if cfg["lat_band_weight"]:
        al = np.abs(np.asarray(cond[tr_idx, names.index("lat")], np.float64))
        log("lat_band_weight " + str(cfg["lat_band_weight"]) + ": draw share tropics / mid / polar " + " / ".join(f"{pw[m].sum():.3f}" for m in (al < 23.5, (al >= 23.5) & (al < 60), al >= 60)))
    dep = None
    if cfg["depart_retie"] and (not 0 < cfg["depart_retie"] <= 1 or not cfg["depart_bank"] or not {"u", "v", "T"} <= set(cfg["depart_vars"])
                                or any(cfg[k] for k in ("obs_op", "depart_flow_scale", "depart_cond", "depart_stab_n2"))):   # dr.44
        raise ValueError("depart_retie: a power above 0 and at most 1, with depart_bank and u, v, T in depart_vars; not together with obs_op, depart_flow_scale, depart_cond or depart_stab_n2")
    if cfg["depart_turn"] and not cfg["depart_bank"]:
        raise ValueError("depart_turn needs depart_bank")
    if cfg["depart_bank"]:                           # T6a: targets become ERA5 + a sampled balloon departure (representativeness spread)
        if not n_prof:
            raise ValueError("depart_bank needs a profile dataset (u, v, T, RH at the 44 heights)")
        lat = np.asarray(cond[tr_idx, names.index("lat")], np.float64)
        doy = np.mod(np.arctan2(cond[tr_idx, names.index("doy_sin")], cond[tr_idx, names.index("doy_cos")]) / (2 * np.pi) * 365.25, 365.25)
        turn = None
        if cfg["depart_turn"]:
            if cfg["init"] or any(cfg[k] for k in ("obs_op", "depart_flow_scale", "depart_cond", "depart_pick", "depart_swap", "depart_retie")):
                raise ValueError("depart_turn: base stage only (no init); not together with obs_op, depart_flow_scale, depart_cond, depart_pick, depart_swap or depart_retie")
            turn = turn_of_target(target[tr_idx])
            if not np.isfinite(turn[1]).all():
                raise ValueError(f"depart_turn: {int((~np.isfinite(turn[1])).sum())} training rows have no wind up to 300 m")
        dep = depart_tables(cfg["depart_bank"], cfg["depart_vars"], ts, lat, doy, target.shape[1], cfg["depart_var_scale"],
                            shear15_of_target(target)[tr_idx] if cfg["depart_by_shear"] else None, cfg["depart_demean"],
                            cfg["depart_var_zmin"], cfg["depart_scale_anom"], cfg["depart_scale_zmax"], cfg["depart_zone_scale"], cfg["depart_scale_zmin"],
                            cfg["depart_scale_smooth"], cfg["depart_var_zmax"], cfg["depart_demean_zmin"], cfg["depart_scale_smooth_ramp"],
                            cfg["depart_station_demean"], cfg["depart_col_trim"], cfg["depart_lowmode_gain"], turn)
        dcond = None
        if cfg["depart_cond"]:                       # dr.14
            if cfg["depart_by_shear"] or cfg["init"] or cfg["obs_op"]:
                raise ValueError("depart_cond: base stage only (the targets must be ERA5 profiles; no init), without depart_by_shear and obs_op")
            dcond = {k: torch.as_tensor(v, dtype=torch.float32, device=device) for k, v in load_depart_cond(cfg["depart_cond"], cfg["depart_bank"]).items() if k in ("mu", "sd", "P", "cmean", "W")}
            log(f"depart_cond: {cfg['depart_cond']}, {len(dcond['P'])} profile patterns")
        pick = None
        size = None
        if cfg["depart_pick"] > 1 or cfg["depart_swap"] > 0:     # dr.25, dr.42
            if cfg["depart_flow_scale"] or cfg["obs_op"] or cfg["depart_by_shear"]:
                raise ValueError("depart_pick / depart_swap: not together with depart_flow_scale, obs_op or depart_by_shear")
            if cfg["depart_swap"] and (cfg["depart_pick"] or cfg["depart_cond"] or cfg["depart_swap_classes"] < 1):
                raise ValueError("depart_swap: needs depart_swap_classes >= 1, and not together with depart_pick or depart_cond")
            pick = load_pick_count(cfg["depart_pick_count"], cfg["depart_bank"])[dep["order"]]
            if cfg["depart_swap"]:
                size = depart_size_class(dep, ts, cfg["depart_swap_classes"])
                log(f"depart_swap: {cfg['depart_swap']} sweeps in {cfg['depart_swap_classes']} size classes by the donor's own low-Ri count (mean {pick.mean():.3f})")
            else:
                log(f"depart_pick: 1 of {cfg['depart_pick']} departures by the donor's own low-Ri count (mean {pick.mean():.3f})")
        elif cfg["depart_pick"] or cfg["depart_pick_count"] or cfg["depart_swap"]:
            raise ValueError(f"depart_pick must be 0 (off) or at least 2 and depart_swap 0 (off) or more, with depart_pick_count; got {cfg['depart_pick']}, {cfg['depart_swap']}, {cfg['depart_pick_count']!r}")
        dep = dict(key=torch.from_numpy(dep["key"]).to(store_dev), start=torch.from_numpy(dep["start"]).to(store_dev),
                   cnt=torch.from_numpy(dep["cnt"]).to(store_dev), bank=torch.from_numpy(dep["bank"]).to(device))
        if turn is not None:
            dep["turn"] = torch.from_numpy(turn[0].astype(np.float32)).to(store_dev)
            log(f"depart_turn: donors turned to the row's 300 m wind, 216 cells; rows per speed third {np.round(np.bincount(dep['key'].cpu().numpy() % 3, minlength=3) / len(tr_idx), 3).tolist()}, "
                f"share of rows in cells under 20 donors {float((dep['cnt'][dep['key']] < 20).float().mean()):.4f}")
        if pick is not None:
            dep["nlow"] = torch.from_numpy(pick).to(device)
        if size is not None:
            dep["size"] = torch.from_numpy(size).to(store_dev)
        if cfg["depart_flow_scale"]:                 # T47: per-row wind-departure factor from the row's own ERA5 low-level speed
            nh = len(HEIGHTS)
            lo = np.asarray(HEIGHTS) <= 3000
            uv = [np.cumsum(np.asarray(target[tr_idx, PROFILE.index(v) * nh:(PROFILE.index(v) + 1) * nh], np.float64), 1)[:, lo] for v in ("u", "v")]
            spd = np.nanmean(np.hypot(*uv), 1)
            spd = np.where(np.isfinite(spd), spd, np.nanmedian(spd))
            fl = np.clip((spd / np.median(spd)) ** cfg["depart_flow_scale"], 0.5, 2.0)
            wm = np.zeros(target.shape[1], np.float32)
            for v in ("u", "v"):
                wm[PROFILE.index(v) * nh:(PROFILE.index(v) + 1) * nh] = 1.0
            dep["flow"], dep["wmask"] = torch.from_numpy(fl.astype(np.float32)).to(store_dev), torch.from_numpy(wm).to(device)
            log(f"depart_flow_scale {cfg['depart_flow_scale']}: wind factor p10 {np.quantile(fl, .1):.2f} median {np.median(fl):.2f} p90 {np.quantile(fl, .9):.2f}")
        log(f"depart_bank: {len(dep['bank']):,} departures, {int((dep['cnt'] > 0).sum())} of {len(dep['cnt'])} {'zone x month x shear-tercile' if cfg['depart_by_shear'] else 'zone x month'} cells, scale {cfg['depart_scale']}, per variable {cfg['depart_var_scale'] or 'none'}, row share {cfg['depart_prob']}{', de-meaned per cell' if cfg['depart_demean'] else ''}{', per-variable scale on the anomaly only' if cfg['depart_scale_anom'] else ''}{' up to ' + str(cfg['depart_scale_zmax']) + ' m' if cfg['depart_scale_zmax'] else ''}{', by zone ' + str(cfg['depart_zone_scale']) if cfg['depart_zone_scale'] else ''}{', x1 below ' + str(cfg['depart_scale_zmin']) if cfg['depart_scale_zmin'] else ''}{', from height ' + str(cfg['depart_var_zmin']) if cfg['depart_var_zmin'] else ''}{', up to height ' + str(cfg['depart_var_zmax']) if cfg['depart_var_zmax'] else ''}{', de-meaned above ' + str(cfg['depart_demean_zmin']) if cfg['depart_demean_zmin'] else ''}")
    t0 = time.time()
    rpath, start, old_usr1 = resume_path(out, resume), 0, None
    if rpath is not None:
        fp = dict(steps=cfg["steps"], seed=cfg["seed"], members=members, rows=len(tr_idx), n_cond=cond.shape[1], n_out=target.shape[1],
                  # V3 s1.133: the merged config and the init file too, so a changed lr, init or loss key is refused, not continued
                  cfg_sha256=hashlib.sha256(json.dumps(cfg, sort_keys=True, default=repr).encode()).hexdigest(),
                  init_sha256=file_sha256(cfg["init"]) if cfg["init"] else None)
        if os.path.exists(rpath):
            rs = torch.load(rpath, map_location="cpu", weights_only=False)
            if "cfg_sha256" not in rs["fingerprint"]:
                raise ValueError(f"resume file {rpath} was written before s1.133 and has no config / init hash, so it cannot be checked "
                                 f"against this run; use a new --out (or move the .resume file away to start fresh)")
            if rs["fingerprint"] != fp:
                raise ValueError(f"resume file {rpath} is from another run: {rs['fingerprint']} vs {fp}")
            for M, st in zip(mem, rs["members"]):
                _member_load(M, st)
            torch.set_rng_state(rs["rng"])
            if gpu and rs.get("cuda_rng") is not None:
                torch.cuda.set_rng_state_all(rs["cuda_rng"])
            start = rs["step"]
            log(f"resumed from {rpath} at step {start}")
        SAVE_NOW.clear()
        if hasattr(signal, "SIGUSR1") and threading.current_thread() is threading.main_thread():
            old_usr1 = signal.signal(signal.SIGUSR1, lambda *_: SAVE_NOW.set())

    def save_resume(step):
        tmp = f"{rpath}.tmp"
        torch.save(dict(step=step, fingerprint=fp, members=[_member_state(M) for M in mem], rng=torch.get_rng_state(),
                        cuda_rng=torch.cuda.get_rng_state_all() if gpu else None), tmp)
        os.replace(tmp, rpath)                       # atomic: a kill mid-write leaves the previous checkpoint
        log(f"resume checkpoint step {step} -> {rpath}")

    for step in range(start + 1, cfg["steps"] + 1):
        for k, M in enumerate(mem):
            if M["done"]:
                continue
            model = M["model"]
            model.train()
            if rw is not None:
                idx = torch.multinomial(rw, cfg["batch"], replacement=True, generator=M["g"])
            elif gperm is None:
                idx = torch.randint(0, len(tr_idx), (cfg["batch"],), device=store_dev, generator=M["g"])
            else:                                    # balance_groups: a uniform group, then a uniform row of it
                gi = torch.randint(0, len(gcnt), (cfg["batch"],), device=store_dev, generator=M["g"])
                r = torch.rand(cfg["batch"], device=store_dev, generator=M["g"])
                idx = gperm[gstart[gi] + (r * gcnt[gi]).long().clamp_max(gcnt[gi] - 1)]
            c = Xc[idx].to(device).float()
            if cfg["cond_jitter_std"]:         # V3 s1.97e (no RNG draw at the default)
                c = c + cfg["cond_jitter_std"] * torch.randn_like(c)
            t = Xt[idx].to(device).float()
            x_data["t_clean"] = t if cfg["ss_link_weight"] else None   # dr.40: before the departure and the splice
            if Xm is not None:                       # mr.30: gaps are found in the data as reported, before a departure is added
                fop = fill_operator(fill_flags((t[:, :n_prof] * ts_d[:n_prof] + tm_d[:n_prof]).view(len(t), len(PROFILE), n_h).cumsum(-1),
                                               cfg["ft_anchor_zmin"] if anchor is not None else None))
            if cfg["dequant_igra"]:                  # V4 B3-01 (no RNG draw at the default)
                t = dequantise_levels(t, cfg["dequant_igra"], ts_d, n_prof, n_h, None if Xo is None else ~Xo[idx].to(device))
            if cfg["obs_tokens"]:                    # V4 B3-01: own numpy stream per step, so a resumed run repeats it
                rng_ = np.random.default_rng([cfg["seed"] + k, step])
                if obs_store is not None:
                    tok_ = obs_store.batch(obs_rows[tr_idx[idx.cpu().numpy()]], rng_, cfg["obs_drop"], device)
                else:
                    ll_ = [c[:, names.index(v)] * norm["cs"][names.index(v)].item() + norm["cm"][names.index(v)].item() if cs[names.index(v)] < 1e29 else torch.zeros_like(c[:, 0]) for v in ("lat", "lon")]
                    tok_ = otk.self_tokens((t[:, :n_prof] * ts_d[:n_prof] + tm_d[:n_prof]).view(len(t), len(PROFILE), n_h).cumsum(-1), torch.tensor(HEIGHTS, dtype=torch.float32),
                                           *ll_, rng_, cfg["obs_max_tok"], cfg["obs_drop"])
            c_anc = c if anchor is None or not cfg["loc_head_l"] else model.loc_head.hide(c)   # B5-01: the frozen model never saw lat / lon
            if dep is not None:
                kk = dep["key"][idx]
                cnt = dep["cnt"][kk]
                j = dep["start"][kk] + (torch.rand(len(idx), device=store_dev, generator=M["g"]) * cnt).long().clamp_max((cnt - 1).clamp_min(0))
                on = cnt > 0
                if cfg["depart_prob"] < 1:           # draw only when on, so the default keeps the past random stream
                    on = on & (torch.rand(len(idx), device=store_dev, generator=M["g"]) < cfg["depart_prob"])
                if Xs is not None:                   # V3 s1.101b (no RNG draw, so the stream is unchanged)
                    on = on & ~Xs[idx]
                if cfg["depart_pick"] > 1:           # dr.25 (no RNG draw when off)
                    r = torch.rand((2, len(idx), cfg["depart_pick"]), device=store_dev, generator=M["g"])
                    jj = (dep["start"][kk][:, None] + torch.minimum((r[0] * cnt[:, None]).long(), (cnt[:, None] - 1).clamp_min(0))).clamp_max(len(dep["bank"]) - 1).to(device)
                    t0_ = t if dcond is None else t + cfg["depart_scale"] * depart_cond_shift(t, kk.to(device), dcond, tm_d, ts_d, len(HEIGHTS))
                    miss = (low_ri_count(t0_[:, None] + cfg["depart_scale"] * dep["bank"][jj].float(), tm_d, ts_d, len(HEIGHTS)) - dep["nlow"][jj]).abs()
                    j = jj.gather(1, (miss + 0.5 * r[1].to(device)).argmin(1, keepdim=True))[:, 0]
                if cfg["depart_swap"]:               # dr.42 (no RNG draw when off)
                    w = on.nonzero()[:, 0]
                    j[w] = swap_donors(t[w.to(device)], j[w], kk[w] * cfg["depart_swap_classes"] + dep["size"][j[w]], dep, cfg["depart_swap"], cfg["depart_scale"], tm_d, ts_d, M["g"])
                d = dep["bank"][j.clamp_max(len(dep["bank"]) - 1).to(device)]   # audit S6-001: an empty trailing cell has start == len(bank); its row is masked by `on` anyway
                if "turn" in dep:                    # depart_turn (no RNG draw)
                    d = turn_wind(d.float(), dep["turn"][idx].to(device), ts_d, len(HEIGHTS))
                if "flow" in dep:                    # T47: wind columns x the row's flow factor
                    d = d.float() * (1.0 + (dep["flow"][idx].to(device).unsqueeze(1) - 1.0) * dep["wmask"])
                if Xo is not None:                   # I7: ERA5 rows get no departure in the operator's variables (the operator models that gap)
                    d = d.float() * (1.0 - Xo[idx].to(device).float().unsqueeze(1) * op_mask)
                if dcond is not None:                # dr.14: from the row's own ERA5 profile, before the random part is added
                    d = d.float() + depart_cond_shift(t, kk.to(device), dcond, tm_d, ts_d, len(HEIGHTS))
                if cfg["depart_retie"]:              # dr.44 (no RNG draw)
                    t = t + retie(t, cfg["depart_scale"] * d, on.to(device), tm_d, ts_d, cfg["depart_retie"]) * on.to(device).unsqueeze(1)
                else:
                    t = t + cfg["depart_scale"] * d * on.to(device).unsqueeze(1)
                if cfg["depart_stab_n2"]:            # V3 s1.44: no statically unstable layers aloft from the random-day departure
                    t_ = stab_adjust(t, tm_d, ts_d, PROFILE.index("T"), len(HEIGHTS), cfg["depart_stab_n2"], cfg["depart_stab_zmin"])
                    t = torch.where(on.to(device).unsqueeze(1), t_, t) if cfg["depart_stab_on_only"] else t_   # dr.25
            top_b = None if Xf is None else Xf[idx].to(device)
            if Xm is not None:
                t = fill_apply(t, fop, tm_d, ts_d)
                top_b = Xm[idx].to(device).long()
                if anchor is not None:               # the anchored variables have a target of their own up there
                    top_b[:, [PROFILE.index(v) for v in (cfg["ft_anchor_vars"] or PROFILE)]] = n_h - 1
            x_data["sgn"] = None if Xh is None else Xh[idx].to(device)   # dr.37
            x_data["y"] = phys_std(t) if cfg["cross_on_data"] and anchor is not None else None   # GX22c (t before the splice)
            if anchor is not None and (cfg["layer_weight"] or cfg["layer_cross_weight"] or cfg["tie_pair_weight"]):   # dr.23, mr.33
                x_data["y_layer"] = phys_std(t)
            if anchor is not None and cfg["ft_anchor_pair"]:   # dr.24: data targets kept, the heights from the seam up leave the score
                top_b = pair_top.expand(len(t), -1) if top_b is None else torch.minimum(top_b.long(), pair_top)
            elif anchor is not None and anc_gain is not None:   # dr.20
                A_ = anchor(c_anc[:, :n_anc], cfg["ft_anchor_gain_draws"]).float()
                j_ = torch.randint(A_.shape[1], (len(A_),), device=A_.device)
                ts_ = anchor_splice_gain(t, A_, j_, anc_zone[idx].to(device), anc_hi, anc_tm, anc_ts, len(HEIGHTS), anc_gain)
                t = ts_ if cfg["ft_anchor_frac"] >= 1 else torch.where(torch.rand(len(t), 1, device=t.device) < cfg["ft_anchor_frac"], ts_, t)
            elif anchor is not None:                 # SB11: one draw from a random init member per row
                ta = anchor(c_anc[:, :n_anc], len(anchor.models)).float()
                ta = ta[torch.arange(len(ta), device=ta.device), torch.randint(ta.shape[1], (len(ta),), device=ta.device)]
                ts_ = anchor_splice(t, ta.to(t.dtype), anc_hi, anc_tm, anc_ts, len(PROFILE), len(HEIGHTS), anc_vi, anc_w)
                if anc_fade or anc_mix:              # SB11p / SB11r (no extra RNG draw unless ft_anchor_mix is set)
                    ts_ = anchor_fade(t, ts_, anc_tm, anc_ts, len(HEIGHTS), anc_fade + [(fi, (torch.rand(len(t), 1, device=t.device) < p).to(t.dtype)) for fi, p in anc_mix])
                t = ts_ if cfg["ft_anchor_frac"] >= 1 else torch.where(torch.rand(len(t), 1, device=t.device) < cfg["ft_anchor_frac"], ts_, t)   # no extra RNG draw at the default
            if Xm is not None and anchor is not None:
                t = fill_apply(t, fop, tm_d, ts_d)   # again: a gap's upper end may be the first anchored height
            ob = obs_draw(t, norm["ts"][:N_PROF].to(t.device), cfg["obs_cond_p"], sigma_range=cfg["obs_sigma_range"], per_var=cfg["obs_sigma_per_var"], nominal_p=cfg["obs_sigma_nominal_p"]) if cfg["obs_cond"] else None
            if sim_drop is not None:                 # V4 B6-01: the model alone; the anchor above saw the full conditions
                c = sim_drop(c, step)
            if cfg["obs_tokens"]:
                c = c + model.obs_tok(tok_).to(c.dtype)
            if getattr(model, "own_loss", False):    # New_Plan 25 / Track 5B own-loss archs (Collision C1: pass ground_swap kind)
                loss = model.train_loss(c, t, dict(score=score, phys_std=phys_std, cfg=cfg, top=top_b, gpu=gpu, kind=None if Xg is None else Xg[idx].to(device)))
            else:
                akw = {}
                if cfg["antithetic"]:                # FIN-4: +/- noise pairs (Student-t chi shared within a pair), cross-pair spread in the loss
                    e = torch.randn(len(c), cfg["m"] // 2, model.noise_dim, device=c.device)
                    akw["eps"] = torch.stack([e, -e], 2).reshape(len(c), cfg["m"], -1)
                    if model.noise_t:
                        nt = model.noise_t
                        ch = torch.distributions.Chi2(torch.tensor(float(nt["nu"]), device=c.device)).sample((len(c), cfg["m"] // 2, int(nt["dims"])))
                        akw["chi"] = ch.repeat_interleave(2, 1)
                    set_pair_mask(cfg["m"])
                if cfg["ddm_p"]:             # BR2: bridge from the target (s = 0) to state 0 (s = 1)
                    sd_ = torch.where(torch.rand(len(t), 1, device=t.device) < cfg["ddm_p"], torch.rand(len(t), 1, device=t.device), torch.ones(len(t), 1, device=t.device))
                    akw["xs"] = torch.cat([(1 - sd_) * torch.nan_to_num(t) + torch.sqrt(sd_ * (1 - sd_)) * torch.randn_like(t), sd_], -1)
                if anchor is not None and cfg["ft_anchor_pair"]:   # dr.24: this member's noise, also given to its own init net below
                    akw["eps"] = torch.randn(len(c), cfg["m"], model.noise_dim, device=c.device)
                    if model.noise_t:
                        akw["chi"] = torch.distributions.Chi2(torch.tensor(float(model.noise_t["nu"]), device=c.device)).sample((len(c), cfg["m"], int(model.noise_t["dims"])))
                if Xp is not None:                   # mr.31
                    m_ = cfg["m_final"] if (cfg["m_final"] and step > cfg["steps"] - cfg["final_steps"]) else cfg["m"]
                    akw["eps"] = site_eps(M["site"], Xp[idx].to(device), m_, model.noise_dim, int(model.noise_t["dims"]) if model.noise_t else 0, cfg["site_effect_sd"])
                with torch.autocast("cuda" if gpu else "cpu", torch.bfloat16, enabled=gpu and cfg["amp"]):
                    s = model(c, cfg["m_final"] if (cfg["m_final"] and step > cfg["steps"] - cfg["final_steps"]) else cfg["m"], **({"obs": ob} if ob is not None else {}), **akw)
                if Xm is not None:                   # mr.30: the members go through the same report as the data
                    s = fill_apply(s.float(), fop, tm_d, ts_d)
                if teacher is not None:
                    with torch.no_grad():
                        ts_ = teacher(c, cfg["distill_m"]).float()
                    loss = energy_distance(phys_std(s.float()), phys_std(ts_)) / math.sqrt(s.shape[-1])
                    if cfg["distill_data_weight"]:
                        loss = loss + cfg["distill_data_weight"] * score(s.float(), t, top_b)
                elif Xo is not None:
                    fl = Xo[idx].to(device)
                    so = obs_apply(s.float(), fl, M["logsig"])
                    if op_low is not None:           # I7g: no error, no gradient on ERA5 rows' low heights
                        so = low_to_target(so, t, fl)
                    loss = score(so, t, top_b, None if Xa is None else Xa[idx].to(device))
                else:
                    sw = (lambda x: x) if Xg is None else (lambda x, k_=Xg[idx].to(device): ground_swap_apply(x, t, k_, gs_tm, gs_ts))   # mr.44
                    mx = None if Xg is None else ground_swap_mixed(Xg[idx].to(device))
                    ap = Xg[idx].to(device) == 2 if cfg["airport_low_boost"] else None
                    loss = score(sw(s.float()), t, top_b, None if Xa is None else Xa[idx].to(device), mx, ap)
                    if Xhb is not None:          # mr.44
                        loss = loss + cfg["airport_hour_mean"] * hour_mean_term(*(x[..., ap_cols] * ts_d[ap_cols] + tm_d[ap_cols] for x in (s.float(), t)), Xhb[idx].to(device))
                    if M["aux"] is not None:     # GX17: the same score on each intermediate block's own head
                        loss = loss + cfg["deep_sup_weight"] * sum(score(sw(hd_(M["aux_h"][i_].float())), t, top_b, None if Xa is None else Xa[idx].to(device), mx, ap) for i_, hd_ in enumerate(M["aux"])) / len(M["aux"])
                if anchor is not None and cfg["ft_anchor_pair"]:   # dr.24
                    with torch.no_grad(), torch.autocast("cuda" if gpu else "cpu", torch.bfloat16, enabled=gpu and cfg["amp"]):
                        b_ = anchor.models[k % len(anchor.models)]((c if not cfg["loc_head_l"] else model.loc_head.hide(c))[:, :n_anc], cfg["m"], **akw)
                    loss = loss + cfg["ft_anchor_pair"] * pair_anchor_loss(phys_std(s.float()) * pair_sc, phys_std(b_.float()) * pair_sc, anc_hi, len(HEIGHTS), pair_vi, anc_w)
                if cfg["antithetic"]:
                    set_pair_mask(None)              # validation and everything else keep all pairs
            if getattr(model, "aux_loss", None) is not None:   # H3: the gate's load-balancing penalty (already weighted by the model)
                loss = loss + model.aux_loss
            if Xbl is not None:                      # V4 B5-01
                loss = loss + cfg["b5_abl_data"] * abl_depth_loss(model.loc_head(c)[1], Xbl[idx].to(device))
            if pair_ab is not None:                  # V3 C5: own RNG draws only when on, so the default keeps its stream
                pk = torch.randint(0, len(pair_ab[0]), (cfg["pair_batch"],), device=store_dev, generator=M["g"])
                ia, ib, pdt = pair_ab[0][pk], pair_ab[1][pk], pair_ab[2][pk.to(device)]
                ca, cb = Xc[ia].to(device).float(), Xc[ib].to(device).float()
                ta_, tb_ = Xt[ia].to(device).float(), Xt[ib].to(device).float()
                e0 = torch.randn(len(ca), cfg["m"], model.noise_dim, device=device)
                e1 = pair_codes(e0, torch.randn_like(e0), pdt, M["log_tau"])
                with torch.autocast("cuda" if gpu else "cpu", torch.bfloat16, enabled=gpu and cfg["amp"]):
                    sa_, sb_ = model(ca, cfg["m"], eps=e0), model(cb, cfg["m"], eps=e1)
                S_ = torch.cat([phys_std(sa_.float()), phys_std(sb_.float())], -1)
                Y_ = torch.cat([phys_std(ta_), phys_std(tb_)], -1)
                loss = loss + cfg["pair_weight"] * energy_score(S_, Y_) / math.sqrt(Y_.shape[-1])
                M["tau_opt"].zero_grad(set_to_none=True)
            x_data["y_layer"] = x_data["t_clean"] = None   # dr.23, dr.40
            x_data["sgn"] = None                     # dr.37: the tie term is off outside training batches
            x_data["y"] = None                       # GX22c: validation and other calls score against their own targets
            M["opt"].zero_grad(set_to_none=True)
            loss.backward()
            gnorm = torch.nn.utils.clip_grad_norm_(model.parameters(), float("inf"))  # measure only, no clipping
            pre_ = [p_[:, sl_].detach().clone() for p_, sl_ in M["widen_amp"]]
            M["opt"].step()
            if pair_ab is not None:
                M["tau_opt"].step()
            if pre_:
                with torch.no_grad():
                    for (p_, sl_), q_ in zip(M["widen_amp"], pre_):
                        p_[:, sl_] += (cfg["init_widen_lr"] - 1.0) * (p_[:, sl_] - q_)   # step x k on the widened columns only
            if cfg["decoupled_sobolev_lambda"]:      # V4 B5-01: after the optimiser step, with this step's learning rate
                from tempest.geo.sh import sobolev_shrink_
                for p_ in M["sh_w"]:
                    sobolev_shrink_(p_, int(round(p_.shape[1] ** 0.5)) - 1, M["sh_g"]["lr"], cfg["decoupled_sobolev_lambda"], cfg["sobolev_s"])
            M["sched"].step()
            if M["ema"] is not None:  # weights averaged over the last ~1/(1-decay) steps; evaluated and saved instead of the raw ones
                with torch.no_grad():
                    d = min(cfg["ema_decay"], (1 + step) / (10 + step)) if cfg["ema_warmup"] else cfg["ema_decay"]
                    torch._foreach_lerp_(list(M["ema"].parameters()), list(model.parameters()), 1 - d)
                    if cfg["ema_lag_steps"] and step == cfg["steps"] - cfg["ema_lag_steps"]:
                        M["ema_lag"] = [p.detach().clone() for p in M["ema"].parameters()]
                    elif cfg["ema_lag_steps"] and step == cfg["steps"]:      # before the last evaluation, so that is what is checked and saved
                        w_ = d ** cfg["ema_lag_steps"]
                        for p_, q_ in zip(M["ema"].parameters(), M["ema_lag"]):
                            p_.sub_(q_, alpha=w_).div_(1 - w_)
                        log(f"ema_lag_steps {cfg['ema_lag_steps']}: took {w_:.3f} of the step {step - cfg['ema_lag_steps']} average out of the final one")
            if step % cfg["eval_every"] == 0 or step == cfg["steps"]:
                if M["ema"] is not None:
                    model = M["ema"]
                model.eval()
                # same validation noise at every check: fresh noise made early stopping chase sampling luck;
                # forking restores the training RNG afterwards, so the training run itself is unchanged
                with torch.no_grad(), torch.random.fork_rng(devices=[torch.device(device)] if gpu else []):
                    torch.manual_seed(M["seed"] + 12345)
                    vb = 8192 if cfg["arch"] == "mlp" else 1024   # the token model holds 44 tokens per sample: smaller chunks
                    vs_ = (lambda x, i_: x) if vg is None else (lambda x, i_: ground_swap_apply(x, vt[i_:i_ + vb], vg[i_:i_ + vb], gs_tm, gs_ts))   # mr.44
                    v = float(sum(score(vs_(model(vc[i:i + vb], cfg["m"]), i), vt[i:i + vb], None if vf is None else vf[i:i + vb], None if va is None else va[i:i + vb],
                                        None if vg is None else ground_swap_mixed(vg[i:i + vb]), vg[i:i + vb] == 2 if cfg["airport_low_boost"] else None)
                                  * len(vc[i:i + vb])
                                  for i in range(0, len(vc), vb)) / len(vc))
                    d = diagnose(model, vc[:vb // 2 if vb < 8192 else 4096], vt[:vb // 2 if vb < 8192 else 4096])
                    hm = None
                    if vhb is not None:          # mr.44: printed only, after v and d, so both keep their draws
                        r_ = (vhb >= 0).nonzero()[:vb, 0]
                        hm = float(hour_mean_term(*(x[..., ap_cols] * ts_d[ap_cols] + tm_d[ap_cols] for x in (model(vc[r_], cfg["m"]).float(), vt[r_])), vhb[r_]))
                tag = f"member {k + 1}  " if members > 1 else ""
                log(f"{tag}step {step:6d}  train {loss.item():.4f}  val {v:.4f}  lr {M['sched'].get_last_lr()[0]:.2e}  "
                    f"grad {gnorm.item():.3f}  {time.time() - t0:.0f}s")
                log(f"    val by var (standardised; ss = spread/skill, 1 ideal): {d}")
                if hm is not None:
                    log(f"    airport_hour_mean on {len(r_)} val rows (not in val): {hm:.5f} = {3 * max(hm, 0) ** .5:.2f} m/s rms per 3-hour bin")
                if getattr(model, "chart", None) is not None and model.chart.lam_sd is not None:
                    log(f"    chart: closure shift sd {float(model.chart.lam_sd):.3f} (target < 0.2)")
                if M["logsig"] is not None:
                    log(f"    obs_op widths (m): " + ", ".join(f"{v} {float(torch.exp(x.detach())):.0f}" for v, x in zip(cfg["obs_op_vars"], M["logsig"])))
                M["history"].append((step, loss.item(), v))
                if step in cfg["snapshot_steps"]:
                    M["snaps"][step] = {n: x.detach().cpu().clone() for n, x in model.state_dict().items()}
                if v < M["best"] or ((cfg["holdout_fold"] is not None or cfg["keep_last"]) and math.isfinite(v)):   # N1 / T6a: fixed step count; ERA5 validation picks nothing. Audit S1-003: never keep a non-finite (NaN) state
                    M["best"], M["bad"] = v, 0
                    M["best_state"] = {n: x.detach().cpu().clone() for n, x in model.state_dict().items()}
                else:
                    M["bad"] += 1
                    if M["bad"] >= cfg["patience"]:
                        log(f"{tag}early stop")
                        M["done"] = True
        if rpath is not None and ((ckpt_every and step % ckpt_every == 0) or SAVE_NOW.is_set()):
            SAVE_NOW.clear()
            save_resume(step)
        if all(M["done"] for M in mem):
            break
    if old_usr1 is not None:
        signal.signal(signal.SIGUSR1, old_usr1)

    for M in mem:                                                                               # F-30: a run whose validation never produced a finite loss has no checkpoint to save
        if M["best_state"] is None:
            raise RuntimeError(f"member seed {M['seed']}: no finite validation loss was ever recorded (NaN or inf); nothing to save. Check the data, learning rate and loss terms.")
        bad_norm = [k for k, v in norm.items() if not bool(torch.isfinite(torch.as_tensor(v)).all())]
        if bad_norm:
            raise RuntimeError(f"normalisation arrays {bad_norm} contain non-finite values; training data has NaN or inf columns")
    def pack(state_of):
        ckpts = [dict(state=state_of(M), cfg={**cfg, "seed": M["seed"]}, norm=norm, n_cond=cond.shape[1],
                      n_out=target.shape[1], linear_cols=linear_cols, product_pairs=pp, sp_offset=sp_offset, val_loss=M["best"],
                      **({"model_kw": model_kw} if model_kw else {}),
                      **({"obs_op_sigma_m": {v: float(torch.exp(x.detach())) for v, x in zip(cfg["obs_op_vars"], M["logsig"])}} if M["logsig"] is not None else {}),
                      **({"pair_tau_h": torch.exp(M["log_tau"].detach()).cpu().tolist()} if "log_tau" in M else {}),
                      history=M["history"], train_years=[int(year[tr_idx].min()), int(year[tr_idx].max())], val_years_range=[int(year[va_idx].min()), int(year[va_idx].max())],
                      **(meta or {})) for M in mem]
        return ckpts[0] if members == 1 else dict(members=ckpts)
    ckpt = pack(lambda M: M["best_state"])
    if out:
        torch.save(ckpt, out)
        for st in sorted(set.intersection(*(set(M["snaps"]) for M in mem))):   # T15 snapshots; never overwrite
            f = f"{os.path.splitext(out)[0]}_step{st}.pt"
            if os.path.exists(f):
                raise FileExistsError(f"{f} exists; snapshots are never overwritten")
            torch.save(pack(lambda M: M["snaps"][st]), f)
            log(f"T15 snapshot step {st} -> {f}")
    return ckpt


def year_mask(year, max_year=None, min_year=None):
    """Rows kept by --max-year / --min-year. V3 s1.04 (S-B6): rows after 2023 are refused, flag or not (2024-25 only with
    TEMPEST_FINAL_GLOBAL=1, 2026 never); a file holding them must be cut with --max-year 2023."""
    year = np.asarray(year)
    m = (year <= (max_year or 9999)) & (year >= (min_year or 0))
    top = int(year[m].max(initial=0))
    if top >= 2026 or (top >= 2024 and os.environ.get("TEMPEST_FINAL_GLOBAL") != "1"):
        raise SystemExit(f"train: rows through {top} would train on locked test years (pass --max-year 2023; 2024-25 need TEMPEST_FINAL_GLOBAL=1; 2026 never)")
    print(f"training years {int(year[m].min(initial=0))}-{top}", flush=True)
    return m


def row_weight_rows(path, n, keep):
    """V3 s1.97d: the row_weight_file (one weight per data-file row) restricted to the kept rows."""
    w = np.load(path)
    assert w.shape == (n,), f"row_weight_file {path}: shape {w.shape}, the data file has {n} rows"
    return w[keep]


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def load_config(path):
    """V3 0wi (R5): a config may name `base = "path"` (repo-relative) and hold only its changes; same merge as scripts/s25_cfg.py
    (tables merge one level deep). One level only: a base that has its own base is refused. Configs without `base` load as before."""
    with open(path, "rb") as f:
        cfg = tomllib.load(f)
    if "base" not in cfg:
        return cfg
    with open(os.path.join(REPO_ROOT, cfg.pop("base")), "rb") as f:
        base = tomllib.load(f)
    if "base" in base:
        raise ValueError(f"{path}: base configs are one level deep (its base names another base)")
    for k, v in cfg.items():
        base[k] = {**base[k], **v} if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return base


_f = dict(type=float)
V4_FLAGS = (                                # (flag, config key, argparse keywords); "s25.x" = the arch's own table. Absent flag = the config's value
    ("--loss-b101", "b101_weight", dict(nargs="?", type=float, const=1.0, help="V4 B1-01: weight of the joint loss (1 without a value)")),
    ("--w-alpha0", "w_alpha0", _f), ("--w-tf", "w_tf", _f), ("--w-gvs", "w_gvs", _f), ("--w-csig", "w_csig", _f), ("--gvs-k", "gvs_k", dict(type=int)),
    ("--data-weight", "data_weight", _f), ("--chart-loss-weight", "chart_loss_weight", _f), ("--ashl-clamp", "ashl_clamp", _f),
    ("--at-sm-crps-gw", "at_sm_crps_gw", _f), ("--film-sa07", "film_sa07", dict(action="store_const", const=True)),
    ("--shear-n2-detach", "ri_shear", dict(action="store_const", const=True, help="V4 B6-01: Ri-aware wind steps with a detached N^2")),
    ("--simformer-dropout", "simformer_dropout", _f), ("--arch", "arch", dict(choices=("mlp", "cno_unet_1d_haart"))),
    ("--base-ch", "s25.base_ch", dict(type=int)), ("--noise-nu", "s25.nu", _f), ("--noise-max-mult", "s25.max_mult", _f),
    ("--erdm-rho", "s25.rho", _f), ("--erdm-sigma-max", "s25.sigma_max", _f), ("--sampler", "s25.sampler", dict(choices=("heun",))),
    ("--sampler-steps", "s25.sampler_steps", dict(type=int)), ("--cfg", "s25.cfg", dict(type=float, help="V4 B2-01: guidance; anything but 1.0 is refused")),
    ("--loc-head-l", "loc_head_l", dict(type=int, help="V4 B5-01: degree of the local head (24-40)")),
    ("--roughness", "roughness", dict(choices=("era5_fsr", "cgls_lc100"))), ("--satclip", "satclip", dict(choices=("none", "l10"))),
    ("--raw-mode", "raw_mode", dict(choices=("raw0", "raw1"))), ("--decoupled-sobolev-lambda", "decoupled_sobolev_lambda", _f), ("--b5-abl-data", "b5_abl_data", _f),
    ("--obs-tokens", "obs_tokens", dict(help="V4 B3-01: observation token store")), ("--dequant-igra", "dequant_igra", dict(nargs="?", type=float, const=0.05)),
    ("--allow-missing-assets", "allow_missing_assets", dict(action="store_const", const=True, help="smoke checks only")),
)


def apply_v4_flags(cfg, a):
    s25 = {}
    for flag, key, _ in V4_FLAGS:
        v = getattr(a, flag[2:].replace("-", "_"))
        if v is not None:
            (s25 if key.startswith("s25.") else cfg)[key.removeprefix("s25.")] = v
    if s25:
        if cfg.get("arch") != "cno_unet_1d_haart":
            raise ValueError(f"{sorted(s25)} act only with --arch cno_unet_1d_haart")
        cfg["s25"] = {**(cfg.get("s25") or {}), **s25}
    return cfg


def apply_no_splice(cfg, data):
    """B3-01 --no-splice: no anchor above the seam, and no dataset whose sonde T stops at 1 km."""
    if "T1k" in os.path.basename(data):
        raise SystemExit(f"--no-splice: {os.path.basename(data)} keeps ERA5 T above 1 km; use the dataset without that cap")
    cfg.update(ft_anchor_zmin=0.0, ft_anchor_taper=0.0, ft_anchor_gain="", ft_anchor_pair=0.0, ft_anchor_fade={}, ft_anchor_mix={}, no_splice=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--config", default="configs/generator.toml")
    ap.add_argument("--max-year", type=int)
    ap.add_argument("--min-year", type=int, help="drop earlier years (same file, shorter history)")
    ap.add_argument("--point-stride", type=int, default=1,
                    help="data-needs test: keep grid points on a (0.25 x N)-degree lattice only (N=2: 1/4 of the points)")
    ap.add_argument("--hour-cycle", type=int, default=1,
                    help="data-needs test: keep 1 of every N hours, shifted by one hour each day (all hours still seen; "
                         "N=16 on the 06-21 h pilot = one hour per day, the global plan's diurnal-cycled store)")
    ap.add_argument("--exclude-group", type=int, action="append", default=[],
                    help="G2 LOBO / G4 LOCO: drop rows of this row_group id (repeatable); needs a dataset with row_group")
    ap.add_argument("--exclude-points", help="RA38 leave-stations-out: text file of store point ids (row_point), one per "
                    "line; their rows are dropped. Default off")
    ap.add_argument("--resume", help="V3 s1.12: 'auto' (<out>.resume) or a path; write resume checkpoints there (every "
                    "--ckpt-every steps and on SIGUSR1) and continue from one if it exists. Default off")
    ap.add_argument("--ckpt-every", type=int, default=0, help="V3 s1.12: steps between resume checkpoints (needs --resume); 0 = only on SIGUSR1")
    ap.add_argument("--val-points", help="RA75e: text file of store point ids (row_point); their rows never train and are the whole "
                    "validation set (early stopping on unseen stations; config needs keep_last = false). Default off")
    ap.add_argument("--max-rows", type=int, help="V3 s1.63 smoke: keep only the first N rows that pass the other filters; default all")
    ap.add_argument("--steps", type=int, help="V3 s1.63 smoke: override the config's steps")
    ap.add_argument("--eval-every", type=int, help="V3 s1.63 smoke: override the config's eval_every")
    ap.add_argument("--seed", type=int, help="override the config's seed")
    for flag, _, kw in V4_FLAGS:
        ap.add_argument(flag, **kw)
    ap.add_argument("--no-splice", action="store_true", help="V4 B3-01: no anchor splice or taper; refuses a dataset with the 1 km sonde-T cap")
    ap.add_argument("--lso", action="store_true", help="V4 B5-01: hold out 10 %% of the stations, each >= 50 km from every kept one (holdout.regional_block_50km); "
                    "their ids go to <out>.lso_points.txt")
    ap.add_argument("--no-amp", action="store_true", help="V3 s1.63: no bf16 autocast on GPU (fp32 throughout); default bf16 on GPU")
    a = ap.parse_args()
    cfg = load_config(a.config)
    for k, v in (("steps", a.steps), ("eval_every", a.eval_every), ("seed", a.seed)):
        if v is not None:
            cfg[k] = v
    apply_v4_flags(cfg, a)
    if a.no_amp:
        cfg["amp"] = False
    if a.no_splice or cfg.get("no_splice"):
        apply_no_splice(cfg, a.data)
    a.lso = a.lso or bool(cfg.get("lso"))
    if a.lso:
        cfg["lso"] = True
    from tempest import runinfo     # V3 0wi: run record (git, argv, input fingerprints, config) in the log, <out>.run.jsonl and data/kit/runs.jsonl
    with runinfo.record("train", a.out, inputs=(a.data, a.config, cfg.get("init")), config=dict(cfg), seed=cfg.get("seed"),
                        max_year=a.max_year, min_year=a.min_year):
        _main(a, cfg)


def _main(a, cfg):
    d = load_npz(a.data)
    m = year_mask(d["year"], a.max_year, a.min_year)
    if a.exclude_group:
        m &= ~np.isin(np.asarray(d["row_group"]), a.exclude_group)
        print(f"excluding groups {a.exclude_group} -> {m.sum()} of {len(m)} rows", flush=True)
    if a.exclude_points:
        pts = np.loadtxt(a.exclude_points, dtype=np.int64, ndmin=1)
        hit = np.isin(np.asarray(d["row_point"]), pts)
        assert hit.any(), f"--exclude-points {a.exclude_points}: no rows at those points (wrong file or store?)"
        m &= ~hit
        print(f"excluding {len(pts)} points ({hit.sum()} rows) -> {m.sum()} of {len(m)} rows", flush=True)
    if cfg.get("raw_mode") == "raw1" and not cfg.get("allow_missing_assets"):
        last = int(d["clim_last"]) if "clim_last" in d else None
        if last is None or last > int(np.asarray(d["year"])[m].max()):
            raise SystemExit(f"raw1: the climatology inputs of {os.path.basename(a.data)} come from a table with last year {last or 'unknown'}, later than the "
                             "training rows; rewrite them with scripts/global/refit_clim_columns.py")
    if a.lso:
        from tempest.geo.holdout import regional_block_50km
        n, rp = [str(x) for x in d["cond_names"]], np.asarray(d["row_point"])
        pts, first = np.unique(rp, return_index=True)
        la, lo = (np.asarray(d["cond"][first, n.index(k)], float) for k in ("lat", "lon"))
        held = pts[regional_block_50km(la, lo)]
        np.savetxt(a.out + ".lso_points.txt", held, fmt="%d")
        m &= ~np.isin(rp, held)
        print(f"--lso: {len(held)} of {len(pts)} stations held out -> {m.sum()} of {len(m)} rows", flush=True)
    if a.point_stride > 1 or a.hour_cycle > 1:
        n = [str(x) for x in d["cond_names"]]
        c = lambda k: np.asarray(d["cond"][:, n.index(k)], dtype=np.float64)
        on = lambda x: np.round(x / 0.25).astype(int) % a.point_stride == 0
        hour = np.round(np.mod(np.arctan2(c("hour_sin"), c("hour_cos")) / (2 * np.pi) * 24, 24)).astype(int) % 24
        doy = np.mod(np.arctan2(c("doy_sin"), c("doy_cos")) / (2 * np.pi) * 365.25, 365.25)
        day = np.asarray(d["year"]).astype(int) * 366 + np.floor(doy + 1e-6).astype(int)
        m &= on(c("lat")) & on(c("lon")) & ((hour + day) % a.hour_cycle == 0)
        print(f"thinning: point stride {a.point_stride}, hour cycle {a.hour_cycle} -> {m.sum()} of {len(m)} rows", flush=True)
    if a.max_rows is not None:
        m[np.flatnonzero(m)[a.max_rows:]] = False
        print(f"--max-rows {a.max_rows} -> {m.sum()} rows", flush=True)
    keep = np.flatnonzero(m)
    if len(keep) and keep[-1] - keep[0] + 1 == len(keep):  # contiguous years: a memory-mapped slice, no 6 GB RAM copy
        keep = slice(keep[0], keep[-1] + 1)
    cond, target, year = (d[k][keep] for k in ("cond", "target", "year"))
    meta = {k: [str(x) for x in d[k]] for k in ("cond_names", "target_names") if k in d}
    if "rh_target" in d:
        meta["rh_target"] = str(d["rh_target"])
    if "ple_edges" in d:                             # GX19: the PLE bin edges (json) travel with the checkpoint, so the bench can rebuild the columns
        meta["ple_edges"] = str(np.asarray(d["ple_edges"]))
    t0 = time.time()
    train(cond, target, np.asarray(year), cfg, out=a.out, meta=meta, members=int(cfg.pop("members", 1)),
          fill_top_idx=d["fill_top_idx"][keep] if (cfg.get("fill_mask") or cfg.get("op_mask")) and "fill_top_idx" in d else None,
          groups=np.asarray(d["row_group"][keep]) if cfg.get("balance_groups") else None,
          obs_era5=np.asarray(d["obs_era5"][keep]) if cfg.get("obs_op") and "obs_era5" in d else None,
          val_only=np.isin(np.asarray(d["row_point"][keep]), np.loadtxt(a.val_points, dtype=np.int64, ndmin=1)) if a.val_points else None,
          row_point=np.asarray(d["row_point"][keep]) if cfg.get("site_effect") else None,
          resume=a.resume, ckpt_every=a.ckpt_every, store_rows=np.arange(len(d["year"]))[keep] if cfg.get("obs_tokens") else None,
          row_weight=row_weight_rows(cfg["row_weight_file"], len(d["year"]), keep) if cfg.get("row_weight_file") else None,
          depart_skip=np.asarray(d[cfg["depart_skip_array"]][keep], bool) if cfg.get("depart_skip_array") else None,
          ground_swap=np.asarray(d[cfg["ground_swap_array"]][keep], np.int8) if cfg.get("ground_swap_array") else None,
          **(dict(zip(("pairs", "pair_dt"), kept_pairs(d, m))) if cfg.get("pair_weight") else {}))
    print(f"trained in {(time.time() - t0) / 60:.1f} min", flush=True)
    if torch.cuda.is_available():
        print(f"peak vram {torch.cuda.max_memory_reserved() / 2**30:.2f} GiB", flush=True)


if __name__ == "__main__":
    main()
