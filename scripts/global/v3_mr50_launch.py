"""mr.50 (C8): one launch-day update from an earlier balloon (6, 12, 24 h old) and, when known, the lowest 3 km of today's column.

One law for both cases, fitted here on balloon pairs to 2018: today's members = prior mean + each height's own share of the old
balloon's departure + ridge law on (the old balloon's departure from the
served members of its own hour, today's departures up to 3 km when known), in height patterns, plus the prior's own departures re-shaped to the law's
left-over size and links, scaled by how unusual the old balloon was (s1.200's storm size, for the cover). Prior: the served members when only the old
balloon is known; the sl.03 net (--fields, one file per variant) shown today's lowest 3 km otherwise. Gate (CAND-2): when fewer than GATE of the 100
served members are like what was seen, the case keeps the linear update. A last widening per band is fitted on half of the stations and used on the other
half, both ways.
Against: dr.31 as served (its numbers were fitted on 2019-21, so it is favoured here); dr.32 = dr.31, then a linear fill above 3 km fitted to 2018.
Rule (plan row, balloons of 2019-21, every age, both cases): u, v and T each better than dr.31 / dr.32 with the 95 % range below 0; 90 % cover
.88-.92; largest wind change 0-5 km not worse (range above 0). With today's lowest 3 km known only the heights above are scored. PASS if one field passes all.
--sized (task_092): one law for both cases on the served members alone, no net, no dr.31 under it and no widening after it; the size of its left-over
is fitted per case (class Sized). Same rule. --seed other than 50: other pairs than the ones the first judge and task_092 looked at.
usage: v3_mr50_launch.py --sized --seed 51 --out O.json
usage: v3_mr50_launch.py --fields A B --years 2019 2021 --out O.json [--fit 3000] [--cases 1000] [--smoke]     (A.pt, B.pt of v3_sl_step0_checks.py sl03)
"""
import argparse, os, sys, time

sys.path[:0] = [".", "scripts/global"]
import numpy as np
import pandas as pd

import v3_served as S
import v3_mr48_memory as M8

AGES = (6, 12, 24); N = 100; NP = 20; GATE = 5.; BANK = "data/kit/v3/s1200"
H = M8.heights(); LOW = np.tile(H <= 3000, 3); WT = np.sqrt(np.gradient(H) * np.exp(-H / 14400)); WT = WT / WT.max(); GR = np.repeat([0, 1, 2], 44) * 3 + np.tile(np.digitize(np.arange(44), [3, 10]), 3)


def cases(prs, ga, seed0):
    """pairs -> dict: station, lat, today's and the old balloon's columns (n, 132), served members today and their mean at the old hour, features"""
    import v3_s1200_fit_storm as FS
    import v3_sl_step0_checks as SL
    d = dict(st=np.array([p[0] for p in prs]), lat=np.array([p[1][0] for p in prs]), old=np.stack([p[5] for p in prs]).reshape(-1, 132).astype(float), y=np.stack([p[6] for p in prs]).reshape(-1, 132).astype(float))
    X, m0, d2 = [], [], []
    for i, p in enumerate(prs):
        x = FS.members(ga, *p[1], M8.when(p[4]), N, seed0 + i).reshape(N, 132); o = FS.members(ga, *p[1], M8.when(p[3]), N, seed0 + i).reshape(N, 132); X.append(x.astype("f4")); m0.append(o.mean(0)); d2.append(like(o, d["old"][i], np.ones(132, bool)))
    d.update(X=np.stack(X), m0=np.stack(m0), match_old=np.array(d2)); d["match_low"] = np.array([like(x.astype(float), y, LOW) for x, y in zip(d["X"], d["y"])])
    t = pd.DatetimeIndex([M8.when(p[4]) for p in prs]); lon = np.array([p[1][1] for p in prs]); d["F"] = SL.feats(d["lat"], lon, t.dayofyear.values, (t.hour.values + lon / 15) % 24, t.year.values); return d


def like(x, y, k):
    """number of the members that are like the column y at the heights k (kernel of one member spread on the six leading patterns of the members)"""
    m, s = x[:, k].mean(0), x[:, k].std(0) + 1e-3; z = (x[:, k] - m) / s; U = np.linalg.svd(z, full_matrices=False)[2][:6]; a = z @ U.T; q = a.std(0) + 1e-9
    return float(np.exp(-(((a - ((y[k] - m) / s) @ U.T) / q) ** 2).mean(1) / 2).sum())


