"""Wave 2 seed card on b5 (2019-21): arms against same-seed references and, as ratios only, against Earth-GRAM 2026. Rule fixed 2026-12-28, before seeds 202 and 303.

    PY scripts/wave12/seed_card.py --arms A101 A202 A303 --refs R101 R202 R303 --out O.json      (names in data/kit/rebuild, no .npz)

Cells: u, v, T x 4 height bands, v also over the 6 lowest levels, u over all levels; fair CRPS, station bootstrap (paired, all seeds together).
PASS  no VETO, and the 10 m wind > 8 m/s is at most 1.35 x as often as in the balloons for every seed
VETO  one cell more than 0.5 % worse with a range above 0 in at least 2 seeds (needs 2 or more seeds)
Earth-GRAM: win / tie / loss of the seed-mean CRPS by the sign of the station range, and the ratio. No absolute score is written.
"""
import argparse
import json
import sys

import numpy as np
import pandas as pd

sys.path[:0] = [".", "scripts/global"]
from earthgram_global import BANDS, boot, heights  # noqa: E402

R = "data/kit/rebuild/"


def fair(e, y, chunk=100):
    """(n, m, L), (n, L) -> (n, L) fair CRPS; NaN where the balloon or a member is missing"""
    m = e.shape[1]; w = (2.0 * np.arange(m) - m + 1)[None, :, None]; out = []
    for i in range(0, len(e), chunk):
        s, o = np.sort(e[i:i + chunk], 1).astype(np.float64), y[i:i + chunk].astype(float)
        out.append(np.abs(s - o[:, None]).mean(1) - (w * s).sum(1) / (m * (m - 1)))
    return np.concatenate(out)


def cells(v, H):
    c = {f"{v} {n}": (H >= lo) & (H < hi) for n, lo, hi in BANDS}
    if v == "u":
        c["u all levels"] = np.ones(len(H), bool)
    if v == "v":
        c["v lowest 6"] = np.arange(len(H)) < 6
    return c


def change(a, r, st):
    """per-case CRPS a against r -> % change and its station range"""
    ok = np.isfinite(a) & np.isfinite(r); s = r[ok].mean()
    return [round(100 * x / s, 2) for x in boot(a[ok] - r[ok], st[ok], np.random.default_rng(0))]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arms", nargs="+", required=True); ap.add_argument("--refs", nargs="+", required=True)
    ap.add_argument("--gram", default="b5_gram26m"); ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    assert len(a.arms) == len(a.refs), "one reference per arm"
    rng = np.random.default_rng(0); t = rng.normal(size=(5, 1)); e = rng.normal(size=(5, 7, 1))
    want = np.abs(e - t[:, None]).mean(1) - np.abs(e[:, :, None] - e[:, None]).sum((1, 2)) / (2 * 7 * 6)
    assert np.allclose(fair(e, t), want), "fair CRPS"
    c = pd.read_csv(R + "b5_cases.csv"); st = c.station.to_numpy(); H = heights(); Y = np.load(R + "b5_truth.npz", allow_pickle=True)
    assert c.year.between(2019, 2021).all() and list(Y["case"]) == c.case.tolist()
    F = {n: np.load(f"{R}{n}.npz", allow_pickle=True) for n in {*a.arms, *a.refs, a.gram}}
    assert all(list(f["case"]) == c.case.tolist() for f in F.values()), "another case order"
    ten, out, gram = {}, {}, {}
    for v in ("u", "v", "T"):
        S = {}
        for n, f in F.items():
            e = f[v]; S[n] = fair(e, Y[v])
            if n in a.arms and v != "T":
                ten[n] = ten.get(n, 0) + e[..., 0].astype(float) ** 2
        for name, j in cells(v, H).items():
            # levels missing in either file leave both sides, so the two means hold the same balloons
            m = lambda x, y: (np.where(np.isfinite(y[:, j]), x[:, j], np.nan), np.where(np.isfinite(x[:, j]), y[:, j], np.nan))
            def pair(x, y):
                p, q = m(x, y); ok = np.isfinite(p).any(1)
                r = np.full((2, len(p)), np.nan); r[0, ok], r[1, ok] = np.nanmean(p[ok], 1), np.nanmean(q[ok], 1)
                return change(r[0], r[1], st)
            mean = lambda ns: np.mean([S[n] for n in ns], 0)
            out[name] = {"per_seed": [pair(S[x], S[y]) for x, y in zip(a.arms, a.refs)], "mean": pair(mean(a.arms), mean(a.refs))}
            g = pair(mean(a.arms), S[a.gram])
            gram[name] = {"ratio": round(1 + g[0] / 100, 3), "result": "win" if g[2] < 0 else "loss" if g[1] > 0 else "tie"}
    obs = (np.hypot(Y["u"][:, 0], Y["v"][:, 0]) > 8).mean()
    c2 = {n: round(float((np.sqrt(x) > 8).mean() / obs), 3) for n, x in ten.items()}
    veto = [k for k, x in out.items() if sum(d > .5 and lo > 0 for d, lo, _ in x["per_seed"]) >= 2]
    r = {"verdict": "PASS" if not veto and max(c2.values()) <= 1.35 else "FAIL", "veto": veto, "ten_m_gt8_ratio": c2, "arms": a.arms, "refs": a.refs,
         "wind_gain_confirmed": all(out[k]["mean"][2] < 0 for k in ("u all levels", "v lowest 6")), "crps_pct": out, "earth_gram_2026": gram,
         "earth_gram_wtl": [sum(x["result"] == k for n, x in gram.items() if n.endswith("km")) for k in ("win", "tie", "loss")]}     # the 12 bands only: the 2 pooled cells overlap them
    txt = json.dumps(r, indent=1); print(txt)
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(txt)


if __name__ == "__main__":
    main()
