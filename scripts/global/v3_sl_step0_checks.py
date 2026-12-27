"""Step-0 checks of the seven bold ideas sl.01-sl.07 (V3_SPRINT_PLAN.md §2.11), with a longer test that starts by itself.

usage: v3_sl_step0_checks.py sl01..sl07 OUT [--smoke] [--kinds=vmix,var2,vsea,vmsea (sl04) | aexp,asinc,ssinc (sl05) | tk (sl02) |
       nearpause,twoaxes,belts (sl01) | scale,covloss (sl03)] [--screen-only] [--subsets (sl06)] | selftest

--screen-only (2026-12-24): no long test, so 2022-23 is never read; verdict = the screen's own rule; OUT.json also gets `cells`
(% change, positive = worse, for the queue digest) and the gains are written as {gain, lo, hi}.
sl01 kinds (round 2, plan §2.12.10): nearpause = heights move only around the tropopause (its zone-mean height is the fixed place);
  twoaxes = fixed-height members moved toward the tropopause-axis members near the drawn tropopause, rank by rank; belts = the whole
  column stretched so the tropopause sits at its own latitude belt's mean height. WMO tropopause, models lin and net.
sl03 kinds (v3): scale = net_masks with its spread widened by one factor / one per band, fitted on half of the stations and scored on
  the other half, both ways; covloss = net_masks with a 90 % cover loss added in the last tenth of the steps.

Ladder (same for every idea, fixed before the first run):
  screen  several variants, fitted <= 2018, judged on 2019-21 with a short training.
          score = 1.0 means the kill rule of the plan row is met.
  long    starts by itself only if the best variant scores >= .5 (half of the rule, rulebook §6.3): the best two variants,
          fitted <= 2021 with longer training and 2 seeds, judged once on 2022-23 (sl.07: on left-out stations <= 2021,
          its table ends there). Verdict = the long test. Below .5: verdict STOP with the best score.
  These are small stand-in models on balloons, not the served recipe: a PASS buys a real training, it changes no default.
Rules (score = 1):
  sl.01  T or u CRPS at 8-18 km >= 2 % better on the tropopause axis than on fixed heights, same model, same data
  sl.02  screen: 10 or fewer joint u-v-T patterns carry >= 70 % of the missing T correlation (1-5 vs 12-18 km, members of the recipe net on b5, mean-swap step, the furthest step kept for b5).
         long: two-stage net: correlation within .05 of the balloons in 4 of 5 zones, mean CRPS <= .5 % worse than the one-stage net
  sl.03  given the lowest 3 km: CRPS 5-12 km >= 15 % better than climatology, no band behind the linear update, cover90 .86-.94
  sl.04  >= 90 % of the 48 cells (u v T x 4 bands x lag .5 1 2 5 days) within .05; spells above own q80 wind within 10 % at 3 heights
  sl.05  >= 90 % of the cells (u v T x 4 bands x 6 distances 100-2000 km) within .05, at stations not used in the fit
  sl.06  screen: rank correlation of the outcome order with the gate order <= .9 (all arms, or the best quarter).
         long: the 2022-23 outcome order foretells the 2019-21 outcome order better than the 2022-23 gate order does
  sl.07  T 0-1 km and wind shear CRPS both >= 5 % better than ERA5 first, balloons after, with the same total steps
Looked at before: 2022-23 was used by many earlier scores of other models, none of these. The smoke uses <= 2017 only
(sl.06: 2019-21 arms). No year after 2023 is read into a result, no holdout station.
"""
import glob, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import pandas as pd
import earthgram_global as EG

H = np.asarray(EG.heights(), float)
ZE = np.array([-90, -60, -23.5, 23.5, 60, 90.1])
SMOKE = "--smoke" in sys.argv
SCREEN_ONLY = "--screen-only" in sys.argv
SUBSETS = "--subsets" in sys.argv                                                                  # sl.06 v2 only
KINDS = next((a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("--kinds=")), None)   # sl.04 / sl.05 only; default = v1 kinds
Y1, Y2, Y3 = (2012, 2015, 2017) if SMOKE else (2018, 2021, 2023)      # fit <= Y1, screen to Y2, long test to Y3
STEPS, LONG = (300, 400) if SMOKE else (12000, 60000)
RNG = np.random.default_rng(0)
zone = lambda lat: np.clip(np.searchsorted(ZE, lat, "right") - 1, 0, 4)
lev = lambda a, b: np.where((H >= a) & (H <= b))[0]


# ---------- data ----------
def feats(lat, lon, doy, lst, year):
    s, w = np.sin(np.radians(lat)), 2 * np.pi * np.asarray(doy) / 365.25
    P = np.stack([s ** k for k in range(7)], 1)
    S = np.stack([np.ones_like(s), np.sin(w), np.cos(w), np.sin(2 * w), np.cos(2 * w)], 1)
    lo, h = np.radians(lon), 2 * np.pi * np.asarray(lst) / 24
    L = np.stack([f(k * lo) for k in (1, 2, 3) for f in (np.sin, np.cos)], 1)
    c = np.cos(np.radians(lat))[:, None]
    D = np.stack([np.sin(h), np.cos(h)], 1)
    X = [np.einsum("ni,nj->nij", P, S).reshape(len(s), -1), np.einsum("ni,nj->nij", L * c, P[:, :4]).reshape(len(s), -1),
         np.einsum("ni,nj->nij", L * c, S[:, 1:3]).reshape(len(s), -1), np.einsum("ni,nj->nij", D, P[:, :3]).reshape(len(s), -1)]
    return np.concatenate(X + [(np.asarray(year)[:, None] - 2005) / 15], 1).astype("f4")


def bank():
    z = np.load("data/kit/v3/s1191/snap_bank.npz")
    d = dict(X=feats(z["lat"], z["lon"], z["doy"], z["lst"], z["year"]), Y=z["obs"], lat=z["lat"], year=z["year"],
             st=np.round(z["lat"], 2) * 1000 + np.round(z["lon"], 2))
    assert d["year"].max() <= 2021
    return d


def dev():
    """balloon truth 2022-23 (the file also holds 2024: dropped before anything is looked at)."""
    c = pd.read_csv("data/kit/rebuild/dev_cases.csv"); q = np.load("data/kit/rebuild/dev_truth.npz")
    k = c.year.isin([2022, 2023]).values
    Y = np.stack([q[v][k] for v in EG.VARS], 1); c = c[k]
    g = np.isfinite(Y).all((1, 2)); Y, c = Y[g], c[g]
    t = pd.DatetimeIndex(c.time_utc); lst = (t.hour + t.minute / 60 + c.lon.values / 15) % 24
    return dict(X=feats(c.lat.values, c.lon.values, t.dayofyear.values, lst, c.year.values), Y=Y.astype("f4"),
                lat=c.lat.values, year=c.year.values, st=c.station.astype("category").cat.codes.values.astype(float))


def take(d, k): return {n: v[k] for n, v in d.items()}


def split(long):
    """(fit, judge)"""
    b = bank()
    if not long: tr, te = b["year"] <= Y1, (b["year"] > Y1) & (b["year"] <= Y2)
    elif SMOKE: tr, te = b["year"] <= Y2, (b["year"] > Y2) & (b["year"] <= Y3)
    else: return b, dev()
    te = RNG.permutation(np.where(te)[0])[:300 if SMOKE else 3000]
    return take(b, tr), take(b, te)


