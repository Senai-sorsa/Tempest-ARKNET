cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# AUD-E5 (copied from rebuild_chain_h5d.sh): T59p + ema_warmup, after H5d, before BUFR A/B. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
a=t59p_emawarm; D=data/train/rebuild_balloon_ft_uv.npz
until grep -q "H5d scored\|H5d failed" $L; do sleep 60; done   # one GPU job at a time
until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
ramok; echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "AUDE5 failed: $a train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "AUDE5 failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_AUDE5.log || eval $P scripts/global/rebuild_t46_score.py t59p_balloon_wbank_t17s500 $a > data/kit/rebuild/exp_AUDE5.log 2>&1
test -e data/kit/rebuild/h10_AUDE5.log || eval $P scripts/global/h10_spectra.py t59p_balloon_wbank_t17s500 $a dev_gram24m > data/kit/rebuild/h10_AUDE5.log 2>&1
echo "AUDE5 scored $(date +%H:%M)" >> $L
