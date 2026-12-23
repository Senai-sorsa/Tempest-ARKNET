cd /c/Users/Senai/Tempest-ARKNET
# RA77j: RA77i with 75 % of training rows at the nominal obs error. Synthetic gate (s = 1) + real ASOS obs on a wind x T multiplier grid, 2023 (pick) and 2022 (score). nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz
R=data/kit/rebuild
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
slot; echo "RA77j start $(date +%H:%M)" >> $L
a=ra77j_obs
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > $R/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "RA77j failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "RA77j trained $(date +%H:%M)" >> $L
for s in pad quad sonde; do
  ram 6000000; test -e $R/${a}_$s.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --obs $s --model-out ${a}_$s > $R/bench_${a}_$s.log 2>&1
  test -e $R/${a}_$s.npz || { echo "RA77j failed: bench $s $(date +%H:%M)" >> $L; exit 1; }
done
test -e $R/exp_RA77j.log || eval $P scripts/global/rebuild_obs_eval.py i5f_ft pad=${a}_pad quad=${a}_quad sonde=${a}_sonde > $R/exp_RA77j.log 2>&1
for y in 2023 2022; do
  for w in 1 2; do for k in 4 8; do
    m=${a}_asos${y#20}_w${w}t$k
    ram 6000000; test -e $R/$m.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --obs pad --obs-year $y --obs-sigma $w,$w,$k,1 --obs-file $R/ra77_asos_pad_$y.csv --model-out $m > $R/bench_$m.log 2>&1
    test -e $R/$m.npz || { echo "RA77j failed: bench $m $(date +%H:%M)" >> $L; exit 1; }
    test -e $R/exp_RA77j_r${y#20}_w${w}t$k.log || eval $P scripts/global/rebuild_obs_eval.py i5f_ft pad=$m file=$R/ra77_asos_pad_$y.csv year=$y > $R/exp_RA77j_r${y#20}_w${w}t$k.log 2>&1
  done; done
done
echo "RA77j scored $(date +%H:%M)" >> $L
