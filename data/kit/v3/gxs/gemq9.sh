cd /c/Users/Senai/Tempest-ARKNET
# V3 2.7 s1.92c (2026-12-19): lr4nf 3-seed member pool (soup fails for lr4nf, 0ub): lr4nf_pool3 vs gxs_lr4nf_s100, vs gx23_pool3, vs gxs_soupS3 (the two Grace output options). Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
test -e data/kit/rebuild/lr4nf_pool3.npz || eval $P scripts/global/v3_zero_train.py pool gxs_lr4nf_s100 gxs_lr4nf_s200 gxs_lr4nf_s300 lr4nf_pool3 > $G/pool_lr4nf_pool3.log 2>&1
test -e data/kit/rebuild/lr4nf_pool3.npz && { score lr4nf_pool3 gxs_lr4nf_s100 lr4nf_pool3; score lr4nf_pool3_vs_gx23pool gx23_pool3 lr4nf_pool3; score lr4nf_pool3_vs_soupS3 gxs_soupS3 lr4nf_pool3; }
echo "gemq9 done $(date '+%m-%d %H:%M')" >> $L
