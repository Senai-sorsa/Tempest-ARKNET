# Final combination test, phase 1 (FINAL_VARIANT_TEST_PLAN §5; user order 2026-12-11). Runs what does not need the retrained net.
# CPU only (CUDA off). One job at a time. DEV 2022-23 for the profile and Mode F stacks, the 2021 card set for the card; nothing fitted on DEV.
# Rules (set before, = the plan §5 / the existing gates):
#  A/B profile (stack_cm1c.py, G = gx22k s100 and s200): full vs base no cell worse with CI > 0 and u/v/T 0-1 km better;
#      leave-one-out keeps a layer only if removing it costs >= 0.2 pt in some cell on BOTH seeds.
#  D  Mode F stack on the shipped net with the D6 router (GX_TOP 750 m, 0ig): 0if strict rule; LOO >= 0.2 pt keeps a layer.
#  H  card pair R5 x R7 (adjust a1 cap 9 K/km 1-12 km + gauss u 12 h / T 36 h), seeds 0 and 1, vs each single card and the base card:
#      the pair stays only if, on both seeds, it keeps the gains of each single (superadiabatic / Ri<0.25 shares of the adjust card
#      within 0.05 in log ratio, lag4km cells of the gauss card within 0.02) and ES / VS are not worse than the better single by > 0.5 %.
# Guards: free RAM >= 4 GB; GPU < 85 C (CPU jobs; loosened from 80 per the user's OK, laptop idles at 79-81 C); 2 min cooldown.
# New files only: each step skips if its log exists. Logs: data/kit/rebuild/final_combo/fc_*.log; progress lines "fc ..." in the queue log.
cd /c/Users/Senai/Tempest-ARKNET
Q=data/kit/rebuild/queue_bag_2026-12-11.log
F=data/kit/rebuild/final_combo
PY=".venv/Scripts/python.exe"
export OMP_NUM_THREADS=6 MKL_NUM_THREADS=6 CUDA_VISIBLE_DEVICES=-1 PYTHONIOENCODING=utf-8
log() { echo "$(date +%H:%M) $*" >> $Q; }
ram() { $PY -E -P -c "
import ctypes
class M(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('m',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in 'tp ap tf af tv av ae'.split()]
s=M(); s.l=ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); print(int(s.ap/2**30*10))"; }
gpu() { nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1; }
guard() { sleep 120; while [ "$(gpu)" -ge 85 ] || [ "$(ram)" -lt 40 ]; do log "fc guard wait: gpu $(gpu) C ram $(ram)/10 GB"; sleep 300; done; }
run() { L=$F/$1.log; shift; [ -e $L ] && { log "fc $L exists, kept"; return 0; }; guard; log "fc start $L"
  "$@" > $L 2>&1 && log "fc done $L: $(grep -E 'RULE|PASS|FAIL' $L | tail -1 | cut -c1-200)" || log "fc FAILED $L: $(tail -1 $L | cut -c1-200)"; }

log "fc phase 1 start"
run fc_A_prof_s100 $PY -E -u -W ignore data/kit/rebuild/stack_cm1c.py gx22k_tfade3_s100
run fc_A_prof_s200 $PY -E -u -W ignore data/kit/rebuild/stack_cm1c.py gx22k_tfade3_s200
run fc_D_mf_shipped_top750 env GX_TOP=750 MF_NPZ=$F/mf_shipped.npz $PY -E -u -W ignore data/kit/rebuild/stack_modef.py .
for s in 0 1; do
  run fc_H_card_adjgd_s$s $PY -E -u -W ignore scripts/flight_realism_card.py card --tag full_fc_adjgd_s$s --seed $s \
    --tmpl gauss --cb-kind diff --cb-lag 12 --cb-lag-t 36 --adjust a1 --adjust-cap 9 --adjust-cap-zmin 1000 --adjust-cap-zmax 12000
done
log "fc phase 1 done"
