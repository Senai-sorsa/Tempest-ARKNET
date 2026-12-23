cd /c/Users/Senai/Tempest-ARKNET
# DP2: RA77b vs RA77i (w2t8) on real METAR with the D25 stations added (ra77_asos_pad_<y>_d25.csv), 2022 + 2023; scoring only, no refit. nohup bash <file> &
L=data/kit/rebuild/chain_DP2.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
R=data/kit/rebuild
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
echo "DP2 start $(date +%H:%M)" >> $L
for y in 2022 2023; do
  F=$R/ra77_asos_pad_${y}_d25.csv
  m=ra77b_obs_d25_${y#20}
  ram 6000000; test -e $R/$m.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/ra77b_obs.pt --raw --obs pad --obs-year $y --obs-file $F --model-out $m > $R/bench_$m.log 2>&1
  test -e $R/$m.npz || { echo "DP2 failed: $m $(date +%H:%M)" >> $L; exit 1; }
  test -e $R/exp_DP2_b_$y.log || eval $P scripts/global/rebuild_obs_eval.py i5f_ft pad=$m file=$F year=$y > $R/exp_DP2_b_$y.log 2>&1
  m=ra77i_obs_d25_${y#20}_w2t8
  ram 6000000; test -e $R/$m.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/ra77i_obs.pt --raw --obs pad --obs-year $y --obs-sigma 2,2,8,1 --obs-file $F --model-out $m > $R/bench_$m.log 2>&1
  test -e $R/$m.npz || { echo "DP2 failed: $m $(date +%H:%M)" >> $L; exit 1; }
  test -e $R/exp_DP2_i_$y.log || eval $P scripts/global/rebuild_obs_eval.py i5f_ft pad=$m file=$F year=$y > $R/exp_DP2_i_$y.log 2>&1
done
echo "DP2 benched $(date +%H:%M)" >> $L
