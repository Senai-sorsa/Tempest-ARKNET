cd /c/Users/Senai/Tempest-ARKNET
# V3 2.10 (2026-12-22), detached so it runs on without the agent. s1.142: dr.22 (b) = (a) + depart_lowmode_gain T 0.5/1/1,
# seeds 0 and 100, on the base table of s1.141 and the live (s1.134-patched, committed) code. s1.141 showed (a) keeps the T spread
# (error/spread 5-12 km 1.03 -> 1.06) but leaves the tropical member correlation weak (+0.10 -> 0.00 on s100, unchanged on s0).
# Each arm: dev bench, report rows vs i5e_dr22a and vs i5e_dr00 of the same seed, E_WORSE_ALL=1 score vs i5e_dr22a (plan rule).
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 nice .venv/Scripts/python -W ignore"
source scripts/queue/lib.sh
disk() { [ "${Q_DRY:-0}" = 1 ] && return 0; [ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { qlog "gemq54 STOP disk C: < 16 GB free"; done_mark gemq54; exit 1; }; }
rows() { local f=$G/report_rows_$1.log; test -e $f && return 0
  qrun $f $P scripts/global/v3_report_rows.py $2 $3; qlog "$1 report rows rc=$? log=$f"; }
D=data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz
qlog "gemq54 start (s1.142 dr.22 b)"
idea depart-clean-t || exit 1
for s in 0 100; do
  disk
  train i5e_dr22b_s$s || continue
  bench i5e_dr22b_s$s dev || continue
  rows i5e_dr22b_s$s i5e_dr22a_s$s i5e_dr22b_s$s
  rows i5e_dr22b_s${s}_vs00 i5e_dr00_s$s i5e_dr22b_s$s
  E_WORSE_ALL=1 score i5e_dr22b_s${s}_all i5e_dr22a_s$s i5e_dr22b_s$s
done
idea ""
done_mark gemq54
