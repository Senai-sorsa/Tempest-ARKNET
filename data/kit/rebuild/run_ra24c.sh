cd /c/Users/Senai/Tempest-ARKNET
# RA24c (2026-12-06 15:0x): i5f_ft + shear_vec_es_weight 1.0 / 3.0 (RA24 dose up) (existing opt-in s25 loss; member shear / turning realism). nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
until grep -qE "SB11r (scored|failed)" $L; do sleep 120; done
slot; echo "RA24c start $(date +%H:%M)" >> $L
for a in ra24c_shearves10 ra24c_shearves30; do
  slot; test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "RA24c failed: train $a $(date +%H:%M)" >> $L; exit 1; }
  echo "$a trained $(date +%H:%M)" >> $L
  ram 6000000; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "RA24c failed: bench $a $(date +%H:%M)" >> $L; exit 1; }
done
A="i5f_ft ra24c_shearves10 ra24c_shearves30"
test -e data/kit/rebuild/exp_RA24c.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb4_ee $A > data/kit/rebuild/exp_RA24c.log 2>&1
test -e data/kit/rebuild/exp_zone_RA24c.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_RA24c.log 2>&1
test -e data/kit/rebuild/exp_qbo_RA24c.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_RA24c.log 2>&1
test -e data/kit/rebuild/exp_RA24c_oro.log || eval $P $S/oro_split.py $A > data/kit/rebuild/exp_RA24c_oro.log 2>&1
test -e data/kit/rebuild/exp_RA24c_phys.log || eval $P $S/ra_phys2.py t43_am_daily $A > data/kit/rebuild/exp_RA24c_phys.log 2>&1
echo "RA24c scored $(date +%H:%M)" >> $L
