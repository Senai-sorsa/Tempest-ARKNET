cd /c/Users/Senai/Tempest-ARKNET
# V3 2.10 (2026-12-22 19:2x), detached so it runs on without the agent. s1.144 dr.37: gxs_dr37_s100 = gxs_dr25_s100 (setup of s1.143:
# s1.142 FAIL, no base arm won, init stays i5e_base; dr.25 keys on since s1.140 PASS) + cross_tie_weight 0.3, live (s1.134-patched) code,
# default fine-tune data. Dev bench, report rows vs gxs_dr25_s100, E_WORSE_ALL=1 score vs gxs_dr25_s100 (rule in the config and the dr.37 row).
# The member tie gap (25-55 deg) is read from the bench file after the run.
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 nice .venv/Scripts/python -W ignore"
source scripts/queue/lib.sh
disk() { [ "${Q_DRY:-0}" = 1 ] && return 0; [ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { qlog "gemq55 STOP disk C: < 16 GB free"; done_mark gemq55; exit 1; }; }
rows() { local f=$G/report_rows_$1.log; test -e $f && return 0
  qrun $f $P scripts/global/v3_report_rows.py $2 $3; qlog "$1 report rows rc=$? log=$f"; }
qlog "gemq55 start (s1.144 dr.37)"
idea wind-temp-tie-loss || exit 1
disk
train gxs_dr37_s100 && bench gxs_dr37_s100 dev && {
  rows dr37_s100 gxs_dr25_s100 gxs_dr37_s100
  E_WORSE_ALL=1 score gxs_dr37_s100_all gxs_dr25_s100 gxs_dr37_s100; }
idea ""
done_mark gemq55
