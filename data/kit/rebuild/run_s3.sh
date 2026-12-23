cd /c/Users/Senai/Tempest-ARKNET
# S3 combined-stack check: S2 model (GX19b PLE16 + GX-I17c indices) + RV1 mean shrink (k refit on S2 B5 members <= 2021, judged DEV 2022-23).
# Rule (set before the run): RV1 V3 on S2 passes the RV1 rule (v 5-12 or 12-18 km >= 0.5 pt better, station-block CI < 0, no band worse)
# AND its v gain is within +-50 % of the S1 gain on gx19b (0g5: v12-18 -0.63) -> the two layers add. B5 bench needs --ix-fill0 (index columns).
L=data/kit/rebuild/chain_S3.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=s2_gx19b_i17c
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
echo "S3 start $(date +%H:%M)" >> $L
test -e data/kit/rebuild/b5_$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --tag b5 --model-out b5_$a > data/kit/rebuild/bench_b5_$a.log 2>&1
test -e data/kit/rebuild/b5_$a.npz || { echo "S3 failed: bench $(date +%H:%M)" >> $L; exit 1; }
eval RV1_MODEL=$a $P -u data/kit/rebuild/rv1_vshrink.py > data/kit/rebuild/s3_rv1_on_s2.log 2>&1 && echo "S3 scored $(date +%H:%M)" >> $L || echo "S3 failed: rv1 $(date +%H:%M)" >> $L
