#!/bin/bash
# New_Plan 27.3 / 29 X2: members of the EXISTING ur2_ftnest networks (SIGMA + NEST + world start + 500; no training) on the 2023-24 rows of
# scripts/ur15_opendata.py, so a tail table fit on the 2021 + 2022 members (data/kit/ur_members/ftnest*_y2022*.npz) can be judged there.
# Same flags as cpu_ur15_eval.sh's ftnest runs, plus --save-members and --stem-suffix _mem (new names: <stem>_mem_tf2324_*; nothing overwritten).
# One evaluation at a time; peak ~19 GB (ftnest_s0 2026-11-19 hit 18.4 GB and paged to 0 GB free from a 15 GB start),
# so the start gate is 19 GB free: idle MemFree on this 32 GB PC is only ~19.5 GB (22 never opens), and ~8 GB of
# Windows standby cache (not in MemFree) is reclaimed first. Waits for no other il6_modeF.py job. A rerun keeps finished files.
# Launch: nohup bash scripts/cpu_x2_ftnest_members.sh &   Log: data/l3.log [X2]; per run data/x2_<name>.log.
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
. scripts/cap_cpu.sh
export OMP_NUM_THREADS=6 PYTHONPATH=.
PY=.venv/Scripts/python
log() { echo "$(date '+%F %T') [X2] $*" >> data/l3.log; }
free_gb() { awk '/^MemAvailable:/ {a=$2} /^MemFree:/ {f=$2} END {print int((a ? a : f)/1048576)}' /proc/meminfo; }   # MemAvailable on Linux; Git Bash has only MemFree
busy() { tasklist //FI "IMAGENAME eq python.exe" //FI "MEMUSAGE gt 2000000" //NH | grep -c "^python" ; }   # shortcut: any python > 2 GB counts as a Mode F eval (they use 14-19 GB)
NEST="--width 512 --depth 2 --coarse 4 --steps 1500 --lr 3e-4 --wd 1e-2 --members 2 --save-rows --all-leads --sigma --nest --device cuda"
mkdir -p data/kit/ur_members
log "start"
for b in nmtx denver; do
  tag=$([ $b = denver ] && echo _den || echo ""); dn=$([ $b = denver ] && echo _denver || echo "")
  TF=data/ur15_${b}_od/2324.npz
  [ -f $TF ] || { log "rows missing for $b"; continue; }
  for S in 0 1; do
    name=ftnest${tag}_s$S; net=models/ur2_ftnest${tag}_s$S.pt; out=data/kit/ur_members/${name}_tf2324.npz
    [ -f $net ] || { log "no $net, skipped"; continue; }
    [ -f $out ] && { log "$name exists, kept"; continue; }
    until [ "$(busy)" -eq 0 ] && [ "$(free_gb)" -ge 19 ]; do sleep 60; done
    $PY -W ignore -u scripts/il6_modeF.py --rows-dir data/modeF_v2$dn $NEST --no-place --seed $S --out $net --test-file $TF \
      --save-cell-rows --stem-suffix _mem --save-members $out > data/x2_$name.log 2>&1 && log "$name done" || log "FAILED $name"
  done
done
log done
