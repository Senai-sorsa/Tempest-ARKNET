cd /c/Users/Senai/Tempest-ARKNET
# 19:1x 2026-12-12: rec_s5 stopped (VRAM spill made both rec trains ~10x slow); resume stream 4/5 once no Mode F / generator train holds the GPU.
until [ "$(ps -ef | grep -E 'modeF_global train|tempest.generator.train' | grep -vc grep)" -eq 0 ] && [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | tr -d '\r ')" -lt 3000 ]; do sleep 60; done
echo "$(date +%H:%M) [45] resume after VRAM-spill stop" >> data/kit/rebuild/queue_mfo1.log
bash data/kit/rebuild/run_mfo1.sh 4 5