# ---------- models ----------
class Net:
    """small sampler net: features + noise -> profile, trained with energy score + CRPS from two draws."""
    def __init__(s, X, Y, steps, seed=0, tf=None, lr=1e-3, pick=None, warm=None, width=512):
        import torch
        s.t, s.dev = torch, "cuda" if torch.cuda.is_available() else "cpu"
        torch.manual_seed(seed)
        T = lambda a: torch.as_tensor(np.asarray(a, "f4"), device=s.dev)
        if warm is None:
            s.xm, s.xs, s.ym, s.ys = T(X.mean(0)), T(X.std(0) + 1e-6), T(Y.mean(0)), T(Y.std(0) + 1e-6)
            L, n = [], X.shape[1] + 32
            for _ in range(3): L += [torch.nn.Linear(n, width), torch.nn.SiLU()]; n = width
            s.net = torch.nn.Sequential(*L, torch.nn.Linear(n, Y.shape[1])).to(s.dev)
        else: s.xm, s.xs, s.ym, s.ys, s.net = warm.xm, warm.xs, warm.ym, warm.ys, warm.net
        x, y = (T(X) - s.xm) / s.xs, (T(Y) - s.ym) / s.ys
        tf = tf(s) if tf else (lambda a: a)
        opt = torch.optim.AdamW(s.net.parameters(), lr=lr, weight_decay=1e-4)
        sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps)
        g = torch.Generator(device=s.dev).manual_seed(seed)
        pick = None if pick is None else T(pick)
        for i in range(steps):
            j = torch.randint(len(x), (2048,), device=s.dev, generator=g) if pick is None else torch.multinomial(pick, 2048, True, generator=g)
            xb, yb = x[j], tf(y[j])
            if hasattr(s, "mask"): xb = s.mask(xb)
            a, b = tf(s.raw(xb)), tf(s.raw(xb))
            n = yb.shape[1] ** .5
            es = ((a - yb).norm(dim=1) + (b - yb).norm(dim=1) - (a - b).norm(dim=1)).mean() / n
            cr = ((a - yb).abs() + (b - yb).abs() - (a - b).abs()).mean()
            opt.zero_grad(); (es + cr + s.extra(xb, yb, i, steps)).backward(); opt.step(); sch.step()
        assert torch.isfinite(es), "training diverged"

    def extra(s, xb, yb, i, steps): return 0.                # sl.03 v3 covloss adds its cover loss here

    def raw(s, x): return s.net(s.t.cat([x, s.t.randn(len(x), 32, device=s.dev)], 1))

    def draw(s, X, m=100):
        """(n, m, D); X (n, F), or (n, m, F) when the input differs per member"""
        X = np.asarray(X, "f4"); X = np.repeat(X[:, None], m, 1) if X.ndim == 2 else X
        out = []
        with s.t.no_grad():
            for x in np.array_split(X.reshape(-1, X.shape[-1]), max(1, len(X) * m // 50000)):
                x = (s.t.as_tensor(x, device=s.dev) - s.xm) / s.xs
                if hasattr(s, "mask"): x = s.mask(x, False)
                out.append((s.raw(x) * s.ys + s.ym).cpu().numpy())
        return np.concatenate(out).reshape(len(X), m, -1)


class Ridge:
    """linear mean per latitude zone + residuals drawn from the same zone."""
    def __init__(s, X, Y, lat, lam=1.0, seed=0):
        s.m, s.s = X.mean(0), X.std(0) + 1e-6; s.f = {}; s.rng = np.random.default_rng(seed)
        A = np.c_[(X - s.m) / s.s, np.ones(len(X))].astype("f8"); z = zone(lat)
        for k in range(5):
            i = np.where(z == k)[0]
            if len(i) < 50: i = np.arange(len(X))
            a, y = A[i], Y[i].astype("f8")
            B = np.linalg.solve(a.T @ a + lam * np.eye(a.shape[1]), a.T @ y)
            s.f[k] = (B, (y - a @ B).astype("f4"))

    def draw(s, X, lat, m=100):
        A = np.c_[(X - s.m) / s.s, np.ones(len(X))]; out = None
        for k in range(5):
            i = np.where(zone(lat) == k)[0]
            if not len(i): continue
            B, r = s.f[k]; e = (A[i] @ B)[:, None] + r[s.rng.integers(len(r), size=(len(i), m))]
            if out is None: out = np.empty((len(X), m, e.shape[-1]), "f4")
            out[i] = e
        return out


# ---------- scores ----------
def crps(e, y):
    """(n, m, ...) and (n, ...) -> (n, ...)"""
    n, m = e.shape[:2]
    return np.concatenate([EG.crps(a.reshape(len(a), m, -1), b.reshape(len(b), -1))
                           for a, b in zip(np.array_split(e, max(1, n // 500)), np.array_split(y, max(1, n // 500)))]).reshape(y.shape)


def gain(new, ref, st, nb=500):
    """% improvement of the mean score, with a 95 % interval from resampled stations; negative numbers = worse"""
    u, g = np.unique(st, return_inverse=True)
    A, B = np.bincount(g, new), np.bincount(g, ref)
    r = np.random.default_rng(1).integers(len(u), size=(nb, len(u)))
    q = 100 * (1 - A[r].sum(1) / B[r].sum(1))
    return [round(float(v), 2) for v in (100 * (1 - A.sum() / B.sum()), *np.percentile(q, [2.5, 97.5]))]


def screen_cells(sc):
    """gains (% better) in the screen dict -> ({name: [% worse, lo, hi]}, the same dict with each gain as {gain, lo, hi})"""
    cells = {}
    def walk(d, path):
        if isinstance(d, dict): return {k: walk(v, path + [str(k)]) for k, v in d.items()}
        if isinstance(d, (list, tuple)) and len(d) == 3 and all(isinstance(v, (float, np.floating)) for v in d):
            m, lo, hi = map(float, d); cells[" ".join(p for p in path if p not in ("cells", "gains"))] = [-m, -hi, -lo]
            return dict(gain=m, lo=lo, hi=hi)
        return d
    return cells, walk(sc, [])


def ladder(sid, out, screen, long):
    """screen() -> ({variant: {'score': x, ...}}, extra); long(best variants) -> (passed, detail)"""
    t0 = time.time(); sc, extra = screen()
    print(json.dumps(sc, indent=1, default=float), flush=True)
    order = sorted(sc, key=lambda v: -sc[v]["score"]); best = sc[order[0]]["score"]
    res = dict(id=sid, smoke=SMOKE, screen=sc, screen_extra=extra, best=order[0], best_score=best, long=None)
    if SCREEN_ONLY:
        ok = [v for v in order if sc[v]["score"] >= .5 and sc[v].get("not_behind", True) and sc[v].get("cover_ok", True)]
        res["cells"], res["screen"] = screen_cells(sc); res["screen_only"] = True
        res["verdict"] = f"PASS (screen: {', '.join(ok)})" if ok else f"FAIL (screen: best {order[0]} {best:.2f}, needs .5 and the rule's side conditions)"
    elif best >= .5 or SMOKE:
        print(f"{sid} screen best {order[0]} {best:.2f} >= .5: long test starts", flush=True)
        ok, res["long"] = long(order[:2]); res["verdict"] = "PASS" if ok else "FAIL"
        print(json.dumps(res["long"], indent=1, default=float))
    else: res["verdict"] = "STOP"
    res["minutes"] = round((time.time() - t0) / 60, 1)
    with open(out + ".json.tmp", "w") as f: json.dump(res, f, indent=1, default=float)
    os.replace(out + ".json.tmp", out + ".json")
    print(f"{sid} verdict: {res['verdict']}{' (smoke, means nothing)' if SMOKE else ''} best {order[0]} score {best:.2f}, "
          f"{'long test ' + json.dumps(res['long'], default=float)[:400] if res['long'] else 'no long test (< .5)'}")


# ---------- sl.01 round 2 (--kinds) ----------
def zone_mean(zt, lat):
    """mean tropopause height per latitude zone (5,), the overall mean where a zone has no row"""
    z = zone(lat); return np.array([zt[z == k].mean() if (z == k).any() else zt.mean() for k in range(5)])


def near_axis(zt, zr, half=6000.):
    """(n, 44) heights of the axis nodes H: the node at zr sits at the tropopause zt, the shift fades to 0 within `half` (or at 18 km)"""
    up, dn = np.minimum(half, 18000 - zr), np.minimum(half, zr - 10); d = np.clip(zt - zr, -.7 * dn, .7 * up)
    a = H[None] - zr[:, None]; w = np.where(a >= 0, 1 - a / up[:, None], 1 + a / dn[:, None])
    return H[None] + d[:, None] * np.clip(w, 0, 1)


def belt_axis(zt, zr):
    """(n, 44) heights of the axis nodes H: the column below / above the tropopause stretched so that it sits at zr"""
    zt = np.clip(zt, 5000, 17000)[:, None]; zr = zr[:, None]
    return np.where(H <= zr, 10 + (H - 10) * (zt - 10) / (zr - 10), zt + (H - zr) * (18000 - zt) / (18000 - zr))


def on_axis(Y, Z): return np.stack([[np.interp(Z[i], H, Y[i, v]) for v in range(3)] for i in range(len(Y))]).astype("f4")
def off_axis(W, Z): return np.stack([[np.interp(H, Z[i], W[i, v]) for v in range(3)] for i in range(len(W))]).astype("f4")


def two_axes(a, b, zt, width=2000.):
    """a, b (n, m, 3, 44) fixed-height and tropopause-axis members, zt (n, m) -> a moved toward b's value of the same rank, weight
    exp(-((z - median zt) / width)^2); the members keep a's order"""
    w = np.exp(-((H[None] - np.median(zt, 1)[:, None]) / width) ** 2)[:, None, None].astype("f4")
    r = a.argsort(1).argsort(1); return (1 - w) * a + w * np.take_along_axis(np.sort(b, 1), r, 1)


# ---------- sl.01 ----------
def trop(T, kind):
    """tropopause height (m), 5-17 km"""
    z = np.arange(5000, 18001, 500.); t = T[:, np.searchsorted(H, z)]
    if kind == "cold": i = t[:, :25].argmin(1)
    else:                                        # WMO: lapse < 2 K/km, and on average over the next 2 km
        ok = np.stack([np.all([t[:, i] - t[:, min(i + k, 26)] <= 2e-3 * (z[min(i + k, 26)] - z[i]) + 1e-6 for k in (1, 2, 3, 4)], 0) for i in range(25)], 1)
        i = np.where(ok.any(1), ok.argmax(1), 24)
    return z[i]


ZB, ZA = np.linspace(0, 1, 30), np.linspace(0, 1, 16)[1:]
def warp(Y, zt):
    """fixed heights -> axis where the tropopause sits at a fixed place (n, 3, 45)"""
    g = np.concatenate([10 + ZB[None] * (zt[:, None] - 10), zt[:, None] + ZA[None] * (18000 - zt[:, None])], 1)
    return np.stack([[np.interp(g[i], H, Y[i, v]) for v in range(3)] for i in range(len(Y))]).astype("f4")


def unwarp(W, zt):
    zt = np.clip(zt, 5000, 17000)
    x = np.where(H <= zt[:, None], (H - 10) / (zt[:, None] - 10), 1 + (H - zt[:, None]) / (18000 - zt[:, None]))
    zz = np.concatenate([ZB, 1 + ZA])
    return np.stack([[np.interp(x[i], zz, W[i, v]) for v in range(3)] for i in range(len(W))]).astype("f4")


def sl01(out):
    k = lev(8000, 18000)
    def run(names, long, seeds):
        tr, te = split(long); res = {}
        cap = 20000 if SMOKE else 10 ** 9
        tr = take(tr, RNG.permutation(len(tr["X"]))[:cap]); te = take(te, slice(0, 100 if SMOKE else 1500))
        for model in sorted({n.split("_")[0] for n in names}):
            for seed in seeds:
                def fit(Y):
                    if model == "lin": return Ridge(tr["X"], Y, tr["lat"], seed=seed).draw(te["X"], te["lat"])
                    return Net(tr["X"], Y, LONG if long else STEPS, seed).draw(te["X"])
                n, y = len(te["X"]), te["Y"]
                ref = crps(fit(tr["Y"].reshape(len(tr["Y"]), -1)).reshape(n, 100, 3, 44), y)
                for ax in ("wmo", "cold"):
                    nm = f"{model}_{ax}"
                    if nm not in names: continue
                    zt = trop(tr["Y"][:, 2], ax)
                    e = fit(np.c_[zt, warp(tr["Y"], zt).reshape(len(zt), -1)]).reshape(n * 100, -1)
                    c = crps(unwarp(e[:, 1:].reshape(-1, 3, 45), e[:, 0]).reshape(n, 100, 3, 44), y)
                    r = {v: gain(c[:, i][:, k].mean(1), ref[:, i][:, k].mean(1), te["st"]) for i, v in enumerate("uvT")}
                    res.setdefault(nm, []).append(r); print(nm, seed, r, flush=True)
                for ax in ("nearpause", "twoaxes", "belts"):                    # round 2
                    nm = f"{model}_{ax}"
                    if nm not in names: continue
                    zt = trop(tr["Y"][:, 2], "wmo").astype(float); zm = zone_mean(zt, tr["lat"]); zr = zm[zone(tr["lat"])]; zq = np.repeat(zm[zone(te["lat"])], 100)
                    if ax == "twoaxes":
                        a = fit(tr["Y"].reshape(len(zt), -1)).reshape(n, 100, 3, 44); e = fit(np.c_[zt, warp(tr["Y"], zt).reshape(len(zt), -1)]).reshape(n * 100, -1)
                        p = two_axes(a, unwarp(e[:, 1:].reshape(-1, 3, 45), e[:, 0]).reshape(n, 100, 3, 44), e[:, 0].reshape(n, 100))
                    else:
                        axis = near_axis if ax == "nearpause" else belt_axis
                        e = fit(np.c_[zt, on_axis(tr["Y"], axis(zt, zr)).reshape(len(zt), -1)]).reshape(n * 100, -1)
                        p = off_axis(e[:, 1:].reshape(-1, 3, 44), axis(e[:, 0].astype(float), zq)).reshape(n, 100, 3, 44)
                    c = crps(p, y); r = {v: gain(c[:, i][:, k].mean(1), ref[:, i][:, k].mean(1), te["st"]) for i, v in enumerate("uvT")}
                    res.setdefault(nm, []).append(r); print(nm, seed, r, flush=True)
        return res
    def screen():
        r = run([f"{m}_{q}" for m in ("lin", "net") for q in KINDS] if KINDS else ["lin_wmo", "lin_cold", "net_wmo", "net_cold"], False, [0])
        return {n: dict(score=max(v[0]["T"][0], v[0]["u"][0]) / 2, gains=v[0]) for n, v in r.items()}, None
    def long(best):
        r = run(best, True, [0, 1])
        ok = {n: any(np.mean([s[v][0] for s in q]) >= 2 and all(s[v][1] > 0 for s in q) for v in "Tu") for n, q in r.items()}
        return any(ok.values()), dict(passed=ok, gains=r)
    ladder("sl.01", out, screen, long)


# ---------- sl.02 ----------
LO, HI = lev(1000, 5000), lev(12000, 18000)
def lowhigh(e):
    """correlation of T 1-5 km with T 12-18 km; e (..., 3, 44) anomalies"""
    return float(np.corrcoef(e[..., 2, LO].mean(-1).ravel(), e[..., 2, HI].mean(-1).ravel())[0, 1])


def sl02(out):
    TK = bool(KINDS) and "tk" in KINDS                       # sl.02 v2 (opt-in --kinds=tk): patterns from the T layers only, u and v left to stage 2
    def patterns(tr, t=False):
        r = Ridge(tr["X"], tr["Y"].reshape(len(tr["Y"]), -1), tr["lat"])
        R = np.concatenate([v[1] for v in r.f.values()]); sd = R.std(0); R = R[RNG.permutation(len(R))[:40000]] / sd
        if not t: return np.linalg.svd(R, full_matrices=False)[2], sd
        V = np.zeros((44, 132)); V[:, 88:] = np.linalg.svd(R[:, 88:], full_matrices=False)[2]; return V, sd
    def screen():
        tr, _ = split(False); V, sd = patterns(tr, TK); pre = "two_tk" if TK else "two_k"
        q = np.load("data/kit/rebuild/b5_truth.npz"); Y = np.stack([q[v] for v in EG.VARS], 1)
        share = {}
        for a in "a" if SMOKE else "abc":
            z = np.load(f"data/kit/rebuild/b5_lr4nf4k_msw3{a}.npz")
            E = np.stack([z[v] for v in EG.VARS], 2).astype("f4"); m = E.mean(1)
            g = np.isfinite(Y).all((1, 2)) & np.isfinite(m).all((1, 2))
            f = lambda x: np.cov((x.reshape(-1, 132) / sd).T.astype("f8"))
            Cm, Cb = f((E - m[:, None])[g]), f((Y - m)[g])
            w = np.zeros((2, 132)); w[0, 88 + LO] = sd[88 + LO]; w[1, 88 + HI] = sd[88 + HI]
            def co(C): c = w @ C @ w.T; return c[0, 1] / np.sqrt(c[0, 0] * c[1, 1])
            c0, c1 = co(Cm), co(Cb)
            for k in (3, 5, 10, 20):
                if TK and k > 10: continue
                P = V[:k].T @ V[:k]; Q = np.eye(132) - P
                share.setdefault(k, []).append((co(P @ Cb @ P + Q @ Cm @ Q) - c0) / (c1 - c0))
            print("members", round(c0, 3), "balloons", round(c1, 3), flush=True)
        s = {f"{pre}{k}": dict(score=float(np.mean(v)) / .7 if k <= 10 else 0., share=float(np.mean(v))) for k, v in share.items()}
        return s, dict(corr_members=c0, corr_balloons=c1)
    def long(best):
        tr, te = split(True); n = len(te["X"]); Yt = tr["Y"].reshape(len(tr["Y"]), -1); V, sd = patterns(tr, TK); mu = Yt.mean(0)
        S = ((Yt - mu) / sd).astype("f4"); res, z = {}, zone(te["lat"])
        def judge(e):
            m = e.mean(1); return crps(e, te["Y"]).mean((1, 2)) , [(lowhigh((e - m[:, None])[z == k]), lowhigh((te["Y"] - m)[z == k])) for k in range(5) if (z == k).sum() > 20]
        for seed in (0, 1):
            b, cb = judge(Net(tr["X"], S, LONG, seed).draw(te["X"]).reshape(n, 100, 3, 44) * sd.reshape(3, 44) + mu.reshape(3, 44))
            res.setdefault("one", []).append(dict(corr=cb))
            for nm in best:
                k = int(nm.split("k")[-1]); a = S @ V[:k].T
                n1, n2 = Net(tr["X"], a, LONG // 2, seed), Net(np.c_[tr["X"], a], S - a @ V[:k], LONG // 2, seed)
                d = n1.draw(te["X"]); e = n2.draw(np.concatenate([np.repeat(te["X"][:, None], 100, 1), d], -1)) + d @ V[:k]
                c, co = judge((e * sd + mu).reshape(n, 100, 3, 44))
                res.setdefault(nm, []).append(dict(corr=co, crps=gain(c / 1., b / 1., te["st"]), near=int(sum(abs(p - q) <= .05 for p, q in co)), zones=len(co)))
                print(nm, seed, res[nm][-1], flush=True)
        ok = {nm: all(r["near"] >= r["zones"] - 1 and r["crps"][0] >= -.5 for r in res[nm]) for nm in best}
        return any(ok.values()), dict(passed=ok, detail=res)
    ladder("sl.02", out, screen, long)


# ---------- sl.03 ----------
def widen_halves(e, y, st, bands, per_band, grid=np.arange(.8, 2.01, .02)):
    """members (n, m, 3, 44) widened about their mean; the factor (one, or one per band) brings the 90 % cover of u, v, T at 5-12 km
    nearest .90 on one half of the stations and is used on the other half, both ways -> (members, factors)"""
    ids = np.unique(st); a = np.isin(st, np.random.default_rng(7).permutation(ids)[:len(ids) // 2]); m = e.mean(1, keepdims=True); d = e - m; out = e.copy(); fs = {}
    lo, hi = np.percentile(d, [5, 95], 1); r = y - m[:, 0]
    groups = {b: (k, k) for b, k in bands.items()} if per_band else {"all": (np.concatenate(list(bands.values())), np.arange(44))}
    for tag, fit, use in (("half 1", a, ~a), ("half 2", ~a, a)):
        for b, (kf, ku) in groups.items():
            cov = [np.mean((r[fit][:, :, kf] >= g * lo[fit][:, :, kf]) & (r[fit][:, :, kf] <= g * hi[fit][:, :, kf])) for g in grid]
            g = float(grid[int(np.argmin(np.abs(np.array(cov) - .90)))]); fs[f"{tag} {b}"] = round(g, 2)
            q = np.ix_(np.where(use)[0], np.arange(e.shape[1]), np.arange(3), ku); out[q] = (m + g * d)[q]
    return out, fs


def sl03(out):
    low, bands = np.where(H <= 3000)[0], {"5-8": lev(5000, 7900), "8-12": lev(8000, 12000)}
    def masked(X, Y, steps, seed, F, covloss=False):
        """one net for any part of the profile: input = features + shown values + mask, random part shown in training"""
        class M(Net):
            def mask(s, x, train=True):
                p = x[:, F:]
                if train:
                    u = s.t.rand(len(x), 1, device=s.dev); top = s.t.rand(len(x), 1, device=s.dev) * 44
                    i = s.t.arange(44, device=s.dev)[None]
                    k = s.t.where(u < .6, i < top, s.t.where(u < .8, s.t.rand(len(x), 44, device=s.dev) < .2, i < 0))
                    k = s.t.where(s.t.rand(len(x), 1, device=s.dev) < .3, i <= int(low[-1]), k)
                else: k = (s.t.arange(44, device=s.dev) <= int(low[-1]))[None].expand(len(x), 44)
                k = k.repeat(1, 3).float()
                return s.t.cat([x[:, :F], p * k, k], 1)
            def extra(s, xb, yb, i, steps):
                """covloss: soft 90 % cover of 20 members per hidden column, squared distance from .90, last tenth of the steps"""
                if not covloss or i < steps - steps // 10: return 0.
                x, y = xb[:512], yb[:512]; e = s.raw(x.repeat_interleave(20, 0)).reshape(len(x), 20, -1)
                q = s.t.quantile(e, s.t.tensor([.05, .95], device=s.dev), dim=1); h = 1 - x[:, -132:]
                c = s.t.sigmoid((y - q[0]) / .05) * s.t.sigmoid((q[1] - y) / .05)
                return 10 * (((c * h).sum(0) / h.sum(0).clamp(min=1) - .90) ** 2).mean()
        n = M.__new__(M); X2 = np.c_[X, Y]
        # the first layer must fit the extra mask columns: build with a zero block, dropped again by mask()
        import torch
        real = torch.nn.Linear
        class L(real):
            def __init__(s, a, b): super().__init__(a + (132 if a == X2.shape[1] + 32 else 0), b)
        torch.nn.Linear = L
        try: n.__init__(X2, Y, steps, seed)
        finally: torch.nn.Linear = real
        return n
    def run(names, long, seeds):
        tr, te = split(long); n = len(te["X"]); st = LONG if long else STEPS; y = te["Y"]
        Y, L = tr["Y"].reshape(len(tr["Y"]), -1), tr["Y"][:, :, low].reshape(len(tr["Y"]), -1)
        XL, TL = np.c_[tr["X"], L], np.c_[te["X"], y[:, :, low].reshape(n, -1)]; res = {}
        sh = lambda e: e.reshape(n, 100, 3, 44)
        for seed in seeds:
            clim = [crps(sh(Ridge(tr["X"], Y, tr["lat"], seed=seed).draw(te["X"], te["lat"])), y), crps(sh(Net(tr["X"], Y, st, seed).draw(te["X"])), y)]
            ens = {"linear": sh(Ridge(XL, Y, tr["lat"], seed=seed).draw(TL, te["lat"]))}
            if "net_fixed" in names: ens["net_fixed"] = sh(Net(XL, Y, st, seed).draw(TL))
            if "net_masks" in names: ens["net_masks"] = sh(masked(tr["X"], Y, st, seed, tr["X"].shape[1]).draw(np.c_[te["X"], y.reshape(n, -1)]))
            if "net_covloss" in names or any(q.startswith("scale") for q in names):                 # v3 (--kinds)
                net = masked(tr["X"], Y, st, seed, tr["X"].shape[1], covloss="net_covloss" in names); e = sh(net.draw(np.c_[te["X"], y.reshape(n, -1)]))
                f = None
                if "net_covloss" in names: ens["net_covloss"] = e
                else:
                    ens["net_masks"] = e; f = {q: widen_halves(e, y, te["st"], bands, q == "scale_band") for q in names}
                    ens.update({q: v[0] for q, v in f.items()}); f = {q: v[1] for q, v in f.items()}; print("widening factors", f, flush=True)
                net.t.save(dict(net=net.net.state_dict(), xm=net.xm, xs=net.xs, ym=net.ym, ys=net.ys, F=tr["X"].shape[1], factors=f, fit_to=int(tr["year"].max()), seed=seed), out + ".pt")
            cl = crps(ens["linear"], y)
            for nm, e in ens.items():
                c, d = crps(e, y), {}
                lo, hi = np.percentile(e, [5, 95], 1); cov = (y >= lo) & (y <= hi)
                for b, k in bands.items():
                    for i, v in enumerate("uvT"):
                        ref = min(clim, key=lambda q: q[:, i][:, k].mean())
                        d[f"{v} {b}"] = dict(vs_clim=gain(c[:, i][:, k].mean(1), ref[:, i][:, k].mean(1), te["st"]),
                                             vs_linear=gain(c[:, i][:, k].mean(1), cl[:, i][:, k].mean(1), te["st"]), cover90=float(cov[:, i][:, k].mean()))
                g = float(np.mean([q["vs_clim"][0] for q in d.values()]))
                r = dict(score=g / 15 if nm != "linear" else 0., mean_gain=g, not_behind=all(q["vs_linear"][0] >= 0 for q in d.values()), cover_ok=all(.86 <= q["cover90"] <= .94 for q in d.values()), cells=d)
                res.setdefault(nm, []).append(r); print(nm, seed, round(g, 2), r["not_behind"], r["cover_ok"], flush=True)
        return res
    def long(best):
        r = run(best, True, [0, 1]); ok = {n: all(q["mean_gain"] >= 15 and q["not_behind"] and q["cover_ok"] for q in r[n]) for n in r}
        return any(ok[n] for n in ok if n != "linear"), dict(passed=ok, detail=r)
    ladder("sl.03", out, lambda: ({n: v[0] for n, v in run(sum([dict(scale=["scale_one", "scale_band"], covloss=["net_covloss"])[q] for q in KINDS], []) if KINDS else ["net_fixed", "net_masks"], False, [0]).items()}, None), long)


# ---------- sl.04, sl.05: station series ----------
BANDS = [lev(10, 1000), lev(1500, 5000), lev(5500, 11000), lev(11500, 18000)]
def bmean(Y): return np.stack([Y[..., v, b].mean(-1) for v in range(3) for b in BANDS], -1)


def series(nst, y0, ymax, bands_only):
    """[(lat, lon, step index of 12 h, year, values, seasonal terms)] of up to nst stations; only years y0..ymax are kept"""
    from tempest.geo.holdout import locked_mask
    files = sorted(glob.glob("data/igra_heights/*.npz")); files = [files[i] for i in np.random.default_rng(5).permutation(len(files))[:nst]]
    def one(f):
        t, lat, lon, _, p = EG.load_station(f)
        k = (t.year >= y0) & (t.year <= ymax)
        if k.sum() < 300: return None
        t, lat, lon = t[k], lat[k], lon[k]
        if locked_mask(lat[-1:], lon[-1:]).any(): return None
        Y = np.stack([p[v][k] for v in EG.VARS], 1).astype("f4")
        h = t.hour.values + t.minute.values / 60; s = np.round((t - pd.Timestamp("1990-01-01")) / pd.Timedelta("12h")).astype(int)
        g = np.isfinite(Y).all((1, 2)) & (np.abs((h + 6) % 12 - 6) <= 1.5)
        _, u = np.unique(s[g], return_index=True); i = np.where(g)[0][u]
        if len(i) < 300: return None
        w = 2 * np.pi * t.dayofyear.values[i] / 365.25; o = (s[i] % 2) - .5
        A = np.stack([np.ones(len(i)), np.sin(w), np.cos(w), np.sin(2 * w), np.cos(2 * w), o, o * np.sin(w), o * np.cos(w)], 1)
        Y = Y[i]; return float(np.median(lat)), float(np.median(lon)), s[i], t.year.values[i], (bmean(Y) if bands_only else Y.reshape(len(i), -1)), A
    with ThreadPoolExecutor(6) as ex: r = [x for x in ex.map(one, files) if x]
    print(len(r), "stations", flush=True); return r


def anomalies(S, fit_to, nfit, ntest):
    """remove each station's own seasonal cycle (fitted <= fit_to)"""
    out = []
    for lat, lon, s, yr, Y, A in S:
        f = yr <= fit_to
        if f.sum() < nfit or (~f).sum() < ntest: continue
        B = np.linalg.lstsq(A[f], Y[f], rcond=None)[0]; out.append(dict(lat=lat, lon=lon, s=s, fit=f, C=(A @ B).astype("f4"), Z=(Y - A @ B).astype("f4")))
    return out


def lagpairs(s, h):
    j = np.searchsorted(s, s + h); ok = j < len(s); ok[ok] = s[j[ok]] == s[ok] + h
    return np.where(ok)[0], j[ok]


def season(s):
    """0 DJF, 1 MAM, 2 JJA, 3 SON from the 12 h step index counted from 1990-01-01"""
    return (((np.asarray(s) / 2) % 365.25 + 31) // 91.3125).astype(int) % 4


def runs(x, s, q):
    """mean length of spells above q; a gap in the record ends a spell"""
    a = x > q; new = a & ~np.r_[False, a[:-1] & (np.diff(s) == 1)]
    return a.sum() / max(new.sum(), 1)


class Slow:
    """slow process for the leading joint patterns: 'ar1' and 'mix' (two memories) per pattern, 'var1' matrix"""
    K, LM = 30, 20
    def __init__(s, D, kind):
        from scipy.optimize import curve_fit
        Z = np.concatenate([d["Z"][d["fit"]] for d in D]); s.sd = Z.std(0); s.kind = kind
        s.V = np.linalg.svd(Z[RNG.permutation(len(Z))[:30000]] / s.sd, full_matrices=False)[2][:s.K]
        P = [(d["Z"][d["fit"]] / s.sd @ s.V.T, d["s"][d["fit"]]) for d in D]
        X = np.concatenate([p for p, _ in P]).astype("f8"); s.C0 = X.T @ X / len(X); s.v = np.diag(s.C0)
        s.rs = (Z / s.sd - X @ s.V).std(0) * s.sd
        C = np.zeros((s.LM + 1, s.K, s.K)); n = np.zeros(s.LM + 1)
        for p, t in P:
            for h in range(1, s.LM + 1):
                i, j = lagpairs(t, h); C[h] += p[i].T.astype("f8") @ p[j]; n[h] += len(i)
        C[1:] /= np.maximum(n[1:], 1)[:, None, None]; r = np.stack([np.diag(C[h]) / s.v for h in range(1, s.LM + 1)])
        if kind == "ar1": s.w, s.a, s.b = np.ones(s.K), np.clip(r[0], 0, .99), np.zeros(s.K)
        elif kind == "mix":
            h = np.arange(1, s.LM + 1); f = lambda h, w, a, b: w * a ** h + (1 - w) * b ** h
            s.w, s.a, s.b = np.array([curve_fit(f, h, r[:, k], [.7, .6, .9], bounds=([0, 0, 0], [1, .97, .999]))[0] for k in range(s.K)]).T
        elif kind == "var1":
            s.A = np.linalg.solve(s.C0, C[1]).T; rad = np.abs(np.linalg.eigvals(s.A)).max()
            s.A *= min(1, .995 / rad)
            e, U = np.linalg.eigh(s.C0 - s.A @ s.C0 @ s.A.T); s.Q = U * np.sqrt(np.clip(e, 0, None))
        elif kind == "vmix":                 # sl.04 v2: var1 matrix + a slow memory per pattern (two decay times, matrix form)
            h = np.arange(1, s.LM + 1); f = lambda h, w, a, b: w * a ** h + (1 - w) * b ** h
            p = np.array([curve_fit(f, h, r[:, k], [.7, .6, .9], bounds=([0, 0, 0], [1, .97, .999]))[0] for k in range(s.K)])
            hi = p[:, 1] < p[:, 2]; s.rho = np.where(hi, p[:, 2], p[:, 1]); s.sv = np.clip(np.where(hi, 1 - p[:, 0], p[:, 0]), 0, .6) * s.v
            s.C0f = s.C0 - np.diag(s.sv); s.A = np.linalg.solve(s.C0f, C[1] - np.diag(s.sv * s.rho)).T
            s.A *= min(1, .995 / np.abs(np.linalg.eigvals(s.A)).max())
            e, U = np.linalg.eigh(s.C0f - s.A @ s.C0f @ s.A.T); s.Q = U * np.sqrt(np.clip(e, 0, None))
        elif kind == "var2":                 # sl.04 v2: VAR(2) by Yule-Walker on lags 1-2 (longer memory than var1)
            G1, G2, K = C[1].T, C[2].T, s.K; S = np.block([[s.C0, G1], [G1.T, s.C0]])
            A12 = np.linalg.solve(S, np.hstack([G1, G2]).T).T; s.F = np.zeros((2 * K, 2 * K)); s.F[:K] = A12; s.F[K:, :K] = np.eye(K)
            s.F[:K] *= min(1, .995 / np.abs(np.linalg.eigvals(s.F)).max()); s.S = S
            e, U = np.linalg.eigh((S - s.F @ S @ s.F.T)[:K, :K]); s.Q = U * np.sqrt(np.clip(e, 0, None))
        elif kind == "vmsea":                # sl.04 v3: vmix with its var1 matrix fit per season (slow memory per pattern kept whole-year)
            h = np.arange(1, s.LM + 1); f = lambda h, w, a, b: w * a ** h + (1 - w) * b ** h
            p = np.array([curve_fit(f, h, r[:, k], [.7, .6, .9], bounds=([0, 0, 0], [1, .97, .999]))[0] for k in range(s.K)])
            hi = p[:, 1] < p[:, 2]; s.rho = np.where(hi, p[:, 2], p[:, 1]); s.sv = np.clip(np.where(hi, 1 - p[:, 0], p[:, 0]), 0, .6) * s.v
            s.A, s.Q, s.C0s, s.ws = [], [], [], []
            for q in range(4):
                c0, c1, m, n1 = np.zeros((s.K, s.K)), np.zeros((s.K, s.K)), 0, 0
                for x, t in P:
                    k = season(t) == q; c0 += x[k].T.astype("f8") @ x[k]; m += k.sum()
                    i, j = lagpairs(t, 1); i, j = i[k[i]], j[k[i]]; c1 += x[i].T.astype("f8") @ x[j]; n1 += len(i)
                c0 = c0 / max(m, 1) - np.diag(s.sv); A = np.linalg.solve(c0, c1 / max(n1, 1) - np.diag(s.sv * s.rho)).T
                A *= min(1, .995 / np.abs(np.linalg.eigvals(A)).max())
                e, U = np.linalg.eigh(c0 - A @ c0 @ A.T); s.A.append(A); s.Q.append(U * np.sqrt(np.clip(e, 0, None))); s.C0s.append(c0); s.ws.append(m)
            s.ws = np.array(s.ws) / sum(s.ws)
        else:                                # "vsea", sl.04 v2: one var1 matrix per season (slow draw per season)
            s.A, s.Q, s.C0s, s.ws = [], [], [], []
            for q in range(4):
                c0, c1, m, n1 = np.zeros((s.K, s.K)), np.zeros((s.K, s.K)), 0, 0
                for x, t in P:
                    k = season(t) == q; c0 += x[k].T.astype("f8") @ x[k]; m += k.sum()
                    i, j = lagpairs(t, 1); i, j = i[k[i]], j[k[i]]; c1 += x[i].T.astype("f8") @ x[j]; n1 += len(i)
                c0 /= max(m, 1); A = np.linalg.solve(c0, c1 / max(n1, 1)).T; A *= min(1, .995 / np.abs(np.linalg.eigvals(A)).max())
                e, U = np.linalg.eigh(c0 - A @ c0 @ A.T); s.A.append(A); s.Q.append(U * np.sqrt(np.clip(e, 0, None))); s.C0s.append(c0); s.ws.append(m)
            s.ws = np.array(s.ws) / sum(s.ws)

    def lagcov(s, h):
        """cov(x_t, x_t+h)"""
        if s.kind == "var1": return s.C0 @ np.linalg.matrix_power(s.A, h).T
        if s.kind == "vmix": return s.C0f @ np.linalg.matrix_power(s.A, h).T + np.diag(s.sv * s.rho ** h)
        if s.kind == "var2": return (np.linalg.matrix_power(s.F, h) @ s.S)[:s.K, :s.K].T
        if s.kind == "vmsea": return sum(w * c @ np.linalg.matrix_power(A, h).T for w, c, A in zip(s.ws, s.C0s, s.A)) + np.diag(s.sv * s.rho ** h)
        if s.kind == "vsea": return sum(w * c @ np.linalg.matrix_power(A, h).T for w, c, A in zip(s.ws, s.C0s, s.A))
        return np.diag(s.v * (s.w * s.a ** h + (1 - s.w) * s.b ** h))

    def sim(s, n, rng, s0=0):
        e = rng.standard_normal((n + 60, 2, s.K)); x = np.zeros((n + 60, s.K))
        if s.kind == "var1":
            for t in range(1, n + 60): x[t] = s.A @ x[t - 1] + s.Q @ e[t, 0]
        elif s.kind == "vmix":
            f, p, q = np.zeros(s.K), np.zeros(s.K), np.sqrt(1 - s.rho ** 2)
            for t in range(1, n + 60): f = s.A @ f + s.Q @ e[t, 0]; p = s.rho * p + q * e[t, 1]; x[t] = f + np.sqrt(s.sv) * p
        elif s.kind == "var2":
            y = np.zeros(2 * s.K)
            for t in range(1, n + 60): y = s.F @ y; y[:s.K] += s.Q @ e[t, 0]; x[t] = y[:s.K]
        elif s.kind == "vmsea":
            z = season(s0 - 60 + np.arange(n + 60)); f, p, q = np.zeros(s.K), np.zeros(s.K), np.sqrt(1 - s.rho ** 2)
            for t in range(1, n + 60): f = s.A[z[t]] @ f + s.Q[z[t]] @ e[t, 0]; p = s.rho * p + q * e[t, 1]; x[t] = f + np.sqrt(s.sv) * p
        elif s.kind == "vsea":
            z = season(s0 - 60 + np.arange(n + 60))
            for t in range(1, n + 60): x[t] = s.A[z[t]] @ x[t - 1] + s.Q[z[t]] @ e[t, 0]
        else:
            p = e[0].copy(); a = np.stack([s.a, s.b]); q = np.sqrt(1 - a ** 2); W = np.sqrt(np.stack([s.w, 1 - s.w]) * s.v)
            for t in range(n + 60): p = a * p + q * e[t]; x[t] = (W * p).sum(0)
        return x[60:]


def sl04(out):
    LAGS, IZ = (1, 2, 4, 10), [int(np.argmin(abs(H - h))) for h in (500, 3000, 10000)]
    def run(names, long):
        fit_to, top = (Y2, Y3) if long else (Y1, Y2)
        D = anomalies(series(40 if SMOKE else 350 if long else 150, fit_to - 9, top, False), fit_to, 800, 200); res = {}
        print(len(D), "stations kept", flush=True)
        B = np.zeros((12, 132))
        for c, (v, b) in enumerate((v, b) for v in range(3) for b in BANDS): B[c, v * 44 + b] = 1 / len(b)
        for nm in names:
            kind, zoned = nm.split("_")[0], nm.endswith("zone")
            grp = [[d for d in D if zone(d["lat"]) in g] for g in (((0, 4), (1, 3), (2,)) if zoned else ((0, 1, 2, 3, 4),))]
            err, sp, W = np.zeros((4, 12)), {i: [0., 0.] for i in IZ}, 0
            obs, mod = np.zeros((4, 12)), np.zeros((4, 12))
            for G in [g for g in grp if len(g) >= 5]:
                M = Slow(G, kind); rng = np.random.default_rng(3); T = [(d["Z"][~d["fit"]], d["s"][~d["fit"]], d["C"][~d["fit"]]) for d in G]
                x = [(z @ B.T, s) for z, s, _ in T]; var = np.concatenate([a for a, _ in x]).var(0); L = (B * M.sd) @ M.V.T
                for li, h in enumerate(LAGS):
                    c, n = np.zeros(12), 0
                    for a, s in x: i, j = lagpairs(s, h); c += (a[i] * a[j]).sum(0); n += len(i)
                    obs[li] += len(G) * c / max(n, 1) / var
                    mod[li] += len(G) * np.einsum("ci,ij,cj->c", L, M.lagcov(h), L) / np.concatenate([a[d["fit"]] for a, d in ((d["Z"] @ B.T, d) for d in G)]).var(0)
                W += len(G)
                for z, s, C in T:
                    if len(s) < 200: continue
                    t = s - s[0]
                    for rep in range(1 if SMOKE else 3):
                        p = M.sim(t[-1] + 1, rng, s0=s[0])[t]
                        for i in IZ:
                            f = lambda k: C[:, k] + (p @ M.V[:, k]) * M.sd[k] + rng.standard_normal(len(t)) * M.rs[k]
                            a, b = np.hypot(z[:, i] + C[:, i], z[:, i + 44] + C[:, i + 44]), np.hypot(f(i), f(i + 44))
                            sp[i][0] += runs(b, s, np.quantile(b, .8)); sp[i][1] += runs(a, s, np.quantile(a, .8))
            err = np.abs(obs - mod) / W; near = float((err <= .05).mean()); ratio = {f"{int(H[i])} m": v[0] / max(v[1], 1e-9) for i, v in sp.items()}
            good = sum(abs(r - 1) <= .1 for r in ratio.values())
            res[nm] = dict(score=min(near / .9, 1.5) * (.5 + .5 * good / 3), near=near, spell_ratio=ratio, spells_ok=good, worst=float(err.max()), err=err.round(3).tolist())
            print(nm, round(near, 2), ratio, flush=True)
        return res
    names = [f"{k}{z}" for k in (KINDS or ("ar1", "mix", "var1")) for z in ("", "_zone")]
    def long(best): r = run(best, True); ok = {n: q["near"] >= .9 and q["spells_ok"] == 3 for n, q in r.items()}; return any(ok.values()), dict(passed=ok, detail=r)
    ladder("sl.04", out, lambda: (run(names, False), None), long)


def sl05(out):
    from scipy.optimize import least_squares
    E = np.array([100, 250, 500, 750, 1000, 1500, 2000])
    # every form is a valid correlation on the sphere (chordal distance, products of valid forms)
    F = {"exp": lambda d, p: p[0] * np.exp(-(d / p[1]) ** p[2]),
         "sinc": lambda d, p: p[0] * np.exp(-(d / p[1]) ** p[2]) * np.sinc(d / (p[3] * np.pi)),
         "two": lambda d, p: p[0] * (p[3] * np.exp(-(d / p[1]) ** p[2]) + (1 - p[3]) * np.exp(-(d / (6 * p[1])) ** p[2]))}
    P0 = {"exp": ([.95, .8, 1.3], [.3, .05, .5], [1, 20, 2]), "sinc": ([.95, 1.2, 1.3, .8], [.3, .05, .5, .15], [1, 20, 2, 20]),
          "two": ([.95, .5, 1.3, .7], [.3, .05, .5, 0], [1, 20, 2, 1])}                    # distances in 1000 km
    # sl.05 v2 (opt-in --kinds=aexp,asinc): direction of the pair, north-south and east-west lengths apart (aspect p[-1], area kept);
    # a stretched distance is not proven valid on the sphere: a check of the idea, not a served form
    ad = lambda q, a: np.sqrt(q[:, 4] ** 2 * a + q[:, 5] ** 2 / a)
    F.update(aexp=lambda q, p: F["exp"](ad(q, p[3]), p), asinc=lambda q, p: F["sinc"](ad(q, p[4]), p))
    P0.update(aexp=([.95, .8, 1.3, 1], [.3, .05, .5, .25], [1, 20, 2, 4]), asinc=([.95, 1.2, 1.3, .8, 1], [.3, .05, .5, .15, .25], [1, 20, 2, 20, 4]))
    X1 = lambda form, q: np.c_[q[:, :4], q[:, -2:]] if form in ("aexp", "asinc") else q[:, 1]
    def run(names, long):
        fit_to, top = (Y2, Y3) if long else (Y1, Y2)
        S = series(120 if SMOKE else 986 if long else 600, fit_to - 7, top, True); D = anomalies(S, fit_to, 300, 100)
        s0 = min(d["s"][0] for d in D); n = max(d["s"][-1] for d in D) - s0 + 1
        def pairs(idx, fit, sea=None):
            X = np.full((len(idx), n, 12), np.nan, "f4")
            for a, i in enumerate(idx): d = D[i]; k = d["fit"] == fit; X[a, d["s"][k] - s0] = d["Z"][k]
            if sea is not None: X[:, season(s0 + np.arange(n)) != sea] = np.nan      # sl.05 v3: pair correlations from one season only
            la, lo = (np.radians([D[i][c] for i in idx]) for c in ("lat", "lon"))
            xyz = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], 1)
            ch = np.linalg.norm(xyz[:, None] - xyz[None], axis=-1); gc = 2 * 6371 * np.arcsin(np.clip(ch / 2, 0, 1)); R = []
            for i in range(len(idx)):
                j = np.where((gc[i] >= 100) & (gc[i] <= 2000) & (np.arange(len(idx)) > i))[0]
                if not len(j): continue
                a, b = X[i][None], X[j]; m = np.isfinite(a[..., 0]) & np.isfinite(b[..., 0]); w = m.sum(1); g = w >= (30 if SMOKE else 100)
                if not g.any(): continue
                a, b = np.where(m[..., None], a, 0)[g], np.where(m[..., None], b, 0)[g]
                r = (a * b).sum(1) / np.sqrt((a ** 2).sum(1) * (b ** 2).sum(1))
                ns = np.abs(la[i] - la[j[g]]) * 6.371; R.append(np.c_[gc[i, j[g]], ch[i, j[g]] * 6.371, np.full(g.sum(), np.degrees((la[i])) * .5) + np.degrees(la[j[g]]) * .5, r, ns, np.sqrt(np.clip((ch[i, j[g]] * 6.371) ** 2 - ns ** 2, 0, None))])
            return np.concatenate(R)
        o = np.random.default_rng(7).permutation(len(D)); fitp, test = pairs(o[::2], True), pairs(o[1::2], False)
        print(len(D), "stations", len(fitp), "fit pairs", len(test), "test pairs", flush=True); res = {}
        fitS = [pairs(o[::2], True, q) for q in range(4)] if any(m.startswith("ssinc") for m in names) else None
        Z3 = lambda l: np.digitize(np.abs(l), [25, 55])
        for nm in names:
            form, zoned = nm.split("_")[0], nm.endswith("zone"); pred = np.full((len(test), 12), np.nan); par = {}
            for g in range(3) if zoned else [None]:
                a, b = (np.ones(len(q), bool) if g is None else Z3(q[:, 2]) == g for q in (fitp, test))
                if a.sum() < 50: a = np.ones(len(fitp), bool)
                for c in range(12):
                    if form == "ssinc":              # sl.05 v3: asinc fit per season, the pooled correlation predicted as the mean of the 4
                        pr = 0
                        for q in range(4):
                            fq = fitS[q]; aq = np.ones(len(fq), bool) if g is None else Z3(fq[:, 2]) == g
                            if aq.sum() < 50: aq = np.ones(len(fq), bool)
                            p = least_squares(lambda p: F["asinc"](X1("asinc", fq[aq]), p) - fq[aq, 3 + c], P0["asinc"][0], bounds=P0["asinc"][1:], loss="soft_l1", f_scale=.1).x
                            pr = pr + F["asinc"](X1("asinc", test[b]), p) / 4; par[f"{g} {c} s{q}"] = p.round(3).tolist()
                        pred[b, c] = pr; continue
                    p = least_squares(lambda p: F[form](X1(form, fitp[a]), p) - fitp[a, 3 + c], P0[form][0], bounds=P0[form][1:], loss="soft_l1", f_scale=.1).x
                    pred[b, c] = F[form](X1(form, test[b]), p); par[f"{g} {c}"] = p.round(3).tolist()
            k = np.digitize(test[:, 0], E) - 1
            err = np.array([[abs((pred[k == q, c] - test[k == q, 3 + c]).mean()) for c in range(12)] for q in range(6) if (k == q).sum() >= 10])
            by = {f"zone{g}": float((np.array([[abs((pred[s, c] - test[s, 3 + c]).mean()) for c in range(12)] for q in range(6)
                  if (s := (k == q) & (Z3(test[:, 2]) == g)).sum() >= 10] or [[np.nan]]) <= .05).mean()) for g in range(3)}
            near = float((err <= .05).mean()); res[nm] = dict(score=near / .9, near=near, near_by_zone=by, worst=float(err.max()), err=err.round(3).tolist(), par=par)
            print(nm, round(near, 2), by, flush=True)
        return res
    names = [f"{k}{z}" for k in (KINDS or ("exp", "sinc", "two")) for z in ("", "_zone")]
    def long(best): r = run(best, True); ok = {n: q["near"] >= .9 for n, q in r.items()}; return any(ok.values()), dict(passed=ok, detail=r)
    ladder("sl.05", out, lambda: (run(names, False), None), long)


# ---------- sl.06 ----------
G5 = np.arange(500, 18001, 500.)
def outcomes(e):
    """(n, m, 3, 44) -> dict of whole-profile outcomes (n, m[, 2])"""
    u, v, T = e[:, :, 0], e[:, :, 1], e[:, :, 2]; i3, i10, i12 = (H <= h for h in (3000, 10000, 12000)); sp = np.hypot(u, v)
    j = np.searchsorted(H, G5[G5 <= 12000]); j = [a for a in j if H[a] in G5]; hi = {H[a]: a for a in j}
    pr = [(hi[z], hi[z + 1000]) for z in hi if z + 1000 in hi]
    return dict(drift=np.stack([np.trapezoid(x[..., i3], H[i3]) for x in (u, v)], -1) / 6,
                shear=np.max([np.hypot(u[..., b] - u[..., a], v[..., b] - v[..., a]) for a, b in pr], 0),
                airpath=1e3 * 9.80665 / 287.05 * np.trapezoid(1 / T[..., i10], H[i10]), limit=(sp[..., i12].max(-1) > 30).astype("f4"), top_wind=sp[..., i12].max(-1))


def sl06(out):
    def score(tag, names):
        c = pd.read_csv(f"data/kit/rebuild/{tag}_cases.csv"); q = np.load(f"data/kit/rebuild/{tag}_truth.npz"); Y = np.stack([q[v] for v in EG.VARS], 1).astype("f4")
        k = np.isfinite(Y).all((1, 2)) & c.year.isin([2022, 2023] if tag == "dev" else [2019, 2020, 2021]).values
        if SMOKE: k &= np.arange(len(k)) % 8 == 0
        Y = Y[k]; oy = outcomes(Y[:, None]); gb = [lev(10, 1000), lev(1500, 5000), lev(5500, 12000), lev(12500, 18000)]
        def one(n):
            try:
                z = np.load(f"data/kit/rebuild/{'' if tag == 'dev' else tag + '_'}{n}.npz")
                if not all(v in z.files and z[v].shape == (len(k), 100, 44) for v in EG.VARS): return None
                e = np.stack([z[v][k] for v in EG.VARS], 2).astype("f4")
            except Exception as x: print("skip", n, type(x).__name__); return None
            if not np.isfinite(e).all(): return None
            s = crps(e, Y).mean(0); r = [s[v, b].mean() for v in range(3) for b in gb]
            for a, x in outcomes(e).items():
                y = oy[a][:, 0]
                if a == "drift":
                    d = np.linalg.norm(x - y[:, None], axis=-1).mean(1); p = np.linalg.norm(x[:, :50] - x[:, 50:], axis=-1).mean(1); r.append((d - .5 * p).mean())
                elif a == "limit": r.append(((x.mean(1) - y) ** 2).mean())
                else: r.append(np.nanmean(EG.crps(x[..., None], y[:, None])))
            return r
        with ThreadPoolExecutor(3) as ex: R = {n: r for n, r in zip(names, ex.map(one, names)) if r}
        A = pd.DataFrame(R).T; A = A / A.median(); return pd.DataFrame(dict(gate=A.iloc[:, :12].mean(1), out=A.iloc[:, 12:].mean(1))).join(A.iloc[:, 12:].set_axis(list(oy), axis=1))
    al = sorted(os.path.basename(x)[:-4] for x in glob.glob("data/kit/rebuild/*.npz")); common = [n for n in al if "b5_" + n in al]
    tags = ("b5", "b5") if SMOKE else ("dev", "b5"); names = common[:8] if SMOKE else [n for n in al if not n.startswith(("b5_", "t40", "t41")) and "truth" not in n]
    st = {}
    def screen():
        A = st["dev"] = score(tags[0], names); top = A.nsmallest(max(5, len(A) // 4), "gate"); sp = lambda q: float(q.gate.corr(q.out, method="spearman"))
        a, b = sp(A), sp(top); print(len(A), "arms", a, b, flush=True)
        ex = {o: float(A.gate.corr(A[o], method="spearman")) for o in A.columns[2:]}
        # order the gate cannot see: rho .9 -> score 1, rho 1 -> 0
        return dict(all_arms=dict(score=(1 - a) / .1, rho=a), best_quarter=dict(score=(1 - b) / .1, rho=b)), dict(arms=len(A), rho_by_outcome=ex, best_by_outcome=A.out.nsmallest(10).to_dict(), best_by_gate=A.gate.nsmallest(10).to_dict())
    def long(_):
        B = score(tags[1], [n for n in common if n in st["dev"].index]); D = st["dev"].loc[B.index]; k = min(10, len(B) // 2); sp = lambda x: float(x.corr(B.out, method="spearman"))
        d = dict(arms=len(B), outcome_order=sp(D.out), gate_order=sp(D.gate), top_by_outcome=float(B.out[D.out.nsmallest(k).index].mean()), top_by_gate=float(B.out[D.gate.nsmallest(k).index].mean()))
        if not SUBSETS: return d["outcome_order"] > d["gate_order"] and d["top_by_outcome"] <= d["top_by_gate"], d
        # sl.06 v2 (opt-in --subsets): order arms by a part of the outcomes, still judged on the mean of all 2019-21 outcomes
        oc = [c for c in D.columns[2:]]; sub = {f"no_{o}": [c for c in oc if c != o] for o in oc}; sub["only_limit"] = ["limit"]
        d["subsets"] = {nm: dict(order=sp(D[c].mean(1)), top=float(B.out[D[c].mean(1).nsmallest(k).index].mean())) for nm, c in sub.items()}
        d["passed"] = {nm: q["order"] > d["gate_order"] + .02 and q["top"] < d["top_by_gate"] for nm, q in d["subsets"].items()}
        return any(d["passed"].values()), d
    ladder("sl.06", out, screen, long)


# ---------- sl.07 ----------
def sl07(out):
    b, e = np.load("data/train/rebuild_balloon_ft.npz"), np.load("data/train/rebuild_g4v3_1M.npz")
    F = 72; sub = lambda n: np.sort(np.random.default_rng(4).permutation(n)[:60000]) if SMOKE else slice(None); rb, re_ = sub(len(b["year"])), sub(len(e["year"]))
    assert list(b["cond_names"][:F]) == list(e["cond_names"]) and list(b["target_names"]) == list(e["target_names"])
    BX, BY, by, pt = b["cond"][rb, :F], b["target"][rb, :132], b["year"][rb], b["row_point"][rb]; EX, EY, ey = e["cond"][re_], e["target"][re_, :132], e["year"][re_]
    BX, EX = np.nan_to_num(BX), np.nan_to_num(EX); g = np.isfinite(BY).all(1); BX, BY, by, pt = BX[g], BY[g], by[g], pt[g]; g = np.isfinite(EY).all(1); EX, EY, ey = EX[g], EY[g], ey[g]
    u = np.random.default_rng(11).permutation(np.unique(pt)); n = max(2, len(u) // 10); h1, h2 = np.isin(pt, u[:n]), np.isin(pt, u[n:2 * n])
    lvl = lambda y: np.cumsum(y.reshape(*y.shape[:-1], 3, 44), -1); dz = np.diff(H)
    k01, kd = lev(10, 1000), [np.where((H[1:] > a) & (H[1:] <= c))[0] for a, c in ((10, 100), (100, 1000), (1000, 5000), (5000, 12000))]
    def tf(s):                                   # train on steps and on the heights they add up to
        t, sd = s.t, s.ys.reshape(3, 44); ls = t.as_tensor(lvl(BY[:50000]).std(0), device=s.dev).float()
        return lambda y: t.cat([y, (t.cumsum(y.reshape(-1, 3, 44) * sd, -1) / ls).reshape(len(y), -1)], 1)
    def run(names, long, seeds):
        top, tot = (Y2 if long else Y1), (LONG if long else STEPS); tr = (by <= top) & ~h1 & ~h2
        te = np.where((h2 & (by >= 2005)) if long else (h1 & (by > (2005 if SMOKE else Y1))))[0]; te = np.random.default_rng(2).permutation(te)[:300 if SMOKE else 3000]
        ek = ey <= top; X = np.concatenate([np.c_[EX[ek], np.zeros(ek.sum(), "f4")], np.c_[BX[tr], np.ones(tr.sum(), "f4")]]); Y = np.concatenate([EY[ek], BY[tr]]); isb = X[:, -1] > 0
        XT = np.c_[BX[te], np.ones(len(te), "f4")]; y = lvl(BY[te]); res = {}
        wt = lambda p: np.where(isb, p / max(isb.sum(), 1), (1 - p) / max((~isb).sum(), 1))
        def shear(l): return np.hypot(np.diff(l[..., 0, :]), np.diff(l[..., 1, :])) / dz * 1e3
        def scores(net):
            l = lvl(net.draw(XT)); a = crps(l[:, :, 2][..., k01], y[:, 2][:, k01]).mean(1); s = crps(shear(l), shear(y)); return a, s
        for seed in seeds:
            fl = X.copy(); fl[:, -1] = 0                                       # today's order knows no instrument
            pre = Net(fl[~isb], Y[~isb], int(tot * .8), seed, tf); ref_net = Net(fl[isb], Y[isb], tot - int(tot * .8), seed, tf, lr=3e-4, warm=pre)
            q = XT.copy(); XT[:, -1] = 0; ref = scores(ref_net); XT[:] = q
            for nm in names:
                p = float(nm.split("_")[0][1:]) / 100
                if nm.endswith("then"): a = Net(X, Y, int(tot * .8), seed, tf, pick=wt(p)); net = Net(X[isb], Y[isb], tot - int(tot * .8), seed, tf, lr=3e-4, warm=a)
                else: net = Net(X, Y, tot, seed, tf, pick=wt(p))
                a, s = scores(net); st = pt[te].astype(float)
                sh = [gain(s[:, k].mean(1), ref[1][:, k].mean(1), st) for k in kd]; T = gain(a, ref[0], st); m = float(np.mean([v[0] for v in sh]))
                res.setdefault(nm, []).append(dict(score=min(T[0], m) / 5, T_0_1km=T, shear=dict(zip(("10-100 m", ".1-1 km", "1-5 km", "5-12 km"), sh)), shear_mean=m)); print(nm, seed, res[nm][-1], flush=True)
        return res
    def long(best): r = run(best, True, [0, 1]); ok = {n: all(q["score"] >= 1 and q["T_0_1km"][1] > 0 for q in v) for n, v in r.items()}; return any(ok.values()), dict(passed=ok, detail=r)
    ladder("sl.07", out, lambda: ({n: v[0] for n, v in run(["p30", "p50", "p100", "p50_then"], False, [0]).items()}, None), long)


def selftest():
    Y = np.stack([np.stack([10 + H / 1e3, -H / 2e3, np.maximum(288 - 6.5e-3 * H, 288 - 6.5e-3 * zt)]) for zt in (9000., 12000., 16000.)]).astype("f4")
    z = trop(Y[:, 2], "wmo"); assert (z == [9000, 12000, 16000]).all(), z
    b = unwarp(warp(Y, z), z); assert np.abs(b - Y)[..., 8:].max() < .3, np.abs(b - Y).max((0, 1))
    s = np.array([0, 1, 2, 5, 6]); assert [a.tolist() for a in lagpairs(s, 1)] == [[0, 1, 3], [1, 2, 4]]
    assert runs(np.array([1, 1, 0, 1, 1]), s, .5) == 2 and runs(np.array([1, 1, 1, 1, 1]), s, .5) == 2.5
    rng = np.random.default_rng(0); f = np.zeros((20000, 5)); e = rng.standard_normal((20000, 5))          # five slow patterns + white noise
    for t in range(1, 20000): f[t] = .8 * f[t - 1] + .6 * e[t]
    x = (f @ np.linalg.qr(rng.standard_normal((132, 5)))[0].T * 12 + .1 * rng.standard_normal((20000, 132))).astype("f4")
    D = [dict(Z=x, s=np.arange(20000), fit=np.ones(20000, bool))]
    for k in ("ar1", "mix", "var1", "vmix", "var2", "vsea", "vmsea"):
        M = Slow(D, k); r = (np.diag(M.lagcov(2)) / M.v)[:5]; q = M.sim(20000, rng)[:, :5]; assert abs(r.mean() - .64) < .03, (k, r.mean())
        assert abs((q[1:] * q[:-1]).mean() / (q ** 2).mean() - .8) < .03 and abs(q.var(0).mean() / M.v[:5].mean() - 1) < .06, k
    o = outcomes(Y[:, None]); assert np.allclose(o["shear"][:, 0], np.hypot(1, .5), atol=1e-4) and np.allclose(o["top_wind"][:, 0], np.hypot(22, 6), atol=1e-3)
    assert gain(np.ones(10) * .9, np.ones(10), np.arange(10.))[0] == 10
    X = rng.standard_normal((4000, 3)).astype("f4"); lat = rng.uniform(-90, 90, 4000); T = X @ np.ones((3, 2)) + rng.standard_normal((4000, 2))
    r = Ridge(X, T, lat).draw(X, lat); assert abs(crps(r, T).mean() - .564) < .03
    zt = np.array([9000., 12000., 16000.]); zr = np.array([10000., 11000., 16500.])
    for ax in (near_axis, belt_axis):
        Z = ax(zt, zr); assert (np.diff(Z, axis=1) > 0).all() and Z.min() >= 10 - 1e-6 and Z.max() <= 18000 + 1e-6, ax
        b = off_axis(on_axis(Y, Z), Z); assert np.abs(b - Y)[..., 8:].max() < 1.2, (ax, np.abs(b - Y).max((0, 1)))
    e = rng.standard_normal((400, 100, 3, 44)); y = 1.3 * rng.standard_normal((400, 3, 44)); w, f = widen_halves(e, y, np.arange(400.) // 10, {"5-8": lev(5000, 7900), "8-12": lev(8000, 12000)}, True)
    assert all(1.2 < v < 1.42 for v in f.values()), f
    c, q = screen_cells(dict(a=dict(cells={"u 5-8": dict(vs_clim=[2., 1., 3.])}))); assert c == {"a u 5-8 vs_clim": [-2., -3., -1.]} and q["a"]["cells"]["u 5-8"]["vs_clim"]["gain"] == 2
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1] == "selftest": selftest(); sys.exit()
    fn, out = globals()[sys.argv[1]], sys.argv[2]
    assert sys.argv[1] in {f"sl0{i}" for i in range(1, 8)}
    ok = dict(sl01=("nearpause", "twoaxes", "belts"), sl03=("scale", "covloss")).get(sys.argv[1])
    if KINDS and ok and (not set(KINDS) <= set(ok) or len(set(KINDS) & {"scale", "covloss"}) > 1): sys.exit(f"--kinds for {sys.argv[1]}: {', '.join(ok)} (sl03: one at a time)")
    if os.path.exists(out + ".json"): sys.exit(out + ".json exists: use a new _vN")
    fn(out)
