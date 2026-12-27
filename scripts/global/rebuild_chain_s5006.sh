cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# AUD-S5006 (copied from rebuild_chain_aude2.sh): t59p_uvrh with a fade-above-top departure bank. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
a=t59p_uvrh_ftop; D=data/train/rebuild_balloon_ft_uvrh.npz; B=data/train/depart_bank_ftop.npz
echo "S5006 start $(date +%H:%M)" >> $L
ramok; test -e $B || eval $P -u -m tempest.calibrate.balloon_cov bank --pairs data/train/balloon_pairs.npz --out $B --fade-top > data/kit/rebuild/build_bank_ftop.log 2>&1
test -e $B || { echo "S5006 failed: bank $(date +%H:%M)" >> $L; exit 1; }
until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
ramok; echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "S5006 failed: $a train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "S5006 failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_S5006.log || eval $P scripts/global/rebuild_t46_score.py t59p_uvrh $a > data/kit/rebuild/exp_S5006.log 2>&1
test -e data/kit/rebuild/h10_S5006.log || eval $P scripts/global/h10_spectra.py t59p_uvrh $a > data/kit/rebuild/h10_S5006.log 2>&1
echo "S5006 scored $(date +%H:%M)" >> $L
