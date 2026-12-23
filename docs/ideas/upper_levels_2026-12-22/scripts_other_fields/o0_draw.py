"""Random draw of problems from other fields, made before looking for any link. 3 problems per field were listed from general knowledge; seed = date."""
import random
F = {
"seismology": ["ground motion model with station terms (kappa, site response)", "receiver function depth/velocity trade-off", "ambient noise calibrates sensors"],
"medical imaging": ["scanner harmonisation (ComBat)", "attenuation map from MR for PET", "reader disagreement without gold standard (STAPLE)"],
"audio restoration": ["bandwidth extension by envelope + excitation", "click removal", "room response removal"],
"super-resolution/texture": ["perception-distortion trade-off", "patch quilting", "paired degradation learning"],
"geostatistics": ["co-kriging with collocated secondary data", "change of support", "trend + residual (external drift)"],
"oceanography": ["surface-to-depth projection (gravest empirical modes)", "float salinity drift correction by deep climatology", "isopycnal averaging"],
"hydrology": ["prediction in ungauged basins (regionalisation)", "flow duration curve transfer", "rating curve uncertainty"],
"finance": ["yield curve long end extrapolation (ultimate forward rate)", "stochastic volatility / volatility clustering", "filtered historical simulation"],
"insurance": ["credibility (Buhlmann) blending of own and group experience", "chain ladder triangle", "tail fitting"],
"epidemiology": ["case mix standardisation", "test sensitivity without gold standard (latent class)", "nowcasting with reporting delays"],
"genetics": ["imputation from a reference panel by haplotype copying", "batch effects", "polygenic shrinkage"],
"speech": ["speaker adaptation from seconds of speech", "noise robust multi-condition training", "vocoder phase generation"],
"astronomy": ["photometric redshift calibration by clustering", "cross calibration of distance ladder", "stellar atmosphere T(tau) scaling"],
"materials": ["multi-fidelity (cheap model + few accurate) delta learning", "fatigue scatter", "equation of state extrapolation"],
"control/tracking": ["interacting multiple models", "covariance intersection (unknown correlation)", "bias state augmentation (Schmidt-Kalman)"],
"forecasting contests": ["simple average of models beats best", "forecast reconciliation of hierarchies", "quantile averaging"],
"weather typing": ["regime dependent errors", "analog ensemble", "day-of-regime age"],
"language models": ["retrieval at run time", "special source tokens / control codes", "pretrain on noisy, fine-tune on clean"],
"survey sampling": ["raking to known margins", "small area estimation", "mode effects between interview types"],
"metrology": ["key comparison with dark uncertainty", "Youden pairs", "interlaboratory drift with travelling standard"],
"guidance": ["ballistic wind / ballistic density weighting", "monte carlo dispersion by principal loads", "pair-of-winds launch-day change"]}
r = random.Random(20261222)
k = r.sample(sorted(F), 16)
for i, f in enumerate(k, 1): print(i, "|", f, "|", r.choice(F[f]))
