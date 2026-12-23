cd /c/Users/Senai/Tempest-ARKNET
# I5d (I5 ladder rung 4): directional slope tfd_* (ETOPO +-8 km mean / RMS slope east and north) on top of I5c's terrain; base i5d_base, fine-tune i5d_ft (SB11k recipe). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
until grep -q done $S/mk_tfd_base.log 2>/dev/null; do sleep 60; done
test -e data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd.npz -a -e data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd.npz || { echo "I5d failed: overlays $(date +%H:%M)" >> $L; exit 1; }
slot; echo "I5d start $(date +%H:%M)" >> $L
test -e models/rebuild/i5d_base.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd.npz --out models/rebuild/i5d_base.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i5d_base.toml > data/kit/rebuild/train_i5d_base.log 2>&1
test -e models/rebuild/i5d_base.pt || { echo "I5d failed: base train $(date +%H:%M)" >> $L; exit 1; }
echo "i5d_base trained $(date +%H:%M)" >> $L
test -e models/rebuild/i5d_ft.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd.npz --out models/rebuild/i5d_ft.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i5d_ft.toml > data/kit/rebuild/train_i5d_ft.log 2>&1
test -e models/rebuild/i5d_ft.pt || { echo "I5d failed: ft train $(date +%H:%M)" >> $L; exit 1; }
echo "i5d_ft trained $(date +%H:%M)" >> $L
for a in i5d_base i5d_ft; do
  ram 6000000
  test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "I5d failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
done
until grep -qE "SB11l (scored|failed)" $L; do sleep 120; done
test -e data/kit/rebuild/exp_I5d.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb11k_anchor12k_taper4500 i9_base i5c_base i5d_base i5c_ft i5d_ft > data/kit/rebuild/exp_I5d.log 2>&1
test -e data/kit/rebuild/exp_zone_I5d.log || eval $P scripts/global/rebuild_zone_score.py sb11k_anchor12k_taper4500 i5d_ft > data/kit/rebuild/exp_zone_I5d.log 2>&1
test -e data/kit/rebuild/exp_I5d_oro.log || eval $P $S/oro_split.py i9_base i5c_base i5d_base sb11k_anchor12k_taper4500 i5c_ft i5d_ft > data/kit/rebuild/exp_I5d_oro.log 2>&1
echo "I5d scored $(date +%H:%M)" >> $L
