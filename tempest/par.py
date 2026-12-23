"""Row-block threading for the scoring numpy work. numpy releases the GIL in its heavy loops, so independent row
blocks run on all the cores a job gets; every row is computed exactly as before, so the numbers are unchanged."""
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np


def n_threads():
    try:
        return max(1, len(os.sched_getaffinity(0)))  # the cores Slurm gave this job, not the whole node
    except AttributeError:  # Windows / macOS
        return os.cpu_count() or 1


def blocks(f, n, step):
    """Run f(i0, i1) for consecutive row blocks [i0, i1) of range(n) in threads; f writes its own slice of the output."""
    starts = range(0, n, max(1, step))
    if len(starts) < 2 or n_threads() == 1:
        for i in starts:
            f(i, min(i + step, n))
        return
    with ThreadPoolExecutor(n_threads()) as ex:
        for r in [ex.submit(f, i, min(i + step, n)) for i in starts]:
            r.result()  # re-raise any error from a block


def rows(f, x, step=256):
    """f applied to row blocks of x (rows along axis 0), results stacked: the threaded form of f(x) for a row-wise f."""
    out = [None] * ((len(x) + step - 1) // step)
    blocks(lambda i, j: out.__setitem__(i // step, f(x[i:j])), len(x), step)
    return np.concatenate(out) if out else f(x)
