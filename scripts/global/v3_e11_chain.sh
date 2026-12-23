#!/bin/bash
# 0q7: after the D6 MERRA-2 climatology is built, score E11 (equatorial 36-76 km winds, MERRA-2 clim vs MLS bundle).
cd "$(dirname "$0")/../.."
L=data/kit/v3/e11/chain_e11.log; mkdir -p data/kit/v3/e11
echo "e11 chain wait $(date +%H:%M)" >> $L
until grep -qE "d6 clim built|d6 clim FAILED" data/kit/v3/d6/chain_d6.log 2>/dev/null; do sleep 300; done
grep -q "d6 clim built" data/kit/v3/d6/chain_d6.log || { echo "e11 skipped: no clim" >> $L; exit 0; }
PYTHONPATH=. OMP_NUM_THREADS=4 nice .venv/Scripts/python.exe -W ignore -u scripts/global/e11_d6_upper_wind.py \
  --out data/kit/v3/e11/e11_wind_v1.json > data/kit/v3/e11/e11_wind_v1.log 2>&1 \
  && echo "E11 wind scored $(date +%H:%M)" >> $L || echo "E11 wind FAILED $(date +%H:%M)" >> $L
