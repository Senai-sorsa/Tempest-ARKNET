cd /c/Users/Senai/Tempest-ARKNET
# V3 2.10 (2026-12-23 02:15), detached. s1.145 dr.20 seed 100, try 3: gemq58's retry died at 01:44 (step ~3750/4000, backward) with CUDA out of memory,
# try 1 at step 250. s200 trains at 2.2 GB, so another process held VRAM. Fix: expandable_segments (less fragmentation) and wait for < 1.5 GB VRAM in use.
# Old logs kept as _try1_oom / _try2_oom. Same config, same rule as gemq57.
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 nice .venv/Scripts/python -W ignore"
source scripts/queue/lib.sh
rows() { local f=$G/report_rows_$1.log; test -e $f && return 0
  qrun $f $P scripts/global/v3_report_rows.py $2 $3; qlog "$1 report rows rc=$? log=$f"; }
waitfor "gemq58 done"
qlog "gemq59 start (s1.145 dr.20 seed 100 try 3 after 2 OOMs, expandable_segments)"
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { qlog "gemq59 STOP disk C: < 16 GB free"; done_mark gemq59; exit 1; }
for i in $(seq 1 120); do u=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1); [ "${u:-0}" -lt 1500 ] && break; sleep 30; done
qlog "gemq59 VRAM in use before train ${u} MiB"
test -e $G/train_gxs_dr25dr20_s100.log && mv $G/train_gxs_dr25dr20_s100.log $G/train_gxs_dr25dr20_s100_try2_oom.log
idea matheron-splice-obs-t,splice-gain-uv || exit 1
train gxs_dr25dr20_s100 && bench gxs_dr25dr20_s100 dev && {
  rows dr25dr20_s100 gxs_dr25_s100 gxs_dr25dr20_s100
  E_WORSE_ALL=1 score gxs_dr25dr20_s100_all gxs_dr25_s100 gxs_dr25dr20_s100; }
idea ""
done_mark gemq59
