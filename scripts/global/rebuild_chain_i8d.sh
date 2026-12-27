cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# I8d: departure bank from soundings with >= 12 finite heights (fade-top), CPU after the I8c overlays; fine-tune after I4b (GPU). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done; }
a=t59p_uvrh_mv12; B=data/train/depart_bank_mv12.npz
until grep -q "I8c overlays built\|I8c failed" $L; do sleep 60; done
ramok; test -e $B || eval $P -u -m tempest.calibrate.balloon_cov bank --pairs data/train/balloon_pairs.npz --out $B --last-year 2021 --fade-top --min-valid 12 > data/kit/rebuild/i8d_bank.log 2>&1
test -e $B || { echo "I8d failed: bank $(date +%H:%M)" >> $L; exit 1; }
echo "I8d bank built $(date +%H:%M)" >> $L
until grep -q "I4b scored\|I4b failed" $L; do sleep 60; done
until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
ramok; echo "I8d start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh.npz --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "I8d failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "I8d failed: bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_I8d.log || eval $P scripts/global/rebuild_t46_score.py t59p_uvrh t59p_uvrh_ftop $a > data/kit/rebuild/exp_I8d.log 2>&1
echo "I8d scored $(date +%H:%M)" >> $L
