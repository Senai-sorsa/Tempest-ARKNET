cd /c/Users/Senai/Tempest-ARKNET
# V3 2.10 (2026-12-22 23:1x), detached so it runs on without the agent.
#  1. s1.145 dr.20: fit data/train/splice_gain_i5e_base.npz (fit_splice_gain.py, CPU) for init i5e_base on the fine-tune table, then
#     gxs_dr25dr20_s100 / _s200 (= the s1.143 setup gxs_dr25 + the splice table, ft_anchor_taper 0); each: dev bench, rows and
#     E_WORSE_ALL=1 score vs gxs_dr25 of the same seed (rule in the configs and the dr.20 row).
#  2. s1.144 variant: gxs_dr37w1_s100 (cross_tie_weight 1.0) vs gxs_dr25_s100, plus the tie gap (tie_stages.py) on the bench file.
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 nice .venv/Scripts/python -W ignore"
source scripts/queue/lib.sh
disk() { [ "${Q_DRY:-0}" = 1 ] && return 0; [ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { qlog "gemq56 STOP disk C: < 16 GB free"; done_mark gemq56; exit 1; }; }
rows() { local f=$G/report_rows_$1.log; test -e $f && return 0
  qrun $f $P scripts/global/v3_report_rows.py $2 $3; qlog "$1 report rows rc=$? log=$f"; }
T=data/train/splice_gain_i5e_base.npz
qlog "gemq56 start (s1.145 dr.20, s1.144 dr37w1)"
idea matheron-splice-obs-t,splice-gain-uv || exit 1; disk
if ! test -e $T; then
  mem 6000000
  qrun $G/fit_splice_gain_i5e_base.log CUDA_VISIBLE_DEVICES=-1 $P docs/ideas/deep_research_2026-12-21/scripts_pregrace_spec/fit_splice_gain.py \
       --config configs/rebuild/gxs_dr25dr20_s100.toml --data $D --out $T
  qlog "splice gain table rc=$? secs=$Q_SECS log=$G/fit_splice_gain_i5e_base.log"
fi
if test -e $T || [ "${Q_DRY:-0}" = 1 ]; then
  for s in 100 200; do
    disk
    train gxs_dr25dr20_s$s && bench gxs_dr25dr20_s$s dev || continue
    rows dr25dr20_s$s gxs_dr25_s$s gxs_dr25dr20_s$s
    E_WORSE_ALL=1 score gxs_dr25dr20_s${s}_all gxs_dr25_s$s gxs_dr25dr20_s$s
  done
else qlog "gemq56 no splice table, s1.145 skipped"; fi
idea wind-temp-tie-loss || exit 1
disk
train gxs_dr37w1_s100 && bench gxs_dr37w1_s100 dev && {
  rows dr37w1_s100 gxs_dr25_s100 gxs_dr37w1_s100
  E_WORSE_ALL=1 score gxs_dr37w1_s100_all gxs_dr25_s100 gxs_dr37w1_s100
  qrun $G/tie_stages_dr37w1_s100.log $P docs/ideas/deep_research_2026-12-21/scripts_innov_outside/tie_stages.py gxs_dr25_s100.npz gxs_dr37w1_s100.npz
  qlog "dr37w1 tie gap rc=$? log=$G/tie_stages_dr37w1_s100.log"; }
idea ""
done_mark gemq56
