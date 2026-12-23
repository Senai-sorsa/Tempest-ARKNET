cd /c/Users/Senai/Tempest-ARKNET
# V3 2.7 s1.90d2 (2026-12-19): after s1.88, 3-seed weight soup of GX23 (soupS50 x gx23_s300 at 2/3) vs single seed and vs the 3-seed member pool. Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
until grep -q "^s1.88 done" $L; do sleep 300; done
test -e models/rebuild/gx23_s300.pt || exit 0
test -e models/rebuild/gxs_soupS3.pt || eval $P scripts/global/v3_zero_train.py soup gxs_soupS50 gx23_s300 0.6667 gxs_soupS3 > $G/soup_gxs_soupS3.log 2>&1
test -e data/kit/rebuild/gxs_soupS3.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/gxs_soupS3.pt --raw --ix-fill0 --ztrop $Z --model-out gxs_soupS3 > $G/bench_gxs_soupS3.log 2>&1
score gxs_soupS3 gxs_stkC_s100 gxs_soupS3
score gxs_soupS3_vs_pool3 gx23_pool3 gxs_soupS3
score gxs_soupS50_vs_pool3 gx23_pool3 gxs_soupS50
echo "gemq3 done $(date '+%m-%d %H:%M')" >> $L
