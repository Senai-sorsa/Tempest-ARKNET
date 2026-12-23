cd /c/Users/Senai/Tempest-ARKNET
for cfg in "8 1000" "10 1e9" "10 1000" "8 5000" "8 12000"; do set -- $cfg
  GX_A=$1 GX_TOP=$2 CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. .venv/Scripts/python -u -W ignore -I data/kit/rebuild/stack_modef.py "$(pwd -W)" > data/kit/rebuild/gx1v_a$1_top$2.log 2>&1; rc=$?
  echo "GX1v a$1 top$2 judged $(date +%H:%M) rc $rc" >> data/kit/rebuild/chain_CM1.log
done
