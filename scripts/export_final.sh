#!/bin/bash
# Group E: export the tool assets with every kept item. NOT run yet (the bundled assets stay as they are until the final model is chosen). Usage: bash scripts/export_final.sh [OUT]
# Kept so far: clean w head + its range map (IL-93), shuffle templates per 2 degree block + refit shear map (IL-95/IL-96), past-date surface pool (F-12), station-correction hybrid (F-11 part 1), lapse-rate map fitted on THIS model's stack (L21b, 2026-11-09: superadiabatic 0.338 -> 0.236, ERA5 0.219; T skill15 better in every band; parity test against tempest/calibrate/lapse_map.py).
# Add --modep models/modeP_post.pt if F-11 part 2 is kept (and drop the plain models/modeP.pt); mode F is included (modeF_v2).
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
OUT=${1:-tempest_weather/assets}
M=${EXPORT_MODEL:-models/generator_80_c4w}          # A24 (2026-11-10): EXPORT_MODEL / EXPORT_TEMPLATES override the model and the template rows (all-hours set: models/l3_c4w + data/train/pilot80_l21_all24_dpd.npz, pass --solar-hours 0-24); defaults unchanged. 2026-11-09: the shipped recipe + C4w (near-ground vector-wind loss), its own calibration / shear map / lapse map; vs generator_80_p2f + lapse map: skill15 +0.0013 / +0.0016 / +0.0013 (score seeds 0 / 1 / 2), RH 0-1 km +0.002-0.005, coverage error better; was models/generator_80_p2f
PYTHONPATH=. .venv/Scripts/python -W ignore -m tempest.export_tool --model $M.pt --calib $M.calib2021.npz \
  --head models/whead_clean.pt --wcalib models/whead_clean.wcalib2021.npz --gust models/gust_model.npz \
  --coherence models/coherence_lagcorr.npz --coherence-dist models/coherence_distcorr.npz --coherence-regimes models/coherence_regimes.npz --post-templates ${EXPORT_TEMPLATES:-data/train/pilot80_dpd.npz} --post-cell 8 --post-smap $M.shearmap2021_cell8.npz --post-lmap $M.lapsemap2021.npz \
  --modef models/modeF_v2.pt --modef-ridge --modep models/modeP.pt --modep-sfc models/modeP_sfc_pool.npz --modep-sta models/station_map_mix.npz \
  "${@:2}" --out "$OUT"
