cd /c/Users/Senai/Tempest-ARKNET
# V3 2.7 s1.92 GX24a stack (2026-12-19): gxs_gx24a_s{100,200} = GX23 + dsm10 + dzs, scored vs gxs_stkC same seed; then the seed soup vs gxs_soupS50 (the GX23 seed soup). Runs after gemq4.sh. Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
mem() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
bench() { mem 4000000; test -e data/kit/rebuild/$1.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$1.pt --raw --ix-fill0 --ztrop $Z --model-out $1 > $G/bench_$1.log 2>&1; test -e data/kit/rebuild/$1.npz; }
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
until grep -q "^gemq2 done" $L && ! ps -ef | grep -v grep | grep -q "gemq2.sh"; do sleep 300; done
soup() { test -e models/rebuild/$4.pt || eval $P scripts/global/v3_zero_train.py soup $1 $2 $3 $4 > $G/soup_$4.log 2>&1; test -e models/rebuild/$4.pt && bench $4; }
until grep -q "^gemq4 done" $L && ! ps -ef | grep -v grep | grep -q "gemq4.sh"; do sleep 300; done
for s in 100 200; do m=gxs_gx24a_s$s; mem 6000000; test -e models/rebuild/$m.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$m.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$m.toml > $G/train_$m.log 2>&1; bench $m && score $m gxs_stkC_s$s $m; done
soup gxs_gx24a_s100 gxs_gx24a_s200 0.5 gxs_gx24a_soupS50 && score gxs_gx24a_soupS50 gxs_soupS50 gxs_gx24a_soupS50
echo "gemq5 done $(date '+%m-%d %H:%M')" >> $L
