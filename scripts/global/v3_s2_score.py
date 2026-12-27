"""Rules S2 and J2 (PC2 brief 3.3): one pre-registered primary cell, seeds planned from the known seed noise, tails cut at fit-year thresholds.

    python scripts/global/v3_s2_score.py score --row dr.20 --primary "crps u 12-18 km" --estar .5 --base b5_mr16_s100 [...] --arm b5_X_s100 [...] --out OUT.json
    python scripts/global/v3_s2_score.py aa    --base b5_mr16_s100 b5_mr16_s200 b5_mr16_s300 [--twin b5_mr16_s100_aa] --out OUT.json     seed noise per cell
    python scripts/global/v3_s2_score.py split --base NAME (a bench with --members 1000) --out OUT.json                                 member noise per cell

Changes d are in % of the reference mean for score cells (lower is better) and in units of the cell for structure cells (change of the distance to the balloons,
lower is better). sd_cell is the seed sd of ONE paired difference; it comes from the aa file (--sd) and else from the provisional numbers below.
S2 (screen, 2019-21): stop after seed 1 if d1 >= 0; PASS if the seed mean d <= -2.0 sd_cell / sqrt(n) at the planned n >= 3 (n = 2 only for a structure primary
with e* >= 5 sd_cell). J2 (one look at DEV 2022-23): d <= -1.645 sd_DEV / sqrt(n) on the seed mean, no veto by a single seed. Both FAIL if any CRPS level
(variable x height) is more than 1 % worse. S2 also asks that no structure cell moves away from the balloons by more than 3 sd_cell (known only with --sd).
The scored files are bare nets (rebuild_bench.py model --raw); names with a post-step mark are refused."""
import argparse
import json
import math
import os
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from tempest.profiles.to_heights import HEIGHTS  # noqa: E402

H = np.asarray(HEIGHTS, float)
SD_CRPS, SD_TAIL, SD_DEV = .234, .45, .264      # % ; provisional until the aa file exists
GUARD = 1.0                                     # % worse on any CRPS level = FAIL
GAMMA = 9.80665 / 1004.0                        # K/m, dry adiabat
CHUNK = 64
YEARS = {"S2": (2019, 2021), "J2": (2022, 2023)}
PERIOD = {"S2": "fit2018", "J2": "fit2021"}


# ---------- rules ----------
def seeds_needed(sd, estar, structure=False):
    """planned seeds: one-sided 2.0 sd limit, 2.487 = its 69 % power point as in the PC2 design"""
    return 2 if structure and estar >= 5 * sd else max(3, math.ceil((2.487 * sd / estar) ** 2 - 1e-9))


def s2(d, sd, structure=False, estar=None):
    """seed differences in run order -> (FUTILE | CONTINUE | PASS | FAIL, text)"""
    d = np.asarray(d, float); n = len(d); need = seeds_needed(sd, estar, structure) if estar else 3; lim = -2.0 * sd / math.sqrt(n); m = d.mean()
    if d[0] >= 0:
        return "FUTILE", f"seed 1 change {d[0]:+.3f} >= 0: stop"
    if n < need:
        return "CONTINUE", f"{n} of {need} seeds, mean change {m:+.3f}"
    return ("PASS" if m <= lim else "FAIL"), f"mean change {m:+.3f} over {n} seeds, asked <= {lim:.3f}"


def j2(d, sd=SD_DEV):
    d = np.asarray(d, float); lim = -1.645 * sd / math.sqrt(len(d)); m = d.mean()
    return ("PASS" if m <= lim else "FAIL"), f"mean change {m:+.3f} over {len(d)} seeds, asked <= {lim:.3f}"


def guard(level):
    """(seeds, 3, 44) change in % -> the CRPS levels that are over GUARD % worse on the seed mean"""
    m = np.asarray(level).mean(0)
    return [f"crps {v} {int(H[k])} m {m[i, k]:+.2f} %" for i, v in enumerate("uvT") for k in range(len(H)) if m[i, k] > GUARD]


# ---------- scores ----------
def chunks(n):
    return [slice(a, a + CHUNK) for a in range(0, n, CHUNK)]


