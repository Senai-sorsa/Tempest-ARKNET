# Bag-mode master queue (2026-12-11, ~5 h unattended, poor cooling, patchy internet). One Mode F train/judge at a time, CPU only.
# Rules are the ones written before each run (run_stack_MS1.sh, run_C2.sh, run_B4.sh headers); q_rules.py applies them.
# Thermal guard before every step: GPU < 70 C and free RAM >= 4 GB, else wait; 3 min cooldown between jobs; 8 threads.
# Summary of every verdict: data/kit/rebuild/queue_bag_2026-12-11.log. Thermal log every 5 min: thermal_bag_2026-12-11.log.
cd /c/Users/Senai/Tempest-ARKNET
Q=data/kit/rebuild/queue_bag_2026-12-11.log
R=data/kit/rebuild
J='C:/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/judge_ab.py'
PY=".venv/Scripts/python.exe"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8
log() { echo "$(date +%H:%M) $*" >> $Q; }
ram() { $PY -E -P -c "
import ctypes
class M(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('m',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in 'tp ap tf af tv av ae'.split()]
s=M(); s.l=ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); print(int(s.ap/2**30*10))"; }  # GB x 10
gpu() { nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1; }
guard() { sleep 180; while [ "$(gpu)" -ge 70 ] || [ "$(ram)" -lt 40 ]; do log "guard wait: gpu $(gpu) C ram $(ram)/10 GB"; sleep 300; done; }
( while true; do echo "$(date +%H:%M) gpu $(gpu) C ram $(ram)/10 GB" >> $R/thermal_bag_2026-12-11.log; sleep 300; done ) &
TH=$!
# train arm G (tag seed flags...) then judge vs dp6_G; skips train if the checkpoint exists
tj() { t=$1; s=$2; shift 2; guard; log "start $t seed $s: $*"
  [ -e results/MF_global/dp6_G$t.pt ] || $PY -W ignore scripts/global/dp6_gefs.py train --arm G --seed $s --tag $t "$@" > $R/train_dp6_G$t.log 2>&1 || { log "failed train $t"; return 1; }
  $PY -W ignore $J "" $t > $R/judge_G$t.log 2>&1 || { log "failed judge $t"; return 1; }
  log "judged $t: $(tail -1 $R/judge_G$t.log)"; }
rule() { v=$($PY -E -P $R/q_rules.py "$@" 2>&1 | tail -1); log "$v"; case "$v" in PASS*) return 0;; *) return 1;; esac; }

log "queue start; waiting for MS1 done"
until grep -q "MS1 done" $R/chain_MS1.log; do sleep 120; done
# 1) MS1 stack: twin (seed 1) for any PASS
for t in _st1a _st1b; do
  [ -e $R/judge_G$t.log ] || { log "MS1 $t has no judge log"; continue; }
  rule ms1 $t || continue
  init=$(grep "^$t " $R/ideas_MS1.txt | sed 's/.*--init \([^ ]*\).*/\1/')
  tj ${t}_s1 1 --conv 64 --init $init --lr 3e-4 && rule house $R/judge_G${t}_s1.log
done
# 2) C2: a, else b; twin for a PASS
c2=""
tj _c2a 0 --fc-drop RH:12000 && rule c2 _c2a && c2=_c2a
[ -z "$c2" ] && tj _c2b 0 --fc-drop RH:15000 && rule c2 _c2b && c2=_c2b
if [ -n "$c2" ]; then tj ${c2}_s1 1 --fc-drop $([ $c2 = _c2a ] && echo RH:12000 || echo RH:15000) && rule c2 ${c2}_s1; else log "C2 both arms FAIL -> next: clim-ratio row rebuild (not coded)"; fi
# 3) B4: a, else b; twin for a PASS
guard; bash $R/run_B4.sh _b4a 0; b4=""
rule b4 _b4a && b4=a
if [ -z "$b4" ]; then guard; bash $R/run_B4.sh _b4b 0 --init results/MF_global/dp6_G.pt --lr 3e-4; rule b4 _b4b && b4=b; fi
if [ "$b4" = a ]; then guard; bash $R/run_B4.sh _b4a_s1 1; rule b4 _b4a_s1; fi
if [ "$b4" = b ]; then guard; bash $R/run_B4.sh _b4b_s1 1 --init results/MF_global/dp6_G.pt --lr 3e-4; rule b4 _b4b_s1; fi
[ -z "$b4" ] && log "B4 both arms FAIL"
# 4) I12b3 alone, after the GX22tp2 chain ends
until grep -q "GX22tp2 all scored" $R/chain_GX22tp2.log; do sleep 120; done
guard; log "start I12b3"
$PY -u data/kit/info/i12b_mix_t_crps.py C:/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad > data/kit/info/i12b3_mix_t_crps.log 2>&1 && log "I12b3 done: $(tail -1 data/kit/info/i12b3_mix_t_crps.log)" || log "I12b3 failed"
log "queue done"
kill $TH
