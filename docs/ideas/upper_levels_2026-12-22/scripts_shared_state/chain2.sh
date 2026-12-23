# after chain.sh: the corrected draw test, the repair and the check on the comparison stations
until [ -f $D/s5_up_score.log ] && ! kill -0 $1 2>/dev/null; do sleep 5; done
$PY $D/s3_draw.py > $D/s3_draw_b.log 2>&1
$PY $D/s6_gate.py gate > $D/s6_gate.log 2>&1
$PY $D/s2_score.py kf gate > $D/s2_score_gate.log 2>&1
$PY $D/s6_gate.py net 0 1 2 3 4 5 > $D/s6_net.log 2>&1
$PY $D/s6_gate.py check > $D/s6_check.log 2>&1
