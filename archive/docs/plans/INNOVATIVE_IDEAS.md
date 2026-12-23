# Innovative Ideas: the Gemini deep-research batch, digested and built on (2026-12-05, v2)

**Source.** A Gemini deep-research batch: 3 top-level notes and a 10-file handover zip (00–09). It holds about 60 distinct ideas, counting the sub-parts of the big "diamonds" and Gemini's own graveyards.

**What this file does with each idea:**
1. Strips it to its core: what it really is once the jargon is removed.
2. Checks it against what this repo has already built or tried.
3. Builds on it: a better or cheaper version, or a new use.
4. Says how it would be applied here, and what it is worth to Tempest.
5. Rates how innovative it is and how far it could reach beyond weather. §6 answers that question directly.

**Two scores per idea:**
- **Tempest value (T, 1–10):** how worth trying it is here.
- **Cross-industry reach (X, 1–10):** how much the core idea could change similar AI systems elsewhere, such as probabilistic generators, forecasters, digital twins and sensor-fusion models.

A high X needs both a real idea and a wide set of users. Rebranded textbook methods score low on novelty even when they are useful.

**Ignored as evidence:** the Elo scores, "tribunal" ratings, millisecond latency budgets and about 25 unchecked citations, most of them 2026 arXiv IDs. Nothing here should be cited until each source has been opened and checked.

---

## 0. Corrections found while digesting (v1 of this file was wrong on two points)

1. **RH already lives in a log saturation-deficit space with a point mass at 100 %.**
   - The global/rebuild generator learns humidity as `ln(T − Td + 1 K)` (`sample.dpd_from_rh` / `rh_from_dpd`, `rh_target = "dpd"`).
   - A negative depression is clipped to saturation, so the model already places an exact point mass at RH = 100 %. That is Gemini's "Betts–Romps log deficit + Tobit Dirac mass" in a simpler form.
   - Adding a CRPS on RH in per cent was tried (F-19) and gave no gain.
   - So v1's #1 pick ("RH saturation point mass", score 8) shrinks to one real gap. The training loss scores the *unclipped* coordinate. When the observation is saturated (dpd = 0), a member at −0.3 is penalised even though it maps to the same RH = 100 %. That is a mis-specified loss at the boundary. The fix is a *censored* CRPS on the dpd coordinate (§2.3).
2. **Directional sub-grid orography is already in the input store, just not used directionally.**
   - `anor` (the angle of the sub-grid orography) and `isor` (its anisotropy) are ERA5 statics; see `geo/statics.py` and `build_global.STATICS`.
   - They enter as absolute angles. Nothing relates them to the wind direction, which is exactly Gemini's GEM-101 insight.
   - This gives a free, download-free first test of the terrain idea (§2.4).

Also stale in the batch itself:
- **Antarctic and Hilo OOD blow-up:** the DI-gated climatology blend already fixed it.
- **RH fine-tuning wrecking u/v/T:** the adopted H5d recipe fine-tunes RH with u, v and T.
- **Schaake scrambling T–RH:** our Schaake is joint, with one real sounding per member for all variables.
- **The 100-member nominal:** already found and used.

---

## 1. The idea families at a glance

Gemini's ~60 ideas reduce to **9 families**. Everything else is a sub-part, a variant or filler.

| # | Family | Core idea, stripped | Gemini IDs | T | X |
|---|---|---|---|---:|---:|
| F1 | **Observation-operator training** | Model the *true* quantity no single sensor sees. Score it through a separate "how this sensor distorts truth" operator per data source. Throw the operators away at inference. | GEM-201, GEM-201H-RO+, Support #0–#5, era offsets, sonde bias, K hierarchy, volcanic mask | 6 | **9** |
| F2 | **Marginal-preserving latent dynamics** | Make a static generator produce time-coherent sequences by evolving its noise with a process whose stationary law *is* the noise prior, so no retraining and no drift. | DIA-605H+ (OU, Ω, CIR), X-201H 4D field, I2 | 7 | **8** |
| F3 | **Training-free conditioning and tail search on a frozen generator** | Treat the generator's noise as the only thing to search or reweight: assimilate a few live observations, or hunt for rare failure scenarios, with importance sampling. | DIA-605H+ latent IS, DIA-701, X-301H+ | 4 | **8** |
| F4 | **Symmetry-aware local context** | Encode a site's surroundings once in a rotation-equivariant form, then rotate it into each sample's flow direction for free. Falsify by rotating the context 180°. | GEM-101, GEM-101H, DIA-603 | 5 | **8** |
| F5 | **Safe fallback outside the training domain** | Measure how far the inputs are from training. Smoothly hand the *whole distribution* (not just the mean) back to a prior as the distance grows. | GEM-201 inference (Mahalanobis γ + EOF contraction), DIA-103 | 4 | 7 |
| F6 | **Structured outputs with physical bounds** | A causal order of outputs (dynamics → humidity), censored outputs with point masses, a frozen trunk + residual head. | DIA-301H, I1, analytic Tobit CRPS | 5 | 6 |
| F7 | **Skill-conditioned inputs ("quality knob")** | Train with deliberately degraded inputs indexed by a skill level, then run any upstream source at its measured skill. Down-weight near-duplicate sources. | X-601+ | 3 → 6 repaired | **8** |
| F8 | **Few-shot local adaptation** | Adapt a global model to one site from a handful of private records, keeping only sufficient statistics, with a coverage guarantee. | X-801H, IC-Tempest-NP | 6 | 7 |
| F9 | **Drift terms kept outside the nonlinear core** | Long-term trends (forcing, instruments) enter as sign-constrained linear terms so the network cannot fingerprint dates. | GEM-201 rank-2 GHG/EESC, X-501 | 5 | 6 |
| — | Domain add-ons | RO Abel operator, MERRA-2 local mode, AMDAR tomography, turbulence spectra, Π-groups, tensor-train core, MS-SWK score | various | 2–5 | 3–6 |

