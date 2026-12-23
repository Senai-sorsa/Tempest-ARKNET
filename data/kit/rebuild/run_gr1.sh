cd /c/Users/Senai/Tempest-ARKNET
# GR1 (user 2026-12-06: GRUAN for training, as the BUFR A/B): A/B pairs from gruan_pairs.py --out-a. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
echo "GR1 start $(date +%H:%M)" >> $L
for X in A B; do
  x=$(echo $X | tr A-Z a-z); B=data/train/rebuild_balloon_ft_uvrh_gru${X}2.npz; D=data/train/rebuild_balloon_ft_uvrh_gru${X}2_ee.npz
  ram 7000000; test -e $B || eval $P -u scripts/global/build_balloon_ft.py --pairs data/train/balloon_pairs_gru${X}2.npz --vars u,v,RH --base data/train/rebuild_g4v3_1M_vfad.npz --out $B > data/kit/rebuild/build_gr1$x.log 2>&1
  test -e $B || { echo "GR1 failed: build $X $(date +%H:%M)" >> $L; exit 1; }
  ram 5000000; test -e $D || eval $P -u scripts/global/add_eesc_feature.py $B $D >> data/kit/rebuild/build_gr1$x.log 2>&1
  test -e $D || { echo "GR1 failed: overlay $X $(date +%H:%M)" >> $L; exit 1; }
done
eval $P /c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad/gr1_check.py >> data/kit/rebuild/build_gr1b.log 2>&1 || { echo "GR1 failed: row check $(date +%H:%M)" >> $L; exit 1; }
for x in a b; do
  a=gr1${x}_sb11n; D=data/train/rebuild_balloon_ft_uvrh_gru$(echo $x | tr a-z A-Z)2_ee.npz
  slot; echo "GR1 $a start $(date +%H:%M)" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "GR1 failed: train $a $(date +%H:%M)" >> $L; exit 1; }
  echo "$a trained $(date +%H:%M)" >> $L
  ram 6000000; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "GR1 failed: bench $a $(date +%H:%M)" >> $L; exit 1; }
  ram 6000000; test -e data/kit/rebuild/rh_$a.npz || eval $P -u scripts/global/rebuild_rh.py model --pt models/rebuild/$a.pt --raw --model-out rh_$a > data/kit/rebuild/bench_rh_$a.log 2>&1
done
A="sb4_ee sb11n_anchor11k_taper4500 sb11n_anchor11k_taper4500_s100 gr1a_sb11n gr1b_sb11n"
test -e data/kit/rebuild/exp_GR1.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 $A > data/kit/rebuild/exp_GR1.log 2>&1
test -e data/kit/rebuild/exp_zone_GR1.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_GR1.log 2>&1
test -e data/kit/rebuild/exp_qbo_GR1.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_GR1.log 2>&1
test -e data/kit/rebuild/exp_RH_GR1.log || eval $P scripts/global/rebuild_rh.py score rh_gr1a_sb11n rh_gr1b_sb11n rh_dev_model clim > data/kit/rebuild/exp_RH_GR1.log 2>&1
echo "GR1 scored $(date +%H:%M)" >> $L
