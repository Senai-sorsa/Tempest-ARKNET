cd /c/Users/Senai/Tempest-ARKNET
# I5g (I5 ladder rung 7): I5e + climatological 1 km wind x slope (TFU_NAMES); base i5g_base, fine-tune i5g_ft (I5f recipe, zmin 11 km). Starts after I5f2's i5f_ft has a slot. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
until grep -q done $S/mk_tfu_base.log 2>/dev/null; do sleep 60; done
test -e data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25_tfu.npz -a -e data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25_tfu.npz || { echo "I5g failed: overlays $(date +%H:%M)" >> $L; exit 1; }
until grep -qE "I5f2 (i5f_ft start|failed)" $L; do sleep 120; done
slot; echo "I5g start $(date +%H:%M)" >> $L
test -e models/rebuild/i5g_base.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25_tfu.npz --out models/rebuild/i5g_base.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i5g_base.toml > data/kit/rebuild/train_i5g_base.log 2>&1
test -e models/rebuild/i5g_base.pt || { echo "I5g failed: base train $(date +%H:%M)" >> $L; exit 1; }
echo "i5g_base trained $(date +%H:%M)" >> $L
test -e models/rebuild/i5g_ft.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25_tfu.npz --out models/rebuild/i5g_ft.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i5g_ft.toml > data/kit/rebuild/train_i5g_ft.log 2>&1
test -e models/rebuild/i5g_ft.pt || { echo "I5g failed: ft train $(date +%H:%M)" >> $L; exit 1; }
echo "i5g_ft trained $(date +%H:%M)" >> $L
for a in i5g_base i5g_ft; do
  ram 6000000
  test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "I5g failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
done
until grep -qE "I5f2 (scored|failed)" $L; do sleep 120; done
A="sb11n_anchor11k_taper4500 i5e_base i5g_base i5e_ft i5e_ft_s100 i5f_ft i5g_ft"
for x in $A; do test -e data/kit/rebuild/$x.npz || A=$(echo $A | sed "s/\b$x\b//"); done
test -e data/kit/rebuild/exp_I5g.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 $A > data/kit/rebuild/exp_I5g.log 2>&1
test -e data/kit/rebuild/exp_zone_I5g.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_I5g.log 2>&1
test -e data/kit/rebuild/exp_qbo_I5g.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_I5g.log 2>&1
test -e data/kit/rebuild/exp_I5g_oro.log || eval $P $S/oro_split.py $A > data/kit/rebuild/exp_I5g_oro.log 2>&1
echo "I5g scored $(date +%H:%M)" >> $L
