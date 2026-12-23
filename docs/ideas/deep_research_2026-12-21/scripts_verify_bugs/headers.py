import zipfile,numpy as np
from numpy.lib import format as f
for p in ["data/train/balloon_pairs.npz","data/train/depart_bank.npz","data/kit/rebuild/b5_truth.npz","data/kit/rebuild/b5_gxs_lr4nf4k_s100.npz"]:
    print(p); z=zipfile.ZipFile(p)
    for n in z.namelist():
        with z.open(n) as h:
            v=f.read_magic(h); s,_,d=(f.read_array_header_1_0 if v==(1,0) else f.read_array_header_2_0)(h); print("  ",n,s,d)
