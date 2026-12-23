cd /c/Users/Senai/Tempest-ARKNET
# V3 2.7 s1.92b (2026-12-19): lr4nf seed soups after gemq7: gxs_lr4nf_soupS50 (s100 x s200) and gxs_lr4nf_soupS3 (x s300 at 2/3), scored vs the GX23 soups gxs_soupS50 / gxs_soupS3 and vs gxs_lr4nf_s100. Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
mem() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
bench() { mem 4000000; test -e data/kit/rebuild/$1.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$1.pt --raw --ix-fill0 --ztrop $Z --model-out $1 > $G/bench_$1.log 2>&1; test -e data/kit/rebuild/$1.npz; }
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
soup() { test -e models/rebuild/$4.pt || eval $P scripts/global/v3_zero_train.py soup $1 $2 $3 $4 > $G/soup_$4.log 2>&1; test -e models/rebuild/$4.pt && bench $4; }
until grep -q "^gemq7 done" $L && ! ps -ef | grep -v grep | grep -q "bash data/kit/v3/gxs/gemq7.sh"; do sleep 300; done
soup gxs_lr4nf_s100 gxs_lr4nf_s200 0.5 gxs_lr4nf_soupS50 && score gxs_lr4nf_soupS50 gxs_soupS50 gxs_lr4nf_soupS50
soup gxs_lr4nf_soupS50 gxs_lr4nf_s300 0.6667 gxs_lr4nf_soupS3 && { score gxs_lr4nf_soupS3 gxs_soupS3 gxs_lr4nf_soupS3; score gxs_lr4nf_soupS3_vs_s100 gxs_lr4nf_s100 gxs_lr4nf_soupS3; }
echo "gemq8 done $(date '+%m-%d %H:%M')" >> $L
