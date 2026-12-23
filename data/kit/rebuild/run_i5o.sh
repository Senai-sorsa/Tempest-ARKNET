cd /c/Users/Senai/Tempest-ARKNET
# I5o (2026-12-06 17:3x): one-network terrain split (terrain_head_only). Runs beside RA24c once SB11r is scored. nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
until grep -qE "SB11r (scored|failed)" $L; do sleep 120; done
sleep 300; slot; echo "I5o start $(date +%H:%M)" >> $L
test -e models/rebuild/i5o_base.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25_tfuh.npz --out models/rebuild/i5o_base.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i5o_base.toml > data/kit/rebuild/train_i5o_base.log 2>&1
test -e models/rebuild/i5o_base.pt || { echo "I5o failed: base train $(date +%H:%M)" >> $L; exit 1; }
echo "i5o_base trained $(date +%H:%M)" >> $L
slot; test -e models/rebuild/i5o_ft.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25_tfuh.npz --out models/rebuild/i5o_ft.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i5o_ft.toml > data/kit/rebuild/train_i5o_ft.log 2>&1
test -e models/rebuild/i5o_ft.pt || { echo "I5o failed: ft train $(date +%H:%M)" >> $L; exit 1; }
echo "i5o_ft trained $(date +%H:%M)" >> $L
ram 6000000; test -e data/kit/rebuild/i5o_ft.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/i5o_ft.pt --raw --model-out i5o_ft > data/kit/rebuild/bench_i5o_ft.log 2>&1
test -e data/kit/rebuild/i5o_ft.npz || { echo "I5o failed: bench $(date +%H:%M)" >> $L; exit 1; }
until grep -qE "RA24c (scored|failed)" $L; do sleep 120; done
A="i5f_ft i5i_ft i5n_z3k i5o_ft"
test -e data/kit/rebuild/exp_I5o.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 $A > data/kit/rebuild/exp_I5o.log 2>&1
test -e data/kit/rebuild/exp_zone_I5o.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_I5o.log 2>&1
test -e data/kit/rebuild/exp_qbo_I5o.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_I5o.log 2>&1
test -e data/kit/rebuild/exp_I5o_oro.log || eval $P $S/oro_split.py $A > data/kit/rebuild/exp_I5o_oro.log 2>&1
test -e data/kit/rebuild/exp_I5o_phys.log || eval $P $S/ra_phys2.py t43_am_daily $A > data/kit/rebuild/exp_I5o_phys.log 2>&1
echo "I5o scored $(date +%H:%M)" >> $L
