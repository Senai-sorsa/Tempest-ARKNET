cd /c/Users/Senai/Tempest-ARKNET
# T8b: GRUAN obs-noise scoring. T only (RS41), wind RS41 (incl. smoothing, upper bound), wind RS92 (instrument, lower bound). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 nice -n 10 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
ram 6000000
echo "T8 start $(date +%H:%M)" >> $L
for a in dev_gram26m sb4_ee t43_am_daily; do
  test -e data/kit/rebuild/t8T_$a.npz   || eval $P scripts/global/obs_noise.py $a t8T_$a T RS41 1 >> data/kit/rebuild/t8_noise.log 2>&1
  test -e data/kit/rebuild/t8w41_$a.npz || eval $P scripts/global/obs_noise.py $a t8w41_$a u,v RS41 1 >> data/kit/rebuild/t8_noise.log 2>&1
  test -e data/kit/rebuild/t8w92_$a.npz || eval $P scripts/global/obs_noise.py $a t8w92_$a u,v RS92 1 >> data/kit/rebuild/t8_noise.log 2>&1
done
for f in t8T t8w41 t8w92; do for a in dev_gram26m sb4_ee t43_am_daily; do test -e data/kit/rebuild/${f}_$a.npz || { echo "T8 failed: ${f}_$a $(date +%H:%M)" >> $L; exit 1; }; done; done
ram 6000000
test -e data/kit/rebuild/exp_T8.log || eval $P scripts/global/t8_score.py dev_gram26m sb4_ee t43_am_daily -- clean t8T t8w41 t8w92 > data/kit/rebuild/exp_T8.log 2>&1
grep -q Traceback data/kit/rebuild/exp_T8.log && echo "T8 failed: score $(date +%H:%M)" >> $L || echo "T8 scored $(date +%H:%M)" >> $L
