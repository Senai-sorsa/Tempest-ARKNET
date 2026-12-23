# usage: bash run.sh script.py args ; waits for 3.5 GB free RAM, 2 threads, low priority, no GPU
cd "$(dirname "$0")"
until [ "$(powershell -NoProfile -c '(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory')" -gt 3670016 ]; do echo waiting for RAM; sleep 20; done
export CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1
nice -n 15 ../../../../.venv/Scripts/python.exe -W ignore -u "$@"
