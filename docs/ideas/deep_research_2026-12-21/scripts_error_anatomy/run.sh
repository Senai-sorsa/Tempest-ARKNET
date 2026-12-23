# usage: run.sh script.py ; waits for the shared RAM lock, releases its own lock on exit (trash: recoverable)
L=docs/ideas/deep_research_2026-12-21/.ramlock; D=docs/ideas/deep_research_2026-12-21/scripts_error_anatomy
until mkdir $L 2>/dev/null; do sleep 20; done; trap "trash $L" EXIT
CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=4 PYTHONIOENCODING=utf-8 PYTHONPATH=".;$D" nice .venv/Scripts/python.exe -W ignore -u $D/$1 > $D/${1%.py}.log 2>&1
