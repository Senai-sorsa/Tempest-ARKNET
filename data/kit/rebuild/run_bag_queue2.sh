# Bag-mode queue 2 (2026-12-11): starts when run_bag_queue.sh logs "queue done". Pre-freeze model-side item from the SpaceX audit:
# CON-24 explicit stability/shear inputs for Mode F (dp6_gefs.py --fc-derived: layer |dV|/dz and dT/dz appended to the forecast summary).
# Arm G seed 0 vs dp6_G on the DP6 split (train 2016-17, val 2018, judge 2019). PASS rule (set before): the house rule (>= 8/16 cells at
# 8-10 d better with CI < 0, no lead x cell > 0.5 % worse with CI > 0, RH 12-18 km 0-2 d <= +0.3 %); a seed-1 twin for a PASS.
# FAIL -> variant _fd2: --fc-derived --epochs 25 (the extra 86 inputs may need longer training); FAIL again -> close as a known limit
# (the MLP already sees the whole profile, so explicit shear/lapse adds nothing).
cd /c/Users/Senai/Tempest-ARKNET
R=data/kit/rebuild
Q=$R/queue_bag_2026-12-11.log
until grep -q "queue done" $Q; do sleep 120; done
source <(sed -n '/^PY=/,/^rule()/p' $R/run_bag_queue.sh | grep -v "^( while\|^TH=")
log "queue2 start (CON-24 fc-derived)"
fd=""
tj _fd1 0 --fc-derived && rule house $R/judge_G_fd1.log && fd=_fd1
[ -z "$fd" ] && tj _fd2 0 --fc-derived --epochs 25 && rule house $R/judge_G_fd2.log && fd=_fd2
if [ -n "$fd" ]; then tj ${fd}_s1 1 --fc-derived $([ $fd = _fd2 ] && echo --epochs 25) && rule house $R/judge_G${fd}_s1.log; else log "CON-24 both arms FAIL"; fi
log "queue2 done"
