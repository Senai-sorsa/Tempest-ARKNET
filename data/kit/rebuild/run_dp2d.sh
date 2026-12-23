cd /c/Users/Senai/Tempest-ARKNET
# DP2d: RA77i wind sigma 1.5, T sigma 4 and 16, vs RA77b on the D25 pad, 2022 + 2023; scoring only.
L=data/kit/rebuild/chain_DP2.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
R=data/kit/rebuild
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
echo "DP2d start $(date +%H:%M)" >> $L
for t in 4 16; do for y in 2022 2023; do
  F=$R/ra77_asos_pad_${y}_d25.csv
  m=ra77i_obs_d25_${y#20}_w15t${t}
  ram 6000000; test -e $R/$m.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/ra77i_obs.pt --raw --obs pad --obs-year $y --obs-sigma 1.5,1.5,$t,1 --obs-file $F --model-out $m > $R/bench_$m.log 2>&1
  test -e $R/$m.npz || { echo "DP2d failed: $m $(date +%H:%M)" >> $L; exit 1; }
done; done
echo "DP2d benched $(date +%H:%M)" >> $L
