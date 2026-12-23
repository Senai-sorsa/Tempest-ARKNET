cd /c/Users/Senai/Tempest-ARKNET
# V3 2.10 (2026-12-22), detached so it runs on without the agent. After gemq52 (s1.140, dr.25):
#  1. report rows (s1.132 script) for gxs_dr25_s100 / _s200 vs gxs_lr4nf4k of the same seed
#  2. s1.134 GPU smoke, part 1: gxs_lr4nf4k_s100 config, 250 steps, live (old) code twice (old vs old2 = GPU noise)
#  3. s1.134: apply data/kit/v3/gxs/s1134_wt.diff (pregrace.patch + tie.patch + s1.133 resume hash + tests; full pytest passed on
#     the worktree with the live data and assets) to the live tree, only if the four files are still as in e661490 and
#     `git apply --check` passes. Otherwise the patched worktree code is used through python -P (train only; bench then runs live code).
#  4. smoke part 2: same 250 steps on the patched code; compare -> EQUAL / DIFF in chain.log
#  5. s1.135 prerequisite: b5 bench of i5e_base
#  6. s1.141: dr.22 (a) x dr.23 2x2 bases, seeds 0 and 100, all 8 on the patched code (i5e_base is from 12-06 code, so it is not
#     reused as i5e_dr00_s0); each arm: dev bench, report rows, E_WORSE_ALL=1 score vs i5e_dr00 of the same seed.
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 nice .venv/Scripts/python -W ignore"
source scripts/queue/lib.sh
PN="PYTHONPATH=/c/Users/Senai/Tempest-ARKNET_wt210 PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 nice .venv/Scripts/python -P -W ignore"
PF="tempest/generator/train.py tempest/generator/s25_losses.py tests/test_v3_resume.py tests/test_v3_s1_63.py"
disk() { [ "${Q_DRY:-0}" = 1 ] && return 0; [ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { qlog "gemq53 STOP disk C: < 16 GB free"; done_mark gemq53; exit 1; }; }
rows() {  # $1 log tag, $2 base, $3 arm (report-only, s1.132)
  local f=$G/report_rows_$1.log; test -e $f && return 0
  qrun $f $P scripts/global/v3_report_rows.py $2 $3; qlog "$1 report rows rc=$? log=$f"; }
smoke() {  # $1 old|old2|new, $2 python command
  test -e models/rebuild/chk_s1134_$1.pt && return 0
  mem 6000000; gpucool; qlog "chk_s1134_$1 train start"
  qrun $G/train_chk_s1134_$1.log $2 -u -m tempest.generator.train --data $D --max-year 2021 --min-year 1991 \
       --config configs/rebuild/gxs_lr4nf4k_s100.toml --steps 250 --eval-every 250 --out models/rebuild/chk_s1134_$1.pt
  qlog "chk_s1134_$1 train rc=$? secs=$Q_SECS log=$G/train_chk_s1134_$1.log"; }

waitfor "gemq52 done"
qlog "gemq53 start; s1134 diff sha256 $(sha256sum $G/s1134_wt.diff | cut -c1-16)"

# 1. s1.140 report rows
idea stable-target-500m || exit 1
for s in 100 200; do test -e $R/gxs_dr25_s$s.npz && rows dr25_s$s gxs_lr4nf4k_s$s gxs_dr25_s$s; done
idea ""
disk

# 2. smoke on the old code
smoke old "$P"; smoke old2 "$P"

# 3. apply the patches to the live tree
if [ "${Q_DRY:-0}" = 1 ]; then echo "DRY: git apply $G/s1134_wt.diff"
elif git diff --quiet e661490 -- $PF && git apply --check $G/s1134_wt.diff 2> $G/s1134_apply.log; then
  git apply $G/s1134_wt.diff >> $G/s1134_apply.log 2>&1 && { PN=$P; qlog "s1134 patches applied to the live tree (uncommitted; files $PF)"; } \
    || qlog "s1134 git apply FAILED log=$G/s1134_apply.log; using worktree code via python -P"
else qlog "s1134 patches NOT applied (live files changed since e661490 or check failed, log=$G/s1134_apply.log); using worktree code via python -P"; fi

# 4. smoke on the patched code, compare
smoke new "$PN"
qrun $G/chk_s1134_compare.log $P $G/chk_s1134_compare.py
qlog "s1134 smoke $(grep -h '^RESULT\|max abs' $G/chk_s1134_compare.log | tr '\n' ' ') log=$G/chk_s1134_compare.log"

# 5. s1.135 prerequisite
bench i5e_base b5

# 6. s1.141 (D = base table, the one i5e_base_bmx0 trained on)
D=data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz
P0=$P
for s in 0 100; do
  for a in dr00 dr22a dr23 dr22a23; do
    case $a in dr00) idea "";; dr22a) idea depart-clean-t;; dr23) idea layer-mean-loss;; dr22a23) idea depart-clean-t,layer-mean-loss;; esac || exit 1
    disk
    P=$PN; train i5e_${a}_s$s; rc=$?; P=$P0; [ $rc = 0 ] || continue
    bench i5e_${a}_s$s dev || continue
    [ $a = dr00 ] && continue
    test -e $R/i5e_dr00_s$s.npz || continue
    rows i5e_${a}_s$s i5e_dr00_s$s i5e_${a}_s$s
    E_WORSE_ALL=1 score i5e_${a}_s${s}_all i5e_dr00_s$s i5e_${a}_s$s
  done
done
idea ""
done_mark gemq53
