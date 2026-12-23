cd /c/Users/Senai/Tempest-ARKNET
# 0oh: d1b_runtime_check of bundle_v3_gx22le on the GPU (the bench npz were made on the GPU; torch.randn streams differ CPU vs CUDA).
# Waits for GPU memory < 6000 MiB (MFO1 trains). New log tag; the CPU attempt is kept in d1b_runtime_check_gx22le.log.
until [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | tr -d ' \r')" -lt 6000 ]; do sleep 60; done
PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=4 nice .venv/Scripts/python -W ignore -u data/kit/rebuild/d1b_runtime_check.py gx22le_s100 bundle_v3_gx22le > data/kit/rebuild/d1b_runtime_check_gx22le_gpu.log 2>&1
