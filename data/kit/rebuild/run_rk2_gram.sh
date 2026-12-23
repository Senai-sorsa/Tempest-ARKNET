cd /c/Users/Senai/Tempest-ARKNET
# RK2 GRAM side (14:5x; relaunched 15:0x with alternating .bin + retry after WinError 5): Earth-GRAM 2026 UseForecast(GFS) on the 234 2023 DEV case-leads, CPU only, ~30 min. nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
echo "RK2g start $(date +%H:%M)" >> $L
test -e data/kit/rebuild/rk2/gram26_uf.npz || CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. .venv/Scripts/python -W ignore -u $S/rk2_gram.py "$(pwd -W)" > data/kit/rebuild/rk2/gram26_uf.log 2>&1
test -e data/kit/rebuild/rk2/gram26_uf.npz && echo "RK2g done $(date +%H:%M)" >> $L || echo "RK2g failed $(date +%H:%M)" >> $L
