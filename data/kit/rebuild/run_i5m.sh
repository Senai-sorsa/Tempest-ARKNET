cd /c/Users/Senai/Tempest-ARKNET
# I5m: training-free height switch, I5i members below Z, I5f above (on-network) and the same for the leave-out pair. nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
O=data/kit/rebuild
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
echo "I5m start $(date +%H:%M)" >> $L
for z in 3000 6000; do
  k=$((z / 1000))k
  test -e $O/i5m_z$k.npz || eval $P $S/i5m_blend.py $O i5i_ft i5f_ft $z i5m_z$k >> $O/blend_i5m.log 2>&1
  test -e $O/i5m_lso_z$k.npz || eval $P $S/i5m_blend.py $O ra38c_i5i_lso_ft ra38_lso_ft $z i5m_lso_z$k >> $O/blend_i5m.log 2>&1
  test -e $O/i5m_z$k.npz && test -e $O/i5m_lso_z$k.npz || { echo "I5m failed: blend $(date +%H:%M)" >> $L; exit 1; }
done
A="i5f_ft i5i_ft i5m_z3k i5m_z6k ra38_lso_ft ra38c_i5i_lso_ft i5m_lso_z3k i5m_lso_z6k"
test -e $O/exp_I5m.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb4_ee $A > $O/exp_I5m.log 2>&1
test -e $O/exp_zone_I5m.log || eval $P scripts/global/rebuild_zone_score.py $A > $O/exp_zone_I5m.log 2>&1
test -e $O/exp_qbo_I5m.log || eval $P scripts/global/rebuild_qbo_score.py $A > $O/exp_qbo_I5m.log 2>&1
test -e $O/exp_I5m_oro.log || eval $P $S/oro_split.py $A > $O/exp_I5m_oro.log 2>&1
echo "I5m scored $(date +%H:%M)" >> $L
