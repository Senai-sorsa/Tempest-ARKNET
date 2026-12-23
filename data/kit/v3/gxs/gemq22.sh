cd /c/Users/Senai/Tempest-ARKNET
# V3 2.8 s1.93e (2026-12-19): 5-seed mean-swap (lr4nf s100..s500 mean + s100 deviations = lr4nf_msw5) vs s100, raw and lapse-mapped; also s400/s500 vs s100 as seed-noise reference. Waits for gemq19 (s400/s500 benches). Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
while ps -ef | grep -v grep | grep -q gemq19.sh; do sleep 120; done
R=data/kit/rebuild
for s in 400 500; do test -e $R/b5_gxs_lr4nf_s$s.npz || { echo "gemq22: s$s bench missing, stop $(date '+%m-%d %H:%M')" >> $L; exit 1; }; done
test -e $R/lr4nf_msw5.npz || eval $P scripts/global/v3_pool_recal.py meanswap gxs_lr4nf_s100 gxs_lr4nf_s200 gxs_lr4nf_s300 gxs_lr4nf_s400 gxs_lr4nf_s500 lr4nf_msw5 > $G/msw5.log 2>&1
score lr4nf_msw5 gxs_lr4nf_s100 lr4nf_msw5
for s in 400 500; do score gxs_lr4nf_s${s}_vs100 gxs_lr4nf_s100 gxs_lr4nf_s$s; done
test -e $R/lr4nf_msw5_lqm70s50.npz || eval $P scripts/global/v3_lapse_map.py lr4nf_msw5 --w 0.7 --split 0.5 > $G/lapse_lr4nf_msw5.log 2>&1
score lr4nf_msw5_lqm70s50 gxs_lr4nf_s100_lqm70s50 lr4nf_msw5_lqm70s50
echo "gemq22 done $(date '+%m-%d %H:%M')" >> $L
