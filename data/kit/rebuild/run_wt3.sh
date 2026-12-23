cd /c/Users/Senai/Tempest-ARKNET
# WT3: WT2 cells95t spread shrink learned in-model (depart_zone_scale u/v by zone), 2 arms in sequence. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrh_ee.npz
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
until [ -e models/rebuild/qbo1b_anchor12k.pt ] || grep -q "QBO1b failed" $L; do sleep 120; done
for a in wt3a_trop55 wt3b_trop55mid60; do
  slot; echo "WT3 $a start $(date +%H:%M)" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "WT3 failed: train $a $(date +%H:%M)" >> $L; continue; }
  echo "$a trained $(date +%H:%M)" >> $L
  ram 6000000
  test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || echo "WT3 failed: bench $a $(date +%H:%M)" >> $L
done
test -e data/kit/rebuild/wt3a_trop55.npz && test -e data/kit/rebuild/wt3b_trop55mid60.npz || { echo "WT3 failed: missing arm $(date +%H:%M)" >> $L; exit 1; }
ram 6000000
A="sb4_ee wt2_sb4_cells95t wt3a_trop55 wt3b_trop55mid60"
test -e data/kit/rebuild/exp_WT3.log || eval $P scripts/global/rebuild_t46_score.py $A > data/kit/rebuild/exp_WT3.log 2>&1
test -e data/kit/rebuild/exp_zone_WT3.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_WT3.log 2>&1
test -e data/kit/rebuild/exp_qbo_WT3.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_WT3.log 2>&1
echo "WT3 scored $(date +%H:%M)" >> $L
