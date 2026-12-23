#!/bin/bash
# 0nt block C variant: 2-seed ensembles (mf_seed_ens.py) in the final stack vs the shipped net. Serial, after chain5 ends.
# Pass rule (set before): swap_verdict.py SWAP PASS for both mf2r_rec_ens2 and mf2r_rh15_ens2; mf2g_plain_ens2 is the control.
cd /c/Users/Senai/Tempest-ARKNET
Q=data/kit/rebuild/queue_bag_2026-12-11.log; R=data/kit/rebuild; F=$R/final_combo; PY=.venv/Scripts/python.exe
until grep -qx "[0-9:]* mf2r-chain5 end" $Q; do sleep 60; done
echo "$(date +%H:%M) mf-ens chain6 start: seed-ensemble stacks rec, rh15, plain (control)" >> $Q
for t in mf2r_rec mf2r_rh15 mf2g_plain; do
  L=$F/fc_C_${t}_ens2.log; [ -e $L ] && continue
  env CUDA_VISIBLE_DEVICES=-1 GX_TOP=750 MF_NPZ=$F/mf_${t}_ens2.npz MF_NPZ_REF=$F/mf_shipped.npz $PY -E -u -W ignore $R/stack_modef.py . > $L 2>&1
  echo "$(date +%H:%M) mf-ens fc_C_${t}_ens2: $($PY -E -P $R/swap_verdict.py $L 2>&1 | tail -1)" >> $Q
done
echo "$(date +%H:%M) mf-ens chain6 end" >> $Q
