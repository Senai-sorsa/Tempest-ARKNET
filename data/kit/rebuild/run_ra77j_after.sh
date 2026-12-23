cd /c/Users/Senai/Tempest-ARKNET
# RA77j launcher (06:1x): start after RA78e has trained (keeps at most 2 GPU jobs), then the own slot gate.
timeout 14400 bash -c 'until grep -qE "RA78e (trained|failed)" data/kit/rebuild/chain_H.log; do sleep 60; done'
sleep 60
bash data/kit/rebuild/run_ra77j.sh
