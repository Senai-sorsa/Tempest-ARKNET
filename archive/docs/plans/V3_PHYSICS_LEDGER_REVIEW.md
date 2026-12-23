# Review of the kit's "Physics, Mathematics and Executable Verification Ledger" (2026-12-17)

The kit ledger (331 lines, external) backs the P-items in `V3_SPRINT_PLAN.md`. This file checks its equations by hand,
marks which claims are measured on this repo and which only come from the kit's synthetic scripts, and lists the
citations still to verify.

How to read the verdicts:
- **holds**: the maths was checked here.
- **fix**: the idea holds, but the text or numbers need correcting.
- **target**: a number from a kit script; measure it in the repo.
- **unverified**: a source or claim not checked yet.

## 1. Equations

| item | kit claim | verdict | note |
| --- | --- | --- | --- |
| P-02 v2 "isentropic theta" | theta(z) = T(z) + (g/cp) z, warp theta, then T_w(z) = theta(z_src(z)) - (g/cp) z | **fix (naming), holds (stability)** | T + g z / cp is the dry static energy divided by cp, not potential temperature (that is T (p0/p)^(R/cp)). With constant g and hydrostatic balance both give the same dry stability test: dT/dz >= -g/cp, which holds exactly when d(T + g z / cp)/dz >= 0. Since dtheta_w/dz = (dz_src/dz) * dtheta/dz_src and dz_src/dz is in [0.20, 2.50], a stable profile stays stable after the warp. Call it "dry static temperature" in code and docs |
| P-02 v2 moisture | warp dpd together with T, u, v | holds | a warp moves values without making new ones, so dpd stays >= 0 if it started >= 0. Saturation (dpd = 0) layers keep their thickness ratio only up to the stretch factor |
| P-03 v2 scaling under the warp | S'^2 = S^2 / J^2, N'^2 at most N^2 / J, so Ri' about J * Ri; at J = 0.2598, S^2 x14.82, N^2 x1.48, Ri 0.65 to 0.0651 | **fix (explain)** | for a warp with stretch s = dz_src/dz = 1/J, du/dz scales by s, so S^2 scales by s^2 (14.82 at J = 0.2598: correct). Under the dry-static warp above, N^2 scales by exactly s (3.85, not 1.48), so Ri' = J * Ri = 0.169. The kit's 1.48 matches a **raw-T** warp, where N^2 is proportional to s dT/dz + g/cp and grows less than s. The 0.0651 (= 0.65 x 1.48 / 14.82) is therefore the raw-T case. Either way compression lowers Ri, so a KHI guard after the warp is justified, but the gate numbers must be measured on the warp actually used |
| P-03 v2 KHI gate | C1 smoothstep t^2 (3 - 2t) on N^2 between 0.5e-5 and 1.5e-5 below 1.5 km, 1 above | holds | t^2 (3 - 2t) is C1 (zero slope at both ends). There is a step in the gate at z_mid = 1.5 km for N^2 below 1.5e-5; it is small because the smoothstep is already 1 there for stable air. Add a test that the gate is continuous in N^2 |
| Hydrostatic integration | trapezoid in ln P with g_k / Tv_k; Tv = T (1 + 0.6078 q); q = eps e / (P - (1 - eps) e) | holds | standard forms (0.6078 = 1/eps - 1 with eps = 0.622) |
| "6-8 Picard passes, residual 3.15e-13" | 3 passes leave 1.17e-5 | **fix (meaning)** | the residual is only fixed-point convergence, not accuracy. The trapezoid error over the grid spacing is far bigger. q depends weakly on P, so passes shrink the change fast. Rule for s2.10: iterate until the change in ln P is below 1e-6 (or 8 passes), and test against a fine-grid reference instead of against itself |
| Gravity | g0(phi) (Re / (Re + z))^2 | holds (approx) | inverse-square free-air reduction from a WGS-84 normal gravity at the surface. `tempest/profiles/thermo.py:44` already has `gravity_wgs84(lat, h)`: reuse it |
| Moist sound speed | a = sqrt(gamma_moist R_d T_v) | holds (approx) | 0s8 already ships a moist sound speed as an opt-in derived extra; reuse it |
| KO-62 intermittency | eta = exp(clip(Z, -3.5, 3.5) - sigma^2 / 2) | **fix (small)** | E[exp(Z - sigma^2/2)] = 1 only without clipping. With the clip the mean is slightly below 1 (negligible for small sigma). Renormalise by the analytic truncated mean, or by the sample mean per draw, and test that the mean is 1 within 1e-3 |
| P-08 BLH SVD | rank-24 SVD of log10(BLH) | holds | log space avoids negative heights. Measure the RMSE target (0.013 in log10, about 3 %) on fit years only |
| Wilks bound | M >= ceil(ln 0.05 / ln 0.99) = 299 for r = 1 | holds | ln 0.05 / ln 0.99 = 298.07, so 299 |
| M = 100 at gamma = 0.99 | confidence 63.4 % | holds | 1 - 0.99^100 = 0.634 |
| 95 % / 95 % at r = 2, M = 100 | 96.29 % | holds | 1 - 0.95^100 - 100 (0.05) 0.95^99 = 1 - 0.0059 - 0.0312 = 0.963 |
| Two-layer split | delta = 0.05 (Monte Carlo) + 0.05 (calibration) | holds (Bonferroni) | a union bound; conservative and fine |
| E-process M >= 449 | "32-point Beta-Binomial mixture" | unverified | the general method (betting confidence sequences) is published; this specific construction and the 449 need a derivation or a simulation in the repo before use |
| DI-Cal v2 | kappa = 1 + c1 ln(1 + max(0, DI - tau75)), one-sided | holds | widens spread only when the shift index is above its 75th percentile. Applying it in log1p(dpd) and mapping back with expm1(max(y, 0)) keeps dpd >= 0 |
| S6-A Huber QC | z_min = min over components of abs(y - mu_k) / sqrt(sigma_k^2 + R) before the mixture weights | holds | a sensible guard: an obs close to any component is not rejected |
| S6-B order | DI-Cal before DoL | holds | assimilating into an uncalibrated prior and then widening it would undo the update |
| asinh in SO(2) head | "opset 17 lacks asinh", use sign(z) ln(abs(z) + sqrt(z^2 + 1)) | **fix (claim)** | the identity is correct. But ONNX has an `Asinh` operator from opset 9. Whether onnxruntime's static quantizer and the CPU provider handle it should be checked with a one-node export (s2.03), not assumed. Note: the algebraic form loses precision for large negative z; the sign form used here is the stable one |
| 56-dim eps contract | 31 trunk + 1 regime + 4 shared + 16 private + 4 terrain = 56 | holds (arithmetic) | adopt it only if s1.43 and s1.44 pass (sprint plan §2.4). Check the current `noise_dim` of the default recipe first; widening the noise changes the trained model and needs a retrain row |

