cd /c/Users/Senai/Tempest-ARKNET
# SB11p (2026-12-06 11:0x): i5f_ft recipe + RH anchor fading out 11 -> 14 km; trains after I5fs is scored; IGRA + GRUAN truth. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
D=data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz
a=sb11p_i5f_rhfade3k
until grep -qE "I5fs (scored|failed)" $L; do sleep 120; done
slot; echo "SB11p start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "SB11p failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
for m in $a i5f_ft; do
  ram 6000000; test -e data/kit/rebuild/$m.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$m.pt --raw --model-out $m > data/kit/rebuild/bench_$m.log 2>&1
  ram 6000000; test -e data/kit/rebuild/rh_$m.npz || eval $P -u scripts/global/rebuild_rh.py model --pt models/rebuild/$m.pt --raw --model-out rh_$m > data/kit/rebuild/bench_rh_$m.log 2>&1
  ram 7000000; test -e data/kit/rebuild/gru_$m.npz || eval $P -u scripts/global/rebuild_bench.py model --tag gru --pt models/rebuild/$m.pt --raw --model-out gru_$m > data/kit/rebuild/bench_gru_$m.log 2>&1
  ram 7000000; test -e data/kit/rebuild/rhgru_$m.npz || eval $P -u scripts/global/rebuild_rh.py model --tag gru --pt models/rebuild/$m.pt --raw --model-out rhgru_$m > data/kit/rebuild/bench_rhgru_$m.log 2>&1
  test -e data/kit/rebuild/$m.npz -a -e data/kit/rebuild/rh_$m.npz -a -e data/kit/rebuild/gru_$m.npz -a -e data/kit/rebuild/rhgru_$m.npz || { echo "SB11p failed: bench $m $(date +%H:%M)" >> $L; exit 1; }
done
A="sb11n_anchor11k_taper4500 sb11o_anchor11k_rh i5f_ft $a"
test -e data/kit/rebuild/exp_SB11p.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 $A > data/kit/rebuild/exp_SB11p.log 2>&1
test -e data/kit/rebuild/exp_zone_SB11p.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_SB11p.log 2>&1
test -e data/kit/rebuild/exp_qbo_SB11p.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_SB11p.log 2>&1
test -e data/kit/rebuild/exp_RH_SB11p.log || eval $P scripts/global/rebuild_rh.py score rh_sb11n_anchor11k_taper4500 rh_sb11o_anchor11k_rh rh_i5f_ft rh_$a rh_dev_model clim > data/kit/rebuild/exp_RH_SB11p.log 2>&1
G="sb11n_anchor11k_taper4500 sb11o_anchor11k_rh i5f_ft $a"
test -e data/kit/rebuild/exp_GRU_RH_SB11p.log || eval $P scripts/global/rebuild_rh.py score --tag gru --var RH $(for m in $G; do printf "rhgru_%s " $m; done) > data/kit/rebuild/exp_GRU_RH_SB11p.log 2>&1
test -e data/kit/rebuild/exp_GRU_T_SB11p.log || eval $P scripts/global/rebuild_rh.py score --tag gru --var T $(for m in $G; do printf "gru_%s " $m; done) > data/kit/rebuild/exp_GRU_T_SB11p.log 2>&1
echo "SB11p scored $(date +%H:%M)" >> $L