def dr31(d, age):
    from tempest.output import launch_day as ld
    C = ld.load(BANK)["dr31"]; return np.stack([ld.update_dr31(x.reshape(N, 3, 44), o.reshape(3, 44), float(age), 0., C, H).reshape(N, 132) for x, o in zip(d["X"], d["old"])])


def field(path, d, seed):
    """members of the sl.03 net shown today's lowest 3 km"""
    import torch
    z = torch.load(path + ".pt", map_location="cpu")
    if z["fit_to"] > 2018:
        raise SystemExit(f"{path}.pt: fitted to {z['fit_to']}, only fits to 2018 are read here")
    if z["F"] != d["F"].shape[1]:
        raise SystemExit(f"{path}.pt: {z['F']} features, not {d['F'].shape[1]}")
    L = [k for k in z["net"] if k.endswith("weight")]; g = torch.Generator().manual_seed(seed); out = []; k = torch.as_tensor(LOW.astype("f4"))
    with torch.no_grad():
        for i in range(0, len(d["y"]), 256):
            x = (torch.as_tensor(np.c_[d["F"][i:i + 256], d["y"][i:i + 256]].astype("f4")) - z["xm"]) / z["xs"]; x = torch.cat([x[:, :z["F"]], x[:, z["F"]:] * k, k.expand(len(x), 132)], 1).repeat_interleave(N, 0)
            x = torch.cat([x, torch.randn(len(x), 32, generator=g)], 1)
            for q in L:
                x = torch.nn.functional.linear(x, z["net"][q], z["net"][q.replace("weight", "bias")]); x = torch.nn.functional.silu(x) if q != L[-1] else x
            out.append((x * z["ys"] + z["ym"]).numpy().reshape(-1, N, 132))
    return np.concatenate(out)


def own(D, R):
    """share of the old departure that is still there today, per height (least squares, held a little towards none)"""
    return (D * R).sum(0) / ((D ** 2).sum(0) + 20 * D.var(0) + 1e-9)


def ridge(Q, R, st, D=None, amp=lambda x: x):
    """R (n, 132 or fewer) ~ each height's own share of D, then a ridge law on Q for what is left, its strength picked by left-out stations. R, D in
    the units of the columns, amp = what the ridge law and the left-over are in -> (law (p, k), left-out residual, shares or None)"""
    ids = np.unique(st); f = np.random.default_rng(5).permutation(len(ids)) % 5; f = f[np.searchsorted(ids, st)]; best = None
    left = lambda t: (R if D is None else R - own(D[t], R[t]) * D)
    A = [amp(left(f != k)) for k in range(5)]; e = np.empty_like(A[0]); eye = np.eye(Q.shape[1])
    for lam in (.03, .1, .3, 1., 3., 10., 100.):
        for k, a in enumerate(A):
            t = f != k; e[~t] = a[~t] - Q[~t] @ np.linalg.solve(Q[t].T @ Q[t] + lam * t.sum() * eye, Q[t].T @ a[t])
        if best is None or (e ** 2).mean() < best[0]:
            best = ((e ** 2).mean(), lam, e.copy())
    al = np.ones(len(Q), bool); return np.linalg.solve(Q.T @ Q + best[1] * len(Q) * eye, Q.T @ amp(left(al))), best[2], None if D is None else own(D, R)


root = lambda A: (lambda e, U: (U * np.sqrt(np.clip(e, 1e-9, None))) @ U.T)(*np.linalg.eigh(A))


