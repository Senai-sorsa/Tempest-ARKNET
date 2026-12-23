"""S3b: the direction part of s3_wave_shape.py again; its |lat|>=15 rows gave NaN because columns with exactly zero or missing energy or wind were kept. Same rule: HOLDS if own - other >= .05, STOP if < .02. usage: s3b_direction.py <scratch dir>"""
import sys, numpy as np
A2 = sys.argv[1]; rng = np.random.default_rng(1); src = open("s3_wave_shape.py", encoding="utf-8").read(); src = src[src.index("r = np.load(A2"):]
src = src.replace("m = m & g;", "m = m & g & np.isfinite(x + y);").replace("cl[m], return_inverse=True); W_", "cl[m], return_inverse=True); print('dropped', (g & ~np.isfinite(x + y)).sum(), end=' | '); W_").replace("ot = w.copy()", "ot = w.copy(); g = g & np.isfinite(w).all(1) & (cxx + cyy > 1e-6)")
exec(compile(src, "s3b", "exec"))
