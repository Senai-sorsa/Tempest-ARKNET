cd /c/Users/Senai/Tempest-ARKNET
# V3 2.8 (2026-12-20) s1.93e2: 5-seed vs 3-seed mean-swap head to head (does pool size matter?). Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
ss() { test -e data/kit/rebuild/$1_ss$2.npz || eval $P scripts/global/v3_simschaake.py $1 --zone $2 --featbase $3 > $G/ss_$1_$2.log 2>&1; }
score lr4nf_msw5_vsmsw3 lr4nf_msw3 lr4nf_msw5
echo "gemq30 done $(date '+%m-%d %H:%M')" >> $L
