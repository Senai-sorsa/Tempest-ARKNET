cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# V3 s1.70-s1.80 (V3_SPRINT_PLAN 2.6): pre-Grace recipe sweep. Each gxs_<k>_s100 config = gx22le_s100 with one change (rule in each config header).
# Screen seed 100 vs gx22le_s100; a screen PASS writes gxs_<k>_s200.toml (seed 200) and confirms vs gx22le_s200. Never overwrites a model, bench or log.
# GXS_BASE (opt-in, V3 s1.84): baseline prefix for screens/confirms, e.g. GXS_BASE=gxs_stkC (default gx22le, as before).
# Usage: nohup bash scripts/global/v3_gxs_chain.sh [arm ...] > /dev/null 2>&1 &   (default: every screen arm in the order below)
L=data/kit/v3/gxs/chain.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
B=${GXS_BASE:-gx22le}
ARMS=${*:-"x2 lr2 m8 lr05 ema b8k sw1 es02 dT20 dT14 stab cc05 ssr02 dp85"}
run() {  # $1 = arm name, $2 = baseline
  a=$1
  until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
  echo "$a train start $(date '+%m-%d %H:%M')" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/v3/gxs/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "$a FAILED train $(date '+%m-%d %H:%M')" >> $L; return 1; }
  until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
  test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --ztrop $Z --model-out $a > data/kit/v3/gxs/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "$a FAILED bench $(date '+%m-%d %H:%M')" >> $L; return 1; }
  test -e data/kit/v3/gxs/score_$a.log || eval $P scripts/global/v3_e_score.py $2 $a > data/kit/v3/gxs/score_$a.log 2>&1
  echo "$a scored: $(grep '^DONE' data/kit/v3/gxs/score_$a.log) $(date '+%m-%d %H:%M')" >> $L
}
test -e data/kit/v3/gxs/score_noise_s200_vs_s100.log || eval $P scripts/global/v3_e_score.py gx22le_s100 gx22le_s200 > data/kit/v3/gxs/score_noise_s200_vs_s100.log 2>&1
for k in $ARMS; do
  run gxs_${k}_s100 ${B}_s100 || continue
  if grep -q "^DONE gxs_${k}_s100 PASS" data/kit/v3/gxs/score_gxs_${k}_s100.log; then
    c=configs/rebuild/gxs_${k}_s200.toml
    test -e $c || sed -e 's/^seed = 100$/seed = 200/' -e "1s/gxs_${k}_s100/gxs_${k}_s200 (seed-200 confirm)/" configs/rebuild/gxs_${k}_s100.toml > $c
    grep -q "^seed = 200$" $c && run gxs_${k}_s200 ${B}_s200
  fi
done
echo "GXS chain done $(date '+%m-%d %H:%M')" >> $L
