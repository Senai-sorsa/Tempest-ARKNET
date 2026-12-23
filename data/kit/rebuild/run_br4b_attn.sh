cd /c/Users/Senai/Tempest-ARKNET
# BR4b: RA78h + vertical attention refinement head (configs/rebuild/br4_attn.toml), head-only fine-tune. nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25.npz
a=br4b_attn
slot; echo "BR4b start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "BR4b failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "BR4b trained $(date +%H:%M)" >> $L
ram 6000000; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "BR4b failed: bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_BR4b.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee i5f_ft ra78h_tz1k $a > data/kit/rebuild/exp_BR4b.log 2>&1
test -e data/kit/rebuild/exp_BR4b_blh.log || eval $P $S/ra78a2.py "$(pwd -W)" i5f_ft ra78h_tz1k $a dev_clim > data/kit/rebuild/exp_BR4b_blh.log 2>&1
test -e data/kit/rebuild/exp_BR4b_bias.log || eval $P $S/br1_bias.py "$(pwd -W)" i5f_ft ra78h_tz1k $a > data/kit/rebuild/exp_BR4b_bias.log 2>&1
echo "BR4b scored $(date +%H:%M)" >> $L