---

## 2. Deep dives on each family

### F1 Observation-operator training ("learn the truth no sensor sees") T 6 · X 9

**What it is.** Today we train on ERA5, which is a 31 km grid box: smooth, and biased in the boundary layer and stratosphere. We then fine-tune on balloons: point values with instrument bias aloft. Each fine-tune is a tug-of-war; see T59a/c and the strat_v1 seam.

F1 changes the target. The generator outputs the *point-scale true column*. Each source gets a small differentiable operator that maps truth to "what this source would report":
- **ERA5 operator:** smooth the members and shrink their spread.
- **Sonde operator:** add a bias that grows with height and sun, plus noise.
- **RO operator:** a limb average.

Each loss is computed after its operator. The operators are discarded at inference.

**Where it is right.** This is the standard data-assimilation "H operator", turned into a *training* principle for a generative model. It explains several of our results in one frame:
- ERA5-trained models are too smooth at 0-1 km.
- Balloon fine-tunes drag the free-troposphere T.
- The departure bank works (it is a hand-built inverse operator).

**Where it is weak.**
- **Identifiability is not free.** A smoothing operator and a generator that is itself too smooth can trade off. A sonde bias and a true warm layer can trade off too. The batch's own fix is the right one: *structural zeros and anchors*. That means sonde bias ≡ 0 below 2 km, RO bias ≡ 0, and an era offset ≡ 0 after 2006. Without at least one anchored source the problem has a gauge freedom.
- The full version (4–6 sources, 0–80 km, RO Abel integrals) is a research programme, not an experiment.

**Building on it (our version):**
1. **Synthetic twin first** (CPU, 1–2 h, no data). Make a known truth, an ERA5-like source (smoothed truth) and a sonde-like source (truth + solar bias aloft + noise).
   - Show that naive joint training is biased.
   - Show that two tiny operators (one smoothing scalar per height band, and one bias spline ≥ 3.5 km × solar elevation) recover truth and bias.
   - This is the go/no-go gate for everything below.
2. **Minimal real version, inside the existing fine-tune** (opt-in, small code). The balloon fine-tune already mixes ERA5 rows and balloon rows. Add two training-only pieces:
   - an `era5_operator` that applies a learnable vertical smoothing and spread-shrink to the *samples* before CRPS on ERA5 rows;
   - a `sonde_bias` parameter vector (heights ≥ 3.5 km × day/night), added to samples before CRPS on balloon rows, with a structural zero below 2 km.

   Distillation to T46c then becomes unnecessary in principle. That is the test: **gate = T59p's 0-1 km gains without distillation, and no T 5-12 km drift.**
3. **A diagnostic that decides whether the sonde operator is worth it** (CPU, 20 min): the DEV T residual (model − sonde) at 5–18 km, split into day and night launches. If there is no day/night split, drop the sonde operator and keep only the ERA5 one.
4. **RO comes later**, and first as *evaluation truth* for 8–40 km (DATA_TO_GET D7). That is the cheapest use of the one anchor source that is bias-free by construction.

**Sub-ideas, each rated:**

| Sub-idea | T | X | Note |
|---|---:|---:|---|
| ERA5 smoothing/shrink operator on training rows | 6 | 8 | The most transferable piece: train on "blurred" data without learning the blur. |
| Sonde bias spline, zero below 2 km, solar term | 6 | 6 | Real physics; diagnose first. |
| Synthetic-twin identifiability gate | 7 | 8 | Cheap, and the right habit for any latent-truth model (DA people call it an OSSE). |
| GNSS-RO Abel operator as a training support | 3 | 4 | A big build; evaluation use first. |
| RO as 8–40 km evaluation truth | 5 | 3 | Needs a download OK (D7). |
| Era offsets (TOVS / AMSU) | 2 | 6 | Not needed while we train ≥ 1991, but the pattern ("instrument-era offsets anchored to the modern era") is general. |
| Volcanic training mask for the trend fit | 3 | 3 | Pinatubo is inside our 1991+ window; a cheap check of the slope fit with and without it. |
| Monotone scale hierarchy K31 ⪯ K300 ⪯ I | 2 | 5 | Elegant, but only matters with ≥ 3 sources. |
| MERRA-2 as Support #0; GNSS-ZTD, ASCAT, CYGNSS | 2 | 3 | Ingest-heavy; off our gaps. |

