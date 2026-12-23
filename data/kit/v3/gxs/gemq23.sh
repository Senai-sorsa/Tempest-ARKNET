cd /c/Users/Senai/Tempest-ARKNET
# V3 2.8 s1.102a check (2026-12-19): is the refiner's spread loss (0.83x with 4 Euler steps) an ODE-discretisation contraction? Apply frf e with 32 steps, score. Waits for gemq21. Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
while ps -ef | grep -v grep | grep -q gemq21.sh; do sleep 60; done
B=gxs_lr4nf_s100
eval $P -u scripts/global/v3_flow_refiner.py apply $B --steps-ode 32 --tag e > $G/frf_apply_s100e_32.log 2>&1
score ${B}_frf32e $B ${B}_frf32e
echo "gemq23 done $(date '+%m-%d %H:%M')" >> $L
