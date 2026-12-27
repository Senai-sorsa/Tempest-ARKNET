"""B5-01: mean ln z0 per 0.125 deg cell from the CGLS-LC100 v3.0.1 class map (epoch 2018, 100 m, CC BY 4.0), for tempest.geo.statics.roughness_grid.
One row of 256 x 256 tiles is held at a time. CPU only; never overwrites.

    python scripts/global/build_lc100_z0.py [--src TIF] [--out NPZ]
"""
import argparse
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tempest.geo.statics import LC100_Z0, Z0_CLASS  # noqa: E402

SRC = "data/raw/cgls_lc100/lc100_v301_2018_class.tif"
BLOCK = 126                     # pixels of 1/1008 deg = 0.125 deg


def block_mean(rows, lut, total, first, block=BLOCK):
    """Add the ln z0 of class rows (r, W) that start at pixel row `first` to total (nlat, nlon)."""
    x = np.add.reduceat(lut[rows], np.arange(0, rows.shape[1], block), axis=1)
    np.add.at(total, (first + np.arange(len(rows))) // block, x)


def build(src, out, block=BLOCK, lat0=80.0, lon0=-180.0, px=1 / 1008):
    import tifffile
    if os.path.exists(out):
        raise SystemExit(f"{out} exists: never overwritten")
    lut = np.full(256, np.log(Z0_CLASS[0]), np.float32)
    for c, z in Z0_CLASS.items():
        lut[c] = np.log(z)
    with tifffile.TiffFile(src) as t:
        g = t.pages[0]
        H, W = g.shape
        if H % block or W % block:
            raise SystemExit(f"{src}: {g.shape} is not a multiple of {block}")
        th, tw = g.tilelength, g.tilewidth
        across, total = -(-W // tw), np.zeros((H // block, W // block), np.float64)
        for r in range(-(-H // th)):
            band = np.zeros((th, across * tw), np.uint8)
            for c in range(across):
                k = r * across + c
                if g.databytecounts[k]:
                    t.filehandle.seek(g.dataoffsets[k])
                    a = np.squeeze(g.decode(t.filehandle.read(g.databytecounts[k]), k)[0])
                    band[:a.shape[0], c * tw:c * tw + a.shape[1]] = a
            block_mean(band[:min(th, H - r * th), :W], lut, total, r * th, block)
    d = block * px
    tmp = out + ".part.npz"
    np.savez_compressed(tmp, logz0=(total / block ** 2).astype(np.float32), lat0=lat0 - d / 2, lon0=lon0 + d / 2, dlat=-d, dlon=d,
                        source=np.array("CGLS-LC100 v3.0.1 epoch 2018 (CC BY 4.0)"))
    os.replace(tmp, out)
    print(f"wrote {out}: {total.shape}, ln z0 {total.min() / block ** 2:.2f}..{total.max() / block ** 2:.2f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out", default=LC100_Z0)
    a = ap.parse_args()
    build(a.src, a.out)