def crps_levels(x, y):
    """(n, 3, 44) fair CRPS, NaN where the balloon has no value"""
    m = x["u"].shape[1]; w = ((2 * np.arange(1, m + 1) - m - 1) / (m * (m - 1)))[None, :, None]; out = np.empty((len(y["u"]), 3, len(H)))
    for i, v in enumerate("uvT"):
        for s in chunks(len(out)):
            e = np.sort(x[v][s].astype(float), 1); out[s, i] = np.abs(e - y[v][s][:, None]).mean(1) - (w * e).sum(1)
    return out


def tail_cells(x, y, st, thr, band):
    """fair threshold-weighted CRPS at frozen thresholds {cell: {station: (44,)}} -> {name: (n,)}"""
    spd = lambda d: np.hypot(d["u"], d["v"]); out = {}                                # noqa: E731
    for name, a, b, f in (("spd>q90", spd(x), spd(y), np.maximum), ("T>q90", x["T"], y["T"], np.maximum), ("T<q10", x["T"], y["T"], np.minimum)):
        t = np.stack([thr[name].get(str(k), np.full(len(H), np.nan)) for k in st]); q, o = f(a, t[:, None]), f(b, t)
        m = a.shape[1]; w = ((2 * np.arange(1, m + 1) - m - 1) / (m * (m - 1)))[None, :, None]; c = np.empty(o.shape)
        for s in chunks(len(c)):
            e = np.sort(q[s].astype(float), 1); c[s] = np.abs(e - o[s][:, None]).mean(1) - (w * e).sum(1)
        for k, j in band.items():
            out[f"tw {name} {k}"] = nanmean(c[:, j])
    return out


def nanmean(a):
    ok = np.isfinite(a)
    return np.where(ok.any(1), np.where(ok, a, 0).sum(1) / np.maximum(ok.sum(1), 1), np.nan)


def energy(x, y):
    """(n,) fair energy score of (n, m, D) against (n, D)"""
    m = x.shape[1]; out = np.empty(len(x))
    for i in range(len(x)):
        a = x[i].astype(float); a = a - a.mean(0); g = a @ a.T; s = np.diag(g); d = np.sqrt(np.maximum(s[:, None] + s[None] - 2 * g, 0)); np.fill_diagonal(d, 0)
        out[i] = np.linalg.norm(x[i] - y[i], axis=1).mean() - d.sum() / (2 * m * (m - 1))
    return out


def variogram(x, y, p, q):
    """(n,) variogram score p = .5 over the pairs (p, q), fair: the member mean's own sampling variance is taken off"""
    m = x.shape[1]; out = np.empty(len(x))
    for i in range(len(x)):
        a = np.sqrt(np.abs(x[i][:, p] - x[i][:, q])); out[i] = ((np.sqrt(np.abs(y[i, p] - y[i, q])) - a.mean(0)) ** 2 - a.var(0, ddof=1) / m).mean()
    return out


def cross_pairs():
    """index pairs of the 132-vector (u, v, T) that join two different variables, every second height"""
    k = np.arange(0, len(H), 2); n = len(H); a, b = (g.ravel() for g in np.meshgrid(k, k, indexing="ij"))
    return np.concatenate([i * n + a for i, _ in ((0, 1), (0, 2), (1, 2))]), np.concatenate([j * n + b for _, j in ((0, 1), (0, 2), (1, 2))])


def complete(y):
    return np.all([np.isfinite(y[v]).all(1) for v in "uvT"], 0)


# ---------- structure ----------
def corr(a, b):
    return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum()))


