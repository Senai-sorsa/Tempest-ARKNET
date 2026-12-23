"""C8 (2026-12-10): latitude-aware IGRA heights, checks on the new raw download (data/raw/dl_igra2_c8). Read-only on stores.
  default: convert a few stations with the default (g0) path into a scratch dir and compare with data/igra_heights
           on the soundings both hold (the raw files were re-downloaded, so NOAA corrections can differ a little).
  frame:   compare the full lat-aware store (data/igra_heights_c8) with the current-code g0 store (data/igra_heights_cur,
           same raw, same code, so only the frame differs): per latitude band, the mean
           change of T at 5 / 10 / 15 km on shared soundings (what the frame fix moves).
Rules (set before):
  default PASS = >= 99 % of the shared soundings bit-identical in u, v, T, RH, lnp, sfc, elev.
  frame   PASS = the store covers >= 95 % of the old store's stations; T changes grow with height, have opposite sign
          in the tropics (|lat| < 20) and the polar band (|lat| > 60), and stay < 0.5 K in band mean (tens of metres).
Years 1991-2025 as the converter caps them; nothing is scored."""
import glob
import os
import sys

import numpy as np

from tempest.ingest.igra_to_heights import EXT_HEIGHTS, convert, load

OLD, NEW, CUR = "data/igra_heights", "data/igra_heights_c8", "data/igra_heights_cur"   # CUR = current code, default g0 frame
KEYS = ("u", "v", "T", "RH", "p", "sfc", "elev")


def shared(a, b):
    ta, tb = a["time"], b["time"]
    if not len(ta) or not len(tb):   # station with no soundings in the window
        return np.array([], int), np.array([], int), True
    _, ia, ib = np.intersect1d(ta, tb, return_indices=True)
    keep = (np.unique(ta, return_counts=True)[1].max() == 1) and (np.unique(tb, return_counts=True)[1].max() == 1)
    return ia, ib, keep


def default(scratch, sids):
    tot = same = 0
    for sid in sids:
        convert(f"data/raw/dl_igra2_c8/{sid}-data.txt.zip", scratch, 1991, 2025)
        a, b = load(os.path.join(scratch, f"{sid}.npz")), load(os.path.join(OLD, f"{sid}.npz"))
        ia, ib, _ = shared(a, b)
        eq = np.ones(len(ia), bool)
        for k in KEYS:
            x, y = a[k][ia], b[k][ib]
            eq &= np.array([np.array_equal(p, q, equal_nan=True) for p, q in zip(x, y)])
        tot += len(ia); same += eq.sum()
        print(f"{sid}: new {len(a['time'])} old {len(b['time'])} shared {len(ia)} identical {eq.mean():.4f}", flush=True)
    f = same / max(tot, 1)
    print(f"default: {same}/{tot} shared soundings identical ({f:.4%}) -> {'PASS' if f >= 0.99 else 'FAIL'}")


def frame():
    old = {os.path.basename(p)[:-4] for p in glob.glob(f"{OLD}/*.npz")}
    new = {os.path.basename(p)[:-4] for p in glob.glob(f"{NEW}/*.npz")}
    cov = len(old & new) / len(old)
    ks = [int(np.flatnonzero(EXT_HEIGHTS == h)[0]) for h in (5000, 10000, 15000)]
    bands = {"tropics": (0, 20), "mid": (20, 60), "polar": (60, 91)}
    acc = {b: [[] for _ in ks] for b in bands}
    for sid in sorted(old & new):
        a, b = load(f"{NEW}/{sid}.npz"), load(f"{CUR}/{sid}.npz")
        assert str(a.get("height_frame", "")) == "wgs84"
        ia, ib, _ = shared(a, b)
        if not len(ia):
            continue
        la = abs(float(np.median(a["lat"][ia])))
        bnd = next(k for k, (lo, hi) in bands.items() if lo <= la < hi)
        for j, k in enumerate(ks):
            d = a["T"][ia, k] - b["T"][ib, k]
            d = d[np.isfinite(d)]
            if len(d):
                acc[bnd][j].append(d.mean())
    print(f"coverage {len(old & new)}/{len(old)} stations ({cov:.1%})")
    m = {}
    for bnd in bands:
        m[bnd] = [float(np.mean(v)) if v else np.nan for v in acc[bnd]]
        print(f"{bnd:8s} ({len(acc[bnd][0])} stations): mean dT at 5/10/15 km = " + " / ".join(f"{x:+.3f}" for x in m[bnd]) + " K")
    grow = all(abs(m[b][2]) >= abs(m[b][0]) for b in ("tropics", "polar"))
    opp = all(np.sign(m["tropics"][j]) == -np.sign(m["polar"][j]) for j in range(3))
    small = all(abs(x) < 0.5 for b in bands for x in m[b])
    ok = cov >= 0.95 and grow and opp and small
    print(f"frame: coverage {cov >= 0.95}, grows {grow}, opposite sign {opp}, < 0.5 K {small} -> {'PASS' if ok else 'FAIL'}")


if __name__ == "__main__":
    if sys.argv[1] == "default":
        default(sys.argv[2], sys.argv[3:])
    else:
        frame()
