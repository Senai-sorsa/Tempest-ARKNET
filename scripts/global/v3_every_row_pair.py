"""0x101, idea depart-every-row on nets trained from 2001 on: a target check before the GPU and the verdict after it. Years 1995-2000, raw, CPU.

    python scripts/global/v3_every_row_pair.py target --bank data/train/depart_bank_2001_2018_siteT10.npz --out OUT.json
    python scripts/global/v3_every_row_pair.py judge --base b5e_R --arm b5e_A --peak PEAK.json --score SCORE.json --out OUT.json

Roughness: log rms wind change per level step (rough() of v3_every_row_target_screen.py) at 10-18 km; its sd over members and launches as a ratio to the balloons' sd.
Flights count when u and v are there at every level from 100 m up and hold no filled wind (filled()) at 10-18 km. Low Ri: layers() of v3_layerstab_read.py on the layers the balloon has, each case with equal weight.

target: ERA5 columns of balloon launches 1995-2000 (44 judge stations and holdout places left out) plus donors of the bank, as the two configs draw them.
  It must hold before the pair is trained: the every-row target at most 1.25 (a net copies its target, so more cannot reach the line of the pair), the reference target
  at least 1.15 times the every-row one (else there is nothing to repair in these years), low Ri of the every-row target at most 5 % above the reference in all four bands.
judge: the four lines of 0x101. 1 roughness of the arm at most 1.25; 2 peak shear CRPS below the reference with its range; 3 no cell over 1 % worse with a clear range and
  no T tail above q90 clearly worse; 4 low Ri at 0-1, 1-3, 3-6, 6-12 km at most 5 % above the reference. One miss closes depart-every-row; all met: seeds 202 and 303."""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path[:0] = [".", "scripts/global"]
import v3_layerstab_read as LS
from v3_every_row_target_screen import rough
from tempest.profiles.to_heights import HEIGHTS

H = np.asarray(HEIGHTS, float)
MID = .5 * (H[1:] + H[:-1])
FIRST, LAST = 1995, 2000
BANDS = {"0-1 km": (0, 1000), "1-3 km": (1000, 3000), "3-6 km": (3000, 6000), "6-12 km": (6000, 12000)}
ARMS = {"reference": (.7, 1.3, 1.4), "every_row": (1., 1.09, 1.17)}      # depart_prob, wind factor, T factor of the two configs
B5_SD = .358      # balloon sd of the 2019-21 cases by the same count, shown only: balloons of 1995-2000 differ more from one another (.430), which makes the 1.25 line easier
ROUGH_MAX, NEED_GAP, LOW_MAX = 1.25, 1.15, 1.05
T_HOT = "tw T>q90"


def spread(x):
    """sd of the log roughness at 10-18 km over launches (and members); x (..., variables, heights)"""
    return float(rough(x)[..., 2].std())


def wind_there(o):
    return np.isfinite(o[:, :2][:, :, H >= 100]).all((1, 2))


def filled(o, lo, hi):
    """rows of o (n, u v .., 44) with a filled wind between lo and hi: u and v keep their slope from one layer to the next, as interpolation over missing levels does"""
    g = np.diff(o[:, :2], axis=-1) / np.diff(H)
    return ((np.abs(np.diff(g, axis=-1)).max(1) < 1.5e-4)[:, (H[1:-1] >= lo) & (H[1:-1] <= hi)]).any(1)


def low_share(x, o):
    """x (n, m, 3, 44), balloons o (n, 3, 44) -> {band: (net, balloon)} share of low Ri, every case with equal weight"""
    ob = LS.layers(*(o[:, i].astype(float) for i in range(3)), H)[0]
    seen, net = np.isfinite(ob), np.empty(ob.shape)
    for a in range(0, len(x), 200):
        net[a:a + 200] = LS.layers(*(x[a:a + 200, :, i].astype(float) for i in range(3)), H)[0].mean(1)
    out = {}
    for b, (lo, hi) in BANDS.items():
        w = seen & (MID >= lo) & (MID < hi)
        n = w.sum(1)
        k = n > 0
        out[b] = tuple(float((np.where(w, q, 0).sum(1)[k] / n[k]).mean()) for q in (net, ob))
    return out


