"""V3 depart-turn-nofade: verdict of the one-seed screen against 2.1, rule of proactive_074 field 8, fixed 2026-12-28 before the run (plan row dr.48).
PASS all of: tie of wind speed below 1 km (mean lam90 over level pairs, all members) at least .024 lower than 2.1 with a station range below 0; 10 m >8 m/s ratio <= 1.35;
u, v, T CRPS each at most 1 % worse than 2.1; low-Ri share <= .2291. CRPS, 10 m and Ri come from the grade_step.py file. A fail also exits 0: it is a result.
--ri-bands (option B of D-35, task_103 section 4, fixed 2026-12-28 before any b5e score): line 4 becomes low Ri per height band, layers() of v3_layerstab_read.py on the layers the
balloon has, every case with equal weight: no band both above the balloons and more than 5 % above the reference. The pooled share is then only shown.
usage: v3_depart_turn_screen.py --arm A.npz --ref R.npz --grade G.json --out O.json [--truth T.npz] [--ri-bands]"""
import argparse
import json
import os
import sys

import numpy as np

sys.path[:0] = [".", "scripts/global"]
from v3_layerstab_read import layers
from tempest.profiles.to_heights import HEIGHTS

H = np.asarray(HEIGHTS, float)
LOW, K3 = np.flatnonzero(H < 1000), int(np.flatnonzero(H == 300)[0])
OFF = ~np.eye(len(LOW), dtype=bool)
MID = .5 * (H[1:] + H[:-1])
BANDS = {"0-1 km": (0, 1000), "0.5-1 km": (500, 1000), "1-3 km": (1000, 3000), "3-6 km": (3000, 6000), "6-12 km": (6000, 12000), "above 12 km": (12000, np.inf)}
SHOWN = {"0-0.1 km": (0, 100), "0.1-0.5 km": (100, 500)}                    # printed, no line


def tie(P, C):
    return (P / np.maximum(C, 1)[..., :, None])[..., OFF].mean(-1)


def parts(s, site, ns):                              # (cases, members, low levels) -> per-station exceedance products and counts, thresholds pooled over all
    e = (s > np.quantile(s, .9, axis=(0, 1))).astype(np.float32)
    P, C = np.zeros((ns, len(LOW), len(LOW))), np.zeros((ns, len(LOW)))
    for i, x in enumerate(e):
        P[site[i]] += x.T @ x; C[site[i]] += x.sum(0)
    return P, C


def band_share(q, seen):                             # low-Ri share per layer (cases, layers) -> per band, every case with equal weight
    out = {}
    for b, (lo, hi) in {**BANDS, **SHOWN}.items():
        w = seen & (MID >= lo) & (MID < hi); n = w.sum(1); k = n > 0
        out[b] = float((np.where(w, q, 0).sum(1)[k] / n[k]).mean())
    return out


def low_ri_bands(files, truth):
    with np.load(truth, allow_pickle=True) as t:
        ob = layers(*(t[k].astype(float) for k in "uvT"), H)[0]
    seen, out = np.isfinite(ob), {}
    out["balloon"] = band_share(ob, seen)
    for n, f in files.items():
        with np.load(f) as d:
            x = [d[k] for k in "uvT"]
        assert len(x[0]) == len(ob), n
        q = np.concatenate([layers(*(y[i:i + 100].astype(float) for y in x), H)[0].mean(1) for i in range(0, len(ob), 100)])
        assert np.isfinite(q[seen]).all(), f"{n}: a layer the balloon has is missing"
        out[n] = band_share(q, seen)
    return {b: {n: round(v[b], 5) for n, v in out.items()} | {"ok": not (out["arm"][b] > out["balloon"][b] and out["arm"][b] > 1.05 * out["ref"][b])} for b in out["balloon"]}


def main():
    ap = argparse.ArgumentParser()
    for k in ("arm", "ref", "grade", "out"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--truth", default="data/kit/rebuild/b5_truth.npz")
    ap.add_argument("--ri-bands", action="store_true")
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists; give a new name")
    with np.load(a.truth, allow_pickle=True) as t:
        so, st = np.hypot(t["u"], t["v"]).astype(np.float32), np.array([str(c).split("|")[0] for c in t["case"]])
    ok = np.isfinite(so[:, LOW]).all(1) & np.isfinite(so[:, K3])
    site = np.unique(st[ok], return_inverse=True)[1]; ns = site.max() + 1
    boot = np.random.default_rng(0).integers(0, ns, (2000, ns))
    res, B = {"cases": int(ok.sum()), "stations": int(ns)}, {}
    P, C = parts(so[ok][:, None, LOW], site, ns); res["balloon_tie"] = round(float(tie(P.sum(0), C.sum(0))), 4)
    for n in ("ref", "arm"):
        with np.load(getattr(a, n)) as d:
            s = np.hypot(d["u"][ok].astype(np.float32), d["v"][ok].astype(np.float32))
        assert np.isfinite(s[..., :K3 + 1]).all(), n
        P, C = parts(s[..., LOW], site, ns); B[n] = tie(P[boot].sum(1), C[boot].sum(1))
        o = so[ok]
        res[n] = {"members": s.shape[1], "tie": round(float(tie(P.sum(0), C.sum(0))), 4), "ten_over8": round(float((s[..., 0] > 8).mean() / (o[:, 0] > 8).mean()), 3),
                  "ten_over10": round(float((s[..., 0] > 10).mean() / (o[:, 0] > 10).mean()), 3), "calm": round(float((s[..., 0] < 1.5).mean() / (o[:, 0] < 1.5).mean()), 3),
                  "w300_over20": round(float((s[..., K3] > 20).mean() / (o[:, K3] > 20).mean()), 3),
                  "ten_speed_when_w300_under_2": round(float(s[..., 0][s[..., K3] < 2].mean() / o[:, 0][o[:, K3] < 2].mean()), 3)}
    res["tie_change"] = [round(float(z), 4) for z in (res["arm"]["tie"] - res["ref"]["tie"], *np.percentile(B["arm"] - B["ref"], [2.5, 97.5]))]
    with open(a.grade, encoding="utf-8") as h:
        g = json.load(h)
    assert os.path.basename(g["arm"]) == os.path.basename(a.arm) and os.path.basename(g["prev"]) == os.path.basename(a.ref), "the grade belongs to other files"
    m = g["metrics"]
    res["crps_pct_vs_ref"], res["low_ri"], res["ten_over8_grade"] = g["crps_pct_vs_prev"], m["after_ri_hi_shear"], m["c2_guard"]["ratio"]
    res["lines"] = {"tie": res["tie_change"][0] <= -.024 and res["tie_change"][2] < 0, "ten_over8": m["c2_guard"]["ratio"] <= 1.35,
                    "crps": all(v <= 1 for v in g["crps_pct_vs_prev"].values()), "low_ri": m["after_ri_hi_shear"] <= .2291}
    if a.ri_bands:
        res["low_ri_bands"] = low_ri_bands({"ref": a.ref, "arm": a.arm}, a.truth)
        res["lines"]["low_ri"] = all(res["low_ri_bands"][b]["ok"] for b in BANDS)
    res["verdict"] = "PASS" if all(res["lines"].values()) else "FAIL"
    with open(a.out, "w", encoding="utf-8") as h:
        json.dump(res, h, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
