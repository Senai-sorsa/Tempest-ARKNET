cd /c/Users/Senai/Tempest-ARKNET
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=t59p_uvrh
test -e data/kit/rebuild/rh_$a.npz || eval $P -u scripts/global/rebuild_rh.py model --pt models/rebuild/$a.pt --raw --model-out rh_$a > data/kit/rebuild/bench_rh_$a.log 2>&1
test -e data/kit/rebuild/rh_$a.npz && eval $P scripts/global/rebuild_rh.py score rh_t59p_balloon_wbank_t17s500 rh_$a rh_dev_model clim > data/kit/rebuild/exp_RH_H5d.log 2>&1
echo "H5d RH rescored $(date +%H:%M) (rebuild_rh.py --site-elev-input parser fix)" >> data/kit/rebuild/chain_H.log
