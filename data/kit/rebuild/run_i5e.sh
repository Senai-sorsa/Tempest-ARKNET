cd /c/Users/Senai/Tempest-ARKNET
# I5e (I5 ladder rung 5): I5d + directional slope at +-25 km; base i5e_base, fine-tune i5e_ft (SB11k recipe). Starts after I5ds scores. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
until grep -q done $S/mk_tfd25_base.log 2>/dev/null; do sleep 60; done
test -e data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz -a -e data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz || { echo "I5e failed: overlays $(date +%H:%M)" >> $L; exit 1; }
until grep -qE "I5ds (scored|failed)" $L; do sleep 120; done
slot; echo "I5e start $(date +%H:%M)" >> $L
test -e models/rebuild/i5e_base.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz --out models/rebuild/i5e_base.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i5e_base.toml > data/kit/rebuild/train_i5e_base.log 2>&1
test -e models/rebuild/i5e_base.pt || { echo "I5e failed: base train $(date +%H:%M)" >> $L; exit 1; }
echo "i5e_base trained $(date +%H:%M)" >> $L
test -e models/rebuild/i5e_ft.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz --out models/rebuild/i5e_ft.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i5e_ft.toml > data/kit/rebuild/train_i5e_ft.log 2>&1
test -e models/rebuild/i5e_ft.pt || { echo "I5e failed: ft train $(date +%H:%M)" >> $L; exit 1; }
echo "i5e_ft trained $(date +%H:%M)" >> $L
for a in i5e_base i5e_ft; do
  ram 6000000
  test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "I5e failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
done
until grep -qE "I5ds (scored|failed)" $L; do sleep 120; done
test -e data/kit/rebuild/exp_I5e.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb11k_anchor12k_taper4500 i5d_base i5e_base i5d_ft i5d_ft_s100 i5e_ft > data/kit/rebuild/exp_I5e.log 2>&1
test -e data/kit/rebuild/exp_zone_I5e.log || eval $P scripts/global/rebuild_zone_score.py sb11k_anchor12k_taper4500 i5d_ft i5e_ft > data/kit/rebuild/exp_zone_I5e.log 2>&1
test -e data/kit/rebuild/exp_I5e_oro.log || eval $P $S/oro_split.py i5d_base i5e_base sb11k_anchor12k_taper4500 i5d_ft i5d_ft_s100 i5e_ft > data/kit/rebuild/exp_I5e_oro.log 2>&1
echo "I5e scored $(date +%H:%M)" >> $L
