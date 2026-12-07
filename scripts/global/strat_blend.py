"""Cold-T tail rung (REBUILD_LOCAL_EXPERIMENTS 2026-12-05 11:2x): the balloon fine-tune costs tw T<q10 12-18 km +1.6..3.3 %
while base-only arms show none. Test without training: take one arm's bench file and swap in another arm's VAR above
TOP m (member for member; the two ensembles are independent, so the profile is spliced, not averaged).

    python scripts/global/strat_blend.py FT BASE TOP_M OUT [VARS=T]     # writes data/kit/rebuild/OUT.npz, never overwrites
"""
import os
import sys

import numpy as np

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG  # noqa: E402
from rebuild_bench import OUT  # noqa: E402


def splice(ft, base, above):
    """-> ft with the columns marked by `above` taken from base."""
    out = ft.copy()
    out[..., above] = base[..., above]
    return out


def main(ft, base, top, out, vars_="T"):
    dst = os.path.join(OUT, out + ".npz")
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    a, b = np.load(os.path.join(OUT, ft + ".npz")), np.load(os.path.join(OUT, base + ".npz"))
    assert list(a["case"]) == list(b["case"])
    above = np.asarray(EG.heights()) > float(top)
    assert above.shape == (a["T"].shape[-1],) and 0 < above.sum() < len(above)
    res = {v: (splice(a[v], b[v], above) if v in vars_.split(",") else a[v]) for v in EG.VARS}
    np.savez_compressed(dst, case=a["case"], **res)
    print(f"wrote {dst}: {vars_} above {top} m ({above.sum()} levels) from {base}, rest from {ft}")


if __name__ == "__main__":
    x = np.zeros((2, 3, 4)); y = np.ones((2, 3, 4)); m = np.array([False, False, True, True])
    s = splice(x, y, m)
    assert (s[..., 2:] == 1).all() and (s[..., :2] == 0).all() and (x == 0).all()
    main(*sys.argv[1:6])
