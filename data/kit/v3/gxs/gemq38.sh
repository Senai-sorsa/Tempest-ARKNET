cd /c/Users/Senai/Tempest-ARKNET
# V3 2.8 s1.94a (2026-12-20): lapse map with latitude bands (--lat) vs the plain lapse map, on the 4k seeds s100/s200 and on the 4k full stack (msw3a, msw3b); CPU only, runs beside gemq37. Never overwrites.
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
ss() { test -e data/kit/rebuild/$1_ss$2.npz || eval $P scripts/global/v3_simschaake.py $1 --zone $2 --featbase $3 > $G/ss_$1_$2.log 2>&1; }
R=data/kit/rebuild
for s in 100 200; do b=gxs_lr4nf4k_s$s
  test -e $R/${b}_lqm70s50.npz || eval $P scripts/global/v3_lapse_map.py $b --w 0.7 --split 0.5 > $G/lapse_$b.log 2>&1
  test -e $R/${b}_lqm70s50lat.npz || eval $P scripts/global/v3_lapse_map.py $b --w 0.7 --split 0.5 --lat > $G/lapse_${b}_lat.log 2>&1
  score ${b}_lqm70s50lat ${b}_lqm70s50 ${b}_lqm70s50lat
done
for x in "a 100" "b 200"; do set -- $x; m=lr4nf4k_msw3$1
  test -e $R/${m}_lqm70s50lat.npz || eval $P scripts/global/v3_lapse_map.py $m --w 0.7 --split 0.5 --lat > $G/lapse_${m}_lat.log 2>&1
  ss ${m}_lqm70s50lat high gxs_lr4nf4k_s$2
  score ${m}_lqm70s50lat_sshigh ${m}_lqm70s50_sshigh ${m}_lqm70s50lat_sshigh
done
echo "gemq38 done $(date '+%m-%d %H:%M')" >> $L
