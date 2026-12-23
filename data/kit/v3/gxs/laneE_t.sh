cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=.
# wait for the full pytest (never score while pytest runs)
until grep -q "pytest_s1177_v1 rc=" data/kit/v3/gxs/chain.log; do sleep 60; done
L=data/kit/v3/upper/laneE/s1177_judge_v1.log
echo "s1177 judge (F1a T height curve: base / C / CK, SABER DEV + lidar 2000-21) start $(date '+%m-%d %H:%M') log=$L" >> data/kit/v3/gxs/chain.log
t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe scripts/global/v3_s1177_tcurve_judge.py --out data/kit/v3/upper/laneE/s1177_judge_v1.json > $L 2>&1
echo "s1177 judge rc=$? secs=$(( $(date +%s) - t0 )) $(date '+%m-%d %H:%M')" >> data/kit/v3/gxs/chain.log
