cd /c/Users/Senai/Tempest-ARKNET
# V3 2.7 s1.90d follow-ups (2026-12-19): soup weight / seed-soup variants now (bench-only), seed-200 confirms of soupA50 / hybL after gemq.sh. Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
mem() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
bench() { mem 4000000; test -e data/kit/rebuild/$1.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$1.pt --raw --ix-fill0 --ztrop $Z --model-out $1 > $G/bench_$1.log 2>&1; test -e data/kit/rebuild/$1.npz; }
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
soup() { test -e models/rebuild/$4.pt || eval $P scripts/global/v3_zero_train.py soup $1 $2 $3 $4 > $G/soup_$4.log 2>&1; test -e models/rebuild/$4.pt && bench $4; }
soup gxs_stkC_s100 gxs_stkA_s100 0.7 gxs_soupA70_s100 && score gxs_soupA70_s100 gxs_stkC_s100 gxs_soupA70_s100
soup gxs_stkC_s100 gxs_stkA_s100 0.3 gxs_soupA30_s100 && score gxs_soupA30_s100 gxs_stkC_s100 gxs_soupA30_s100
soup gxs_stkC_s100 gxs_stkC_s200 0.5 gxs_soupS50 && { score gxs_soupS50 gxs_stkC_s100 gxs_soupS50; score gxs_soupS50_vs_s200 gxs_stkC_s200 gxs_soupS50; }
echo "gemq2 soups done $(date '+%m-%d %H:%M')" >> $L
until grep -q "^gemq done" $L && ! ps -ef | grep -v grep | grep -q "gemq.sh\|v3_gxs_chain.sh"; do sleep 300; done
for m in gxs_stkA_s200 gxs_lr4_s200; do mem 6000000; test -e models/rebuild/$m.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$m.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$m.toml > $G/train_$m.log 2>&1; bench $m; done
soup gxs_stkC_s200 gxs_stkA_s200 0.5 gxs_soupA50_s200 && score gxs_soupA50_s200 gxs_stkC_s200 gxs_soupA50_s200
test -e data/kit/rebuild/gxs_hybL_s200.npz || eval $P scripts/global/v3_zero_train.py hybrid gxs_lr4_s200 gxs_stkC_s200 gxs_hybL_s200 > $G/hyb_gxs_hybL_s200.log 2>&1
score gxs_hybL_s200 gxs_stkC_s200 gxs_hybL_s200
echo "gemq2 done $(date '+%m-%d %H:%M')" >> $L