**Cross-industry reach (X 9), and why it is the most important idea in the batch.** Almost every applied ML system trains on *proxies* of the truth: blurred, biased, or censored by the instrument. A model trained straight on them learns the instrument, not the world. F1 is a general recipe: one latent truth, one cheap operator per data source, proper scores in each source's own space, and anchors for identifiability. It applies to:
- **Medical imaging and diagnostics:** the same tissue seen by scanners of different makes and resolutions; lab assays with known biases; label noise from different annotators, of which Dawid–Skene is the discrete ancestor.
- **Remote sensing:** satellite pixels vs ground stations; crop yield from coarse imagery vs field plots.
- **Autonomous systems:** lidar, radar and camera, each with its own blur and bias, fused into one learned world state.
- **Epidemiology:** reported cases = an under-reporting and delay operator on true infections.
- **Energy and industry:** smart-meter vs SCADA vs billing data; digital twins trained on several sensor generations.
- **Finance:** one latent price observed through venues with different latency and microstructure noise.

The parts are known: measurement-error models, DA observation operators, proper scores. The *combination*, a generative model trained by proper scores through discardable per-source operators with structural anchors, is where the innovation lies, and it travels.

### F2 Marginal-preserving latent dynamics ("make any static generator move in time") T 7 · X 8

**What it is.** Our generator draws one independent profile per call. Ask it for hour 0, 1, 2… and you get unrelated profiles: lag-1 correlation 0.81 against the observed 0.96 (23.T3 MISS).

The fix is to evolve the *noise* instead of redrawing it: ε_{t+Δ} = ρ ε_t + √(1−ρ²) η. Every ε_t is still exactly N(0, I), so every single-time forecast keeps its calibration, while consecutive draws become correlated. ρ = exp(−Δt/τ) can depend on the regime.

**Our generator has three random inputs** (`model.forward`):
- **ε**, Gaussian: AR(1) as above.
- **χ**, chi-square, the Student-t tail divisor: this is where Gemini's Poisson-Gamma CIR step is *exactly* the right tool. It is a Markov chain whose stationary law is the same chi-square, so the heavy tails persist realistically in time instead of flickering. Audit S2-009 noted that the existing chain freezes χ across steps.
- **ξ**, the T3 head's internal draw (`model.py:333`, marked as a shortcut with no override): it needs an override before any temporal mode can work with a T3 model.

**Where Gemini over-builds.** The skew-symmetric Ω ("non-reversible circulation for diurnal asymmetry") assumes the noise dimensions carry a diurnal phase. Nothing shows that, and the diurnal cycle already comes in through the conditioning (solar hour). Drop it. The same goes for the "Brenier gauge fixer".

**Building on it:**
1. **Per-dimension τ fitted to data.** Fit τ_k on ≤ 2021 consecutive-sounding pairs (00/12 Z) by matching the lag correlation of the output. Large-scale noise dims will want long τ and small-scale ones short τ. That is GRAM's CorrMonte split, but learned.
2. **Couple to H9.** H9 (CorrMonte lag tests) already gives us the gate: the lag-difference CRPS at 6 and 12 h. The same benchmark scores this.
3. **A product feature it unlocks: the launch-window probability.** "What is the chance that winds stay under the limit for a whole 3-hour window?" needs time-coherent members. Independent draws overstate the chance that *some* hour fails. This is a real customer question, and today we answer it wrongly.

**How to apply.** Add `sample(..., noise_state=…)`, which returns and accepts (ε, χ, ξ). It is opt-in, and the default stays bit-for-bit. Test that the marginals match the default to within Monte-Carlo error and that lag-1 rises.

| Sub-idea | T | X | Note |
|---|---:|---:|---|
| AR(1)/OU on ε, τ per dimension | 7 | 8 | Cheap, exact, high value. |
| Exact Gamma/CIR chain for the χ tail block | 5 | 7 | Keeps heavy tails persistent; general for heavy-tailed scenario generators. |
| Non-reversible Ω, synoptic-tendency Ω, Brenier fixer | 1 | 3 | Over-built. |
| 4D advected space–time latent field (X-201H) | 3 | 6 | The spatial cousin: correlated noise along a trajectory. Do the time version first. |

**Cross-industry reach (X 8).** Many teams have a good *static* conditional generator and need sequences:
- **Finance:** scenario paths for risk.
- **Energy:** load and wind/solar power paths for grid planning.
- **Insurance:** catastrophe event sequences.
- **Healthcare:** synthetic patient trajectories.
- **Video and robotics:** temporal consistency.

The usual answer is to retrain a sequence model. Evolving the latent with a process whose stationary law equals the prior is retraining-free, provably keeps every marginal, and needs only one fitted time scale per latent dimension. The CIR/Gamma trick extends it to heavy-tailed priors, which most risk applications need. The pieces are known (OU processes, latent interpolation); packaging them as a calibration-preserving upgrade for any noise-driven generator is under-used and broadly valuable.

### F3 Training-free conditioning and tail search on a frozen generator T 4 · X 8

