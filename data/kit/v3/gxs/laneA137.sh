#!/bin/bash
# V3 s1.136 (dr.26 16k aloft, vs dr.01 alone, target crps u 12-18) then s1.137 (dr.02 re-order, then dr.11 cap), a/b/c, E_WORSE_ALL=1
cd /c/Users/Senai/Tempest-ARKNET
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8
P="nice -n 10 .venv/Scripts/python"; G=data/kit/v3/gxs; L=$G/chain.log; PS=scripts/global/v3_post_stack.py
sc() { E_WORSE_ALL=1 E_TARGETS="$3" $P scripts/global/v3_e_score.py $1 $2 > $G/score_$2_all.log 2>&1
       echo "s1137q $2 vs $1: $(grep -h '^DONE' $G/score_$2_all.log | tail -1) $(date +'%m-%d %H:%M')" >> $L; }
mk() { [ -f data/kit/rebuild/$4.npz ] || $P $PS make $1 $2 $3 $4 > $G/post_$4.log 2>&1; }
n=0
for r in a b c; do S=lr4nf4k_msw3${r}_lqm70s50_sshigh_uv
  mk $r a16,bl $S ${S}_a16bl; sc ${S}_bl50 ${S}_a16bl "crps u 12-18 km"
  grep -q "^DONE.* PASS" $G/score_${S}_a16bl_all.log && n=$((n+1)); done
echo "s1136 a16 PASS on $n of 3 $(date +'%m-%d %H:%M')" >> $L
for r in a b c; do S=lr4nf4k_msw3${r}_lqm70s50_sshigh_uv
  if [ $n -eq 3 ]; then C=a16,bl; B0=${S}_a16bl; else C=bl; B0=${S}_bl50; fi
  mk $r $C,ro $S ${B0}ro; sc $B0 ${B0}ro "vario T"
  $P scripts/global/v3_report_rows.py $B0 ${B0}ro > $G/report_rows_${B0}ro.log 2>&1
  mk $r $C,ro,cap $S ${B0}rocap; sc ${B0}ro ${B0}rocap "crps T 0-1 km"
  $P scripts/global/v3_report_rows.py ${B0}ro ${B0}rocap > $G/report_rows_${B0}rocap.log 2>&1
  $P $PS share $S $B0 ${B0}ro ${B0}rocap > $G/share_${B0}rocap.log 2>&1
done
echo "laneA137 done $(date +'%m-%d %H:%M')" >> $L
