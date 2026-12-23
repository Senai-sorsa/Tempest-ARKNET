S=$1   # scratch folder
bash run.sh s3b_direction.py $S > s3b_direction.log 2>&1
bash run.sh s4a_factor.py $S/stw $S > s4a_factor.log 2>&1
bash run.sh s4_draw.py $S/gs $S/stw/sw $S/stw/factor.npz > s4_draw.log 2>&1
echo done >> s4_draw.log
