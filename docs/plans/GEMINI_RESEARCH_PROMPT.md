# Research task: find the experiments that let Tempest beat Earth-GRAM everywhere

You have the full `gemini-research` branch of the Tempest repository. Before anything else, read these files in this order:
1. `RESEARCH_BRIEF.md`: the measured state. It gives the scoreboard against Earth-GRAM 2024b, the ranked weaknesses with numbers, the believed causes, the data on hand and the hard constraints.
2. `TRIED.md`: ideas already tried, with their outcomes. Do not re-propose these unless you name the specific new twist and why it would change the outcome.
3. `ROADMAP.md` and `GEMINI.md`: the stages, and the choices already checked and made on purpose.
4. The code that the ideas touch:
   - `tempest/generator/model.py`, `train.py`, `s25_losses.py`, `sample.py`;
   - `tempest/generator/build_global.py`;
   - `scripts/global/build_balloon_ft.py`;
   - `tempest/forecast/modeF_global.py`;
   - `tempest/scoring/`.

   Ground every proposal in how the code actually works, and name the functions and config keys it would change.

## The goal

**Tempest 2** is a learned global atmosphere generator. It gives ensembles of u, v, T and RH profiles from 0 to 18 km now, and from 0 to 80 km later, at any place and time. It must:
- **(a)** beat NASA Earth-GRAM (2024b is measured; the 2026 upgrades are credited at NASA's published value) on every scored cell;
- **(b)** match or beat each Earth-GRAM feature: correlated trajectory draws, hour-to-hour pairs, 18-80 km, the boundary layer, and the others listed in the brief;
- **(c)** beat a station's own sounding climatology near the ground.

It is already ahead on most cells. What is left is the hard part. Your job is to find the ideas, from the research literature and from your own reasoning, that remove the remaining weaknesses.

## What we need from you

### Part 1: wide literature search (do this properly, it is the main value you add)

We cannot search the literature the way you can. Search widely and deeply: arXiv (physics.ao-ph, cs.LG, stat.ML, stat.ME), JAMES, QJRMS, MWR, GMD, AMT, BAMS, Weather and Forecasting, NeurIPS/ICML/ICLR climate and science workshops, and ECMWF, NASA, NOAA, DWD, Met Office and UK/US lab technical memos and reports. Include 2023-2026 work and older foundational papers. For each weakness below, find **at least 5 relevant papers or methods**, and more if they exist. Prefer work that has a measured result on a problem shaped like ours: a probabilistic generator trained with proper scores, sparse in-situ observations combined with gridded reanalysis, or vertical profiles.

Cover at least these threads, and follow any others you find useful:

1. **Learning from sparse, noisy, biased point observations together with dense, smooth reanalysis.** This is our weakness #1 and #3. Look at:
   - observation-space losses, and losses defined on "where the obs exist" masks;
   - multi-fidelity learning and learned observation operators;
   - representativeness-error models;
   - bias-aware or partial-pooling fine-tuning;
   - domain adaptation and continual learning without forgetting (distillation, EWC, LoRA/adapters, rehearsal);
   - how ML weather models (GraphCast, GenCast, AIFS, FGN, NeuralGCM, Aardvark, FuXi, Stormer, ArchesWeather, AIFS-CRPS) and observation-trained models (end-to-end obs-to-forecast, e.g. Aardvark Weather, GraphDOP, NNJA-based work, ECMWF's direct-observation prediction work) handle obs;
   - how radiosonde temperature biases (radiation, lag) are corrected (RAOBCORE/RICH, GRUAN processing) before sondes are used as targets.
2. **Boundary layer realism in ML generators.** Inversions, low-level jets, the diurnal cycle, shear and superadiabatic layers that reanalysis smooths. Look at:
   - downscaling and super-resolution of profiles;
   - stochastic boundary-layer parameterisation learned from LES or towers;
   - conditioning on surface observations;
   - site-specific post-processing (EMOS/DRN/BQN with station embeddings).
3. **Calibrated generative ensembles.** Our 1-99 % misses are about 2× nominal. Look at:
   - CRPS-family and kernel scores (energy, variogram, MMD with different kernels, signature kernels);
   - scoring-rule minimisation and its known failure modes (marginal sharpness vs joint calibration);
   - diffusion vs engression vs flow-matching for weather ensembles, and when each wins;
   - noise-injection designs (FGN functional noise, AIFS-CRPS, per-layer vs global noise);
   - conformal and distributional calibration *inside* training (not post-hoc);
   - spread-skill regularisers.
4. **Sharper wind marginals above 1 km** (we tie a plain monthly climatology there). What extra predictability exists in the free troposphere and lower stratosphere at climate timescales without a forecast? Look at:
   - teleconnections, and lagged drivers beyond ENSO/QBO/AO (MJO, PNA, NAO, SSW precursors, blocking indices, soil moisture, sea-ice, SST patterns);
   - regime-conditioned climatologies (weather regimes, self-organising maps, k-means);
   - analog methods.

   Equally important: evidence on whether *any* method beats monthly climatology for free-tropospheric wind CRPS at no-forecast lead times. If it is not possible, say so with evidence, and we will stop spending effort there.
5. **Vertical structure and spectra.** Tropopause sharpness (cold point), jet maxima, gravity-wave variance and k⁻⁵ᐟ³ vs k⁻³ spectra. Look at:
   - spectral and wavelet losses, structure-function losses;
   - architectures along height (1-D convolutions, transformers over levels, Fourier neural operators, implicit neural representations in height);
   - hybrid models that add physics-based perturbation spectra (for example, a learned model plus a stochastic gravity-wave spectrum).
6. **Extending to 80 km.** Look at:
   - ML or statistical models of the middle atmosphere (ERA5 and MERRA-2 above 1 hPa, SABER, MLS, lidar, rocketsondes);
   - blending with NRLMSIS;
   - known reanalysis problems above 1 hPa;
   - how to calibrate density spread at 30-80 km without a manual knob (Earth-GRAM's OPEN-12 weakness).
7. **Correlated draws in time and along a trajectory.** Earth-GRAM's CorrMonte and CorrTraj features. Look at:
   - conditional generators for time pairs;
   - shared-noise designs;
   - learned temporal decorrelation;
   - stochastic weather generators with space-time correlation;
   - Schaake shuffle and ensemble copula coupling variants for profiles and trajectories.
8. **Evaluation.** Look at:
   - better tail scores (twCRPS, Brier for exceedance, quantile scores);
   - multivariate calibration tests (band-depth rank histograms, the average-rank histogram);
   - a spectral or variogram score for vertical profiles;
   - how ECMWF, WeatherBench2 and the radiosonde verification literature score profiles against sondes fairly, including representativeness.
9. **Adjacent fields with the same structure.** Probabilistic downscaling in hydrology, space weather (thermosphere density models), ocean profiles (Argo), air-quality vertical profiles, and aviation turbulence models. Look anywhere a model learns distributions of 1-D profiles from mixed obs and model data.

For each paper or method found, record:
- the citation, with a link (arXiv ID or DOI);
- the setting and its measured result (numbers if given);
- why it maps (or does not map) to our case;
- what it would cost here (code, data, compute).

Mark clearly what you **verified in the source** versus what you **infer**. Do not cite a paper you have not found. If a claim is from memory and you could not confirm it, mark it "unverified".

### Part 2: synthesis, where the new ideas come from

Do not just list papers. Combine three things:
- what the literature shows works for models like ours;
- what our own results show (the brief and `TRIED.md`, especially the patterns in §4 of the brief);
- your own analysis of *why* each of our weaknesses exists.

From that, produce **new, specific, testable ideas**, including some that no single paper proposes. Think hard about mechanisms. Examples of the kind of reasoning we want (do not stop at these):
- T59 shows that balloon targets fix low-level wind but collapse spread and blur the tropopause. Why exactly? Fewer rows, different noise structure, or loss of ERA5's joint structure? What training design keeps both?
  - mixed batches with an indicator input;
  - an observation-operator head;
  - a residual "balloon adapter" with a frozen backbone;
  - two-stage noise (an ERA5 latent plus a sonde representativeness latent);
  - something better.
- The departure bank adds spread without discrimination. Is there a way to make the representativeness spread *conditional* (on stability, wind speed, terrain, time of day) that the literature supports?
- Wind CRPS above 1 km ties climatology. Is that a capacity problem, an input problem or a predictability ceiling? Which cheap diagnostic would tell us?
- Can a single design fix both calibration (1-99 % misses) and structure (variograms), or do they trade off? What does theory on scoring rules say?

For every idea, give:
- **Name, hypothesis and mechanism** (why it should work, tied to evidence);
- **Which weakness it targets** (from §3 of the brief) and which Earth-GRAM item;
- **The exact change:** the files, functions and config keys, as a code sketch or pseudocode precise enough to implement. All new behaviour must be opt-in, with defaults unchanged;
- **The experiment:** the arm vs the baseline (T46c), the data, the steps, and the gate written before scoring (target cell + the cells that must not get worse);
- **Cost:** laptop GPU hours (12 GB GPU, 32 GB RAM shared, about 1-2 h per arm), any new data (size, source, licence), and any new dependency;
- **Risk and failure signal:** what result would kill the idea early;
- **Expected effect size**, with your confidence and why.

### Part 3: deliverables (all in one markdown report)

1. **An executive summary:** the 5 ideas with the best expected gain per GPU hour, and the single most important one.
2. **A literature table, grouped by thread (1-9),** with the fields from Part 1.
3. **At least 25 experiment proposals** in the Part 2 format, ranked by expected gain per cost. Group them as:
   - **(A)** fixes for the measured weaknesses, runnable on data we already have;
   - **(B)** fixes that need new data (say which data and why it is worth the download);
   - **(C)** the unbuilt Earth-GRAM features (18-80 km, CorrMonte/CorrTraj, boundary layer, spectra);
   - **(D)** evaluation upgrades that would change what we believe.
4. **A "kill list":** directions the literature and our data say are dead ends, so we stop spending on them.
5. **A suggested order:** the next 10 experiments, with dependencies (what must pass before what), fitting one experiment per laptop slot.
6. **Leakage and fairness review of every proposal:** confirm none touches 2024+ data, the held-out stations or the DEV years in training or selection, and that the comparison with Earth-GRAM stays fair (GRAM gets its best settings).

## How to work

- **Work hard and look wide.** We want breadth (many fields, many groups, recent preprints) *and* depth (read the methods sections, not just abstracts). If a thread looks empty, say what you searched.
- **Be specific to this codebase.** "Use a diffusion model" is not a proposal. "Replace the FiLM noise in `Block` with ..., keep `afcrps`, add config key `x` defaulting to off, and expect ... because paper Y showed ... on Z" is.
- **Be honest about uncertainty.** Separate measured facts, cited results and your own speculation. A well-argued "this cannot beat climatology, here is why" is as useful as a new idea.
- **Respect the constraints in §6 of the brief.** An idea that needs a cluster or new data can still be proposed, but mark it and give a laptop-scale pilot first.
- **Do not propose re-running anything on 2024-2026 data, tuning on the DEV years, or using held-out stations.**
