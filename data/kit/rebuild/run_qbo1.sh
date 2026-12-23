cd /c/Users/Senai/Tempest-ARKNET
# QBO1: QBO phase as a main-network input (copies qbo30_nl/qbo50_nl), base + SB4-recipe ft. GPU-slot gated. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
for s in rebuild_g4v3_1M_vfad_ee rebuild_balloon_ft_uvrh_ee; do
  ram 7000000; test -e data/train/${s}_qnl.npz || eval $P -u scripts/global/add_dup_feature.py data/train/$s.npz data/train/${s}_qnl.npz qbo30 qbo50 >> data/kit/rebuild/qbo1_overlay.log 2>&1
  test -e data/train/${s}_qnl.npz || { echo "QBO1 failed: overlay $s $(date +%H:%M)" >> $L; exit 1; }
done
echo "QBO1 overlays built $(date +%H:%M)" >> $L
slot; echo "QBO1 start $(date +%H:%M)" >> $L
test -e models/rebuild/qbo1_base.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_ee_qnl.npz --out models/rebuild/qbo1_base.pt --max-year 2021 --min-year 1991 --config configs/rebuild/qbo1_base.toml > data/kit/rebuild/train_qbo1_base.log 2>&1
test -e models/rebuild/qbo1_base.pt || { echo "QBO1 failed: base train $(date +%H:%M)" >> $L; exit 1; }
echo "qbo1_base trained $(date +%H:%M)" >> $L
slot
test -e models/rebuild/qbo1_ft.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_ee_qnl.npz --out models/rebuild/qbo1_ft.pt --max-year 2021 --min-year 1991 --config configs/rebuild/qbo1_ft.toml > data/kit/rebuild/train_qbo1_ft.log 2>&1
test -e models/rebuild/qbo1_ft.pt || { echo "QBO1 failed: ft train $(date +%H:%M)" >> $L; exit 1; }
echo "qbo1_ft trained $(date +%H:%M)" >> $L
for a in qbo1_base qbo1_ft; do
  ram 6000000; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "QBO1 failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
done
ram 6000000
test -e data/kit/rebuild/exp_QBO1.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee sb4_ee_s100 qbo1_base qbo1_ft > data/kit/rebuild/exp_QBO1.log 2>&1
test -e data/kit/rebuild/exp_qbo_QBO1.log || eval $P scripts/global/rebuild_qbo_score.py sb4_ee i7e_sb4mix qbo1_base qbo1_ft > data/kit/rebuild/exp_qbo_QBO1.log 2>&1
test -e data/kit/rebuild/exp_zone_QBO1.log || eval $P scripts/global/rebuild_zone_score.py sb4_ee qbo1_ft > data/kit/rebuild/exp_zone_QBO1.log 2>&1
echo "QBO1 scored $(date +%H:%M)" >> $L
