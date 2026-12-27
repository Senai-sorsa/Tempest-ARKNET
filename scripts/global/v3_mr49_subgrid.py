"""mr.49 (C6): one fixed sub-grid roughness per member (tempest_arknet.subgrid.member_detail), on the s1.201 constants.
Each member draws its fine wind from its own stream and carries one roughness factor for the whole flight, so member 0 is the same for
every number of members and members differ from each other as much as sondes do.

fit: raw 1-2 s sondes of 2017-18 (their own values at the 44 model heights + the member's detail, against the sonde). Per band 0-2 / 2-10 /
  10-18 km: spread = the factor's size (or, when the members already differ too much, the share of the patchiness kept) so that the spread
  of log roughness (rms 100 m wind change per flight) over flights equals the sondes'; gain so that the mean largest 100 m change is right.
judge (rule of the plan row): sondes of 2019, two seeds, each of which must pass, every band:
  (1) mean largest 100 m wind change per flight / the sondes': .95-1.05;  (2) member 0 bit for bit the same with 1, 7 and 100 members;
  (3) spread of log roughness / the sondes': .90-1.10;  (4) every value at the model heights unchanged.
  Printed only: rms and 95 % peak ratios, 100-500 m, and the served s1.201 form beside it.
Reads 2017-2019 only (the raw sondes hold no later year the rule may use).
usage: v3_mr49_subgrid.py fit --last-year 2018 --table T.npz --out O.json | judge --years 2019 2021 --table T.npz --out O.json [--smoke]
"""
import argparse, glob, os, sys, time

sys.path[:0] = [".", "scripts/global"]
import numpy as np

import v3_served as S
import v3_s1201_peak_judge as PJ
from tempest_arknet import subgrid as sg

BANDS = list(PJ.BAND); SEEDS = (2, 3)


def load(y0, y1, cap=None):
    X, la, mo, sid = [], [], [], []
    for f in sorted(glob.glob("data/kit/rebuild/gx21_raw_t/*.npz")):
        with np.load(f) as z:
            x = z["X"]; ok = (z["year"] >= y0) & (z["year"] <= y1) & np.isfinite(x).all((1, 2)) & (z["dz"] < 12)
            X.append(x[ok]); la.append(z["lat"][ok]); mo.append(z["month"][ok]); sid.append(z["sid"][ok].astype(str))
    X, la, mo, sid = (np.concatenate(a) for a in (X, la, mo, sid))
    if cap and len(X) > cap:
        k = np.sort(np.random.default_rng(49).permutation(len(X))[:cap]); X, la, mo, sid = X[k], la[k], mo[k], sid[k]
    X = X.astype(float)
    if np.nanmean(X[:, 2]) < 100:
        X[:, 2] += 273.15
    return X, la, mo, sid


def band(u, v, b, k=10):
    """per flight (rms, largest) change over k * 10 m inside band b"""
    lo, hi = PJ.BAND[b]; F = sg.FINE; i = np.where((F[:-k] >= lo) & (F[k:] <= hi))[0]; s2 = (u[:, i + k] - u[:, i]) ** 2 + (v[:, i + k] - v[:, i]) ** 2
    return np.sqrt(s2.mean(1)), np.sqrt(s2.max(1))


def fit(a, t0):
    if a.last_year > 2018:
        raise SystemExit("--last-year: the fit reads sondes up to 2018 only")
    X, la, mo, sid = load(2017, a.last_year, 300 if a.smoke else None); n = X[:, :, sg.NODE]
    base = np.stack([PJ.fine(n[:, k]) for k in range(2)], 1); P = sg.member_parts(n[:, 0], n[:, 1], n[:, 2], la, mo, 1)
    law = dict(gain=[], patch=[], spread=[]); info, why = {}, []
    for j, b in enumerate(BANDS):
        rr, rp = band(X[:, 0], X[:, 1], b); want = np.log(rr).std()

        def ask(w, g):
            q, t = (1 + w, 0.) if w < 0 else (1., w); m = sg.member_amp(P, [g] * 3, [q] * 3, [t] * 3)[:, None, sg.SEG]
            r, p = band(*np.moveaxis(base + P["d"] * m, 1, 0), b); return np.log(r).std() / want, p.mean() / rp.mean()

        def gain(w):                                             # the largest change grows with the gain: a few false-position steps
            lo, hi = .3, 2.5; flo, fhi = ask(w, lo)[1] - 1, ask(w, hi)[1] - 1
            if flo * fhi > 0:
                return lo if abs(flo) < abs(fhi) else hi
            g = 1.
            for _ in range(12):
                f = ask(w, g)[1] - 1
                if abs(f) < 2e-3:
                    break
                lo, hi, flo, fhi = (g, hi, f, fhi) if f * flo > 0 else (lo, g, flo, f); g = .5 * (lo + hi - (hi - lo) * (fhi + flo) / (fhi - flo))
            return g
        lo, hi = -1., .8; ends = [ask(w, gain(w))[0] for w in (lo, hi)]
        if ends[0] >= 1 or ends[1] <= 1:
            w = lo if ends[0] >= 1 else hi; why.append(f"{b} km: spread not reachable ({ends[0]:.2f} .. {ends[1]:.2f} x the sondes)")
        else:
            for _ in range(8):
                w = .5 * (lo + hi); lo, hi = (w, hi) if ask(w, gain(w))[0] < 1 else (lo, w)
        g = gain(w); s, p = ask(w, g); at = ask(0., 1.)
        for k, v in zip(("gain", "patch", "spread"), (g, min(1., 1 + w), max(0., w))):
            law[k].append(float(v))
        info[f"{b} km"] = dict(gain=g, patch=min(1., 1 + w), spread=max(0., w), spread_ratio=s, peak_ratio=p, spread_ratio_before=at[0], peak_ratio_before=at[1])
        print(f"  {b:5s} km: gain {g:.3f} patchiness kept {min(1., 1 + w):.2f} member factor {max(0., w):.3f} | spread {at[0]:.3f} -> {s:.3f}, largest 100 m change {at[1]:.3f} -> {p:.3f}", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.table)), exist_ok=True)
    if os.path.exists(a.table):
        raise SystemExit(f"{a.table} exists: never overwritten")
    np.savez(a.table, **{k: np.array(v) for k, v in law.items()}, last_year=a.last_year, smoke=a.smoke)
    S.finish(a.out, "mr.49 fit", not why, why, {}, a.smoke, t0, law=law, bands=info, sondes=len(X), stations=len(set(sid)), last_year=a.last_year, table=a.table)


