"""mr.48, CPU test: does one memory table per region cure the too large 100-300 km wind change? (method: claude3, task_005 A)

Four fields (time, km): (5 h, 60 km), (20, 450), (60, 900), (5, 900), likeness (1 + d / L) exp(-d / L) in time and chord distance. The amounts of each
field per region (132 x 132, u v T by height) are fitted on balloon departures of 2016-17 at 12, 24, 48 h and 100-1200 km; 48 columns kept, the rest and
the 60 km field are noise. Test on station pairs 100-300 km apart in 2018: change ratio = sqrt((1 - likeness of the table) / (1 - likeness of the balloons)),
wind levels 5-12 km. Rule, written before the run: PASS when the regional table gives .90-1.10 in North America, Europe and East Asia.
Printed only: the same ratio with one table for the whole belt 20-50 deg and for the belt from 50 deg (today's split), the other bands, T, 95 % ranges
over stations. Month means and each station's spread use 2009-18, so 2018 is not fully unseen (same for all tables).
usage: v3_mr48_regions.py --out O.json [--smoke]"""
import argparse, os, sys, time

sys.path[:0] = [".", "scripts/global"]
import numpy as np

import v3_mr48_memory as M
import v3_served as S

FIELDS = ((5., 60.), (20., 450.), (60., 900.), (5., 900.)); LAGS = (12, 24, 48); KMS = ((100, 300), (300, 600), (600, 1200)); W = np.array([4, 1, 3, 1, 4, 2, 1.]); BANDS = ((0, 1), (1, 5), (5, 12), (12, 18))
REGIONS = {"North America": (20, 60, -135, -55), "Europe": (36, 62, -11, 40), "East Asia": (20, 55, 100, 146)}


def mat(d, s):
    return (1 + d / s) * np.exp(-d / s)


def chord(km):
    return 2 * M.K.KM * np.sin(km / (2 * M.K.KM))


def pairs(ii, km, lo, hi, cap, seed=0):
    I, J = np.where((km[np.ix_(ii, ii)] >= lo) & (km[np.ix_(ii, ii)] < hi)); p = np.random.default_rng(seed).permutation(len(I))[:cap]
    return [(ii[I[q]], ii[J[q]], 0) for q in p]


def lagcov(D, ii, km, cap):
    """-> covariance at lag 0 (132, 132), list of 3 time and 3 distance covariances, mean chord distances"""
    C0 = sum(D[i][5].T.astype(float) @ D[i][5] for i in ii) / sum(len(D[i][5]) for i in ii); s0 = np.sqrt(np.diag(C0)); out, dm = [], []

    def add(ps):
        c, va, vb, n, s = np.zeros((132, 132)), np.zeros(132), np.zeros(132), 0, 0.
        for i, j, l in ps:
            _, p, q = np.intersect1d(D[i][4], D[j][4] - l, return_indices=True); a, b = D[i][5][p].astype(float), D[j][5][q].astype(float)
            c += a.T @ b; va += (a * a).sum(0); vb += (b * b).sum(0); n += len(p); s += len(p) * chord(km[i, j])
        f = s0 / np.maximum(va * vb, 1e-12) ** .25; return (c + c.T) / 2 * np.outer(f, f), s / max(n, 1)
    for l in LAGS:
        out.append(add([(i, i, l) for i in ii])[0])
    for lo, hi in KMS:
        c, d = add(pairs(ii, km, lo, hi, cap)); out.append(c); dm.append(d)
    return C0, out, dm


def fit(C0, X, dm, columns=48, steps=300):
    """-> amounts (4, 132, 132), summing to a correlation matrix; what the 48 columns do not hold is moved to field 0"""
    ph = np.array([[1] + [mat(l, s) for l in LAGS] + [mat(d, L) for d in dm] for s, L in FIELDS]); ph[0, 1:] = 0
    Cs = np.array([C0] + X); B = [C0 / 4] * 4; P = sum(np.multiply.outer(ph[j], B[j]) for j in range(4))
    for _ in range(steps):
        for j in range(4):
            g = np.tensordot(W * ph[j], Cs - P + np.multiply.outer(ph[j], B[j]), 1) / (W * ph[j] ** 2).sum(); e, U = np.linalg.eigh((g + g.T) / 2)
            n = (U * np.maximum(e, 0)) @ U.T; P += np.multiply.outer(ph[j], n - B[j]); B[j] = n
    d = 1 / np.sqrt(np.diag(sum(B))); B = [x * np.outer(d, d) for x in B]; E = [np.linalg.eigh(x) for x in B[1:]]; cut = np.sort(np.concatenate([e for e, _ in E]))[-columns]
    keep = [(U[:, e >= cut] * e[e >= cut]) @ U[:, e >= cut].T for e, U in E]; return np.array([sum(B) - sum(keep), *keep])


