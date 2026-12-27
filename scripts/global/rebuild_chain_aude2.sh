cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# AUD-E2 (copied from rebuild_chain_aude5.sh): T59p fine-tune data in the grid-orography height frame, after AUD-E5, before BUFR A/B. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
a=t59p_agl; D=data/train/rebuild_balloon_ft_uv_agl.npz
until grep -q "AUDE5 scored\|AUDE5 failed" $L; do sleep 60; done   # one GPU job at a time (H5d -> AUD-E5 -> AUD-E2 -> BUFR)
ramok; test -e $D || eval $P -u scripts/global/build_balloon_ft.py --vars u,v --agl-frame --base data/train/rebuild_g4v3_1M_vfad.npz --out $D > data/kit/rebuild/build_$a.log 2>&1
test -e $D || { echo "AUDE2 failed: $a build $(date +%H:%M)" >> $L; exit 1; }
until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
ramok; echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "AUDE2 failed: $a train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "AUDE2 failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_AUDE2.log || eval $P scripts/global/rebuild_t46_score.py t59p_balloon_wbank_t17s500 $a > data/kit/rebuild/exp_AUDE2.log 2>&1
test -e data/kit/rebuild/h10_AUDE2.log || eval $P scripts/global/h10_spectra.py t59p_balloon_wbank_t17s500 $a dev_gram24m > data/kit/rebuild/h10_AUDE2.log 2>&1
echo "AUDE2 scored $(date +%H:%M)" >> $L
