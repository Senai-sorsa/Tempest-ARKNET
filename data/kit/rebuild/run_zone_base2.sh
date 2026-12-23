cd /c/Users/Senai/Tempest-ARKNET
# Polar cold-tail by base model: t46c / i9_base / i9b_base / i5c_base (candidate anchor teachers). CPU only. Run with nohup bash <file> &
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 7000000 ]; do sleep 60; done
test -e data/kit/rebuild/exp_zone_basechk2.log || eval $P scripts/global/rebuild_zone_score.py t46c_wind_half i9_base i9b_base > data/kit/rebuild/exp_zone_basechk2.log 2>&1
