cd /c/Users/Senai/Tempest-ARKNET
# T8: GRUAN GDP -> data/gruan_heights (handover 2026-12-05). CPU, low priority, 2 workers, resumable. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
echo "GRUAN convert start $(date +%H:%M)" >> $L
PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore -u -m tempest.ingest.gruan_to_heights --workers 2 >> data/kit/rebuild/gruan_convert.log 2>&1
grep -q "gruan_to_heights done" data/kit/rebuild/gruan_convert.log && echo "GRUAN convert done $(date +%H:%M)" >> $L || echo "GRUAN convert failed $(date +%H:%M)" >> $L
