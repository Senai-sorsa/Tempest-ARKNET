#!/bin/bash
# 0py: wait for the D6 MERRA-2 pull to end, then build the 18-76 km fit-year climatology layer.
cd "$(dirname "$0")/../.."
L=data/kit/v3/d6/chain_d6.log; mkdir -p data/kit/v3/d6
echo "d6 chain wait $(date +%H:%M)" >> $L
until grep -qE "all days done|still missing|^stop:" data/raw/fetch_d6_merra2.log 2>/dev/null; do sleep 300; done
echo "d6 pull ended $(date +%H:%M): $(tail -1 data/raw/fetch_d6_merra2.log)" >> $L
PYTHONPATH=. OMP_NUM_THREADS=4 nice .venv/Scripts/python.exe -W ignore -u scripts/global/build_d6_clim.py \
  --out data/kit/v3/d6/merra2_clim.npz > data/kit/v3/d6/build_d6_clim.log 2>&1 \
  && echo "d6 clim built $(date +%H:%M)" >> $L || echo "d6 clim FAILED $(date +%H:%M)" >> $L
