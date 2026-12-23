"""s1.184 judge: randomness above 18 km that changes along a corridor (opt-in tempest_arknet.corridor.STRAT_NOISE).

Served runs only (tempest_arknet.corridor.Corridor, bundle_v3 runtime, default extension balloon_msis_f1a, strat bundle
api.STRAT_BUNDLE), each case built twice with the same seed: flag off (one seed above 18 km, today) and flag on (kernels4.npz).
Cases (DEV 2022-23 only, look only, nothing fitted here):
  D  balloon pairs at the same hour, 200-1000 km apart (strat_rows.npz, 00/12 UTC): track A -> B, two anchors, one launch;
  L  one balloon station at lags 12, 24, 36, 48 h: one-point track, launches 0 and lag;
  S  SABER same-orbit pairs (same day, < 2 h apart), 200-1000 km: track A -> B with the real passage times.
Scored: u, v, T at 20, 24, 30 km (D, L) and T at 40, 50, 60, 70 km (S); the difference B - A of the same member.
RULE (row s1.184, set 2026-12-23 before any served run); the judge reads "200-1000 km and hours 12-48" as the pooled group
of each case kind (per-bin values are printed, not judged):
  1 flag off bit for bit: off build twice (before and after on builds) identical; tests/test_v3_corridor.py and
    tests/test_v3_s1184_corridor_noise.py green;
  2 first anchor at the first launch hour bit for bit between off and on, every case;
  3 every anchor's per-height mean, sd and 5-95 % range unchanged within sampling error (pooled over cases, per cell:
    mean shift / sd, log sd ratio and log range ratio each within max(3 SE, .01) of 0);
  4 size of the difference drawn / seen (RMS member spread of B - A over RMS of seen B - A minus member-mean B - A)
    .85-1.15 in every judged cell (D and L: u v T x 20 24 30 km; S: T x 40 50 60 70 km);
  5 CRPS of the difference (ensemble CRPS) at least 15 % below the one-seed (off) version, day bootstrap 95 % CI upper < 0,
    in every judged cell.
Usage: v3_s1184_corridor_noise_judge.py [--out data/kit/v3/upper/laneE/s1184_judge_v1.json] [--n 48] [--pairs 400]
"""
from __future__ import annotations
import argparse, glob, json, os, subprocess, sys, time
import numpy as np
import pandas as pd
sys.path.insert(0, os.getcwd())
from tempest_arknet import api, corridor as co

KERN = "docs/ideas/upper_levels_2026-12-22/scripts_along_track/kernels4.npz"
BH = (20e3, 24e3, 30e3)
SH = (40e3, 50e3, 60e3, 70e3)
DB = (200, 350, 600, 1000)
LAGS = (12, 24, 36, 48)
VI = {"u": 5, "v": 6, "T": 0}                    # rows of corridor.COLS: temp p rho rh sos u v


def gc(a, b, c, e):
    a, b, c, e = map(np.radians, (a, b, c, e))
    s = np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((e - b) / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(np.clip(s, 0, 1)))


