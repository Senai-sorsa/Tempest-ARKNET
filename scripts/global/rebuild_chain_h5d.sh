cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# H5d balloon-RH fine-tune (copied from rebuild_chain_bufrAB.sh): after B5f, before BUFR A/B. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
a=t59p_uvrh; D=data/train/rebuild_balloon_ft_uvrh.npz
until grep -q "B5f scored\|t46c_le2018 train failed\|t59p_b5f train failed" $L; do sleep 60; done   # GPU free; BUFR is the other heavy job
ramok; test -e $D || eval $P -u scripts/global/build_balloon_ft.py --vars u,v,RH --base data/train/rebuild_g4v3_1M_vfad.npz --out $D > data/kit/rebuild/build_$a.log 2>&1
test -e $D || { echo "H5d failed: $a build $(date +%H:%M)" >> $L; exit 1; }
until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
ramok; echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "H5d failed: $a train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "H5d failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
ramok; test -e data/kit/rebuild/rh_$a.npz || eval $P -u scripts/global/rebuild_rh.py model --pt models/rebuild/$a.pt --raw --model-out rh_$a > data/kit/rebuild/bench_rh_$a.log 2>&1
test -e data/kit/rebuild/exp_H5d.log || eval $P scripts/global/rebuild_t46_score.py t59p_balloon_wbank_t17s500 $a > data/kit/rebuild/exp_H5d.log 2>&1
test -e data/kit/rebuild/exp_RH_H5d.log || eval $P scripts/global/rebuild_rh.py score rh_t59p_balloon_wbank_t17s500 rh_$a rh_dev_model clim > data/kit/rebuild/exp_RH_H5d.log 2>&1
test -e data/kit/rebuild/h10_H5d.log || eval $P scripts/global/h10_spectra.py t59p_balloon_wbank_t17s500 $a dev_gram24m > data/kit/rebuild/h10_H5d.log 2>&1
echo "H5d scored $(date +%H:%M)" >> $L
