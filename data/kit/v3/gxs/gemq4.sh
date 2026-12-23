cd /c/Users/Senai/Tempest-ARKNET
# V3 2.7 s1.82/s1.82b seed-200 confirms (2026-12-19): lr4nf and lr4am6 PASS vs gxs_stkC_s100 (0tn); retrain seed 200 and score vs gxs_stkC_s200 after gemq2.sh. Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
mem() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
bench() { mem 4000000; test -e data/kit/rebuild/$1.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$1.pt --raw --ix-fill0 --ztrop $Z --model-out $1 > $G/bench_$1.log 2>&1; test -e data/kit/rebuild/$1.npz; }
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
until grep -q "^gemq2 done" $L && ! ps -ef | grep -v grep | grep -q "gemq2.sh"; do sleep 300; done
for m in gxs_lr4nf_s200 gxs_lr4am6_s200; do mem 6000000; test -e models/rebuild/$m.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$m.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$m.toml > $G/train_$m.log 2>&1; bench $m; done
score anchor_vs_gx23_s200 gxs_stkC_s200 gxs_lr4nf_s200 gxs_lr4am6_s200
echo "gemq4 done $(date '+%m-%d %H:%M')" >> $L
