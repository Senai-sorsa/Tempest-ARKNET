cd /c/Users/Senai/Tempest-ARKNET
# V3 2.7 s1.92b (2026-12-19): gxs_lr4nf_s300 vs gx23_s300 (third seed), then GX24b = lr4nf + dsm10 + dzs + rhc, seeds 100 / 200, vs gxs_lr4nf and gxs_stkC same seed. Runs after gemq5.sh. Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
mem() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
bench() { mem 4000000; test -e data/kit/rebuild/$1.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$1.pt --raw --ix-fill0 --ztrop $Z --model-out $1 > $G/bench_$1.log 2>&1; test -e data/kit/rebuild/$1.npz; }
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
until grep -q "^gemq2 done" $L && ! ps -ef | grep -v grep | grep -q "bash data/kit/v3/gxs/gemq2.sh"; do sleep 300; done
until grep -q "^gemq5 done" $L && ! ps -ef | grep -v grep | grep -q "bash data/kit/v3/gxs/gemq5.sh"; do sleep 300; done
train() { mem 6000000; test -e models/rebuild/$1.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$1.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$1.toml > $G/train_$1.log 2>&1; bench $1; }
train gxs_lr4nf_s300 && score gxs_lr4nf_s300 gx23_s300 gxs_lr4nf_s300
for s in 100 200; do m=gxs_gx24b_s$s; train $m && { score $m gxs_lr4nf_s$s $m; score ${m}_vs_gx23 gxs_stkC_s$s $m; }; done
echo "gemq7 done $(date '+%m-%d %H:%M')" >> $L