def structure(x, y, lat):
    """{cell: {"arm": members' value, "balloon": balloons' value}}: spread / error, two T links, the poleward-wind link, unstable layers, the first T step"""
    out = {}; mean = {v: x[v].mean(1) for v in "uvT"}; dev = {v: x[v] - mean[v][:, None] for v in "uvT"}; err = {v: y[v] - mean[v] for v in "uvT"}; m = x["u"].shape[1]
    at = lambda a, b: (H >= a) & (H <= b)                                              # noqa: E731
    for v in "uvT":
        for name, j in (("0-1 km", at(0, 1000)), ("12-18 km", at(12000, 18000)), ("13-18 km", at(13000, 18000))):
            ok = np.isfinite(err[v][:, j]); s2_ = dev[v][..., j].var(1, ddof=1) * (1 + 1 / m)
            out[f"SSR {v} {name}"] = dict(arm=float(np.sqrt(s2_[ok].mean() / (err[v][:, j][ok] ** 2).mean())), balloon=1.0)

    def link(name, a, b):
        ea, eb = (nanall(q) for q in (a[1], b[1])); ok = np.isfinite(ea) & np.isfinite(eb); ea, eb = ea[ok] - ea[ok].mean(), eb[ok] - eb[ok].mean()
        out[name] = dict(arm=corr(a[0].mean(-1), b[0].mean(-1)), balloon=corr(ea, eb))
    band = lambda v, j: (dev[v][..., j], err[v][:, j])                                 # noqa: E731
    link("T link 3-9 / 13-17 km", band("T", at(3000, 9000)), band("T", at(13000, 17000)))
    sg = np.where(np.asarray(lat) >= 0, 1.0, -1.0); a = band("v", at(0, 1000)); link("v* - T link 0-1 km", (a[0] * sg[:, None, None], a[1] * sg[:, None]), band("T", at(0, 1000)))
    j = np.flatnonzero(at(11000, 18000)); bad = lambda T: (np.diff(T[..., j], axis=-1) + GAMMA * np.diff(H[j]))  # noqa: E731
    b = bad(y["T"]); b = b[np.isfinite(b)]; out["N2<0 11-18 km"] = dict(arm=float((bad(x["T"]) < 0).mean()), balloon=float((b < 0).mean()))
    i, k = (int(np.flatnonzero(H == z)[0]) for z in (10, 50)); d, o = x["T"][..., k] - x["T"][..., i], y["T"][:, k] - y["T"][:, i]; ok = np.isfinite(o)
    out["T step 10-50 m out of range"] = dict(arm=float(((o < d.min(1)) | (o > d.max(1)))[ok].mean()), balloon=2 / (m + 1))
    return out


def nanall(a):
    """row mean, NaN unless the row is complete"""
    return np.where(np.isfinite(a).all(1), np.nan_to_num(a).mean(1), np.nan)


def toward(base, arm, balloon):
    """change of the distance to the balloons: negative = nearer"""
    return abs(arm - balloon) - abs(base - balloon)


# ---------- run ----------
def halves(x):
    m = x["u"].shape[1] // 2
    return [{v: a[:, :m] for v, a in x.items()}, {v: a[:, m:2 * m] for v, a in x.items()}]


def bands():
    import rebuild_exp as RE
    return {b: np.arange(len(H))[j] for b, j in RE.BAND.items()}


def measure(x, y, c, thr, band):
    """one bench -> dict(cells {name: (n,)}, levels (n, 3, 44), structure)"""
    L = crps_levels(x, y); cells = {f"crps {v} {b}": nanmean(L[:, i, j]) for i, v in enumerate("uvT") for b, j in band.items()}
    cells.update(tail_cells(x, y, c.station.to_numpy(str), thr["thresholds"], band)); ok = np.flatnonzero(complete(y)); sd = np.concatenate([thr["sd"][v] for v in "uvT"])
    X, Y = np.concatenate([x[v][ok] for v in "uvT"], 2) / sd, np.concatenate([y[v][ok] for v in "uvT"], 1) / sd
    for name, val in (("ES 132", energy(X, Y)), ("VS cross", variogram(X, Y, *cross_pairs()))):
        cells[name] = np.full(len(c), np.nan); cells[name][ok] = val
    return dict(cells=cells, levels=L, structure=structure(x, y, c.lat.to_numpy(float)))


def changes(b, a):
    """paired change of arm a against base b: % for score cells and levels, distance change for structure cells"""
    pct = {m: 100 * np.nanmean(a["cells"][m] - b["cells"][m]) / np.nanmean(b["cells"][m]) for m in b["cells"]}
    lev = 100 * np.nanmean(a["levels"] - b["levels"], 0) / np.nanmean(b["levels"], 0)
    st = {m: toward(b["structure"][m]["arm"], a["structure"][m]["arm"], b["structure"][m]["balloon"]) for m in b["structure"]}
    return {k: float(v) for k, v in {**pct, **st}.items()}, lev


