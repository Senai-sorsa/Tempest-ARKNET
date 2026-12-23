cd /c/Users/Senai/Tempest-ARKNET
# DP6: Mode F arms on paired HRES / GEFS rows (train 2016-17, val 2018, test 2019). Waits for the RV1m GPU chain.
L=data/kit/rebuild/chain_DP6.log
P="env PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -u -W ignore"
until grep -q "RV1m done" data/kit/rebuild/chain_RV1m.log 2>/dev/null; do sleep 120; done
for a in A C B G; do
  test -e results/MF_global/dp6_$a.pt || $P scripts/global/dp6_gefs.py train --arm $a > data/kit/rebuild/train_dp6_$a.log 2>&1
  test -e results/MF_global/dp6_$a.pt && echo "dp6 $a trained $(date +%H:%M)" >> $L || echo "dp6 $a failed $(date +%H:%M)" >> $L
done
$P scripts/global/dp6_gefs.py judge --arms C,B,G > data/kit/rebuild/dp6_judge.log 2>&1
echo "DP6 done $(date +%H:%M)" >> $L