def test(D, ps, km, H, tables, seed=9):
    """balloons of these pairs against each table: {table: {band: [ratio, low, high]}}; ranges over stations, both ends of a pair drawn"""
    st = np.unique([i for i, _, _ in ps] + [j for _, j, _ in ps]); q = np.empty((len(ps), 3, 132)); n = np.zeros(len(ps)); d = np.zeros(len(ps))
    for k, (i, j, _) in enumerate(ps):
        _, a, b = np.intersect1d(D[i][4], D[j][4], return_indices=True); x, y = D[i][5][a].astype(float), D[j][5][b].astype(float)
        q[k] = (x * y).sum(0), (x * x).sum(0), (y * y).sum(0); n[k] = len(a); d[k] = chord(km[i, j])
    ia, ib = (np.searchsorted(st, [p[z] for p in ps]) for z in (0, 1)); rng = np.random.default_rng(seed)
    cnt = np.stack([np.ones(len(st)), *(np.bincount(rng.integers(0, len(st), len(st)), minlength=len(st)) for _ in range(1000))]); w = cnt[:, ia] * cnt[:, ib]
    s = np.einsum("wk,kab->wab", w, q); obs = s[:, 0] / np.sqrt(s[:, 1] * s[:, 2]); wn = w * n; ph = np.stack([wn @ mat(d, L) for _, L in FIELDS], 1) / wn.sum(1)[:, None]; ph[:, 0] = 0   # 60 km field: noise here, as in the fit
    out = {}
    for name, B in tables.items():
        like = ph @ np.array([np.diag(b) for b in B]); r = {}
        for lo, hi in BANDS:
            z = (H >= lo * 1000) & (H < hi * 1000)
            for v, k in (("wind", np.concatenate([z, z, np.zeros(44, bool)])), ("T", np.concatenate([np.zeros(88, bool), z]))):
                g = np.sqrt((1 - like[:, k]).mean(1) / (1 - obs[:, k]).mean(1)); r[f"{v} {lo}-{hi}"] = [float(g[0]), *map(float, np.nanpercentile(g[1:], [2.5, 97.5]))]
        out[name] = r
    return out, len(ps), len(st), int(n.sum())


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("--out", required=True); p.add_argument("--smoke", action="store_true"); a = p.parse_args(); t0 = time.time()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists")
    h0, h1, h2 = (int(np.datetime64(f"{y}-01-01", "h").astype(int)) for y in (2016, 2018, 2019)); hrs = np.arange(h0, h2, 12); H = M.heights()
    D = []
    for d in M.balloons(2009, 2018, hrs, 150 if a.smoke else None, means=True):
        x = d[5].reshape(len(d[5]), 132); D.append((*d[:5], x / x.std(0)))
    A = [(*d[:4], d[4][d[4] < h1], d[5][d[4] < h1]) for d in D]; Z = [(*d[:4], d[4][d[4] >= h1], d[5][d[4] >= h1]) for d in D]
    la, lo = (np.array([d[k] for d in D], float) for k in (1, 2)); lo = (lo + 180) % 360 - 180; km = np.triu(M.km_table(D), 1); use = np.array([len(x[4]) >= 50 for x in A]) & np.array([len(x[4]) >= 20 for x in Z])
    print(f"{len(D)} stations, {use.sum()} used, {sum(len(d[4]) for d in D)} balloons ({time.time() - t0:.0f} s)", flush=True); cap = 60 if a.smoke else 500; T, cells, ok, why, sizes = {}, {}, [], [], {}
    for name, k in {"belt 20-50": (abs(la) >= 20) & (abs(la) < 50), "belt 50-90": abs(la) >= 50}.items():
        T[name] = fit(*lagcov(A, np.flatnonzero(k & use), km, cap)); print(f"  {name} fitted ({time.time() - t0:.0f} s)", flush=True)
    for name, (a0, a1, o0, o1) in REGIONS.items():
        ii = np.flatnonzero((la >= a0) & (la < a1) & (lo >= o0) & (lo < o1) & use); ps = pairs(ii, km, 100, 300, 10 ** 6)
        if len(ps) < 8:
            why.append(f"{name}: only {len(ps)} pairs"); ok.append(False); continue
        cells[name], n, s, m = test(Z, ps, km, H, {"region": fit(*lagcov(A, ii, km, cap)), **T}); sizes[name] = dict(stations=len(ii), pairs=n, pair_stations=s, common_balloons=m); g = cells[name]["region"]["wind 5-12"]; ok.append(.9 <= g[0] <= 1.1)
        why.append(f"{name} {g[0]:.2f} [{g[1]:.2f}, {g[2]:.2f}] (belt tables {cells[name]['belt 20-50']['wind 5-12'][0]:.2f} / {cells[name]['belt 50-90']['wind 5-12'][0]:.2f}, {n} pairs)")
        print("  " + why[-1], {k: round(v[0], 2) for k, v in cells[name]["region"].items()}, f"({time.time() - t0:.0f} s)", flush=True)
    S.finish(a.out, "mr.48", all(ok), "change of wind 5-12 km over 100-300 km, table / balloons, 2018: " + "; ".join(why), cells, a.smoke, t0, sizes=sizes, fields=FIELDS)


if __name__ == "__main__":
    main()
