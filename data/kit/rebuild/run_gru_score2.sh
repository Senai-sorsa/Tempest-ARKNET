cd /c/Users/Senai/Tempest-ARKNET
# v2 (07:5x): waits for the old run_gru_score.sh child (pid 25066) and for GR1 after "GR1 resume". GR1 test side (user 2026-12-06): score arms against GRUAN truth on DEV 2022-23 (gru_cases.csv, 1277 cases). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
run() {   # $1 = arm (models/rebuild/$1.pt)
  ram 7000000; test -e data/kit/rebuild/gru_$1.npz || eval $P -u scripts/global/rebuild_bench.py model --tag gru --pt models/rebuild/$1.pt --raw --model-out gru_$1 > data/kit/rebuild/bench_gru_$1.log 2>&1
  ram 7000000; test -e data/kit/rebuild/rhgru_$1.npz || eval $P -u scripts/global/rebuild_rh.py model --tag gru --pt models/rebuild/$1.pt --raw --model-out rhgru_$1 > data/kit/rebuild/bench_rhgru_$1.log 2>&1
  test -e data/kit/rebuild/gru_$1.npz -a -e data/kit/rebuild/rhgru_$1.npz || { echo "GRU failed: $1 $(date +%H:%M)" >> $L; exit 1; }
}
while ps -p 25066 > /dev/null; do sleep 30; done
echo "GRU v2 start $(date +%H:%M)" >> $L
for m in sb4_ee sb11n_anchor11k_taper4500; do run $m; done
until sed -n '/GR1 resume/,$p' $L | grep -qE "GR1 (scored|failed)"; do sleep 120; done
for m in gr1a_sb11n gr1b_sb11n; do test -e models/rebuild/$m.pt && run $m; done
until grep -qE "SB11o (scored|failed)" $L; do sleep 120; done
test -e models/rebuild/sb11o_anchor11k_rh.pt && run sb11o_anchor11k_rh
A=""; for m in sb4_ee sb11n_anchor11k_taper4500 gr1a_sb11n gr1b_sb11n sb11o_anchor11k_rh; do test -e data/kit/rebuild/gru_$m.npz && A="$A $m"; done
for v in u v T; do
  test -e data/kit/rebuild/exp_GRU_$v.log || eval $P scripts/global/rebuild_rh.py score --tag gru --var $v $(for m in $A; do printf "gru_%s " $m; done) > data/kit/rebuild/exp_GRU_$v.log 2>&1
done
test -e data/kit/rebuild/exp_GRU_RH.log || eval $P scripts/global/rebuild_rh.py score --tag gru --var RH $(for m in $A; do printf "rhgru_%s " $m; done) > data/kit/rebuild/exp_GRU_RH.log 2>&1
echo "GRU scored $(date +%H:%M)" >> $L
