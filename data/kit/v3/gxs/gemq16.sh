cd /c/Users/Senai/Tempest-ARKNET
# V3 2.8 Wave 0 (2026-12-19): s1.100a Sobol QMC bench (rebuild_bench --qmc) on lr4nf s100/s200 + a --seed 1 resample control on s100 (noise floor); waits for gemq13 (GPU). Never overwrites.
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
until grep -q "^gemq13 done" $L; do sleep 300; done
qb() {  # $1 model, $2 out, $3 extra flags
  mem 4000000
  test -e data/kit/rebuild/$2.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$1.pt --raw --ix-fill0 --ztrop $Z --model-out $2 $3 > $G/bench_$2.log 2>&1
  test -e data/kit/rebuild/$2.npz || { echo "$2 FAILED bench $(date '+%m-%d %H:%M')" >> $L; return 1; }
}
qb gxs_lr4nf_s100 gxs_lr4nf_s100_rs1 "--seed 1" && score gxs_lr4nf_s100_rs1 gxs_lr4nf_s100 gxs_lr4nf_s100_rs1
qb gxs_lr4nf_s100 gxs_lr4nf_s100_qmc "--qmc" && score gxs_lr4nf_s100_qmc gxs_lr4nf_s100 gxs_lr4nf_s100_qmc
qb gxs_lr4nf_s200 gxs_lr4nf_s200_qmc "--qmc" && score gxs_lr4nf_s200_qmc gxs_lr4nf_s200 gxs_lr4nf_s200_qmc
echo "gemq16 done $(date '+%m-%d %H:%M')" >> $L
