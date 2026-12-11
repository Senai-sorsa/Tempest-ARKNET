cd /c/Users/Senai/Tempest-ARKNET
# H1c (copied from rebuild_chain_template.sh): H1b retry with a cumulative head at lr 1e-2. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log; a=h1c_head_cum_lr1e2; D=data/train/rebuild_balloon_ft_uv_dz.npz
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
ramok; echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "$a train failed $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --site-elev-input --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "$a no bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_H1c_clim.log || eval $P /c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad/score_clim.py \"'H1c vs T59p and station clim - DEV 2022-23'\" t59p_balloon_wbank_t17s500 h1b_head_truedz $a > data/kit/rebuild/exp_H1c_clim.log 2>&1
test -e data/kit/rebuild/h10_H1c.log || eval $P scripts/global/h10_spectra.py t59p_balloon_wbank_t17s500 h1b_head_truedz $a dev_gram24m > data/kit/rebuild/h10_H1c.log 2>&1
echo "H1c scored $(date +%H:%M)" >> $L
