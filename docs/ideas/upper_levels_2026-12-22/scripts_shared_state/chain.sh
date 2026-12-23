# waits for the filter, then runs the remaining fits one after the other (env.sh is sourced by the caller)
until [ -f $SS/kf_5.npz ]; do sleep 10; grep -q Error $D/s1_kf_b.log && exit 1; done; sleep 5
$PY $D/s2_score.py kf zon > $D/s2_score_kf.log 2>&1
$PY $D/s3_draw.py > $D/s3_draw.log 2>&1
$PY $D/s2_net2.py 0 1 2 3 4 5 > $D/s2_net2.log 2>&1
$PY $D/s2_score.py net2 > $D/s2_score_net2.log 2>&1
$PY $D/s4_up.py net 0 1 2 3 4 5 > $D/s4_up.log 2>&1
$PY $D/s4b_up_kf.py 0 1 2 3 4 5 > $D/s4b_up_kf.log 2>&1
$PY $D/s5_up_score.py > $D/s5_up_score.log 2>&1
