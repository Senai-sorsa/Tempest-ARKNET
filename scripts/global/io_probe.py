"""Cheap cluster probe (no GPU, no model): is scoring slow because of scattered memmap row reads?
Times, on one dataset file not read recently:
  (1) a sample of the scattered row reads tempest.scoring.score did (memmap fancy index), extrapolated to a full score;
  (2) the one-pass read into RAM the fix does (np.array);
and prints the thread / CPU / GPU environment the jobs run in (the other suspect: thread oversubscription).
  python scripts/global/io_probe.py data/train/g2_hilo_dpd.npz"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, ".")
from tempest.generator.train import _load  # noqa: E402

path = sys.argv[1]
nsample = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
print(f"file {path}  {os.path.getsize(path) / 1e9:.2f} GB")
print(f"os.cpu_count {os.cpu_count()}  usable cpus {len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else '?'}  "
      f"OMP_NUM_THREADS={os.environ.get('OMP_NUM_THREADS')}  SLURM_CPUS_PER_TASK={os.environ.get('SLURM_CPUS_PER_TASK')}")
try:
    import torch
    print(f"torch threads {torch.get_num_threads()}  cuda {torch.cuda.is_available()}")
except ImportError:
    pass

d = _load(path)
t = d["target"]
n = len(t)
full = 5000 * 199 * 2  # lower bound: only the clim + clim15 draws (pool_scores and the Gaussian fits read more; the cache warms as it goes)
rng = np.random.default_rng(0)
idx = rng.integers(0, n, nsample)  # unsorted, like draws.ravel() in score.py
t0 = time.time()
x = t[idx]
dt = time.time() - t0
assert x.shape == (nsample, t.shape[1])
print(f"(1) scattered memmap read: {nsample:,} rows in {dt:.1f} s -> {dt / nsample * 1e6:.0f} us/row; "
      f"a score reads at least {full / 1e6:.1f} M rows -> >= ~{dt / nsample * full / 60:.0f} min cold (laptop: ~220 us/row)")
t0 = time.time()
a = np.array(t)
dt2 = time.time() - t0
print(f"(2) one-pass read into RAM: {a.nbytes / 1e9:.2f} GB in {dt2:.1f} s ({a.nbytes / 1e9 / max(dt2, 1e-9):.2f} GB/s)")
t0 = time.time()
y = a[rng.integers(0, n, 5000 * 199)]
print(f"(3) the same scattered reads from RAM: {len(y):,} rows in {time.time() - t0:.1f} s")
assert np.array_equal(a[idx], x)  # same bytes either way
print("VERDICT:", "memmap reads are the bottleneck" if dt / nsample * full > 10 * (dt2 + 60) else "memmap reads are NOT the main cost; look elsewhere")
