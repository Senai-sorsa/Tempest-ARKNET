cd /c/Users/Senai/Tempest-ARKNET
# V3 2.6 noise-FAIL confirms (rule set before any arm scored): seed-200 retrain of each listed arm vs gx22le_s200. Runs after followups2.sh ends.
# Usage: nohup bash data/kit/v3/gxs/confirm_noisefail.sh arm1 arm2 ... > /dev/null 2>&1 &
until grep -q "^followups2 scored" data/kit/v3/gxs/chain.log; do sleep 120; done
L=data/kit/v3/gxs/chain.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
for k in "$@"; do
  a=gxs_${k}_s200
  echo "$a train start $(date '+%m-%d %H:%M')" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/v3/gxs/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "$a FAILED train" >> $L; continue; }
  test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --ztrop $Z --model-out $a > data/kit/v3/gxs/bench_$a.log 2>&1
  test -e data/kit/v3/gxs/score_$a.log || eval $P scripts/global/v3_e_score.py gx22le_s200 $a > data/kit/v3/gxs/score_$a.log 2>&1
  echo "$a scored: $(grep '^DONE' data/kit/v3/gxs/score_$a.log) $(date '+%m-%d %H:%M')" >> $L
done
echo "noisefail confirms done $(date '+%m-%d %H:%M')" >> $L