class Law:
    """the one update; low: today's lowest 3 km is known too"""
    def __init__(s, d, P, low):
        s.low = low; e = (d["y"] - d["X"].mean(1)).reshape(-1, 3, 44) * WT; s.E = np.stack([np.linalg.eigh(e[:, v].T @ e[:, v])[1][:, ::-1].T for v in range(3)]); s.sd = s.amp(d["y"] - d["X"].mean(1), False).std(0) + 1e-9
        s.sl = (d["y"] - d["X"].mean(1))[:, LOW].std(0) + 1e-9; Q, mp = s.see(d), P.mean(1); s.belts = {}; b = s.belt(d["lat"]); R = d["y"] - mp; s.top = 6 * (d["old"] - d["m0"]).std(0); D = s.dep(d)
        dev = s.amp((P[:, ::5] - mp[:, None]).reshape(-1, 132)).reshape(len(P), -1, 132)
        for k in (0, 1, 2, "all"):
            i = np.ones(len(b), bool) if k == "all" else b == k
            if k != "all" and (i.sum() < 300 or len(np.unique(d["st"][i])) < 10):
                continue
            c, r, w = ridge(Q[i], R[i], d["st"][i], D[i], s.amp); Sr = r.T @ r / len(r); Sr = .95 * Sr + .05 * np.diag(np.diag(Sr)); q = dev[i].reshape(-1, 132); Sp = q.T @ q / len(q) * 20 / 19; Sp = Sp + .02 * np.diag(np.diag(Sp)) + 1e-4 * np.eye(132)
            h = root(Sp); hi = np.linalg.inv(h); T = hi @ root(h @ Sr @ h) @ hi; z = s.storm(d)[i]; g = np.stack([np.log(np.clip((r[:, GR == j] ** 2 / np.diag(Sr)[GR == j]).mean(1), .02, 50)) for j in range(9)], 1)
            z1 = np.c_[np.ones(len(z)), z]; co = np.linalg.solve(z1.T @ z1 + np.diag([0, 30.]), z1.T @ g); f = np.exp(z1 @ co); s.belts[k] = (c, T, co, f.mean(0), w)

    belt = staticmethod(lambda lat: np.clip(np.searchsorted(M8.BELTS, np.abs(lat), "right") - 1, 0, 2))

    def amp(s, x, scale=True):
        a = np.einsum("nvh,vkh->nvk", x.reshape(-1, 3, 44) * WT, s.E).reshape(-1, 132); return a / s.sd if scale else a

    def see(s, d):
        a = np.clip(s.amp(d["old"] - d["m0"]), -6, 6).reshape(-1, 3, 44)[:, :, :NP].reshape(len(d["y"]), -1); return np.c_[a, np.clip((d["y"] - d["X"].mean(1))[:, LOW] / s.sl, -6, 6)] if s.low else a

    def dep(s, d):
        return np.clip(d["old"] - d["m0"], -s.top, s.top)

    def storm(s, d):
        a = np.clip(s.amp(d["old"] - d["m0"]), -6, 6).reshape(-1, 3, 44)[:, :, :NP]; return np.log(np.clip((a ** 2).mean((1, 2)), .1, 10))[:, None]

    def on(s, d, P):
        Q, z, b, out = s.see(d), s.storm(d), s.belt(d["lat"]), np.empty_like(P); mp = P.mean(1); D = s.dep(d)
        for i in range(len(P)):
            c, T, co, f0, w = s.belts.get(int(b[i]), s.belts["all"]); sc = np.sqrt(np.exp(co[0] + co[1] * z[i, 0]) / f0)[GR]
            a = (Q[i] @ c + s.amp(P[i] - mp[i]) @ T * sc) * s.sd; out[i] = mp[i] + w * D[i] + (np.einsum("nvk,vkh->nvh", a.reshape(N, 3, 44), s.E) / WT).reshape(N, 132)
            if s.low:
                out[i][:, LOW] = d["y"][i][LOW]
        return out


