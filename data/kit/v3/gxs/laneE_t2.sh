cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=.
C=data/kit/v3/gxs/chain.log
# never run pytest while a scoring job runs: wait for the GPU queue step (train, bench, score) to finish
until grep -q "gemq58 done" $C; do sleep 60; done
L=data/kit/v3/upper/laneE/pytest_s1179_v1.log
echo "$(date '+%Y-%m-%d %H:%M:%S') start pytest_s1179_v1 (full, 16 threads: test_flags_off golden is thread-count dependent)" >> $C
OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $L 2>&1
echo "$(date '+%Y-%m-%d %H:%M:%S') pytest_s1179_v1 rc=$? log=$L" >> $C
L=data/kit/v3/upper/laneE/s1179_judge_v1.log
echo "s1179 judge (learned T shape: base / CK / S, n 96, seeds 0 1, SABER DEV + lidar 2000-21) start $(date '+%m-%d %H:%M') log=$L" >> $C
t0=$(date +%s)
OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 nice -n 19 .venv/Scripts/python.exe scripts/global/v3_s1179_tshape_judge.py --out data/kit/v3/upper/laneE/s1179_judge_v1.json > $L 2>&1
echo "s1179 judge rc=$? secs=$(( $(date +%s) - t0 )) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t2 done $(date '+%m-%d %H:%M')" >> $C
