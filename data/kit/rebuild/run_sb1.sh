cd /c/Users/Senai/Tempest-ARKNET
# Cold-T tail rung sb1: ft T below the cut, base T above (no training). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="env PYTHONPATH=. .venv/Scripts/python -u"
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
echo "SB1 start $(date +%H:%M)" >> $L
for x in "t59p_uvrh t46c_wind_half 12000 sb_t59_T12" "t59p_uvrh_s100 t46c_wind_half 12000 sb_s100_T12" "i9_ft i9_base 12000 sb_i9_T12" "t59p_uvrh t46c_wind_half 10000 sb_t59_T10"; do
  set -- $x; test -e data/kit/rebuild/$4.npz || $P scripts/global/strat_blend.py $1 $2 $3 $4 >> data/kit/rebuild/sb1_build.log 2>&1
  test -e data/kit/rebuild/$4.npz || { echo "SB1 failed: build $4 $(date +%H:%M)" >> $L; exit 1; }
done
test -e data/kit/rebuild/exp_SB1.log || $P scripts/global/rebuild_t46_score.py t59p_uvrh sb_t59_T12 sb_s100_T12 sb_i9_T12 sb_t59_T10 > data/kit/rebuild/exp_SB1.log 2>&1 && echo "SB1 scored $(date +%H:%M)" >> $L || echo "SB1 failed: score $(date +%H:%M)" >> $L
