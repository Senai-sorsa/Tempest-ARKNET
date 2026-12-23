cd /c/Users/Senai/Tempest-ARKNET
# V3 2.7 s1.87b (2026-12-19): lapse map (w 0.7, split 0.5) refit on lr4nf's own b5 bench, seeds 100 / 200 (lr4nf inversion-share cost, 0u9). Never overwrites.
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
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
for s in 100 200; do
  m=gxs_lr4nf_s$s
  bench $m b5 || continue
  test -e data/kit/rebuild/${m}_lqm70s50.npz || eval $P scripts/global/v3_lapse_map.py $m --w 0.7 --split 0.5 > $G/lqm_$m.log 2>&1
  test -e $G/bl_lqm_$m.log || eval $P scripts/global/v3_bl_score.py $m ${m}_lqm70s50 > $G/bl_lqm_$m.log 2>&1
  score lqm_$m $m ${m}_lqm70s50
  score lqm_${m}_vs_gx23lqm gxs_stkC_s${s}_lqm70s50 ${m}_lqm70s50
done
echo "gemq10 done $(date '+%m-%d %H:%M')" >> $L
