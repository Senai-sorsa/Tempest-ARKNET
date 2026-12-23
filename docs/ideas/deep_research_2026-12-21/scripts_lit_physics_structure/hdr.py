"""Print npz member shapes without loading them."""
import sys, zipfile
import numpy as np
from numpy.lib import format as F
for p in sys.argv[1:]:
    print(p); zf = zipfile.ZipFile(p)
    for n in zf.namelist():
        with zf.open(n) as f:
            v = F.read_magic(f); s = (F.read_array_header_1_0 if v == (1, 0) else F.read_array_header_2_0)(f)
        print("  ", n, s[0], s[2])
    z = np.load(p, allow_pickle=True)
    for k in ("cond_names", "names", "target_names"):
        if k in z.files: print("  ", k, list(map(str, z[k])) if len(z[k]) < 90 else [str(x) for x in z[k][::44]])
