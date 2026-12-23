cd /c/Users/Senai/Tempest-ARKNET
# RV1m: ra78h_tz1k fine-tune + opt-in ensemble-mean terms (a = mean MSE, b = mean slope). nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_RV1m3.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ]; do sleep 85; done; }
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25.npz
until grep -qE "DP10 judged|failed" data/kit/rebuild/chain_DP10.log 2>/dev/null; do sleep 120; done
for a in rv1m_e; do
  slot; echo "$a start $(date +%H:%M)" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "$a failed: train $(date +%H:%M)" >> $L; continue; }
  echo "$a trained $(date +%H:%M)" >> $L
  test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "$a failed: bench $(date +%H:%M)" >> $L; continue; }
  test -e data/kit/rebuild/exp_$a.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee i5f_ft ra78h_tz1k $a > data/kit/rebuild/exp_$a.log 2>&1
  echo "$a scored $(date +%H:%M)" >> $L
done
echo "RV1m3 done $(date +%H:%M)" >> $L
