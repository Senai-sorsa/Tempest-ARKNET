cd /c/Users/Senai/Tempest-ARKNET
# I5c: terrain inputs (ETOPO tf_sd2/tf_sd8/tf_tpi8) on the SB11h recipe: base i5c_base (I9 + terrain), fine-tune i5c_ft (SB11h from i5c_base). Starts when SB11hs or SB11k has trained and a GPU slot is free. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
until grep -qE "(sb11h_anchor12k_taper6k_s100|sb11k_anchor12k_taper4500) trained|SB11(hs|k) failed" $L; do sleep 120; done; slot; echo "I5c start $(date +%H:%M)" >> $L
test -e models/rebuild/i5c_base.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_tf_ee.npz --out models/rebuild/i5c_base.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i5c_base.toml > data/kit/rebuild/train_i5c_base.log 2>&1
test -e models/rebuild/i5c_base.pt || { echo "I5c failed: base train $(date +%H:%M)" >> $L; exit 1; }
echo "i5c_base trained $(date +%H:%M)" >> $L
test -e models/rebuild/i5c_ft.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_ee_tfs.npz --out models/rebuild/i5c_ft.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i5c_ft.toml > data/kit/rebuild/train_i5c_ft.log 2>&1
test -e models/rebuild/i5c_ft.pt || { echo "I5c failed: ft train $(date +%H:%M)" >> $L; exit 1; }
echo "i5c_ft trained $(date +%H:%M)" >> $L
for a in i5c_base i5c_ft; do
  ram 6000000
  test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "I5c failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
done
until grep -qE "SB11k (scored|failed)" $L; do sleep 120; done
test -e data/kit/rebuild/exp_I5c.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb4_ee i9_base i5c_base sb11h_anchor12k_taper6k i5c_ft > data/kit/rebuild/exp_I5c.log 2>&1
test -e data/kit/rebuild/exp_zone_I5c.log || eval $P scripts/global/rebuild_zone_score.py sb11h_anchor12k_taper6k i5c_ft > data/kit/rebuild/exp_zone_I5c.log 2>&1
echo "I5c scored $(date +%H:%M)" >> $L