def low_ok(arm, ref):
    return all(arm[b][0] <= LOW_MAX * ref[b][0] for b in BANDS)


def target(a):
    import rebuild_bench as RB
    from tempest.generator.train import _load_one, depart_tables
    from tempest.geo.global_store import STORE, points
    from tempest.geo.holdout import locked_mask
    pr, pts = _load_one("data/train/balloon_pairs.npz"), points(STORE)
    point, la, lo = np.asarray(pr["point"]), np.asarray(pts["lat"]), np.asarray(pts["lon"])
    near = np.zeros(len(la), bool)
    for s in pd.read_csv(os.path.join(RB.EG.KIT, "global_stations.csv")).itertuples():
        near |= (abs(la - s.lat) < 1) & (abs((lo - s.lon + 180) % 360 - 180) < 1)
    year = np.asarray(pr["time"]).astype("datetime64[Y]").astype(int) + 1970
    ok = ~locked_mask(la, lo) & ~near
    J = np.flatnonzero((year >= FIRST) & (year <= LAST) & ok[point])
    J = np.sort(np.random.default_rng(3).choice(J, min(len(J), 6 * a.launches), replace=False))
    era, obs = pr["era"][J][:, :3].astype(float), pr["obs"][J][:, :3].astype(float)
    k = np.flatnonzero(np.isfinite(era).all((1, 2)) & wind_there(obs) & np.isfinite(obs[:, 2, H >= 100]).all(1) & ~filled(obs, 1e4, 18e3))
    k = np.sort(np.random.default_rng(4).permutation(k)[:a.launches])
    J, era, obs = J[k], era[k], obs[k]
    n, nh = len(J), len(H)
    doy = (np.asarray(pr["time"])[J].astype("datetime64[M]").astype(int) % 12) * 30.44 + 15
    sd, out = spread(np.nan_to_num(obs)), {}
    for name, (prob, fw, ft) in {**ARMS, "every_row": (*ARMS["every_row"][:2], a.t_factor)}.items():
        T = depart_tables(a.bank, ["u", "v", "T"], np.ones(4 * nh), la[point[J]], doy, 4 * nh, {"u": fw, "v": fw, "T": ft}, None, False,
                          {"u": 1000., "v": 1000.}, True, 16000., None, {"T": [4000., 0., 0.], "u": [1000.] * 3, "v": [1000.] * 3})
        s, c = T["start"][T["key"]], T["cnt"][T["key"]]
        assert (c > 0).all(), "a launch without donors"
        x = np.empty((n, a.draws, 3, nh), np.float32)
        for m in range(a.draws):
            r = np.random.default_rng(50 + m)
            j = s + np.minimum((r.random(n) * c).astype(int), c - 1)
            d = np.cumsum(np.asarray(T["bank"][j])[:, :3 * nh].astype(float).reshape(n, 3, nh), -1)
            x[:, m] = np.where((r.random(n) < prob)[:, None, None], era + d, era)
        out[name] = dict(rough=spread(x) / sd, rough_by_2019_21_balloons=spread(x) / B5_SD, low_ri=low_share(x, obs), added_sd=[float((x[:, :, i] - era[:, None, i]).std()) for i in range(3)])
    r, e = out["reference"], out["every_row"]
    met = {"every-row target at most 1.25": e["rough"] <= ROUGH_MAX, "reference at least 1.15 times it": r["rough"] >= NEED_GAP * e["rough"],
           "low Ri at most 5 % up": low_ok(e["low_ri"], r["low_ri"])}
    return dict(step="target", launches=n, places=int(len(np.unique(point[J]))), draws=a.draws, bank=a.bank, t_factor=a.t_factor, balloon_sd=sd, arms=out, met=met)


