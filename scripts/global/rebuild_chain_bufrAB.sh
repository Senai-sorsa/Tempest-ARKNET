cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# BUFR step-1 A/B (copied from rebuild_chain_template.sh): needs data/train/balloon_pairs_bufr{A,B}.npz from bufr_pairs.py. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
for X in A B; do
  a=t59p_bufr$X; D=data/train/rebuild_balloon_ft_uv_bufr$X.npz
  ramok; test -e $D || eval $P -u scripts/global/build_balloon_ft.py --pairs data/train/balloon_pairs_bufr$X.npz --vars u,v --base data/train/rebuild_g4v3_1M_vfad.npz --out $D > data/kit/rebuild/build_$a.log 2>&1
  test -e $D || { echo "$a build failed $(date +%H:%M)" >> $L; exit 1; }
  until grep -q "AUDE2 scored\|AUDE2 failed" $L && grep -q "S5006 scored\|S5006 failed" $L && grep -q "AUDE1 scored\|AUDE1 failed" $L; do sleep 60; done   # one GPU job at a time (... -> AUD-E2 -> S5-006 -> BUFR)
  until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
  ramok; echo "$a train start $(date +%H:%M)" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "$a train failed $(date +%H:%M)" >> $L; exit 1; }
  echo "$a trained $(date +%H:%M)" >> $L
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "$a no bench $(date +%H:%M)" >> $L; exit 1; }
  ramok; test -e data/kit/rebuild/rh_$a.npz || eval $P -u scripts/global/rebuild_rh.py model --pt models/rebuild/$a.pt --raw --model-out rh_$a > data/kit/rebuild/bench_rh_$a.log 2>&1
done
test -e data/kit/rebuild/exp_BUFR1.log || eval $P scripts/global/rebuild_t46_score.py t59p_balloon_wbank_t17s500 t59p_bufrA t59p_bufrB > data/kit/rebuild/exp_BUFR1.log 2>&1
test -e data/kit/rebuild/h10_BUFR1.log || eval $P scripts/global/h10_spectra.py t59p_balloon_wbank_t17s500 t59p_bufrA t59p_bufrB dev_gram24m > data/kit/rebuild/h10_BUFR1.log 2>&1
test -e data/kit/rebuild/exp_RH_BUFR1.log || eval $P scripts/global/rebuild_rh.py score rh_t59p_balloon_wbank_t17s500 rh_t59p_bufrA rh_t59p_bufrB rh_dev_model clim > data/kit/rebuild/exp_RH_BUFR1.log 2>&1
echo "BUFR1 A/B scored $(date +%H:%M)" >> $L
