cd /c/Users/Senai/Tempest-ARKNET
# I5es + I5f (re-based on I5e, 2026-12-06 08:3x): seed check of i5e_ft (seed 100) and i5f_ft (I5e + SB11n anchor zmin 11 km). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
D=data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz
until grep -qE "SB11o .* start|SB11o failed" $L; do sleep 60; done   # SB11o takes its slot first
for a in i5e_ft_s100 i5f_ft; do
  slot; echo "I5f2 $a start $(date +%H:%M)" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "I5f2 failed: train $a $(date +%H:%M)" >> $L; exit 1; }
  echo "$a trained $(date +%H:%M)" >> $L
  ram 6000000; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "I5f2 failed: bench $a $(date +%H:%M)" >> $L; exit 1; }
done
A="sb11n_anchor11k_taper4500 i5d_ft i5d_ft_s100 i5e_ft i5e_ft_s100 i5f_ft"
test -e data/kit/rebuild/exp_I5f.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb4_ee $A > data/kit/rebuild/exp_I5f.log 2>&1
test -e data/kit/rebuild/exp_zone_I5f.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_I5f.log 2>&1
test -e data/kit/rebuild/exp_qbo_I5f.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_I5f.log 2>&1
test -e data/kit/rebuild/exp_I5f_oro.log || eval $P $S/oro_split.py $A > data/kit/rebuild/exp_I5f_oro.log 2>&1
echo "I5f2 scored $(date +%H:%M)" >> $L