class Sized(Law):
    """Law with the size of the left-over fitted per case and group of patterns, from the storm size and the spread the prior itself has there: the prior's
    spread varies more from day to day than the left-out errors do. Every number from left-out stations of the pairs to 2018, nothing from the judged years"""
    def __init__(s, d, P, low):
        super().__init__(d, P, low); Q, mp, b, D, z, s.size = s.see(d), P.mean(1), s.belt(d["lat"]), s.dep(d), s.storm(d), {}
        for k in s.belts:
            i = np.ones(len(b), bool) if k == "all" else b == k; r = ridge(Q[i], (d["y"] - mp)[i], d["st"][i], D[i], s.amp)[1]; V = np.stack([s.spread(p, m, s.belts[k][1])[1] for p, m in zip(P[i], mp[i])]); C = []
            for g in range(9):
                r2 = (r[:, GR == g] ** 2).mean(1); A = np.c_[np.ones(len(r2)), z[i], np.log(V[:, g])]
                q = np.linalg.solve(A.T @ A + np.diag([0, 30., 30.]), A.T @ np.log(np.clip(r2, 1e-3 * r2.mean(), None))); q[0] += np.log(r2.mean() / np.exp(A @ q).mean()); C.append(q)
            s.size[k] = np.array(C)

    def spread(s, p, m, T):
        """re-shaped departures of one case (N, 132) and their variance per group"""
        a = s.amp(p - m) @ T; return a, np.array([a[:, GR == g].var(0).mean() for g in range(9)])

    def on(s, d, P):
        Q, z, b, out = s.see(d), s.storm(d), s.belt(d["lat"]), np.empty_like(P); mp = P.mean(1); D = s.dep(d)
        for i in range(len(P)):
            k = int(b[i]) if int(b[i]) in s.belts else "all"; c, T, _, _, w = s.belts[k]; q = s.size[k]; a, V = s.spread(P[i], mp[i], T)
            a = (Q[i] @ c + a * np.sqrt(np.exp(q[:, 0] + q[:, 1] * z[i, 0] + q[:, 2] * np.log(V)) / V)[GR]) * s.sd; out[i] = mp[i] + w * D[i] + (np.einsum("nvk,vkh->nvh", a.reshape(-1, 3, 44), s.E) / WT).reshape(-1, 132)
            if s.low:
                out[i][:, LOW] = d["y"][i][LOW]
        return out


class Fill:
    """dr.32: linear fill above 3 km from today's lowest 3 km, on top of given members"""
    def __init__(s, d, x):
        m, sd = x.mean(1), x.std(1) + 1e-3; z = np.clip((d["y"] - m) / sd, -6, 6); s.c, r, _ = ridge(z[:, LOW], z[:, ~LOW], d["st"]); s.f = np.sqrt(np.clip((r ** 2).mean(0) / (z[:, ~LOW] ** 2).mean(0), .05, 1))

    def on(s, d, x):
        m, sd = x.mean(1), x.std(1) + 1e-3; z = np.clip((d["y"] - m) / sd, -6, 6); out = x.copy(); out[:, :, ~LOW] = (m[:, ~LOW] + sd[:, ~LOW] * (z[:, LOW] @ s.c))[:, None] + s.f * (x - m[:, None])[:, :, ~LOW]; out[:, :, LOW] = d["y"][:, None, LOW]; return out


