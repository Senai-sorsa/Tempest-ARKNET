#!/bin/bash
# V3 s1.90d2: hybN seed 200 (lr4nf < 11 km, GX23 > 14 km) once gemq4 has benched gxs_lr4nf_s200. CPU only.
cd /c/Users/Senai/Tempest-ARKNET; G=data/kit/v3/gxs; L=$G/chain.log; P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python"
until grep -q "^gemq4 done" $L || test -e data/kit/v3/gxs/score_anchor_vs_gx23_s200.log; do sleep 300; done
test -e data/kit/rebuild/gxs_lr4nf_s200.npz || { echo "gemq6: no gxs_lr4nf_s200 bench $(date '+%m-%d %H:%M')" >> $L; exit 1; }
test -e data/kit/rebuild/gxs_hybN_s200.npz || eval $P scripts/global/v3_zero_train.py hybrid gxs_lr4nf_s200 gxs_stkC_s200 gxs_hybN_s200 > $G/hyb_gxs_hybN_s200.log 2>&1
f=$G/score_gxs_hybN_s200.log; test -e $f || eval $P scripts/global/v3_e_score.py gxs_stkC_s200 gxs_hybN_s200 > $f 2>&1
echo "gxs_hybN_s200 scored: $(grep '^DONE' $f) $(date '+%m-%d %H:%M')" >> $L
echo "gemq6 done $(date '+%m-%d %H:%M')" >> $L
