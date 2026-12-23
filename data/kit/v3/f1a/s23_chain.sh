# S2-3 full F1a run chain (2026-12-16). Waits for the D6 pull to log "2021 done", caches 2011-2021, then appends the S2-3 arms
# to the V3 spool (train 1991-2019, check 2020-21; DEV 2022-23 and later untouched). Rule = scripts/global/f1a_rule.py (set before).
#   S23|f1a_s23_b      base: all years for T and winds (no era split)
#   S23|f1a_s23_c      --t-from 2005                  vs b
#   S23|f1a_s23_d      --t-from 2005 --t-from-uv-above 60000   vs c
cd /c/Users/Senai/Tempest-ARKNET
L=data/kit/v3/f1a/s23_chain.log
S=data/kit/v3/spool
echo "$(date '+%m-%d %H:%M') wait for D6 2021" >> $L
until grep -q "^2021 done\|2021 done" data/raw/fetch_d6_merra2.log; do sleep 300; done
until [ "$(powershell -c "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)" | tr -d '\r')" -ge 4 ]; do sleep 120; done
echo "$(date '+%m-%d %H:%M') cache 2011-2021" >> $L
PYTHONPATH=. OMP_NUM_THREADS=4 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_cache.py --years 2011 2021 >> data/kit/v3/f1a_cache_f.log 2>&1
for y in $(seq 2011 2021); do [ -e data/kit/v3/f1a/cache/$y.npz ] || { echo "$(date '+%m-%d %H:%M') cache $y missing -> stop" >> $L; exit 1; }; done
B="--train 1991 2019 --check 2020 2021 --dropout 0.1"
cat >> $S/queue.txt <<Q
S23|f1a_s23_b|f1a_s23_b|$B
S23|f1a_s23_c|f1a_s23_b|$B --t-from 2005
S23|f1a_s23_d|f1a_s23_c|$B --t-from 2005 --t-from-uv-above 60000
Q
echo "$(date '+%m-%d %H:%M') S23 arms queued" >> $L
grep -q "spool done" $S/verdicts.log && [ "$(tail -1 $S/verdicts.log | grep -c 'spool done')" = 1 ] && { (nohup bash $S/run_f1a_spool.sh >> $S/runner.log 2>&1 &); echo "$(date '+%m-%d %H:%M') spool relaunched" >> $L; }
echo "$(date '+%m-%d %H:%M') chain done" >> $L
