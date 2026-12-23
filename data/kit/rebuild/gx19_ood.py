"""GX19 OOD check (MASTER_PLAN 0ey): rough-terrain training rows (years <= 2021, sdor >= its 75th pct), terrain inputs
(add_ple_feature.COLS) scaled x1 / x2 / x3, PLE columns rebuilt from the scaled values. Per model: RMS shift of the
member mean and the mean spread ratio of the u / v / T targets at or below 1 km, relative to x1. Rule (set before the run):
gx19_ple outputs finite, and at x2 and x3 its mean shift <= 1.5 x ra78h_tz1k's and its spread ratio within x1.5 of ra78h_tz1k's.

    python data/kit/rebuild/gx19_ood.py [pt ...]    (default: models/rebuild/ra78h_tz1k.pt models/rebuild/gx19_ple.pt)
"""
import json
import os
import sys

import numpy as np

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import add_ple_feature as PLE
from tempest.generator.sample import Sampler
from tempest.generator.train import _load_one

DATA = os.environ.get("GX19_DATA", "data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple.npz")  # GX19_DATA: overlay matching the model's PLE bins
REP, NROW = 16, 1500


def main(pts):
    z = _load_one(DATA)
    base = _load_one(str(np.asarray(z["base_npz"])))
    names = [str(x) for x in z["cond_names"]]
    tn = [str(x) for x in base["target_names"]]
    cond = np.asarray(z["cond"])
    yr, sd = cond[:, names.index("year")], cond[:, names.index("sdor")]
    ok = np.flatnonzero((yr <= 2021) & (sd >= np.quantile(sd[yr <= 2021], 0.75)))
    rows = cond[np.random.default_rng(19).choice(ok, NROW, replace=False)].astype(np.float32)
    low = [j for j, n in enumerate(tn) if n.split("_")[0] in ("u", "v", "T") and
           (n.endswith("sfc10") or (n.split("_")[-1][1:].isdigit() and int(n.split("_")[-1][1:]) <= 1000))]
    ti = [names.index(c) for c in PLE.COLS]
    res = {}
    for pt in pts:
        smp = Sampler(pt)
        n = len(smp.cond_names)
        assert smp.cond_names == names[:n], f"{pt}: cond_names not a prefix of the overlay's"
        edges = json.loads(smp.ple_edges) if smp.ple_edges else None
        stats = {}
        for s in (1.0, 2.0, 3.0):
            x = rows.copy()
            x[:, ti] *= s
            if edges:
                x[:, len(names) - len(PLE.names_of(edges)):] = PLE.from_cond(x, names, edges)
            out = np.asarray(smp(np.repeat(x[:, :n], REP, 0)))[:, low].reshape(NROW, REP, -1)
            assert np.isfinite(out).all(), f"{pt} x{s}: non-finite output"
            stats[s] = (out.mean(1), out.std(1))
        tag = os.path.basename(pt).removesuffix(".pt")
        res[tag] = {s: (float(np.sqrt(np.mean((stats[s][0] - stats[1.0][0]) ** 2))), float(np.mean(stats[s][1]) / np.mean(stats[1.0][1])))
                    for s in (2.0, 3.0)}
        for s, (sh, sr) in res[tag].items():
            print(f"{tag:14s} x{s:g}: mean shift RMS {sh:.3f}, spread ratio {sr:.3f}", flush=True)
    if len(res) == 2:
        (a, ra), (b, rb) = res.items()
        ok_ = all(rb[s][0] <= 1.5 * ra[s][0] and 1 / 1.5 <= rb[s][1] / ra[s][1] <= 1.5 for s in (2.0, 3.0))
        print(f"OOD rule ({b} vs {a}): {'PASS' if ok_ else 'FAIL'}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["models/rebuild/ra78h_tz1k.pt", "models/rebuild/gx19_ple.pt"])
