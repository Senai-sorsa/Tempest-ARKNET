cd /c/Users/Senai/Tempest-ARKNET
# I5n: I5m z3k with seam-coherent member pairing (i5n_pair.py, band +-500 m). nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
O=data/kit/rebuild
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
echo "I5n start $(date +%H:%M)" >> $L
for z in 3000; do
  k=$((z / 1000))k
  test -e $O/i5n_z$k.npz || eval $P $S/i5n_pair.py $O i5i_ft i5f_ft $z 500 i5n_z$k >> $O/blend_i5n.log 2>&1
  test -e $O/i5n_lso_z$k.npz || eval $P $S/i5n_pair.py $O ra38c_i5i_lso_ft ra38_lso_ft $z 500 i5n_lso_z$k >> $O/blend_i5n.log 2>&1
  test -e $O/i5n_z$k.npz && test -e $O/i5n_lso_z$k.npz || { echo "I5n failed: blend $(date +%H:%M)" >> $L; exit 1; }
done
A="i5f_ft i5i_ft i5m_z3k i5n_z3k ra38_lso_ft i5m_lso_z3k i5n_lso_z3k"
test -e $O/exp_I5n.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb4_ee $A > $O/exp_I5n.log 2>&1
test -e $O/exp_zone_I5n.log || eval $P scripts/global/rebuild_zone_score.py $A > $O/exp_zone_I5n.log 2>&1
test -e $O/exp_qbo_I5n.log || eval $P scripts/global/rebuild_qbo_score.py $A > $O/exp_qbo_I5n.log 2>&1
test -e $O/exp_I5n_oro.log || eval $P $S/oro_split.py $A > $O/exp_I5n_oro.log 2>&1
echo "I5n scored $(date +%H:%M)" >> $L