def pair_sd(runs):
    """sd of ONE paired difference per cell from k same-recipe runs: sqrt 2 x the sd between runs"""
    r = np.sqrt(2); out = {m: float(r * 100 * np.std([np.nanmean(q["cells"][m]) for q in runs], ddof=1) / np.mean([np.nanmean(q["cells"][m]) for q in runs])) for m in runs[0]["cells"]}
    out.update({m: float(r * np.std([q["structure"][m]["arm"] for q in runs], ddof=1)) for m in runs[0]["structure"]})
    return out


def pooled_floor(sd):
    """three seeds leave two degrees of freedom per cell, so a CRPS cell's sd never counts below the pooled one of its family"""
    fam = [v for k, v in sd.items() if k.startswith("crps ")]; p = math.sqrt(sum(v * v for v in fam) / len(fam)) if fam else 0.
    return {k: max(v, p) if k.startswith("crps ") else v for k, v in sd.items()}


def run(a):
    import pandas as pd

    import earthgram_global as EG
    import rebuild_bench as RB
    import v3_screen_score as SS
    from tempest.scoring import tail_thresholds as TT
    import wind_qc
    names = a.base + (a.arm or []) + (a.twin or []); t0 = time.time()
    if [n for n in names if SS.POST_TAG.search(n)]:
        raise SystemExit("a post step is in a bench name; S2 / J2 read bare nets")
    if len(set(names)) != len(names) or (a.cmd == "score" and len(a.base) != len(a.arm or [])):
        raise SystemExit("--base and --arm need the same number of different names, paired by seed")
    fc, ft = RB.case_files("dev" if a.rule == "J2" else "b5"); c = pd.read_csv(fc); z = np.load(ft); keep = np.array(c.year.between(*YEARS[a.rule]))
    if list(z["case"]) != c.case.tolist():
        raise SystemExit("truth order differs from the cases")
    if a.stations:
        with open(a.stations, encoding="utf-8") as f:
            keep &= c.station.isin([q["station"] if isinstance(q, dict) else q for q in json.load(f)["stations"]]).to_numpy()
    if a.smoke:
        keep &= np.random.default_rng(1).random(len(c)) < .1
    whole, c = c, c[keep].reset_index(drop=True); y = wind_qc.truth({v: z[v].astype(float)[keep] for v in "uvT"}); thr = TT.load(TT.period_path(PERIOD[a.rule])); band = bands()

    def bench(n):
        with np.load(os.path.join(RB.OUT, n + ".npz")) as f:
            if list(f["case"]) != whole.case.tolist():
                raise SystemExit(f"{n}: other cases than the truth")
            x = {v: f[v][keep].astype(np.float32) for v in "uvT"}
        if not all(np.isfinite(q).all() for q in x.values()):
            raise SystemExit(f"{n}: members are not finite")
        return x

    def measured(n):
        x = bench(n); r = measure(x, y, c, thr, band); r["m"] = x["u"].shape[1]; print(f"  scored {n}, {r['m']} members ({time.time() - t0:.0f} s)", flush=True); return r
    head = dict(rule=a.rule, row=a.row, signal=SS.SIGNAL, cases=len(c), stations=int(c.station.nunique()), thresholds=dict(file=os.path.basename(TT.period_path(PERIOD[a.rule])), sha256=thr["sha256"]), smoke=bool(a.smoke))
    if a.cmd == "split":
        x = bench(a.base[0]); p, q = (measure(h, y, c, thr, band) for h in halves(x)); d, lev = changes(p, q); m = x["u"].shape[1]
        return dict(**head, base=a.base, members=m, half_gap=d, level_gap_rms=float(np.sqrt((lev ** 2).mean())), verdict=f"DONE halves of {m // 2} members: 12 CRPS cells differ by {np.mean([abs(v) for k, v in d.items() if k.startswith('crps')]):.3f} % on average")
    B = [measured(n) for n in a.base]
    if a.cmd == "aa":
        out = dict(**head, base=a.base, sd=pair_sd(B), balloon={k: v["balloon"] for k, v in B[0]["structure"].items()}, structure={n: {k: v["arm"] for k, v in r["structure"].items()} for n, r in zip(a.base, B)})
        if a.twin:
            out["twin"] = {n: changes(B[0], measured(n))[0] for n in a.twin}          # same seed trained again: the noise no seed plan can take away
        return dict(out, verdict=f"DONE seed noise of one paired difference from {len(B)} seeds")
    A = [measured(n) for n in a.arm]
    if len({r["m"] for r in A + B}) > 1:
        raise SystemExit("base and arm have different member counts")
    ch = [changes(b, q) for b, q in zip(B, A)]; per = {k: [d[k] for d, _ in ch] for k in ch[0][0]}; struct = set(B[0]["structure"])
    if a.primary not in per:
        raise SystemExit(f"--primary {a.primary!r} is not a cell; one of {sorted(per)}")
    sd = {k: SD_DEV if a.rule == "J2" else SD_TAIL if k.startswith("tw") else SD_CRPS for k in per if k not in struct}
    if a.sd:
        with open(a.sd, encoding="utf-8") as f:
            sd.update({k: v for k, v in pooled_floor(json.load(f)["sd"]).items() if a.rule == "S2" or k in struct})
    if a.primary not in sd:
        raise SystemExit("a structure primary needs --sd (the aa file)")
    word, why = s2(per[a.primary], sd[a.primary], a.primary in struct, a.estar) if a.rule == "S2" else j2(per[a.primary], sd[a.primary])
    hurt = guard([lev for _, lev in ch]); away = [f"{k} {np.mean(per[k]):+.3f} away from the balloons" for k in sorted(struct) if k in sd and np.mean(per[k]) > 3 * sd[k]] if a.rule == "S2" else []
    if word == "PASS" and hurt + away:
        word = "FAIL"
    rng = {k: [round(float(v), 3) for v in EG.boot(100 * np.mean([q["cells"][k] - b["cells"][k] for b, q in zip(B, A)], 0) / np.mean([np.nanmean(b["cells"][k]) for b in B]), c.station.to_numpy(str), np.random.default_rng(3))] for k in B[0]["cells"]}
    return dict(**head, verdict=f"{word} ({a.rule}, raw model): {a.primary}: {why}" + ("; " + "; ".join((hurt + away)[:6]) if hurt + away else ""), word=word, primary=a.primary, estar=a.estar, sd_cell=sd[a.primary], sd_source=a.sd or "provisional",
                base=a.base, arm=a.arm, change=per, station_range=rng, guard_levels=hurt, structure_away=away, structure={k: dict(base=float(np.mean([b["structure"][k]["arm"] for b in B])), arm=float(np.mean([q["structure"][k]["arm"] for q in A])), balloon=B[0]["structure"][k]["balloon"]) for k in sorted(struct)})


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("cmd", choices=("score", "aa", "split")); p.add_argument("--rule", choices=("S2", "J2"), default="S2")
    p.add_argument("--row", default=""); p.add_argument("--base", nargs="+", required=True); p.add_argument("--arm", nargs="+"); p.add_argument("--twin", nargs="+", help="aa: the first --base seed trained a second time")
    p.add_argument("--primary", help="score: the one cell that decides, named before the run"); p.add_argument("--estar", type=float, help="score: effect of interest, sets the number of seeds")
    p.add_argument("--sd", help="aa file with the measured seed noise"); p.add_argument("--stations"); p.add_argument("--smoke", action="store_true"); p.add_argument("--out", required=True); a = p.parse_args(argv)
    if a.cmd == "score" and not (a.primary and a.arm):
        p.error("score needs --arm and --primary")
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists; a verdict is never overwritten")
    d = run(a)
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent=1)
    for k, v in d.get("structure", {}).items():
        if isinstance(v, dict) and "balloon" in v:
            print(f"{k:32s} base {v['base']:.4f} arm {v['arm']:.4f} balloons {v['balloon']:.4f}")
    print(f"DONE {d['verdict']}"[:900], flush=True)


if __name__ == "__main__":
    main()
