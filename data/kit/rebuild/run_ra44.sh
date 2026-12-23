cd /c/Users/Senai/Tempest-ARKNET
# RA44 / RA44a: location-only bias head (training-free, scratch ra44.py / ra44a.py; arms built 14:5x). Waits for "I5n scored". nohup bash <file> &
L=data/kit/rebuild/chain_H.log
O=data/kit/rebuild
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
until grep -q "I5n scored\|I5n failed" $L; do timeout 60 tail -f /dev/null; done
echo "RA44 start $(date +%H:%M)" >> $L
A="i5e_base ra44_base ra44_base_T ra38_lso_ft ra44_lso ra44_lso_T ra44a_lso ra44a_lso_T i5f_ft ra44a_i5f_T"
test -e $O/exp_RA44.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb4_ee $A > $O/exp_RA44.log 2>&1
test -e $O/exp_zone_RA44.log || eval $P scripts/global/rebuild_zone_score.py $A > $O/exp_zone_RA44.log 2>&1
test -e $O/exp_qbo_RA44.log || eval $P scripts/global/rebuild_qbo_score.py $A > $O/exp_qbo_RA44.log 2>&1
test -e $O/exp_RA44_oro.log || eval $P $S/oro_split.py $A > $O/exp_RA44_oro.log 2>&1
echo "RA44 scored $(date +%H:%M)" >> $L