## 2. Numbers that are targets, not facts

These came from the kit's synthetic verification scripts (`verification_scripts/*.py`, not run here). Each one is
measured by its sprint row before anyone relies on it:

- bundle size about 63.4 MB, latency 40.47 ms P50 / 50.24 ms P95, runtime RAM 185-310 MB (s2.05);
- BLH collapse -58.2 % from B3 (s1.18 measures the real DEV effect);
- 94.2 % inversion loss from B4 (B4 is off by default here, so this does not apply);
- aloft Ri < 0.25 share 8.5 % (model) vs 4.2 % (obs) (s1.44 measures both first);
- S5-B SSW clipping 25.08 % to 0.992 % and 8x RMSE cut (s1.47);
- "+138.9 % unseen-station cliff" and "-85.4 %" from I8b (s1.33);
- OpenRocket "-55.2 % wind error at 500 m AGL" (s2.06; the size depends on site elevation);
- every SU figure (handoff §6).

## 3. Citations to verify before they go in a paper or a default

| ref | used for | status |
| --- | --- | --- |
| arXiv 2606.24593 (SBL regime collapse, Blackadar) | P-04 v2 part 2 | unverified. The Blackadar (1957) inertial oscillation and the Ri_c = 0.25 regime split are classical and can stand alone |
| arXiv 2602.15830v2 (fair ensemble exchangeability) | P-03 v2, P-05 v2 | unverified. The fair-CRPS principle itself is standard (Ferro 2014 style) |
| arXiv 2612.09302 (Monotone Bernstein calibration, Dec 2026) | P-06 | unverified, very recent. Bernstein-polynomial monotone quantile maps are older work. Treat P-06 as an idea, not as cited |
| Pohle, Zahn and Lerch 2026 (sup-t) | kit statistics | dropped from the plan, so no check needed |
| "ACP 2026" IAGOS humidity ram-heating bias (+25 K) | D24 RH exclusion | unverified and doubtful as worded: a 25 K error in a temperature reading would be enormous. The plan scores D24 on T, u, v only at 0-12 km anyway, so the decision holds without this source |
| Seidel et al. 2012 (bulk Richardson BLH from radiosondes) | IGRA-BLH | a known reference; check the exact settings (Ri_c, theta_v, surface excess) against the paper when writing s1.34 |
| Merceret (KSC wind persistence and error covariance) | DoL v2 R_eff | known author on launch-range wind statistics; find the exact report before freezing (c_h, c_m) |
| Waudby-Smith and Ramdas (betting confidence sequences) | e-process bound | published method; the 32-point mixture is the kit's own construction |
| Miles-Howard, KO-62, WGS-84 | several | classical, fine |

## 4. Seam guards: keep, adapt or drop

| guard | verdict |
| --- | --- |
| S1-A DI-Cal inside each regime | keep if s1.41 ships a regime gate; otherwise not needed |
| S1-B DI-Cal on log1p(dpd) | keep (s2.08) |
| S2 smooth ramp 1.5-2.5 km between the terrain head and the shear modes | keep if both s1.44 and s1.45 pass |
| S3-A smoothstep KHI gate | keep (s1.44) |
| S4-A anchor 18-34 km to the post-warp 18 km values | keep if s1.43 passes; check the existing 18 km splice in `tempest_arknet/api.py` first |
| S5-A damped 76-80 km extension | keep (s1.47); compare with the current tail above 76 km |
| S5-B SSW winters (fit years only) in the INT8 calibration set | keep; SSW winters 2009, 2013, 2018, 2019, 2021 are all at or before 2021 |
| S6-A per-component Huber QC | keep (s2.09) |
| S6-B DI-Cal then DoL | keep (s2.09) |

## 5. Things the ledger gets right and the plan relies on

- Do not score AK-only for the upper-air truth. Score raw and with averaging kernels plus obs error, because AK-only
  scoring can reward overdispersion.
- The 0sab height taper is kept and Gaspari-Cohn is dropped, which matches the repo (0sab PASS, 0sa FAIL).
- Never claim 99 % / 90 % at M = 100.
- Strict decimal bundle cap (75,000,000 bytes, not 75 MiB).
- `quantize_dynamic` drifts more than static MatMul / Gemm quantization. Test this; do not remove the existing path.
