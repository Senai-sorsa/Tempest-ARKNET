cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16
echo "$(date '+%F %T') start pytest_s1177_v1 (full, 16 threads: test_flags_off golden is thread-count dependent)" >> data/kit/v3/gxs/chain.log
nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider > data/kit/v3/upper/laneE/pytest_s1177_v1.log 2>&1
echo "$(date '+%F %T') pytest_s1177_v1 rc=$?" >> data/kit/v3/gxs/chain.log