**What it is.** Two uses of the same trick. With a frozen generator G(c, ε), everything uncertain lives in ε, so you can work on ε directly:
- **(a) Live observation assimilation (DIA-605H+ IS):** a launch site has 1–5 fresh observations, such as a tower wind, a METAR or a pilot report. Reweight or resample ε so the members agree with them. The batch's two-stage design is careful:
  - a scout fit of a proposal;
  - fresh draws from a defensive mixture, so the weights stay bounded;
  - a Student-t observation likelihood, so one bad observation can't dominate.
- **(b) Rare-event search (X-301H+):** given a user's failure function F(profile), for example a structural load or a trajectory miss, search ε for the most likely failure atmosphere. Then estimate P(failure) by importance sampling around it (cross-entropy method + defensive mixture).

**Where it is right.** Both need zero training. Our generator is cheap to evaluate, so thousands of evaluations are fine.

**The honest limit.**
- (b) can report P = 10⁻⁵, but our tails are only *verified* to 1–99 %. Beyond that it reports the model's imagination with false precision.
- Any shipped version must print "beyond verified range" whenever the failure region lies outside the quantiles we have checked. That is the innovation we would add: rare-event estimates with a stated verified range.

**Building on it:**
- For (a), the simplest strong version is *output-space* conditioning, which we already have (copula conditioning). Latent IS wins only when the observations are non-Gaussian or nonlinear in the output, such as a wind *speed* or an "RH ≥ 95 %" observation. A good first test: condition on one 0–300 m tower wind at DEV sites and score the 300 m–1.5 km members. That is "does one low observation improve the column above it?" If it doesn't, stop.
- For (b), build it after the final model, as a tool next to the flight-sim trial (the user's trajectory code supplies F).

| Sub-idea | T | X | Note |
|---|---:|---:|---|
| Latent IS for 1–5 live observations | 4 | 7 | Useful when observations are nonlinear; test on one tower wind first. |
| Rare-event CEM + defensive IS, most-likely failure atmosphere | 4 | 8 | Valuable to aerospace users; needs a verified-range guard. |
| Naive 3-step ETKS-IS (DIA-701) | 1 | 2 | Superseded. |

**Cross-industry reach (X 8).** "Search the latent space of a frozen generator for what breaks my system" is the core of:
- scenario-based safety testing for autonomous vehicles;
- stress testing in banking;
- reliability engineering;
- red-teaming generative models.

"Condition a frozen generator on a few observations without retraining" is the core of inverse problems in imaging and geophysics. Neither is new in isolation. The general contribution would be the *guardrail*: refusing to report probabilities beyond the generator's verified tail range. That is exactly what these fields get wrong when they trust learned generators.

### F4 Symmetry-aware local context ("rotate the terrain into the wind") T 5 · X 8

**What it is.** Terrain effects on low-level wind depend on the angle between the terrain and the flow. A ridge across the wind makes a wake; along the wind it makes a channel. Isotropic terrain statistics (height, roughness, slope) can't express this, and our two terrain tries were isotropic: L3-5 statics FAIL, and the H1a–c elevation-offset heads were NULL.

Gemini's idea:
- Encode a 30 km patch of 30 m terrain *once per site* as circular harmonics.
- Rotating the patch into any wind direction is then a phase multiply per harmonic, essentially free per member.
- **The falsification gate:** rotate the terrain 180° at test time. If skill does not drop, the model is not using the directional terrain, so kill the idea.

**What we already have (§0).** ERA5's `anor` and `isor` describe the sub-grid orography's orientation and anisotropy, which is a coarse version of exactly this. They are in the store as absolute angles and are never combined with the wind direction.

**Building on it (cheapest first):**
1. **Zero-download test.** Add the inputs isor·sdor·cos 2(anor − θ_wind) and isor·sdor·sin 2(anor − θ_wind), where θ_wind is the conditioning wind direction (the ERA5/forecast 850 hPa or 1.5 km wind; it is an input, so this is legal).
   - Use 2θ because a ridge has no front and back at m = 2.
   - Train on a frozen trunk with a *non-zero-init* head, which is the H1b lesson: zero-init heads on frozen trunks never moved.
   - Gate: u/v 0-1 km CRPS at DEV sites, plus the 180° test, which for m = 2 is a 90° rotation of anor.
2. **If (1) shows any directional signal,** download 30 m DEM patches for about 250 stations (small; needs an OK) and do Gemini's m = 1–4 harmonic version. m = 1 captures upslope/downslope and coast side, which anor can't.
3. **Coastline direction.** Rotate the land/sea mask the same way: onshore vs offshore flow drives the sea breeze and moisture. It reuses the same code and has real value for RH 0-1 km, our top remaining gap.

| Sub-idea | T | X | Note |
|---|---:|---:|---|
| anor/isor rotated into the wind frame (no download) | 6 | — | The cheapest real test of F4. |
| 30 m DEM circular-harmonic site tensor | 5 | 8 | Only if the above shows signal. |
| 180° rotation falsification gate | 7 | **9** | A general test for any model claiming to use geometry. |
| Coast/land-cover in the wind frame | 5 | 7 | Sea breeze; RH. |
| 10k-ASOS pretraining | 2 | 4 | Surface only, not 0.3–1.5 km. |
| Wind-rose debiasing, Bessel damping, 3 stochastic BL modes | 2 | 3 | Details; decide after the test. |
| Straight-ray horizon tracing (DIA-603) | 1 | 3 | Subsumed. |

**Cross-industry reach (X 8).** "Compile the local geometry once, rotate it into each sample's driving direction, and test by rotating the context" applies wherever a field interacts with fixed surroundings:
- wind-farm siting and wake losses;
- wildfire spread (terrain × wind);
- pollutant and plume dispersion;
- urban microclimate and pedestrian wind;
- coastal currents;
- radio and acoustic propagation;
- drone and air-taxi routing.

Steerable/equivariant networks are known. The new part is the *systems split*: an expensive equivariant encode once per site, then a cheap rotation per sample, for million-member ensembles on a CPU. The **counterfactual-rotation falsification test** generalises further still. Any model claiming to use a structured input should be shown to *lose* skill when that input is symmetry-transformed. That is a cheap, rigorous causal check, missing from most applied ML papers.

### F5 Safe fallback outside the training domain T 4 · X 7

**What it is.**
- Compute a distance from the input conditions to the training cloud. Gemini uses a regularised Mahalanobis distance on *stationary* features only, so that the year or forcing doesn't count as "novel".
- Inside the 99th percentile, change nothing.
- Beyond it, blend the model smoothly toward a prior. The key detail is that the blend *preserves variance*: γ·model + √(1−γ²)·prior-anomaly, so the ensemble doesn't collapse to a narrow mean in exactly the cases where we know least.

**What we already have.** A DI-gated blend toward the 2° climatology was kept; it fixed the Antarctic 0-1 km case. H7 (an epistemic flag from seed spread) failed. So F5 here is a possible *refinement* of the gate (Mahalanobis on stationary features vs DI), not a fix for an open problem.

**Building on it.** Check whether our blend is variance-preserving. A plain linear blend of two ensembles *by member mixing* preserves spread; averaging members does not. If it averages, that is a small real fix. Otherwise park F5.

**Cross-industry reach (X 7).** Every deployed predictive model meets inputs it never saw. The usual answers are to flag them (not useful to the user) or to shrink toward the mean, which is overconfident. "Hand the whole distribution back to a prior, smoothly, with spread preserved, using a distance that ignores known drift features" is a clean, general safety pattern for:
- credit scoring;
- clinical risk;
- demand forecasting;
- industrial monitoring.

Known ingredients; under-used combination.

### F6 Structured outputs with physical bounds T 5 · X 6

**What it is.**
- Generate the dynamics (u, v, T) first.
- Generate humidity *given* them, through a physically shaped coordinate with an exact point mass at saturation.
- Train with a censored score, so members past the boundary are not penalised.
- Optionally, use a frozen trunk + residual head so the humidity work can't harm the winds.

**What we already have (§0).** The dpd coordinate with the saturation clip. F-19 (an RH-percent CRPS) gave no gain.

**What remains, and is worth doing:**
1. **Censored CRPS on the dpd coordinate** (opt-in loss flag; a few lines in `train.py`). Where the observation is saturated, compute CRPS on max(sample, 0), so members below 0 (all "RH 100 %") cost nothing. Where it isn't saturated, nothing changes. The analytic censored-CRPS form exists; the batch's "analytic Tobit CRPS" points at the same thing.
2. **Diagnostic first** (CPU, 15 min): on DEV 0-1 / 1-5 km, compare the share of observations at RH ≥ 99.5 % with the share of members at 100 %. If they already match, item 1 is low value.
3. **IGRA RH quality aloft.** Old humidity sensors are unreliable in the cold upper troposphere. Our "model beats clim at 12–18 km RH" may partly score sensor artefacts. Add a caveat now; split by era or sensor where the metadata allows.

**Dropped:**
- "I1 upstream Schaake (u, v, T only)": a wrong premise, since our Schaake is joint with real templates.
- The latent-noise Schaake for RH.
- A full Betts–Romps mixing-line prior: dpd already captures most of it.

| Sub-idea | T | X | Note |
|---|---:|---:|---|
| Censored CRPS on the dpd coordinate | 6 | 6 | A real loss mis-specification; small fix. |
| Saturation-frequency diagnostic | 6 | — | Decides the above. |
| IGRA RH > 10 km quality caveat | 6 | — | Scoring hygiene. |
| Joint (T, RH) energy score | 3 | 5 | Coupling is already carried by joint Schaake. |
| Frozen trunk + RH head | 3 | 5 | Frozen heads did not train here (H1b). |
| I1 upstream Schaake; latent-noise Schaake | 1 | 2 | Wrong premise. |

**Cross-industry reach (X 6).** Bounded variables with mass at the bound are everywhere:
- zero rainfall;
- zero insurance claims;
- stock-outs (demand censored at inventory);
- saturated sensors;
- 0 % / 100 % cloud cover;
- capacity-capped power output.

Censored and hurdle distributions are textbook. Training an *ensemble generator* with a censored proper score in a physically shaped coordinate is less common, and it is a small general lesson.

### F7 Skill-conditioned inputs ("quality knob"), repaired T 3 → 6 · X 8

**What Gemini proposed.** At training time, feed the model conditioning fields degraded to a known "skill" h ∈ [0, 1] per scale band (h = 0 is pure climatology, h = 1 a perfect forecast). At inference, plug in *any* future forecast model at its skill.

**The bug.** Gemini estimates a new model's skill from *unlabelled* forecasts as Var(forecast)/Var(climatology). That measures sharpness, not skill: a sharp but wrong model gets h ≈ 1. Skill needs verification against truth.

**Repaired version (worth having):**
- Estimate h per band from a *small labelled* sample (a few weeks of the new model vs ERA5 or balloons): h = squared correlation.
- Train once with the degradation knob, and our Mode F works with any NWP or AI forecast, at any lead time, without retraining.
- It also explains *why* Mode F spread must follow lead time: lead is just a decline in h.
- The clone-deweighting part (down-weight forecasts that are near-copies of each other before combining them) is sound and matters as soon as we fuse ≥ 2 forecast sources.

**How to apply.** Mode F already trains with lead-dependent inputs. A pilot: replace the lead index with a band-wise h estimated from verification. Gate: same skill at seen leads, better transfer to an unseen model or lead.

**Cross-industry reach (X 8).** Any downstream model that consumes upstream predictions suffers when the upstream changes:
- a new sensor generation;
- a vendor's new forecast;
- an LLM-extracted feature whose quality shifts.

"Train with a calibrated input-quality knob, then measure each new upstream's quality on a small labelled set" decouples the two and is broadly reusable. Independence-weighting of near-duplicate sources is known in climate multi-model work; it is still rarely applied in ML ensembles.

### F8 Few-shot local adaptation T 6 · X 7

**What it is.** A customer has 30–50 of their own soundings at a private pad. Update the global model's mean and spread at that site with a conjugate Bayesian update that keeps only sums and sums of squares: about 2 KB, no raw data kept, air-gap friendly. Optionally, wrap it in a conformal interval with a coverage guarantee.

**What we already have.** E3/E4: mixing in the station's *own* balloon climatology works. E6: borrowing a *neighbour's* does not. The context-FiLM encoder (IC-Tempest-NP's ancestor) was cut in Loop-3. So F8's analytic route is the natural next step, and IC-Tempest-NP is its heavier backup.

**Building on it.** Test on DEV stations as if only 30 or 50 ≤ 2021 soundings existed (random subsets, several draws). Compare with E3 using the full record and with no adaptation. The curve "skill vs number of private soundings" is itself a sales-relevant result: "bring 40 soundings and gain X % at 0-1 km".

**Cross-industry reach (X 7).** "A global model, a local customer, little and private data" is the standard deployment problem in:
- hospitals;
- factories (one machine's history);
- retail stores;
- edge devices.

Sufficient-statistic conjugate updates + conformal coverage is a simple, auditable, privacy-friendly answer. Known methods, high practical reach.

### F9 Drift terms kept outside the nonlinear core T 5 · X 6

**What it is.** Long-term change (greenhouse warming, stratospheric ozone loss and recovery through the halogen load EESC, instrument eras) enters only as linear, sign-constrained terms added after the network. So the network can't use "what year is it" to memorise weather.

**What we already have.** The slope head learns a linear year trend per place, season and height; a scalar global-temperature input failed (P3-5).

**What is new.** EESC has a turning point (~2000) that a linear year can't fit. It matches the known T 12–18 km drift kink (IL-67). It is a tiny public table (needs an OK) and one `linear_features` run.

**Cross-industry reach (X 6).** Non-stationarity is everywhere: inflation in prices, sensor ageing, population growth. "Known drivers as constrained linear terms outside the flexible core" is a sound, general anti-overfitting pattern. It is not new, but often ignored by deep-learning practice.

### Domain add-ons and the rest

| Idea | T | X | Digest |
|---|---:|---:|---|
| S2S indices (OMI RMM1/2 + 100 hPa v'T' wave-1/2, lag 5 d) as linear features | 5 | 3 | Data is local (OMI); T43a/b daily inputs left winds flat, so expect small. Gate ≥ 1 % over 5 seeds. |
| Local MERRA-2 72-level harmonic climatology (50–80 km) | 4 | 3 | The 50–80 km slice with tides is a real gap; the 55–65 TB plan is not realistic here. |
| Ri/N²-conditioned turbulence spectra replacing Dryden (RiWave-4D, Y-101+) | 4 | 6 | Matters for flight-sim; no local truth. Outside weather, *conditioned, non-Gaussian turbulence* matters for wind-turbine fatigue loads (X 6). |
| Multi-scale increment energy score (MS-SWK) | 4 | 6 | Close to our P-2 step loss and variogram work. As a general *structure-aware proper score* for any generated sequence or field it travels (X 6). |
| Buckingham-Π dimensionless transfer from HRRR | 2 | 6 | Weak for us (HRRR PBL bias, 1/N² singularity). The general principle, features built from dimensionless groups so a model transfers across scales, is valuable in engineering ML (X 6). |
| Tensor-train hypernetwork distilled core (Y-401+) | 2 | 5 | Speed is not our bottleneck. Hypernetwork + low-rank weights for edge deployment is known. |
| AMDAR/Mode-S aircraft profiles | 4 | 3 | Already planned as truth (L1); training support later. |
| In-context station encoder (IC-Tempest-NP) | 4 | 6 | Backup to F8; neural-process style. |
| 45–80 km tidal density (X-701H) | 3 | 2 | Re-entry add-on. |
| Unified "Tempest-U" 32-D latent rebuild | 1 | 3 | A rewrite that contradicts our record (architecture changes stay in noise). |
| Vertical HyperINR / B-spline operator (GEM-303) | 1 | 2 | Rebranded smooth basis. |
| Mode-F 15-parcel back-trajectory history | 1 | 3 | Gemini killed its own Lagrangian version. |
| GNSS-ZTD, ASCAT, CYGNSS supports | 2 | 3 | Off our gaps. |
| Elo ladders, tribunal scores, latency to the ms, "unbeatable for 10 years" | — | — | Theatre. |

**Gemini's graveyard: agreement check.** We agree with every kill except one partial (DIA-602), listed first:
- **DIA-602 AMDAR: partial disagreement.** Aircraft profiles as *truth* are worth having.
- DIA-102 S2S-JEPA: the 4-index version survives above.
- DIA-601 standalone RO: RO as evaluation truth survives.
- DIA-701; DIA-103 (28 MB OOD table); DIA-603; DIA-604; DIA-606.
- DIA-401 Sinkhorn copula: parametric copulas W2, 22.V5 and X1 failed here.
- DIA-101 steady Ekman.
- DIA-202/203/303/402/403/501/502/503.
- GEM-301 cloud condensate (unobserved); GEM-203; GEM-102; GEM-202 (ballistic loss tied, T18).
- P1, P3, P5, INN-201/303/304.
- X-402, X-501, Y-202, X-401, X-502, X-702, Y-302, X-302 and Y-301. Their kill reasons are physically sound.

---

## 3. What to try, in order (Tempest value)

| Order | Item | Family | Cost | Gate |
|---:|---|---|---|---|
| 1 | Saturation-frequency diagnostic + IGRA RH-aloft caveat | F6 | CPU 30 min | Decides item 4 |
| 2 | Day/night sonde T residual 5–18 km | F1 | CPU 20 min | Decides the sonde operator |
| 3 | Synthetic-twin identifiability test | F1 | CPU/GPU 1–2 h | Go/no-go for item 7 |
| 4 | Censored CRPS on the dpd coordinate (opt-in loss) | F6 | GPU 1 run | RH 0-5 km CRPS beyond seed scatter, u/v/T unchanged |
| 5 | anor/isor in the wind frame + 90° rotation test (no download) | F4 | GPU 1 run | u/v 0-1 km gain *and* loss under rotation |
| 6 | Latent AR(1) on ε (+ CIR on χ; ξ override) for time coherence | F2 | CPU + small code | lag-1 at MAF/HDX, H9 lag-difference CRPS, marginals unchanged |
| 7 | Minimal ERA5-operator (+ sonde bias) fine-tune without distillation | F1 | GPU 1–2 runs | T59p 0-1 km gains without distillation |
| 8 | Few-sounding conjugate adaptation curve | F8 | CPU 2 h | Skill vs N soundings |
| 9 | S2S indices; EESC linear feature (tiny download, needs OK) | –/F9 | GPU 1 run each | ≥ 1 % over seeds |
| 10 | Skill-conditioned Mode F pilot | F7 | GPU | Transfer to an unseen lead or model |
| later | DEM harmonics (if 5 passes); RO evaluation truth; latent-IS tower test; rare-event tool with a verified-range guard | F4/F1/F3 | downloads / product | — |

Every new option is opt-in; the defaults stay bit-for-bit; each needs a test. Nothing replaces the adopted recipe until it passes the usual DEV gates (≥ 2 seeds, no cell worse than the seed scatter).

---

## 4. Per-idea scorecard (all ideas, one line each)

| Idea | Family | T | X |
|---|---|---:|---:|
| ERA5 smoothing/shrink operator (training-only) | F1 | 6 | 8 |
| Sonde bias spline with structural zero | F1 | 6 | 6 |
| Synthetic-twin identifiability gate | F1 | 7 | 8 |
| GNSS-RO training support (Abel) | F1 | 3 | 4 |
| RO as evaluation truth 8–40 km | F1 | 5 | 3 |
| Era offsets | F1 | 2 | 6 |
| Volcanic mask | F1 | 3 | 3 |
| Monotone scale hierarchy | F1 | 2 | 5 |
| MERRA-2 / ZTD / ASCAT / CYGNSS supports | F1 | 2 | 3 |
| Latent AR(1)/OU, τ per dimension | F2 | 7 | 8 |
| CIR/Gamma chain for the t-tail block | F2 | 5 | 7 |
| Non-reversible Ω / tendency Ω / Brenier fixer | F2 | 1 | 3 |
| 4D advected latent field | F2 | 3 | 6 |
| Latent IS for live observations | F3 | 4 | 7 |
| Rare-event CEM-IS + verified-range guard | F3 | 4 | 8 |
| Naive ETKS-IS (DIA-701) | F3 | 1 | 2 |
| anor/isor in the wind frame | F4 | 6 | — |
| 30 m DEM harmonic site tensor | F4 | 5 | 8 |
| Rotation falsification gate | F4 | 7 | 9 |
| Coast/land cover in the wind frame | F4 | 5 | 7 |
| 10k-ASOS pretraining | F4 | 2 | 4 |
| Wind-rose debias, Bessel damping, BL modes | F4 | 2 | 3 |
| Ray-traced horizons | F4 | 1 | 3 |
| Mahalanobis gate + variance-preserving fallback | F5 | 4 | 7 |
| GPD OOD table (DIA-103) | F5 | 1 | 2 |
| Censored CRPS on dpd | F6 | 6 | 6 |
| Saturation diagnostic / RH-aloft caveat | F6 | 6 | — |
| Joint (T, RH) energy score | F6 | 3 | 5 |
| Frozen trunk + RH head | F6 | 3 | 5 |
| I1 upstream Schaake; latent-noise Schaake | F6 | 1 | 2 |
| Skill-conditioned inputs (repaired) | F7 | 6 | 8 |
| Unlabelled variance-ratio skill estimate (as proposed) | F7 | 1 | 1 |
| Clone-deweighted multi-source fusion | F7 | 4 | 7 |
| Conjugate few-shot adaptation + conformal | F8 | 6 | 7 |
| In-context station encoder | F8 | 4 | 6 |
| EESC / rank-2 forcing terms outside the core | F9 | 5 | 6 |
| S2S indices | — | 5 | 3 |
| Local MERRA-2 mode | — | 4 | 3 |
| Conditioned turbulence spectra | — | 4 | 6 |
| Multi-scale increment energy score | — | 4 | 6 |
| Buckingham-Π transfer | — | 2 | 6 |
| Tensor-train hyper-core | — | 2 | 5 |
| AMDAR truth / tomography | — | 4 | 3 |
| Tidal density 45–80 km | — | 3 | 2 |
| Tempest-U rebuild | — | 1 | 3 |
| HyperINR / B-spline operator | — | 1 | 2 |
| Back-trajectory history | — | 1 | 3 |

---

## 5. Lessons from the batch itself

1. **Gemini's best contributions are its tests, not its architectures.** The synthetic twin, the 180° rotation and "≥ 1 % over 5 seeds" are worth adopting as habits.
2. **Its biggest error pattern** was proposing fixes for problems our record had already closed (OOD blow-up, RH-trunk damage, Schaake coupling, the miss nominal), because it reasoned from summaries. Always check the repo before building.
3. **The ideas that survive digestion** all share one property: they change *what the model is trained against or how its randomness is used* (F1, F2, F3, F4, F7), not the network. That matches our own Law 1: architecture tweaks stay inside the seed noise.

## 6. Answer: the most innovative ideas with the widest impact beyond weather

Ranked by how much the core idea could change similar AI systems in other industries (novelty × breadth):

1. **Observation-operator training of generative models (F1).** "Model the truth, score each data source through its own discardable distortion operator, anchor at least one source, and check identifiability on a synthetic twin first."
   - Nearly every industry trains on proxies of the truth, and models silently learn the instruments.
   - This is the most general and most important idea in the batch.
   - Reaches: medical imaging and labs, remote sensing, autonomous-vehicle sensor fusion, epidemiology, energy metering, finance.
2. **Counterfactual symmetry falsification + compile-once / rotate-per-sample context (F4).**
   - The rotation test is a cheap, rigorous causal check that any model claiming to use geometry or context should pass.
   - The compile/rotate split makes geometry-aware ensembles nearly free.
   - Reaches: wind energy, wildfire, dispersion, urban climate, telecoms, drone routing.
3. **Marginal-preserving latent dynamics for static generators (F2).** It turns any calibrated one-shot generator into a calibrated sequence generator without retraining, and keeps heavy tails persistent via the Gamma/CIR chain.
   - Reaches: financial scenarios, grid planning, insurance catastrophe sets, synthetic patient trajectories, video consistency.
4. **Skill-conditioned inputs with labelled skill estimation (F7, repaired).** Downstream models stop breaking when the upstream source changes: train with a quality knob, measure each new source on a small labelled set, and down-weight near-duplicate sources.
   - Reaches: any ML pipeline fed by other models or changing sensors, including LLM-extracted features.
5. **Latent-space rare-event search with a verified-range guardrail (F3).** Stress testing of learned generators is spreading in AV safety, banking and reliability. The missing piece in those fields is exactly the guardrail: refusing to quote probabilities beyond the tail range that was verified.
6. **Variance-preserving fallback outside the training domain (F5)** and **private few-shot conjugate adaptation (F8).** Known ingredients, but simple, auditable safety and deployment patterns that most deployed models lack.
   - Reaches: credit and clinical risk; hospitals and factories with private local data.

Honest caveat: none of these is new from first principles. Each recombines established tools (data-assimilation operators, OU processes, importance sampling, equivariant networks, conjugate updates). Their innovation is the recombination and the *testable recipe*, and that is what would carry to other fields.
