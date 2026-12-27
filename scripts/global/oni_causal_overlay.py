"""D-30: copy a training file with its ONI column on the causal form (the last season complete before the row's month).
Rows, targets and every other input stay as they are; the copy is an overlay on the same base file (tempest.generator.train._load).
Works for base, balloon and airport files. Refused: a stored ONI that is not the centred table's to the last bit (another index
file, or causal already), any second column built from ONI, an existing destination.

    python scripts/global/oni_causal_overlay.py SRC.npz DST.npz
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)


def main(src, dst, root=os.path.join(ROOT, "data", "raw", "indices")):
    from tempest.generator.train import _load
    from tempest.ingest import indices
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    with np.load(src) as h:
        base = str(h["base_npz"]) if "base_npz" in h.files else os.path.abspath(src)
        extra = {k: h[k] for k in h.files if k not in ("base_npz", "cond", "cond_names")} if "base_npz" in h.files else {}
    z = _load(src); names = [str(x) for x in z["cond_names"]]; used = [n for n in names if "oni" in n.lower()]
    if "oni_form" in z or used != ["oni"]:
        raise SystemExit(f"{src}: causal already, or other inputs built from ONI: {used}")
    k, t = names.index("oni"), np.asarray(z["row_time"]); cond = np.array(z["cond"])
    old, new = (indices.at(indices.load(root, f), t)[:, 0].astype(cond.dtype) for f in indices.ONI_FORMS)
    if not np.array_equal(cond[:, k], old):
        raise SystemExit(f"{src}: {int((cond[:, k] != old).sum())} of {len(old)} rows do not hold the centred ONI of {root}")
    if not np.isfinite(new).all():
        raise SystemExit("rows without a causal ONI")
    cond[:, k] = new
    with open(dst, "xb") as f:
        np.savez(f, base_npz=np.array(base), cond=cond, cond_names=np.array(names), oni_form=np.array("causal"), **extra)
    print(f"wrote {dst}: {len(new)} rows, ONI changed by {np.sqrt(np.mean((new - old) ** 2.0)):.3f} rms")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
