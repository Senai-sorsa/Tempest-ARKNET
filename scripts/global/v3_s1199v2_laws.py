"""V3 s1.199 v2: variant likeness laws for corridor.CORRIDOR_PATTERN (law folders only; tempest/output/corridor_pattern.py
unchanged). Each folder holds n1_law.npz and m3_law.npz with the same pattern basis E as data/kit/v3/s1199.

  a      u and v share one law per pattern: L and tau geometric mean of u's and v's, p and q their mean (the joint draw then
         mixes u's and v's amplitudes with one root, keeping the fresh draws' u-v link; weak point (c) u with v 1.19)
  b125   patterns 1-6 (largest scale, the ones the landing integral collects) L x 1.25 (weak point: landing differences
         5 / 18 km worse at 100-300 km)
  b150   the same, L x 1.5
  c      a and b150 together
usage: v3_s1199v2_laws.py [--src data/kit/v3/s1199] [--dst data/kit/v3/s1199v2]
"""
import argparse
import os

import numpy as np

K_LOW = 6


def tie(n1, m3):
    for d, a, b in ((n1, "L", "p"), (m3, "tau", "p")):
        g = np.sqrt(d[a][:, 0] * d[a][:, 1])
        m = (d[b][:, 0] + d[b][:, 1]) / 2
        d[a][:, 0] = d[a][:, 1] = g
        d[b][:, 0] = d[b][:, 1] = m


def widen(n1, f):
    n1["L"][:, :, :K_LOW] *= f


def save(path, d):
    tmp = path + ".tmp.npz"
    np.savez(tmp, **d)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="data/kit/v3/s1199"); ap.add_argument("--dst", default="data/kit/v3/s1199v2")
    a = ap.parse_args()
    for name, steps in (("a", ("tie",)), ("b125", (1.25,)), ("b150", (1.5,)), ("c", ("tie", 1.5))):
        n1 = {k: v.copy() for k, v in np.load(os.path.join(a.src, "n1_law.npz")).items()}
        m3 = {k: v.copy() for k, v in np.load(os.path.join(a.src, "m3_law.npz")).items()}
        for s in steps:
            tie(n1, m3) if s == "tie" else widen(n1, s)
        out = os.path.join(a.dst, name)
        os.makedirs(out, exist_ok=True)
        for f in ("n1_law.npz", "m3_law.npz"):
            if os.path.exists(os.path.join(out, f)):
                raise SystemExit(f"{out}/{f} exists: not overwritten")
        save(os.path.join(out, "n1_law.npz"), n1)
        save(os.path.join(out, "m3_law.npz"), m3)
        print(name, "L u/v k0-3", n1["L"][1, 0, :4].round(0), n1["L"][1, 1, :4].round(0))


if __name__ == "__main__":
    main()
