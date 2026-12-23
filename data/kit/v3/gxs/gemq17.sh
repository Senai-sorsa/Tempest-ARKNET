cd /c/Users/Senai/Tempest-ARKNET
# V3 2.8 B0 (2026-12-19): s1.102a residual flow refiner (v3_flow_refiner.py) on lr4nf s100: build pairs (150k <= 2021 rows, k 32), fit (val 2021), apply 4 / 8 Euler steps, score vs gxs_lr4nf_s100; lapse map on top. Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
FR="scripts/global/v3_flow_refiner.py"
test -e data/kit/v3/flow/pairs_gxs_lr4nf_s100_n150k.npz || eval $P -u $FR build gxs_lr4nf_s100 --ptag _n150k > $G/frf_build_s100.log 2>&1
test -e models/rebuild/frf_gxs_lr4nf_s100a.pt || eval $P -u $FR fit gxs_lr4nf_s100 --ptag _n150k --tag a > $G/frf_fit_s100a.log 2>&1
echo "frf s100 fit: $(tail -1 $G/frf_fit_s100a.log) $(date '+%m-%d %H:%M')" >> $L
for n in 4 8; do
  eval $P -u $FR apply gxs_lr4nf_s100 --steps-ode $n --tag a > $G/frf_apply_s100a_$n.log 2>&1
  score gxs_lr4nf_s100_frf${n}a gxs_lr4nf_s100 gxs_lr4nf_s100_frf${n}a
done
a=gxs_lr4nf_s100_frf4a; test -e data/kit/rebuild/${a}_lqm70s50.npz || eval $P scripts/global/v3_lapse_map.py $a --w 0.7 --split 0.5 > $G/lapse_$a.log 2>&1
score ${a}_lqm70s50 gxs_lr4nf_s100_lqm70s50 ${a}_lqm70s50
echo "gemq17 (tag a) done $(date '+%m-%d %H:%M')" >> $L
