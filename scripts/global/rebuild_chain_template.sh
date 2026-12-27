cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# template: copy, set a= (arm), the config, and the exp_/h10_ log names; run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log; a=t59s_balloon_rhbank; D=data/train/rebuild_balloon_ft_uv.npz
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
ramok; echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "$a train failed $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "$a no bench $(date +%H:%M)" >> $L; exit 1; }
ramok; test -e data/kit/rebuild/exp_T59s.log || eval $P scripts/global/rebuild_t46_score.py t46c_wind_half t59h_balloon_uv_tbank t59j_balloon_uv_wbank07 t59n_balloon_wbank_t17s t59p_balloon_wbank_t17s500 t59q_balloon_spdtail03 $a > data/kit/rebuild/exp_T59s.log 2>&1
eval $P scripts/global/h10_spectra.py t46c_wind_half t59h_balloon_uv_tbank t59j_balloon_uv_wbank07 t59n_balloon_wbank_t17s t59p_balloon_wbank_t17s500 t59q_balloon_spdtail03 $a dev_gram24m > data/kit/rebuild/h10_T59s.log 2>&1
echo "T59s scored $(date +%H:%M)" >> $L
ramok; test -e data/kit/rebuild/rh_$a.npz || eval $P -u scripts/global/rebuild_rh.py model --pt models/rebuild/$a.pt --raw --model-out rh_$a > data/kit/rebuild/bench_rh_$a.log 2>&1
eval $P scripts/global/rebuild_rh.py score rh_t59p_balloon_wbank_t17s500 rh_$a rh_dev_model clim > data/kit/rebuild/exp_RH_T59s.log 2>&1
echo "T59s RH scored $(date +%H:%M)" >> $L
