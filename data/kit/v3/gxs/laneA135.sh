#!/bin/bash
# V3 s1.135 (dr.01): 50/50 base blend above 11 km on the GX25b stack a/b/c; DEV gate E_WORSE_ALL=1, target crps T 12-18; b5 fit-years check
cd /c/Users/Senai/Tempest-ARKNET
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8
P="nice -n 10 .venv/Scripts/python"; G=data/kit/v3/gxs; L=$G/chain.log
for r in a b c; do
  S=lr4nf4k_msw3${r}_lqm70s50_sshigh_uv; O=${S}_bl50
  [ -f data/kit/rebuild/$O.npz ] || $P scripts/global/v3_base_blend.py make $S i5e_base $O > $G/blend_$O.log 2>&1
  $P scripts/global/v3_base_blend.py b5 b5_lr4nf4k_msw3$r b5_i5e_base > $G/b5blend_msw3$r.log 2>&1
  E_WORSE_ALL=1 E_TARGETS="crps T 12-18 km" $P scripts/global/v3_e_score.py $S $O > $G/score_${O}_all.log 2>&1
  echo "s1135 $O scored: $(grep -h '^DONE\|RESULT' $G/score_${O}_all.log | tail -1) $(date +'%m-%d %H:%M')" >> $L
done
echo "laneA135 done $(date +'%m-%d %H:%M')" >> $L
