#!/bin/sh
# C8 (2026-12-10): convert the new raw IGRA (data/raw/dl_igra2_c8) twice, current code: g0 default and lat-aware. New folders only.
cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8
.venv/Scripts/python -W ignore -u -m tempest.ingest.igra_to_heights --raw data/raw/dl_igra2_c8 --out data/igra_heights_cur --workers 5 > data/kit/rebuild/c8_convert_cur.log 2>&1 &
.venv/Scripts/python -W ignore -u -m tempest.ingest.igra_to_heights --raw data/raw/dl_igra2_c8 --out data/igra_heights_c8 --lat-aware --workers 5 > data/kit/rebuild/c8_convert_lat.log 2>&1 &
wait
tail -1 data/kit/rebuild/c8_convert_cur.log; tail -1 data/kit/rebuild/c8_convert_lat.log
grep -c FAILED data/kit/rebuild/c8_convert_cur.log data/kit/rebuild/c8_convert_lat.log
.venv/Scripts/python -W ignore -u data/kit/rebuild/c8_igra_check.py frame > data/kit/rebuild/c8_igra_check_frame.log 2>&1
cat data/kit/rebuild/c8_igra_check_frame.log
