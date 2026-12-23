cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=8 PYTHONPATH=.
P=".venv/Scripts/python.exe scripts/global/cmp_score.py"
L=data/kit/cmp
run(){ log=$1; shift; nice -n 10 $P "$@" > $L/$log 2>&1; echo "EXIT $?" >> $L/$log; }
run score_dev_all.log dev
run score_dev_droprep.log dev --drop-repaired
run score_dev_g26_deep.log dev --only V2 V1 clim G26m G26n --deep
run score_y2024.log y2024 --locked
run score_y2025.log y2025 --locked
run score_y2024_deep.log y2024 --locked --only V2 V1 clim G26m G26n --deep
run score_y2025_deep.log y2025 --locked --only V2 V1 clim G26m G26n --deep
echo ALLDONE >> $L/run_scores.done
