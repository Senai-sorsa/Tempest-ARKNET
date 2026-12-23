cd /c/Users/Senai/Tempest-ARKNET
# BR17 fit set: ra78h_tz1k members on the b5 cases (2019-21, <= 2021 only) for the training-free 10-200 m lapse quantile map. nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=b5_ra78h_tz1k
echo "BR17 b5 sample start $(date +%H:%M)" >> $L
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/ra78h_tz1k.pt --raw --tag b5 --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz && echo "BR17 b5 sampled $(date +%H:%M)" >> $L || echo "BR17 b5 failed $(date +%H:%M)" >> $L
