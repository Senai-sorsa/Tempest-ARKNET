cd /c/Users/Senai/Tempest-ARKNET
# V3 2.10 s1.140 (2026-12-22): dr.25 stable T target from 500 m (depart_stab_n2 2e-5, zmin 500), seeds 100 / 200,
# each scored with E_WORSE_ALL=1 vs gxs_lr4nf4k of the same seed. Rule in configs/rebuild/gxs_dr25_s100.toml and the s1.140 row.
# Helpers from scripts/queue/lib.sh (same as gemq51's: wait for RAM / GPU temp, never overwrite); nice + 4 BLAS threads per the rulebook.
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 nice .venv/Scripts/python -W ignore"
source scripts/queue/lib.sh
idea stable-target-500m || exit 1
for s in 100 200; do
  train gxs_dr25_s$s && bench gxs_dr25_s$s dev && bench gxs_dr25_s$s b5 || continue
  E_WORSE_ALL=1 score gxs_dr25_s${s}_all gxs_lr4nf4k_s$s gxs_dr25_s$s
done
done_mark gemq52
