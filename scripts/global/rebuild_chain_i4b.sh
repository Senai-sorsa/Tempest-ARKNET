cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# I4 censored-RH arm (copied from rebuild_chain_h5d.sh): after AUD-E1c scoring frees the GPU / CPU slot. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
a=i4b_rh_pct; D=data/train/rebuild_balloon_ft_uvrh.npz
until grep -q "I8c scored\|I8c failed" $L; do sleep 60; done
test -e $D || { echo "I4b failed: no $D $(date +%H:%M)" >> $L; exit 1; }
until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
ramok; echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "I4b failed: $a train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "I4b failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
ramok; test -e data/kit/rebuild/rh_$a.npz || eval $P -u scripts/global/rebuild_rh.py model --pt models/rebuild/$a.pt --raw --model-out rh_$a > data/kit/rebuild/bench_rh_$a.log 2>&1
test -e data/kit/rebuild/exp_I4b.log || eval $P scripts/global/rebuild_t46_score.py t59p_uvrh i4_rh_censor $a > data/kit/rebuild/exp_I4b.log 2>&1
test -e data/kit/rebuild/exp_RH_I4b.log || eval $P scripts/global/rebuild_rh.py score rh_t59p_uvrh rh_i4_rh_censor rh_$a clim > data/kit/rebuild/exp_RH_I4b.log 2>&1
test -e data/kit/rebuild/innov_I4b_sat.log || eval $P scripts/global/innov_diag.py sat t59p_uvrh i4_rh_censor $a > data/kit/rebuild/innov_I4b_sat.log 2>&1
echo "I4b scored $(date +%H:%M)" >> $L
