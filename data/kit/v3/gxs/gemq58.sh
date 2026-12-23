cd /c/Users/Senai/Tempest-ARKNET
# V3 2.10 (2026-12-23 00:30), detached. s1.145 dr.20 seed 100 retry: gemq57's gxs_dr25dr20_s100 train died at 00:00 with CUDA out of memory
# (step ~250, member 2; something else held VRAM then; s200 trains fine at 2.2 GB). Same config, same rule as gemq57. Old log kept as _try1_oom.
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 nice .venv/Scripts/python -W ignore"
source scripts/queue/lib.sh
rows() { local f=$G/report_rows_$1.log; test -e $f && return 0
  qrun $f $P scripts/global/v3_report_rows.py $2 $3; qlog "$1 report rows rc=$? log=$f"; }
waitfor "gemq57 done"
qlog "gemq58 start (s1.145 dr.20 seed 100 retry after OOM)"
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { qlog "gemq58 STOP disk C: < 16 GB free"; done_mark gemq58; exit 1; }
test -e $G/train_gxs_dr25dr20_s100.log && mv $G/train_gxs_dr25dr20_s100.log $G/train_gxs_dr25dr20_s100_try1_oom.log
idea matheron-splice-obs-t,splice-gain-uv || exit 1
train gxs_dr25dr20_s100 && bench gxs_dr25dr20_s100 dev && {
  rows dr25dr20_s100 gxs_dr25_s100 gxs_dr25dr20_s100
  E_WORSE_ALL=1 score gxs_dr25dr20_s100_all gxs_dr25_s100 gxs_dr25dr20_s100; }
idea ""
done_mark gemq58