def judge(a):
    import rebuild_bench as RB
    import v3_screen_score as SS
    if not (a.base.startswith("b5e_") and a.arm.startswith("b5e_")):
        raise SystemExit("0x101 is judged on b5e benches")
    peak, score = (json.load(open(f, encoding="utf-8")) for f in (a.peak, a.score))
    if (peak["cases"], peak["arm"], list(peak["ratio"])) != ("b5e", a.arm, [a.base]):
        raise SystemExit("--peak is of another pair or case set")
    if (score.get("case_set"), score["base"], score["arm"], score["smoke"]) != ("b5e", [a.base], [a.arm], False):
        raise SystemExit("--score is of another pair, another case set or a smoke")
    cells = score["cells"]
    if not any(m.startswith(T_HOT) for m in cells):
        raise SystemExit("the score holds no T tail above q90")
    fc, ft = RB.case_files("b5e")
    c, z = pd.read_csv(fc), np.load(ft)
    if list(z["case"]) != c.case.tolist() or not c.year.between(FIRST, LAST).all():
        raise SystemExit("b5e cases: truth order or years")
    o = np.stack([z[v].astype(float) for v in "uvT"], 1)
    k = wind_there(o) & ~filled(o, 1e4, 18e3)
    ro = rough(np.nan_to_num(o[k]))[:, 2]
    u, i = np.unique(c.station.to_numpy(str)[k], return_inverse=True)
    rows = [np.flatnonzero(i == s) for s in range(len(u))]
    pick = np.random.default_rng(3).integers(0, len(u), (500, len(u)))
    out = {}
    for name, d in zip(("reference", "arm"), SS.load([a.base, a.arm], c, np.ones(len(c), bool))):
        x = np.stack([d[v] for v in "uvT"], 2).astype(np.float32)
        q = rough(x[k])[..., 2]
        boot = [q[w].std() / ro[w].std() for w in (np.concatenate([rows[s] for s in p]) for p in pick)]
        out[name] = dict(rough=float(q.std() / ro.std()), rough_by_2019_21_balloons=float(q.std() / B5_SD), rough_range=[float(t) for t in np.percentile(boot, [2.5, 97.5])], low_ri=low_share(x, o))
    worse = [m for m, v in cells.items() if (v[0] > 1 or m.startswith(T_HOT)) and v[1] > 0]
    p = peak["ratio"][a.base]
    met = {"1 roughness at most 1.25": out["arm"]["rough"] <= ROUGH_MAX, "2 peak shear better, range clear": p[2] < 1, "3 no cell worse": not worse,
           "4 low Ri at most 5 % up": low_ok(out["arm"]["low_ri"], out["reference"]["low_ri"])}
    return dict(step="judge", rule="0x101", base=a.base, arm=a.arm, cases=len(c), rough_cases=int(k.sum()), balloon_sd=float(ro.std()), nets=out, peak_ratio=p,
                cells_worse=worse, met=met)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    t, j = s.add_parser("target"), s.add_parser("judge")
    t.add_argument("--bank", required=True)
    t.add_argument("--launches", type=int, default=4000)
    t.add_argument("--draws", type=int, default=8)
    t.add_argument("--t-factor", type=float, default=ARMS["every_row"][2], help="depart_var_scale T of the every-row arm")
    for k in ("base", "arm", "peak", "score"):
        j.add_argument(f"--{k}", required=True)
    for q in (t, j):
        q.add_argument("--out", required=True)
    a = p.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    d = target(a) if a.cmd == "target" else judge(a)
    d["met"] = {k: bool(v) for k, v in d["met"].items()}
    d["verdict"] = "PASS" if all(d["met"].values()) else "FAIL"
    print(json.dumps(d, indent=1))
    with open(a.out, "x", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
    if a.cmd == "target" and d["verdict"] == "FAIL":
        raise SystemExit("target check FAILED: the trainings that wait for this row must not start")


if __name__ == "__main__":
    main()
