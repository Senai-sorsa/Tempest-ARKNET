cd /c/Users/Senai/Tempest-ARKNET
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
# V3 2.8 (2026-12-20): redo of gemq26's vs-raw scores for msw3b/msw3c (vsraw2 logs scored vs the lqm base: score() sets a global b that clobbered the loop's). Literal names, tag vsraw3. Never overwrites.
score lr4nf_msw3b_lqm70s50_sshigh_vsraw3 gxs_lr4nf_s200 lr4nf_msw3b_lqm70s50_sshigh
score lr4nf_msw3c_lqm70s50_sshigh_vsraw3 gxs_lr4nf_s300 lr4nf_msw3c_lqm70s50_sshigh
echo "gemq27 done $(date '+%m-%d %H:%M')" >> $L
