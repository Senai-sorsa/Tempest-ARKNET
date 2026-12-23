cd /c/Users/Senai/Tempest-ARKNET
# DP2c: RA77i obs-sigma variants (wind trusted less) vs RA77b on the D25 pad, 2022 + 2023; scoring only. nohup bash <file> &
L=data/kit/rebuild/chain_DP2.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
R=data/kit/rebuild
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
echo "DP2c start $(date +%H:%M)" >> $L
for w in 1 1.5; do for y in 2022 2023; do
  F=$R/ra77_asos_pad_${y}_d25.csv
  m=ra77i_obs_d25_${y#20}_w${w/./}t8
  ram 6000000; test -e $R/$m.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/ra77i_obs.pt --raw --obs pad --obs-year $y --obs-sigma $w,$w,8,1 --obs-file $F --model-out $m > $R/bench_$m.log 2>&1
  test -e $R/$m.npz || { echo "DP2c failed: $m $(date +%H:%M)" >> $L; exit 1; }
done; done
echo "DP2c benched $(date +%H:%M)" >> $L
