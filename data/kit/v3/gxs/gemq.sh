cd /c/Users/Senai/Tempest-ARKNET
# V3 2.7 (2026-12-18): Gemini pre-Grace plan queue (supersedes the paused anchor.sh / anchor2.sh / sweep3.sh waiters). Never overwrites a model, bench or log.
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
score() {  # $1 log name, $2 base, rest arms
  f=$G/score_$1.log; n=$1; b=$2; shift 2
  test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1
  echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L
}
echo "gemq start $(date '+%m-%d %H:%M')" >> $L
# s1.87: lapse map (w 0.7, split 0.5) refit on GX23's own b5 bench, each seed
for s in 100 200; do
  m=gxs_stkC_s$s
  bench $m b5 || continue
  test -e data/kit/rebuild/${m}_lqm70s50.npz || eval $P scripts/global/v3_lapse_map.py $m --w 0.7 --split 0.5 > $G/lqm_$m.log 2>&1
  test -e $G/bl_lqm_$m.log || eval $P scripts/global/v3_bl_score.py $m ${m}_lqm70s50 > $G/bl_lqm_$m.log 2>&1
  score lqm_$m $m ${m}_lqm70s50
done
echo "s1.87 done $(date '+%m-%d %H:%M')" >> $L
# s1.90d: zero-training soups and altitude hybrid (seed 100)
for x in "gxs_lr4_s100 0.5 gxs_soupL50_s100" "gxs_lr4_s100 0.7 gxs_soupL70_s100" "gxs_stkA_s100 0.5 gxs_soupA50_s100"; do
  set -- $x
  test -e models/rebuild/$3.pt || eval $P scripts/global/v3_zero_train.py soup gxs_stkC_s100 $1 $2 $3 > $G/soup_$3.log 2>&1
  test -e models/rebuild/$3.pt && bench $3 dev && score $3 gxs_stkC_s100 $3
done
test -e data/kit/rebuild/gxs_hybL_s100.npz || eval $P scripts/global/v3_zero_train.py hybrid gxs_lr4_s100 gxs_stkC_s100 gxs_hybL_s100 > $G/hyb_gxs_hybL_s100.log 2>&1
score gxs_hybL_s100 gxs_stkC_s100 gxs_hybL_s100
echo "s1.90d done $(date '+%m-%d %H:%M')" >> $L
# s1.82 / s1.82b: lr 4e-4 with the stratospheric T anchor kept (chain base gx22le, as set before); also vs x2, lr4 and GX23
bash scripts/global/v3_gxs_chain.sh lr4f6 lr4nf lr4am6
score anchor_vs_x2_s100 gxs_x2_s100 gxs_lr4f6_s100 gxs_lr4nf_s100 gxs_lr4am6_s100
score anchor_vs_lr4_s100 gxs_lr4_s100 gxs_lr4f6_s100 gxs_lr4nf_s100 gxs_lr4am6_s100
score anchor_vs_gx23_s100 gxs_stkC_s100 gxs_lr4f6_s100 gxs_lr4nf_s100 gxs_lr4am6_s100
# s1.83: stkC with the T anchor never fading; vs GX23
bash scripts/global/v3_gxs_chain.sh stkCnf
score stkCnf_vs_gx23_s100 gxs_stkC_s100 gxs_stkCnf_s100
# s1.88: third seed, GX23 vs gx22le; then the stratified 3-seed pool vs single-seed GX23
for m in gx22le_s300 gx23_s300; do train $m && bench $m dev; done
score gx23_s300 gx22le_s300 gx23_s300
test -e data/kit/rebuild/gx23_pool3.npz || { test -e data/kit/rebuild/gx23_s300.npz && eval $P scripts/global/v3_zero_train.py pool gxs_stkC_s100 gxs_stkC_s200 gx23_s300 gx23_pool3 > $G/pool_gx23_pool3.log 2>&1; }
test -e data/kit/rebuild/gx23_pool3.npz && score gx23_pool3 gxs_stkC_s100 gx23_pool3
echo "s1.88 done $(date '+%m-%d %H:%M')" >> $L
# s1.89-s1.90 + s1.84 subset: training arms vs GX23 (seed-200 confirm on PASS, by the chain)
GXS_BASE=gxs_stkC bash scripts/global/v3_gxs_chain.sh str dsm10 dzs emaw anti mf8 loww cspec02 cder05 csht2 riw lrm rhc itw cx8k
echo "gemq done $(date '+%m-%d %H:%M')" >> $L
