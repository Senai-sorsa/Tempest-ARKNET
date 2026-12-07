"""QBO1 (REBUILD_LOCAL_EXPERIMENTS 2026-12-05 19:2x): copies of existing cond columns under NAME_nl, so a column that is a
linear feature (kept out of the main network: model.Generator drops linear_cols from keep_cols) also reaches the main
network. Reason: qbo30 / qbo50 are linear only, so the QBO phase can shift the mean but never the spread; SB4 is fast AND
over-spread in the QBO30-easterly tropical 12-18 km cell. rebuild_bench.py fills NAME_nl from the bundle's NAME input.

    python scripts/global/add_dup_feature.py SRC.npz DST.npz qbo30 qbo50     # overlay; SRC may itself be an overlay; never overwrites
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
SUFFIX = "_nl"


def widen(cond, names, cols):
    """-> (cond with copies of `cols` appended, new names)."""
    assert not {c + SUFFIX for c in cols} & set(names), "already duplicated"
    idx = [names.index(c) for c in cols]
    return np.concatenate([cond, cond[:, idx]], 1), names + [c + SUFFIX for c in cols]


def main(src, dst, *cols):
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    z = np.load(src)
    if "base_npz" in z.files:                        # overlay: keep its base, widen its cond
        base, cond, names = str(z["base_npz"]), np.asarray(z["cond"]), [str(x) for x in z["cond_names"]]
    else:
        base, cond, names = os.path.abspath(src), np.asarray(z["cond"]), [str(x) for x in z["cond_names"]]
    out, new = widen(cond, names, list(cols))
    np.savez(dst, base_npz=np.array(base), cond=out.astype(cond.dtype), cond_names=np.array(new))
    print(f"wrote {dst}: {len(out)} rows, + {new[len(names):]} (base {base})")


if __name__ == "__main__":
    c, n = widen(np.arange(6.0).reshape(2, 3), ["a", "b", "c"], ["c", "a"])
    assert n == ["a", "b", "c", "c_nl", "a_nl"] and (c[:, 3] == c[:, 2]).all() and (c[:, 4] == c[:, 0]).all()
    if len(sys.argv) > 3:
        main(*sys.argv[1:])
    else:
        print("selftest ok")
