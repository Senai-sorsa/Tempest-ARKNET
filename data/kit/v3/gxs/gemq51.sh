cd /c/Users/Senai/Tempest-ARKNET
# V3 2.8 B0 s1.102c (2026-12-19): spectral-power CRPS / patch ES arms on lr4nf, screen vs gxs_lr4nf_s100; waits for gemq19 (GPU). Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
mem() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
bench() {  # $1 model name, $2 tag (dev|b5)
  o=$1; t=""; [ "$2" = b5 ] && { o=b5_$1; t="--tag b5"; }
  mem 4000000
  test -e data/kit/rebuild/$o.npz || eval $P -u scripts/global/rebuild_bench.py model $t --pt models/rebuild/$1.pt --raw --ix-fill0 --ztrop $Z --model-out $o > $G/bench_$o.log 2>&1
  test -e data/kit/rebuild/$o.npz || { echo "$o FAILED bench $(date '+%m-%d %H:%M')" >> $L; return 1; }
}
train() {  # $1 config / model name
  mem 6000000
  until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
  echo "$1 train start $(date '+%m-%d %H:%M')" >> $L
  test -e models/rebuild/$1.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$1.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$1.toml > $G/train_$1.log 2>&1
  test -e models/rebuild/$1.pt || { echo "$1 FAILED train $(date '+%m-%d %H:%M')" >> $L; return 1; }
}
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
# V3 s1.101f (2026-12-21): 16k-base 3-seed recheck. Train the seed-300 twin, b5 benches for the 3 seeds, 3-seed mean-swap (each seed as the deviation source),
# each scored with E_WORSE_ALL=1 vs the 8k 3-seed mean-swap lr4nf4k_msw3{a,b,c}. Waits for gemq50b. Never overwrites.
until grep -q "^gemq50b done" $L; do sleep 60; done
R=data/kit/rebuild
train gxs_lr4nf4kb16_s300 && bench gxs_lr4nf4kb16_s300 dev || exit 1
for s in 100 200 300; do bench gxs_lr4nf4kb16_s$s b5 || exit 1; done
for x in "a 100 200 300" "b 200 100 300" "c 300 100 200"; do set -- $x
  m=lr4nf4kb16_msw3$1
  test -e $R/$m.npz || eval $P scripts/global/v3_pool_recal.py meanswap gxs_lr4nf4kb16_s$2 gxs_lr4nf4kb16_s$3 gxs_lr4nf4kb16_s$4 $m > $G/msw_$m.log 2>&1
  test -e $R/$m.npz || { echo "$m FAILED meanswap $(date '+%m-%d %H:%M')" >> $L; continue; }
  E_WORSE_ALL=1 score ${m}_vs8k_all lr4nf4k_msw3$1 $m
done
echo "gemq51 done $(date '+%m-%d %H:%M')" >> $L