def score(x, d, low):
    """-> ({quantity: value per case}, cover) of members (n, m, 132)"""
    k = ~LOW if low else np.ones(132, bool); c = np.full((len(x), 132), np.nan); c[:, k] = S.crps(x[:, :, k], d["y"][:, k]); q = {v: np.nanmean(c[:, 44 * i:44 * i + 44], 1) for i, v in enumerate(S.VARS)}
    lo, hi = np.percentile(x, [5, 95], 1); cov = float(((d["y"] >= lo) & (d["y"] <= hi))[:, k].mean()); h = H <= 5000
    big = lambda z: np.hypot(z[..., :44] - d["old"][:, None, :44], z[..., 44:88] - d["old"][:, None, 44:88])[..., h].max(-1); q["largest wind change 0-5 km"] = S.crps(big(x)[:, :, None], big(d["y"][:, None]))[:, 0]; return q, cov


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--fields", nargs="+", default=[]); ap.add_argument("--sized", action="store_true"); ap.add_argument("--seed", type=int, default=50); ap.add_argument("--years", type=int, nargs=2, default=(2019, 2021)); ap.add_argument("--fit", type=int, default=3000); ap.add_argument("--cases", type=int, default=1000)
    ap.add_argument("--out", required=True); ap.add_argument("--smoke", action="store_true"); a = ap.parse_args(); t0 = time.time(); S.years_ok(*a.years)
    if a.years[0] <= 2018:
        raise SystemExit("--years: the laws are fitted to 2018, the first scored year must be 2019 or later")
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    if bool(a.fields) == a.sized:
        raise SystemExit("give either --fields or --sized")
    for f in a.fields:
        if not os.path.exists(f + ".pt"):
            raise SystemExit(f"{f}.pt is missing: run v3_sl_step0_checks.py sl03 first")
    import v3_sl_step0_checks as SL
    from tempest.output.global_atmosphere import GlobalAtmosphere
    ga = GlobalAtmosphere(); rng = np.random.default_rng(a.seed); nf, nc = (60, 40) if a.smoke else (a.fit, a.cases); per = 2 if a.smoke else 12; day = lambda y: int(np.datetime64(f"{y}-01-01", "h").astype(int))
    hrs = np.concatenate([day(2010) + 24 * b + np.arange(0, 72, 6) for b in np.sort(rng.permutation((365 * 9 - 5) // 3)[:300]) * 3]); D = {"fit": M8.balloons(2010, 2018, hrs, 150 if a.smoke else None), "judge": M8.balloons(*a.years, None, 100 if a.smoke else None)}
    print(f"  {len(D['fit'])} stations to 2018, {len(D['judge'])} in {a.years}, {time.time() - t0:.0f} s", flush=True); why = {f: [] for f in a.fields}; both, cells, info = [], {}, {}
    for age in AGES:
        p = {k: M8.day_pairs(D[k], n, rng, age, per) for k, n in (("fit", nf), ("judge", nc))}; info[f"{age} h"] = dict(fit_pairs=len(p["fit"]), judge_pairs=len(p["judge"]), judge_places=len({q[0] for q in p["judge"]}))
        if min(len(p["fit"]), len(p["judge"])) < 20 or info[f"{age} h"]["judge_places"] < 4:
            both.append(f"{age} h: too few pairs ({len(p['fit'])} to fit, {len(p['judge'])} to score)"); print("  " + both[-1], flush=True); continue
        d, j = cases(p["fit"], ga, 10 ** 6), cases(p["judge"], ga, 2 * 10 ** 6); x31, y31 = dr31(d, age), dr31(j, age); fill = Fill(d, x31); y32 = fill.on(j, y31)
        for name, low in [("balloon only", False)] + [(f, True) for f in a.fields or ["served"]]:
            P, Q = (d["X"], j["X"]) if a.sized or not low else (field(name, d, 1), field(name, j, 2))
            if a.sized:
                P, Q = P.astype(float), Q.astype(float)
            x = (Sized if a.sized else Law)(d, P, low).on(j, Q); ref = y32 if low else y31
            gate = j["match_old"] < GATE if not low else (j["match_low"] < GATE); x[gate] = ref[gate]; bands = {b: np.where((H >= lo) & (H <= hi) & (~low | (H > 3000)))[0] for b, (lo, hi) in S.BANDS.items()}; bands = {b: k for b, k in bands.items() if len(k)}
            raw = score(x, j, low)[1]; w, fs = (x, None) if a.sized else SL.widen_halves(x.reshape(-1, N, 3, 44), j["y"].reshape(-1, 3, 44), j["st"], bands, True); w = w.reshape(-1, N, 132); (qn, cn), (qr, cr) = score(w, j, low), score(ref, j, low)
            tag = f"{age} h " + (f"lowest 3 km, {os.path.basename(name)}" if low else name); bad = why[name] if low and not a.sized else both; info[tag] = dict(cover=cn, cover_before_widening=raw, cover_reference=cr, widening=fs, gated=float(gate.mean()))
            for k in qn:
                c = cells[f"{tag} {k}"] = S.change(qr[k], qn[k], j["st"])
                if (k in S.VARS and c[2] >= 0) or (k not in S.VARS and c[1] > 0):
                    bad.append(f"{tag}: {k} {c[0]:+.1f} % [{c[1]:+.1f}, {c[2]:+.1f}]")
            if not .88 <= cn <= .92:
                bad.append(f"{tag}: cover {cn:.3f}")
            print(f"  {tag}: {len(gate)} pairs, " + ", ".join(f"{k} {cells[f'{tag} {k}'][0]:+.1f} %" for k in qn) + f"; cover {raw:.3f} -> {cn:.3f} (reference {cr:.3f}), gated {gate.mean():.2f}, {time.time() - t0:.0f} s", flush=True)
    ok = [f for f in a.fields if not both and not why[f]]
    S.finish(a.out, "mr.50", not both if a.sized else bool(ok), both + sum(why.values(), []), cells, a.smoke, t0, passed_fields=[os.path.basename(f) for f in ok], cases=info, sized=a.sized, seed=a.seed)


if __name__ == "__main__":
    main()