def ratio(a, b, sid, f):
    """f(a) / f(b) with a station bootstrap"""
    us, iv = np.unique(sid, return_inverse=True); at = [np.where(iv == i)[0] for i in range(len(us))]; rng = np.random.default_rng(3); r = []
    for _ in range(400):
        k = np.concatenate([at[i] for i in rng.integers(0, len(us), len(us))]); r.append(f(a[k]) / f(b[k]))
    return [float(f(a) / f(b)), *map(float, np.percentile(r, [2.5, 97.5]))]


def judge(a, t0):
    S.years_ok(*a.years)
    with np.load(a.table) as z:
        law = {k: z[k] for k in ("gain", "patch", "spread")}; ly, sm = int(z["last_year"]), bool(z["smoke"])
    if ly >= a.years[0] or (sm and not a.smoke):
        raise SystemExit(f"{a.table}: fitted to {ly} (smoke {sm}), not usable for a judge on {a.years}")
    X, la, mo, sid = load(a.years[0], min(a.years[1], 2019), 300 if a.smoke else None); n = X[:, :, sg.NODE]; q = (n[:, 0], n[:, 1], n[:, 2], la, mo)
    base = np.stack([PJ.fine(n[:, k]) for k in range(2)], 1); why, cells, shown = [], {}, {}; R = PJ.stats(X[:, 0], X[:, 1]); spread = lambda r: float(np.log(r).std())
    for seed in SEEDS:
        w = base + sg.member_detail(*q, seed, law); on = PJ.ratios(PJ.stats(w[:, 0], w[:, 1]), R); u, v, *_ = PJ.served(X, la, mo, seed, True)
        shown[f"seed {seed}"] = dict(member=on, s1201=PJ.ratios(PJ.stats(u, v), R))
        if not np.array_equal(w[:, :, sg.NODE], n[:, :2]):
            why.append(f"seed {seed}: values at the model heights changed")
        for b in BANDS:
            (r0, p0), (r1, p1), (r2, p2) = band(X[:, 0], X[:, 1], b), band(w[:, 0], w[:, 1], b), band(u, v, b)
            pk, sp = ratio(p1, p0, sid, np.mean), ratio(r1, r0, sid, spread); cells[f"ratio largest 100 m change {b} km seed {seed}"] = pk; cells[f"ratio roughness spread {b} km seed {seed}"] = sp
            print(f"  seed {seed} {b:5s} km: largest 100 m change {pk[0]:.3f} [{pk[1]:.3f}, {pk[2]:.3f}] (s1.201 {p2.mean() / p0.mean():.3f}), spread of roughness {sp[0]:.3f} [{sp[1]:.3f}, {sp[2]:.3f}] "
                  f"(s1.201 {spread(r2) / spread(r0):.3f}), rms {on[f'100m {b}']['rms']:.3f}, 95 % peak {on[f'100m {b}']['peak95']:.3f}", flush=True)
            if not .95 <= pk[0] <= 1.05:
                why.append(f"seed {seed} {b} km: largest 100 m change {pk[0]:.3f} x the sondes'")
            if not .9 <= sp[0] <= 1.1:
                why.append(f"seed {seed} {b} km: spread of roughness {sp[0]:.3f} x the sondes'")
    one = [np.repeat(np.asarray(x)[:1], 100, 0) for x in q]; d = [sg.member_detail(*(x[:m] for x in one), 5, law)[0] for m in (1, 7, 100)]
    same = all(np.array_equal(d[0], x) for x in d[1:])
    if not same:
        why.append("member 0 changes with the number of members")
    S.finish(a.out, "mr.49", not why, why, cells, a.smoke, t0, member0_same=same, sondes=len(X), stations=len(set(sid)), years_used=[a.years[0], min(a.years[1], 2019)], shown=shown, table=a.table)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="do", required=True)
    f = sub.add_parser("fit"); f.add_argument("--last-year", type=int, default=2018); j = sub.add_parser("judge"); j.add_argument("--years", type=int, nargs=2, default=(2019, 2021))
    for p in (f, j):
        p.add_argument("--table", required=True); p.add_argument("--out", required=True); p.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    (fit if a.do == "fit" else judge)(a, time.time())
