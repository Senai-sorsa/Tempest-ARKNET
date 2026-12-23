cd /c/Users/Senai/Tempest-ARKNET
# V3 2.10 (2026-12-22 23:1x), detached. s1.145 dr.20 retry: gemq56's table fit failed (fit_splice_gain.py read the toml without its
# base, so init was None; log fit_splice_gain_i5e_base_try1_tomlbase.log); the script now uses train.load_config. The fit runs on CPU now
# (beside gemq56's GPU train); the two arms train after gemq56 is done (one GPU job at a time). Same arms and rule as in gemq56 part 1.
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 nice .venv/Scripts/python -W ignore"
source scripts/queue/lib.sh
disk() { [ "${Q_DRY:-0}" = 1 ] && return 0; [ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { qlog "gemq57 STOP disk C: < 16 GB free"; done_mark gemq57; exit 1; }; }
rows() { local f=$G/report_rows_$1.log; test -e $f && return 0
  qrun $f $P scripts/global/v3_report_rows.py $2 $3; qlog "$1 report rows rc=$? log=$f"; }
T=data/train/splice_gain_i5e_base.npz
qlog "gemq57 start (s1.145 dr.20 retry)"
idea matheron-splice-obs-t,splice-gain-uv || exit 1
if ! test -e $T; then
  mem 6000000
  qrun $G/fit_splice_gain_i5e_base.log CUDA_VISIBLE_DEVICES=-1 $P docs/ideas/deep_research_2026-12-21/scripts_pregrace_spec/fit_splice_gain.py \
       --config configs/rebuild/gxs_dr25dr20_s100.toml --data $D --out $T
  qlog "splice gain table rc=$? secs=$Q_SECS log=$G/fit_splice_gain_i5e_base.log"
fi
test -e $T || [ "${Q_DRY:-0}" = 1 ] || { qlog "gemq57 no splice table, stop"; idea ""; done_mark gemq57; exit 1; }
waitfor "gemq56 done"
for s in 100 200; do
  disk
  train gxs_dr25dr20_s$s && bench gxs_dr25dr20_s$s dev || continue
  rows dr25dr20_s$s gxs_dr25_s$s gxs_dr25dr20_s$s
  E_WORSE_ALL=1 score gxs_dr25dr20_s${s}_all gxs_dr25_s$s gxs_dr25dr20_s$s
done
idea ""
done_mark gemq57
