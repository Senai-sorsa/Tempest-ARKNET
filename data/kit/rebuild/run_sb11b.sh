cd /c/Users/Senai/Tempest-ARKNET
# SB11b + QBO1c: anchor splice fixed (level space). Sequential on one GPU slot. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
for x in "sb11b_anchor12k data/train/rebuild_balloon_ft_uvrh_ee.npz" "qbo1c_anchor12k data/train/rebuild_balloon_ft_uvrh_ee_qnl.npz"; do
  set -- $x; a=$1; D=$2
  slot; echo "SB11b $a start $(date +%H:%M)" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "SB11b failed: train $a $(date +%H:%M)" >> $L; continue; }
  echo "$a trained $(date +%H:%M)" >> $L
  ram 6000000
  test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || echo "SB11b failed: bench $a $(date +%H:%M)" >> $L
done
test -e data/kit/rebuild/sb11b_anchor12k.npz && test -e data/kit/rebuild/qbo1c_anchor12k.npz || { echo "SB11b failed: missing arm $(date +%H:%M)" >> $L; exit 1; }
until [ -e data/kit/rebuild/qbo1b_anchor12k.npz ] || grep -q "QBO1b failed" $L; do sleep 120; done
ram 6000000
A="sb4_ee qbo1_base qbo1_ft sb10_uvT12 sb11_anchor12k sb11b_anchor12k qbo1c_anchor12k"
test -e data/kit/rebuild/exp_SB11b.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 $A > data/kit/rebuild/exp_SB11b.log 2>&1
test -e data/kit/rebuild/exp_zone_SB11b.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_SB11b.log 2>&1
test -e data/kit/rebuild/exp_qbo_SB11b.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_SB11b.log 2>&1
echo "SB11b scored $(date +%H:%M)" >> $L
