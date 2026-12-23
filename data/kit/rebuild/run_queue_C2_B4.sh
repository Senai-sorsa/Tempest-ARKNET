# Queue (2026-12-11): after MS1 ends (one Mode F eval at a time), run C2 arm 1 then B4 arm 1. Rules are in run_C2.sh / run_B4.sh.
cd /c/Users/Senai/Tempest-ARKNET
until grep -q "MS1 done" data/kit/rebuild/chain_MS1.log; do sleep 120; done
bash data/kit/rebuild/run_C2.sh
bash data/kit/rebuild/run_B4.sh _b4a 0
echo "queue C2 B4 done $(date +%H:%M)" >> data/kit/rebuild/chain_B4.log