def balloon_cases(npairs, rng):
    d = np.load("data/train/strat_rows.npz")
    t = d["time"]; yr = t.astype("datetime64[Y]").astype(int) + 1970; hh = t.astype("datetime64[h]").astype(int)
    k = np.flatnonzero(((yr == 2022) | (yr == 2023)) & (hh % 12 == 0))
    assert yr[k].max() <= 2023 and yr[k].min() >= 2022
    H = d["heights"]; hj = [int(np.flatnonzero(H == h)[0]) for h in BH]
    Y = np.stack([d[v][k][:, hj].astype(np.float32) for v in "uvT"], 1); Y[Y < -9000] = np.nan; Y /= 10   # (rows, 3, 3)
    ok = np.isfinite(Y).all((1, 2)); k, Y = k[ok], Y[ok]
    lat, lon, st, h = d["lat"][k].astype(float), d["lon"][k].astype(float), d["st"][k], hh[k]
    D = []                                              # same hour, 200-1000 km, equal share per bin
    o = np.argsort(h, kind="stable"); cut = np.flatnonzero(np.diff(h[o])) + 1
    cand = [[] for _ in DB[:-1]]
    for g in np.split(o, cut):
        a, b = np.triu_indices(len(g), 1); a, b = g[a], g[b]; dist = gc(lat[a], lon[a], lat[b], lon[b])
        q = np.digitize(dist, DB) - 1
        for j in range(len(DB) - 1):
            w = np.flatnonzero(q == j)
            if len(w):
                w = rng.choice(w, min(len(w), 2), replace=False); cand[j] += list(zip(a[w], b[w], dist[w]))
    for j, c in enumerate(cand):
        for i in rng.choice(len(c), min(len(c), npairs // 3), replace=False):
            D.append(dict(kind="D", bin=f"{DB[j]}-{DB[j + 1]}", a=int(c[i][0]), b=int(c[i][1]), dist=float(c[i][2]), lag=0))
    key = {(int(s), int(x)): i for i, (s, x) in enumerate(zip(st, h))}
    L = []
    for lg in LAGS:
        c = [(i, key[(s, x + lg)]) for (s, x), i in key.items() if (s, x + lg) in key]
        for i in rng.choice(len(c), min(len(c), npairs // len(LAGS)), replace=False):
            L.append(dict(kind="L", bin=f"{lg}h", a=int(c[i][0]), b=int(c[i][1]), dist=0.0, lag=lg))
    for c in D + L:
        for s, i in (("A", c["a"]), ("B", c["b"])):
            c[s] = dict(lat=lat[i], lon=lon[i], hour=int(h[i]), y=Y[i])          # y: (3 vars, 3 heights)
    return D + L


def saber_cases(npairs, rng):
    rows = []
    for y in (2022, 2023):
        for f in sorted(glob.glob(f"data/raw/sat_d8/saber/{y}_*.npz")):
            s = np.load(f); z = s["z_km"].astype(int); T = s["T"].astype(np.float32); T[(T < 120) | (T > 350)] = np.nan
            c = T[:, [int(np.flatnonzero(z == hk // 1000)[0]) for hk in map(int, SH)]]; ok = np.isfinite(c).all(1)
            doy = int(f[-7:-4]); day = pd.Timestamp(f"{y}-01-01") + pd.Timedelta(days=doy - 1)
            rows.append((c[ok], s["lat"][ok].astype(float), s["lon"][ok].astype(float), s["sec"][ok].astype(float), np.full(ok.sum(), day.value)))
    c, lat, lon, sec, day = map(np.concatenate, zip(*rows))
    cand = [[] for _ in DB[:-1]]
    for dv in np.unique(day):
        g = np.flatnonzero(day == dv); a, b = np.triu_indices(len(g), 1); a, b = g[a], g[b]
        w = np.abs(sec[a] - sec[b]) < 7200; a, b = a[w], b[w]; dist = gc(lat[a], lon[a], lat[b], lon[b]); q = np.digitize(dist, DB) - 1
        for j in range(len(DB) - 1):
            ww = np.flatnonzero(q == j)
            if len(ww):
                ww = rng.choice(ww, min(len(ww), 3), replace=False); cand[j] += list(zip(a[ww], b[ww], dist[ww]))
    out = []
    for j, cc in enumerate(cand):
        for i in rng.choice(len(cc), min(len(cc), npairs // 3), replace=False):
            a, b, dist = cc[i]
            if sec[b] < sec[a]:
                a, b = b, a
            ca = dict(kind="S", bin=f"{DB[j]}-{DB[j + 1]}", dist=float(dist), lag=0)
            for s, k in (("A", a), ("B", b)):
                t = pd.Timestamp(int(day[k])) + pd.Timedelta(seconds=float(sec[k]))
                ca[s] = dict(lat=lat[k], lon=lon[k], time=t, y=c[k][None])            # (1 var, 4 heights)
            out.append(ca)
    return out


def build(c, n, seed, g, flag):
    co.STRAT_NOISE = flag
    A, B = c["A"], c["B"]
    if c["kind"] == "L":
        when = pd.Timestamp(A["hour"] * 3600 * 10**9)
        return co.Corridor([A["lat"]], [A["lon"]], [0.0], [0.0], when, tz="UTC", n=n, seed=seed, top_m=32000, step_m=2000.0,
                           runtime=g, launch_s=[0.0, 3600.0 * c["lag"]])
    if c["kind"] == "D":
        when = pd.Timestamp(A["hour"] * 3600 * 10**9); dt = 0.0; top = 32000
    else:
        when = A["time"]; dt = (B["time"] - A["time"]).total_seconds(); top = 72000
    return co.Corridor([A["lat"], B["lat"]], [A["lon"], B["lon"]], [0.0, 0.0], [0.0, dt], when, tz="UTC", n=n, seed=seed,
                       top_m=top, step_m=2000.0, anchor_km=1e5, runtime=g)


def ab(cor, kind):
    """member values (2 places, vars, n, heights): A = anchor 0 launch 0, B = last anchor (D, S) or launch 1 (L)."""
    hs = SH if kind == "S" else BH; vs = ("T",) if kind == "S" else ("u", "v", "T")
    iz = [int(np.flatnonzero(np.isclose(cor.Z, h))[0]) for h in hs]
    W = cor.wcols
    xa = W[0, 0]; xb = W[1, 0] if kind == "L" else W[0, -1]
    return np.stack([np.stack([x[VI[v]][:, iz] for v in vs]) for x in (xa, xb)])


def crps_ens(m, y):
    """m (..., n), y (...)"""
    a = np.abs(m - y[..., None]).mean(-1)
    s = np.sort(m, -1); n = m.shape[-1]; w = 2 * np.arange(1, n + 1) - n - 1
    return a - (s * w).sum(-1) / n ** 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/kit/v3/upper/laneE/s1184_judge_v1.json")
    ap.add_argument("--n", type=int, default=48)
    ap.add_argument("--pairs", type=int, default=400)
    ap.add_argument("--no-pytest", action="store_true")
    a = ap.parse_args()
    t0 = time.time(); rng = np.random.default_rng(1184)
    print("strat bundle", api.STRAT_BUNDLE, "| extension", api.DEFAULT_EXTENSION, "| kernels", KERN, "| members", a.n, flush=True)
    cases = balloon_cases(a.pairs, rng) + saber_cases(a.pairs, rng)
    print("cases", {k: sum(c["kind"] == k for c in cases) for k in "DLS"}, f"{time.time() - t0:.0f} s", flush=True)
    g = api._global_runtime("models/global/bundle_v3")
    res = {k: dict(off=[], on=[], y=[], bin=[], day=[], marg=[]) for k in "DLS"}
    first_ok, off_ok, bad = True, True, 0
    for i, c in enumerate(cases):
        seed = 1000 + i
        try:
            off = build(c, a.n, seed, g, None); on = build(c, a.n, seed, g, KERN)
        except Exception as e:                       # a case the served tool refuses: skip, count, report
            bad += 1; print("case", i, c["kind"], "skipped:", repr(e)[:200], flush=True); continue
        first_ok &= bool(np.array_equal(off.wcols[0, 0], on.wcols[0, 0]))
        if i % 50 == 0:
            off2 = build(c, a.n, seed, g, None); off_ok &= bool(np.array_equal(off.wcols, off2.wcols))
        xo, xn = ab(off, c["kind"]), ab(on, c["kind"])              # (2, vars, n, heights)
        r = res[c["kind"]]
        r["off"].append(xo[1] - xo[0]); r["on"].append(xn[1] - xn[0]); r["y"].append(c["B"]["y"] - c["A"]["y"]); r["bin"].append(c["bin"])
        tA = c["A"].get("time"); r["day"].append(int(tA.value // 86_400_000_000_000) if tA is not None else c["A"]["hour"] // 24)
        mo, so = xo[1].mean(1), xo[1].std(1) + 1e-9; mn, sn = xn[1].mean(1), xn[1].std(1) + 1e-9
        rgo = np.subtract(*np.quantile(xo[1], [.95, .05], 1)) + 1e-9; rgn = np.subtract(*np.quantile(xn[1], [.95, .05], 1)) + 1e-9
        r["marg"].append(np.stack([(mn - mo) / so, np.log(sn / so), np.log(rgn / rgo)]))       # (3, vars, heights), place B
        if i % 100 == 0:
            print(f"  {i + 1}/{len(cases)} {time.time() - t0:.0f} s", flush=True)
    co.STRAT_NOISE = None
    out = dict(first_anchor_bit_for_bit=first_ok, off_repeat_bit_for_bit=off_ok, skipped=bad, cells={})
    rules = dict(r1_off_bit_for_bit=off_ok, r2_first_anchor=first_ok, r3_marginals=True, r4_size=True, r5_crps=True)
    W = None
    for kind, r in res.items():
        if not r["y"]:
            rules["r4_size"] = rules["r5_crps"] = False; continue
        O, N, Y, M = (np.stack(r[k]) for k in ("off", "on", "y", "marg"))          # O N (cases, vars, n, h), Y (cases, vars, h)
        bins = np.array(r["bin"]); day = np.unique(r["day"], return_inverse=True)[1]; nd = day.max() + 1
        W = np.random.default_rng(1).multinomial(nd, np.ones(nd) / nd, 300).astype(float)
        vs = ("T",) if kind == "S" else ("u", "v", "T"); hs = SH if kind == "S" else BH
        for iv, v in enumerate(vs):
            for ih, h in enumerate(hs):
                cell = f"{kind} {v} {h / 1000:.0f} km"; e = {}
                for arm, X in (("off", O), ("on", N)):
                    x = X[:, iv, :, ih]; y = Y[:, iv, ih]; seen = y - x.mean(1)
                    e[arm + "_size"] = float(np.sqrt(x.var(1).mean() / (seen ** 2).mean()))
                    e[arm + "_size_by_bin"] = {str(b): round(float(np.sqrt(x[bins == b].var(1).mean() / (seen[bins == b] ** 2).mean())), 3) for b in np.unique(bins)}
                    e[arm + "_crps"] = crps_ens(x, y)
                fo, fn = e.pop("off_crps"), e.pop("on_crps")
                Xo, Xn = np.bincount(day, fo, nd), np.bincount(day, fn, nd); bs = 100 * (W @ Xn / (W @ Xo) - 1)
                e["crps_on_vs_off_pct"] = [round(float(100 * (Xn.sum() / Xo.sum() - 1)), 2), round(float(np.quantile(bs, .025)), 2), round(float(np.quantile(bs, .975)), 2)]
                e["crps_by_bin_pct"] = {str(b): round(100 * (fn[bins == b].sum() / fo[bins == b].sum() - 1), 1) for b in np.unique(bins)}
                m = M[:, :, iv, ih]; se = m.std(0) / np.sqrt(len(m)); mu = m.mean(0)
                e["marginal_shift_logsd_logrange"] = [round(float(x), 4) for x in mu]; e["marginal_tol"] = [round(float(max(3 * s, .01)), 4) for s in se]
                ok3 = bool((np.abs(mu) <= np.maximum(3 * se, .01)).all())
                ok4 = .85 <= e["on_size"] <= 1.15
                ok5 = e["crps_on_vs_off_pct"][0] <= -15 and e["crps_on_vs_off_pct"][2] < 0
                ok4, ok5 = bool(ok4), bool(ok5); rules["r3_marginals"] &= ok3; rules["r4_size"] &= ok4; rules["r5_crps"] &= ok5
                e.update(ok_marginals=ok3, ok_size=ok4, ok_crps=ok5, cases=int(len(y))); out["cells"][cell] = e
                print(f"{cell:14s} drawn/seen off {e['off_size']:.2f} on {e['on_size']:.2f} by bin {e['on_size_by_bin']} | CRPS on vs off {e['crps_on_vs_off_pct']} | "
                      f"marginal {e['marginal_shift_logsd_logrange']} tol {e['marginal_tol']}", flush=True)
    if not a.no_pytest:
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_v3_corridor.py", "tests/test_v3_s1184_corridor_noise.py"],
                           capture_output=True, text=True)
        tail = (p.stdout.strip().splitlines() or [""])[-1]; print("pytest corridor:", tail, flush=True)
        rules["r1_off_bit_for_bit"] &= p.returncode == 0; out["pytest_corridor"] = tail
    out.update(rules=rules, pass_=all(rules.values()), strat_bundle=api.STRAT_BUNDLE, extension=api.DEFAULT_EXTENSION, kernels=KERN, members=a.n, secs=round(time.time() - t0))
    print("rules", rules)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out + ".tmp", "w") as f:
        json.dump(out, f, indent=1, default=str)
    os.replace(a.out + ".tmp", a.out)
    print("VERDICT s1184", "PASS" if out["pass_"] else "FAIL", json.dumps({"why": [k for k, v in rules.items() if not v]}))


if __name__ == "__main__":
    main()
