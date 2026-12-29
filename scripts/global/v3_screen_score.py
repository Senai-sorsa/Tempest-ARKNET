"""Rule S scorer (sprint plan 2.12): one screen on the 2019-21 balloon cases, arm against its same-seed reference.

    python scripts/global/v3_screen_score.py --row mr.35 --base b5_mr16_s100 --arm b5_q7_v10_s100 --target 'u / v variogram -.5 %' --out OUT.json
    several seeds: --base A_s100 A_s200 A_s300 --arm B_s100 B_s200 B_s300 (paired in order, per-case differences averaged over the seeds)
    --reported FILE (opt-in, D-27; rule and file: reported_wind.py): 100-300 m wind is judged on reported balloon levels only, the same mask for reference
    and arm; the old score on all levels stands beside it. Without the option nothing changes.
    --stations STA.json: only the left-out stations of v3_mr16_tables.py --step lso; --rule within2pct: the mr.16 reproduction rule

The RAW model decides (user rule 2026-12-24): the b5 files hold the bare nets (rebuild_bench.py model --raw: no spread calibration, no climatology blend; no
post step such as re-ordering, lapse map or cap runs after it), and every cell, target, veto and the verdict are read there. A name that carries a post-step
tag is refused. Beside it, as diagnostics only, the same cells
  served   after the whole served post stack (served_stack), each fitted step on the other stations;
  blended  after a climatology blend whose weight blend_w is fitted for each arm, variable and height band on the other station folds, so a better raw model
           shows as a blend_w nearer 0 (told for the raw model and for the served stack).
Neither ever enters the verdict.

PASS = every target clause holds, no other cell > 1 % worse with its range clear of 0, and with 3 seeds no new shadow-card fault. On fewer seeds a new shadow
fault is an advisory flag, never a veto (user, 2026-12-24). mr.84 doses are reported (TIE), not judged."""
import argparse
import json
import os
import re
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
SIGNAL = "raw: climatology blend off, calibration and post steps off"
TRACE = "the clim_* inputs and the diagnostic blend read the served 1991-2023 climatology table, which holds the scored years; same table for base and arm"
YEARS = (2019, 2021)
CASE_YEARS = {"b5": YEARS, "b5e": (1995, 2000)}      # --cases; b5e (0x101) only for nets trained from 2001 on
W_GRID = np.linspace(0, 1, 21)
FOLDS = 4
ZTROP = os.path.join("data", "kit", "v3", "q7", "tropo_clim_le2018.npz")
BUNDLE = os.path.join("models", "global", "bundle_v3")
POST_TAG = re.compile(r"_(lqm|ss(full|low|mid|high)|a16|bl|ro|cap|snap|lim|(?<!q7_)pair|inv|site)(?=\d|_|$)|blrocap")     # marks of a post step in a bench name; q7_pair is a training arm (paired anomalies)
STACK = "lqm .7 split .5 > SimSchaake high u, v > 16k add-on 9-12 km > i5e base blend 11-14 km > T re-order > lapse cap"
PARTNERS = ("lr4nf4k_msw3a", "lr4nf4kb16_msw3a", "i5e_base")                 # finished nets the served stack leans on, the same for reference and arm
HARD_SEEDS = 3


# ---------- small statistics ----------
def direction_crps(xu, xv, yu, yv, calm=2.0, chunk=64):
    """(n,) fair CRPS of the wind direction on the circle (degrees), mean over the heights where the balloon saw at least `calm` m/s"""
    tx, ty = np.degrees(np.arctan2(xu, xv)).astype(np.float32), np.degrees(np.arctan2(yu, yv)).astype(np.float32); m = tx.shape[1]
    gap = lambda a, b: np.abs((a - b + 180) % 360 - 180)
    out = np.empty(len(tx))
    for a in range(0, len(tx), chunk):
        t = tx[a:a + chunk]; o = np.where(np.hypot(yu, yv)[a:a + chunk] >= calm, ty[a:a + chunk], np.nan)
        pair = sum(gap(t[:, k:], t[:, :m - k]).sum(1) for k in range(1, m)) / (m * (m - 1))     # half the mean over ordered pairs
        s = gap(t, o[:, None]).mean(1) - pair; ok = np.isfinite(s)
        out[a:a + chunk] = np.where(ok.any(1), np.where(ok, s, 0).sum(1) / np.maximum(ok.sum(1), 1), np.nan)
    return out


def cover90(x, y, j):
    """{v: 90 % cover}, nominal .90 for a 100-member set read at ranks 5 .. 95 (percentiles 5 and 95 of m members)"""
    r = {}
    for v in "uvT":
        lo, hi = np.percentile(x[v][..., j], [5, 95], 1); t = y[v][:, j]; ok = np.isfinite(t)
        r[v] = float(((t >= lo) & (t <= hi))[ok].mean())
    return r


def spread(x, j):
    return {v: float(np.sqrt(x[v][..., j].var(1, ddof=1).mean())) for v in "uvT"}


def balloon_share(x, y, st, j):
    """{v: share of the error variance (balloon - ensemble mean) that is fixed per station}, sampling part taken off, mean over the levels j"""
    r = {}
    for v in "uvT":
        e = y[v][:, j] - x[v][..., j].mean(1); q = []
        for k in range(e.shape[1]):
            g = [e[st == s, k][np.isfinite(e[st == s, k])] for s in np.unique(st)]; g = [t for t in g if len(t) > 1]
            if len(g) < 3:
                continue
            within = np.mean([t.var(ddof=1) for t in g]); between = np.var([t.mean() for t in g], ddof=1) - np.mean([t.var(ddof=1) / len(t) for t in g])
            q.append(max(between, 0) / (max(between, 0) + within))
        r[v] = float(np.mean(q))
    return r


# ---------- blended diagnostic ----------
def clim_quantiles(c, H, m):
    """{v: (n, m, 44)} sorted quantiles of the served climatology table, as the served blend draws them"""
    from tempest.geo import clim_global
    from tempest.scoring import clim_blend as cb
    from tempest.scoring.score import physical_names
    tab = clim_global.load(os.path.join(BUNDLE, "clim_2deg.npz")); sp0, oro = cb.grids(tab); names = physical_names()
    t = pd.to_datetime(c.time_utc).to_numpy("M8[ns]"); out = {v: [] for v in "uvT"}
    for a in range(0, len(c), 200):
        s = slice(a, a + 200); q = cb.table_quantiles(tab, sp0, oro, c.lat.to_numpy(float)[s], c.lon.to_numpy(float)[s], c.elev.to_numpy(float)[s], t[s], m)
        for v in out:
            out[v].append(q[..., [names.index(f"{v}_{int(h)}") for h in H]])
    return {v: np.concatenate(q) for v, q in out.items()}


def folds(st, k=FOLDS, seed=16):
    u = np.unique(st); f = np.random.default_rng(seed).permutation(len(u)) % k
    return f[np.searchsorted(u, st)]


def blend_curve(x, q, y, bands):
    """(W, n, B) fair CRPS of (1 - w) x + w q per case and band; both sorted, so one sort serves every weight"""
    m = x.shape[1]; xs = np.sort(x, 1).astype(np.float32); qs = q.astype(np.float32); t = y[:, None].astype(np.float32)
    i = ((2 * np.arange(1, m + 1) - m - 1) / (m * (m - 1))).astype(np.float32)
    sx, sq = np.einsum("nmd,m->nd", xs, i), np.einsum("nmd,m->nd", qs, i); out = np.empty((len(W_GRID), len(x), len(bands)))
    for k, w in enumerate(W_GRID.astype(np.float32)):
        s = np.abs((1 - w) * xs + w * qs - t).mean(1) - ((1 - w) * sx + w * sq)
        out[k] = np.stack([nanmean(s[:, j]) for j in bands], 1)
    return out


def nanmean(a):
    ok = np.isfinite(a)
    return np.where(ok.any(1), np.where(ok, a, 0).sum(1) / np.maximum(ok.sum(1), 1), np.nan)


def blend_arm(x, q, y, fold, band):
    """-> (blended ensemble, {'u 0-1 km': blend_w}): the weight of a case is fitted on the other station folds; the number told is their mean"""
    from tempest.scoring.clim_blend import blend
    out, told = {}, {}
    for v in "uvT":
        cur = blend_curve(x[v], q[v], y[v], list(band.values())); w = np.zeros((len(fold), x[v].shape[2]))
        for b, (name, j) in enumerate(band.items()):
            f = {k: float(W_GRID[np.nanmean(cur[:, fold != k, b], 1).argmin()]) for k in np.unique(fold)}
            w[:, j] = np.array([f[k] for k in fold])[:, None]; told[f"{v} {name}"] = round(float(np.mean(list(f.values()))), 3)
        above = np.setdiff1d(np.arange(w.shape[1]), np.concatenate([np.atleast_1d(np.arange(w.shape[1])[j]) for j in band.values()]))
        if len(above):
            raise SystemExit(f"levels {above} are in no band")
        out[v] = blend(x[v], q[v], w)
    return out, told


# ---------- served stack diagnostic ----------
def served_stack(x, y, c, fold, H, partners):
    """the post steps of the served V3 recipe on one bare net -> (ensemble, notes). Lapse map and analog bank read the other station folds, the T re-order
    leaves the case's own station out; the partner nets are the finished ones of the recipe."""
    import v3_lapse_map as LM
    import v3_post_stack as PS
    import v3_simschaake as SS
    from v3_base_blend import blend as base_blend
    i10, i200 = int(np.flatnonzero(H == 10)[0]), int(np.flatnonzero(H == 200)[0]); k = LM.classes(c); notes = []; x = {v: x[v].astype(float).copy() for v in "uvT"}; M = x["u"].shape[1]
    dm, dy = x["T"][..., i200] - x["T"][..., i10], y["T"][:, i200] - y["T"][:, i10]
    fit = {f: LM.fit(dm[fold != f], dy[fold != f], k[fold != f]) for f in np.unique(fold)}; T = x["T"].copy()
    for f, tab in fit.items():
        T[fold == f] = LM.apply(x["T"][fold == f], H, k[fold == f], tab, .7, split=.5)
    x["T"] = T; lo, hi, za = SS.ZONES["high"]; lev = np.flatnonzero((H >= lo) & (H <= hi)); anchor = None if za is None else int(np.flatnonzero(H == za)[0])
    t = {v: SS.fill_h(y[v], H) for v in "uvT"}; ok = np.all([np.isfinite(t[v]).all(1) for v in "uvT"], 0); s = np.concatenate([x[v].mean(1) for v in "uvT"], 1); s = (s - s.mean(0)) / (s.std(0) + 1e-6)
    for f in np.unique(fold):
        bank, me = np.flatnonzero(ok & (fold != f)), np.flatnonzero(fold == f)
        if len(bank) < M:
            notes.append(f"analog re-order left out for fold {f}: {len(bank)} balloons"); continue
        for i, nb in zip(me, bank[SS.neighbours(s[me], s[bank], M)]):
            for v in "uv":
                x[v][i] = SS.shuffle(x[v][i], t[v][nb], lev, anchor)
    a8, a16, base = partners; x = PS.aloft16(x, a8, a16, H); x = {v: base_blend(x[v], base[v], H) for v in "uvT"}; lat, st = c.lat.to_numpy(float), c.station.to_numpy(str)
    x["T"] = PS.cap_T(PS.reorder_T(x["T"], lat, st, x["T"], y["T"], lat, st, H, PS._G()), H)
    return x, notes


# ---------- site share of the model (mr.31) ----------
def model_share(pt, c, j, ztrop, cases=30, sites=64, inner=16, seed=5, oni="centred"):
    """{v: share of the served variance that one drawn site code fixes}, mean over cases and the levels j; codes stand in the noise numbers after the
    Student-t ones, as tempest.generator.train.site_eps trained them"""
    import torch

    import rebuild_bench as RB
    from tempest.generator.sample import Sampler
    from tempest.output.global_atmosphere import GlobalAtmosphere
    from tempest.profiles.to_heights import HEIGHTS, PROFILE
    cfg = torch.load(pt, map_location="cpu", weights_only=True); cfg = cfg.get("members", [cfg])[0]["cfg"]; K, sd, d0 = int(cfg.get("site_effect") or 0), float(cfg.get("site_effect_sd", .3)), int(cfg.get("noise_t_dims") or 0)
    if not K:
        raise SystemExit(f"{pt}: trained without site_effect, it has no site share to check")
    ga = GlobalAtmosphere(BUNDLE, oni=oni); ga.ztab = dict(np.load(ztrop)); ga.cal = None; ga.floor, ga.end = np.zeros_like(ga.floor), np.full_like(ga.end, 1e9)
    c = c.iloc[np.unique(np.linspace(0, len(c) - 1, cases).astype(int))].reset_index(drop=True); smp, set_case = RB.pt_raw(ga, c, pt, ix_fill0=True); seen = []

    class Tap(Sampler):
        def __call__(self, cond):
            seen.append(np.array(cond[:1])); return super().__call__(cond)
    smp.__class__ = Tap; n = len(HEIGHTS); g = torch.Generator().manual_seed(seed); torch.manual_seed(seed); between, total = np.zeros((2, 3)); used = 0
    for i, r in enumerate(c.itertuples()):
        seen.clear(); set_case(i, r); ga.sample(r.lat, r.lon, r.time_utc, 100, seed=i, elevation=float(r.elev)); x0 = torch.as_tensor(seen[0], dtype=torch.float32); all_, b = [], np.zeros((3, n))
        for net, nm in smp.members:
            dev = nm["cm"].device; e = torch.randn(sites, inner, net.noise_dim, generator=g); z = torch.randn(sites, 1, K, generator=g)
            e[..., d0:d0 + K] = np.sqrt(1 - sd * sd) * z + sd * e[..., d0:d0 + K]
            with torch.inference_mode():
                y = net(((x0.to(dev) - nm["cm"]) / nm["cs"]).expand(sites * inner, -1), 1, eps=e.reshape(-1, net.noise_dim).to(dev))[:, 0] * nm["ts"] + nm["tm"]
            y = y.cpu().numpy().reshape(sites, inner, -1); y = np.stack([np.cumsum(y[..., k * n:(k + 1) * n], -1) for k in map(PROFILE.index, "uvT")], 2)
            b += (y.mean(1).var(0, ddof=1) - y.var(1, ddof=1).mean(0) / inner) / len(smp.members); all_.append(y.reshape(-1, 3, n))
        v = np.concatenate(all_).var(0); between += b[:, j].mean(1); total += v[:, j].mean(1); used += 1
    return {v: float(max(p, 0) / t) for v, p, t in zip("uvT", between, total)}


# ---------- target clauses ----------
def ask(rel, names, pct, lab):
    """names' mean change (each cell scaled by its own reference) must be <= -pct with its range below 0"""
    m, lo, hi = rel(names)
    return dict(ok=bool(m <= -pct and hi < 0), text=f"{lab} {m:+.2f} % [{lo:+.2f}, {hi:+.2f}], asked <= -{pct:g} % and clear of 0"), names


def same(rel, names, lab):
    m, lo, hi = rel(names)
    return dict(ok=bool(lo <= 0), text=f"{lab} {m:+.2f} % [{lo:+.2f}, {hi:+.2f}], asked not clearly worse"), names


def tropic_link(x, lat, H):
    """per case: sums over the members of (ab, aa, bb), a = T 5-10 km, b = T 12.5-17 km, departures from the ensemble mean as in the shadow card; 0 poleward of 30 degrees"""
    d = x["T"] - x["T"].mean(1, keepdims=True); a, b = (d[..., (H >= p) & (H <= q)].mean(-1) for p, q in ((5000, 10000), (12500, 17000)))
    return np.stack([(a * b).sum(1), (a * a).sum(1), (b * b).sum(1)], 1) * (np.abs(lat) < 30)[:, None]


def link_change(base, arm, st, nb=2000):
    """[n, 3] sums per seed -> link of the reference, of the arm (seeds averaged), and the change with its 95 % range over stations"""
    has = base[0][:, 1] > 0; u, i = np.unique(np.asarray(st)[has], return_inverse=True)
    by = [np.stack([np.stack([np.bincount(i, s[has][:, j], len(u)) for j in range(3)], 1) for s in g]) for g in (base, arm)]
    r = lambda s: (s[..., 0] / np.sqrt(s[..., 1] * s[..., 2])).mean(0)  # noqa: E731
    k = np.random.default_rng(3).integers(0, len(u), (nb, len(u))); b, a = (r(s.sum(1)) for s in by); d = r(by[1][:, k].sum(2)) - r(by[0][:, k].sum(2))
    return dict(base=float(b), arm=float(a), change=float(a - b), lo=float(np.percentile(d, 2.5)), hi=float(np.percentile(d, 97.5)), cases=int(has.sum()), stations=len(u))


def clauses(target, R):
    """'a; b' -> [(clause, result)], the cells they name. R holds rel(names) and the lazy side numbers. An unknown clause raises."""
    rel = R["rel"]; out, named = [], []; low = ["crps u 0-1 km", "crps v 0-1 km"]; t = re.sub(r"^\s*3-seed mean:", "", target)
    for q in (s.strip() for s in t.split(";")):
        n = []
        if q in ("crps all", "crps all, shear tail and roughness shown"):
            m, lo, hi = rel(R["cells15"]); r = dict(ok=bool(m <= 2) if R["within"] else None, text=f"mean of the 15 cells {m:+.2f} % [{lo:+.2f}, {hi:+.2f}]" + (", asked <= +2 %" if R["within"] else ", shown"))
        elif q == "no optimum at a grid edge":
            r = dict(ok=None, text="read over the whole dose curve when all its jobs are done, not in one job")
        elif q == "wind crps 0-1 km measured rows -2 %":
            r, n = ask(rel, low, 2, "u and v CRPS 0-1 km (balloon cases)")
        elif q == "T crps 12-18 km not worse":
            r, n = same(rel, ["crps T 12-18 km"], "T CRPS 12-18 km")
        elif q == "crps 0-1 km -.5 %":
            r, n = ask(rel, low + ["crps T 0-1 km"], .5, "u, v, T CRPS 0-1 km")
        elif q == "u / v variogram -.5 %":
            r, n = ask(rel, ["vario u", "vario v"], .5, "u and v variogram")
        elif q == "u crps 12-18 km -.5 %":
            r, n = ask(rel, ["crps u 12-18 km"], .5, "u CRPS 12-18 km")
        elif q == "wind-direction error -.5 %":
            r, n = ask(rel, ["wind direction"], .5, "wind-direction CRPS")
        elif q == "0-1 km cold tail not worse":
            r, n = same(rel, ["tw T<q10 0-1 km"], "T below q10, 0-1 km")
        elif q == "u crps not over .5 % worse":
            n = [f"crps u {b}" for b in R["bands"]]; m, lo, hi = rel(n); r = dict(ok=bool(m <= .5), text=f"u CRPS all heights {m:+.2f} % [{lo:+.2f}, {hi:+.2f}], asked <= +.5 %")
        elif q == "T-wind tie gap a third smaller":
            b, a = (abs(k["links"]["v0-1 T0-1"]["25-55"]["m"] - k["links"]["v0-1 T0-1"]["25-55"]["o"]) for k in R["cards"]); r = dict(ok=bool(a <= b * 2 / 3), text=f"gap to the balloons {b:.3f} -> {a:.3f}, asked <= {b * 2 / 3:.3f}")
        elif q == "tropical T link -.15":
            k = R["tlink"](); r = dict(ok=bool(k["change"] <= -.15 and k["hi"] < 0), text=f"members' T link 5-10 with 12.5-17 km within 30 deg {k['base']:+.3f} -> {k['arm']:+.3f}, change {k['change']:+.3f} [{k['lo']:+.3f}, {k['hi']:+.3f}], {k['cases']} cases, {k['stations']} stations, asked <= -.15 with the range clear of 0", **k)
        elif q == "p18 / p1 repaired":
            b, a = (k["pressure"]["p18/p1"]["error_over_spread"] for k in R["cards"]); r = dict(ok=bool(abs(a - 1) <= .2 and abs(a - 1) < abs(b - 1)), text=f"error over spread {b:.2f} -> {a:.2f}, asked within 20 % of 1 and nearer than the reference")
        elif q == "total spread 0-1 km within 3 %":
            s = R["spread"](); m = np.mean([s[1][v] / s[0][v] for v in "uvT"]); r = dict(ok=bool(abs(m - 1) <= .03), text=f"arm over reference {m:.3f} (" + ", ".join(f"{v} {s[1][v] / s[0][v]:.3f}" for v in "uvT") + ")")
        elif q == "cover 0-1 km .88-.92":
            s = R["cover"](); m = np.mean(list(s[1].values())); r = dict(ok=bool(.88 <= m <= .92), text=f"90 % cover {np.mean(list(s[0].values())):.3f} -> {m:.3f} (" + ", ".join(f"{v} {s[1][v]:.3f}" for v in "uvT") + ")")
        elif q == "site share of variance within 20 %":
            o, m = R["share"](); f = np.mean(list(m.values())) / np.mean(list(o.values())); r = dict(ok=bool(abs(f - 1) <= .2), text=f"model over balloons {f:.2f} (" + ", ".join(f"{v} {m[v]:.3f} / {o[v]:.3f}" for v in "uvT") + ")")
        else:
            raise SystemExit(f"target clause not known: {q!r}")
        out.append((q, r)); named += n
    return out, named


# ---------- run ----------
def load(names, c, sel):
    import rebuild_bench as RB
    for n in names:
        x = RB.load_model(n, c); yield {v: a[sel] for v, a in x.items()}


FLIGHT = (("landing 3 km energy m", "landing|3 km|energy_m"), ("10 km", "landing|10 km|energy_m"), ("10 km spread m", "landing|10 km|spread_m"), ("rail 0-30 m wind CRPS", "rail_0_30m|wind_crps"),
          ("peak shear 0-3 km CRPS /s", "peak_shear|0-3 km|crps_per_s"), ("Max-Q load CRPS Pa rad", "max_q|q_alpha_0.5-3km|crps"))


def bare(name):
    """a bench name without the mark of its case set"""
    return re.sub(r"^b5e?_", "", name)


def card(arm, x, y, c, files, tag, span="2019-21"):
    """part A of the shadow card, saved under the arm's name so the digest finds it"""
    import v3_shadow_card as SC
    name = arm + tag; dig = SC.digest(SC.VERSION, *files, tag, len(c)); d, path = SC.cached(name, dig)
    if d is None:
        r = SC.part_a(x, y, c)
        d = dict(card=SC.VERSION, arm=name, digest=dig, data=f"{span} balloons, n {len(c)}", report_only=True, part_a=r, lines=SC.lines_a(r))
        try:
            d = SC.save(path, d)
        except FileExistsError:             # a score job running beside this one saved the same card first
            d = SC._round(d)
    return d


def leaf_mean(a):
    """leafwise mean of equal dicts of numbers"""
    if isinstance(a[0], dict):
        return {k: leaf_mean([x[k] for x in a]) for k in a[0]}
    if all(isinstance(x, (int, float)) for x in a):
        return float(np.mean(a))
    return a[0]


def stem(names):
    s = [re.fullmatch(r"(.*)_s(\d+)", n) for n in names]
    if len(names) == 1 or not all(s) or len({q[1] for q in s}) > 1:
        return "+".join(names)
    return f"{s[0][1]}_s{s[0][2]}-{s[-1][2]}"


def run(a):
    import earthgram_global as EG
    import rebuild_bench as RB
    import rebuild_exp as RE
    import v3_shadow_card as SC
    from tempest.scoring import tail_thresholds as TT
    if [n for n in a.base + a.arm if POST_TAG.search(n)]:
        raise SystemExit(f"{[n for n in a.base + a.arm if POST_TAG.search(n)]}: a post step is in this bench; rule S reads bare nets")
    early, first, last = a.cases == "b5e", *CASE_YEARS[a.cases]; span = f"{first}-{last % 100:02d}"
    if [n for n in a.base + a.arm if n.startswith("b5e_") != early]:
        raise SystemExit(f"--cases {a.cases}: a bench of another case set is named")
    if early and a.reported:
        raise SystemExit("--reported holds 2019-21 levels only, not --cases b5e")
    form = RB.oni_form(a.base + a.arm)      # D-30: base and arm on the same ONI
    t0 = time.time(); fc, ft = RB.case_files(a.cases); c = pd.read_csv(fc); z = np.load(ft)
    if list(z["case"]) != c.case.tolist() or not c.year.between(first, last).all():
        raise SystemExit(f"{a.cases} cases: truth order or years are not {span}")
    if len(a.base) != len(a.arm) or set(a.base) & set(a.arm) or len(set(a.arm)) != len(a.arm):
        raise SystemExit("--base and --arm need the same number of different names, paired by seed")
    keep = np.ones(len(c), bool); tag = ""
    if a.stations:
        with open(a.stations, encoding="utf-8") as f:
            s = [q["station"] if isinstance(q, dict) else q for q in json.load(f)["stations"]]
        keep = np.array(c.station.isin(s)); tag = "_lso"
        if len(set(c.station[keep])) != len(set(s)):
            raise SystemExit(f"--stations: not all of them are in the {a.cases} cases")
    if a.smoke:
        keep &= np.random.default_rng(1).random(len(c)) < .2; tag += "_smoke"
    whole, c = c, c[keep].reset_index(drop=True); y = {v: z[v].astype(float)[keep] for v in "uvT"}; st = c.station.to_numpy(str); sel = np.ones(len(c), bool); H = np.asarray(RE.H, float); low = H <= 1000
    band = {b: np.arange(len(H))[j] for b, j in RE.BAND.items()}; thr = TT.load()["thresholds"]
    yd, thd, mask = y, thr, None                # the truth and thresholds that decide
    if a.reported:
        import reported_wind as RW
        mask = RW.load(a.reported); yd, thd = RW.apply(mask, c.case, y, H, thr)
    cells15 = [f"crps {v} {b}" for v in "uvT" for b in band] + [f"vario {v}" for v in "uvT"]; lab = [stem([n[3:] if n.startswith("b5_") else n for n in q]) + tag for q in (a.base, a.arm)]
    print(f"### V3 E: {lab[1]} vs {lab[0]} - {span} balloons, {len(c)} cases, {len(set(st))} stations, row {a.row}", flush=True); print(f"signal {SIGNAL}", flush=True)
    q = clim_quantiles(c, H, 100); fold = folds(st)
    lk = ([], []); raw, mix, ws, cards, side, srv, sws, notes = ([], []), ([], []), ([], []), ([], []), ([], []), ([], []), ([], []), set(); rep, near = ([], []), ([], []); partners = None if early else list(load(["b5_" + n for n in PARTNERS], whole, keep))      # the partner nets trained on 1995-2000 and have no b5e bench
    for k, names in enumerate((a.base, a.arm)):
        for name, x in zip(names, load(names, whole, keep)):
            if x["u"].shape[1] != 100 or not all(np.isfinite(x[v]).all() for v in "uvT"):
                raise SystemExit(f"{name}: not 100 finite members")
            score = lambda e, y=y, thr=thr: {**RE.scores(e, y, sel), **RE.tails(e, y, sel, st, thr=thr), "wind direction": direction_crps(e["u"], e["v"], y["u"], y["v"])}  # noqa: E731
            raw[k].append(score(x))
            if mask:
                s = score(x, yd, thd); rep[k].append({**raw[k][-1], **{m: s[m] for m in RW.CELLS}}); near[k].append(RW.near_ground(x, yd, st, H, thd))
            lk[k].append(tropic_link(x, c.lat.to_numpy(float), H)); e, w = blend_arm(x, q, y, fold, band); mix[k].append(score(e)); ws[k].append(w)
            e, m = (x, ()) if early else served_stack(x, y, c, fold, H, partners); srv[k].append(score(e)); sws[k].append(blend_arm(e, q, y, fold, band)[1]); notes |= set(m)
            cards[k].append(card(name[3:] if name.startswith("b5_") else name, x, y, c, [os.path.join(RB.OUT, name + ".npz")] + ([a.stations] if a.stations else []), tag, span))
            side[k].append(dict(spread=spread(x, low), cover=cover90(x, yd, low), share=balloon_share(x, yd, st, low)))
            print(f"  scored {name} ({time.time() - t0:.0f} s)", flush=True)

    def table(s):
        """per-case change in % of the reference mean, seeds averaged: {cell: (n,)}"""
        b, d = ({m: np.mean([r[m] for r in s[0]], 0) for m in s[0][0]}, {m: np.mean([p[m] - r[m] for r, p in zip(*s)], 0) for m in s[0][0]})
        return {m: 100 * d[m] / np.nanmean(b[m]) for m in d}

    def boot(t, names):
        return [round(float(v), 3) for v in EG.boot(np.mean([t[m] for m in names], 0), st, np.random.default_rng(3))]
    old, raw = raw, rep if mask else raw        # from here on `raw` is the score that decides
    T, B, S = table(raw), table(mix), table(srv); cells, bcells, scells = ({m: boot(t, [m]) for m in t} for t in (T, B, S))
    mean_card = [leaf_mean([d["part_a"] for d in q_]) for q_ in cards]; lines = [SC.flat(SC.lines_a(m)) for m in mean_card]; mean_side = [leaf_mean(q_) for q_ in side]
    if len(a.arm) > 1:
        for k in (0, 1):
            dig = SC.digest(SC.VERSION, *[d["digest"] for d in cards[k]]); d, path = SC.cached(lab[k], dig)
            if d is None:
                SC.save(path, dict(card=SC.VERSION, arm=lab[k], digest=dig, data=f"{span} balloons, n {len(c)}, mean of {len(cards[k])} seeds", report_only=True, part_a=mean_card[k], lines=SC.lines_a(mean_card[k])))

    def share():
        pts = [os.path.join(a.models, RB.ONI_MARK.sub("", bare(n)) + ".pt") for n in a.arm]
        return mean_side[1]["share"], leaf_mean([model_share(p, c, low, a.ztrop, cases=6 if a.smoke else 30, oni=form) for p in pts])
    R = dict(rel=lambda n: boot(T, n), cells15=cells15, bands=list(band), within=a.rule == "within2pct", cards=mean_card, tlink=lambda: link_change(*lk, st), share=share, spread=lambda: [s["spread"] for s in mean_side], cover=lambda: [s["cover"] for s in mean_side])
    got, named = clauses(a.target, R)
    hurt = [m for m, v in cells.items() if m not in named and v[0] > 1 and v[1] > 0]; fault = [k for k in lines[1] if lines[0].get(k) and not lines[1][k]]
    judged = [r["ok"] for _, r in got if r["ok"] is not None]; bad = [f"{q_}: {r['text']}" for q_, r in got if r["ok"] is False]
    hard = len(a.arm) >= HARD_SEEDS; flags = [f"new shadow fault: {k}" for k in fault]
    veto = [] if R["within"] else [f"{m} {cells[m][0]:+.2f} % worse" for m in hurt] + (flags if hard else [])
    word = "TIE" if not judged else "PASS" if all(judged) and not veto else "FAIL"
    why = "; ".join(bad + veto) or ("shown only, the dose curve is read at the end" if word == "TIE" else "; ".join(f"{q_}: {r['text']}" for q_, r in got))
    W, SW = ([leaf_mean(w) for w in g] for g in (ws, sws)); m15, b15, s15 = (boot(t, cells15) for t in (T, B, S)); mean_w = lambda g: dict(base=round(float(np.mean(list(g[0].values()))), 4), arm=round(float(np.mean(list(g[1].values()))), 4))  # noqa: E731
    d = dict(signal=SIGNAL, verdict=f"{word} (raw model): {why}", row=a.row, base=a.base, arm=a.arm, oni_form=form, target=a.target, rule=a.rule or "S", smoke=bool(a.smoke), cases=len(c), stations=len(set(st)),
             targets={q_: r for q_, r in got}, cells=cells, mean_of_15=dict(zip(("mean", "lo", "hi"), m15)), other_cells_worse=hurt, new_shadow_faults=fault,
             shadow_rule=f"hard ({len(a.arm)} seeds)" if hard and not R["within"] else f"advisory ({len(a.arm)} seed{'s' * (len(a.arm) > 1)})", advisory=[] if hard and not R["within"] else flags,
             seeds={n: {m: round(float(100 * np.nanmean(p[m] - r[m]) / np.nanmean(r[m])), 3) for m in cells15} for n, r, p in zip(a.arm, *raw)},
             low_1km=dict(zip(("base", "arm"), mean_side)),
             blended=dict(note="diagnostic only, never in the verdict; weight fitted on the other station folds, seeds averaged", cells=bcells, mean_of_15=dict(zip(("mean", "lo", "hi"), b15)),
                          blend_w=dict(base=W[0], arm=W[1]), blend_w_mean=mean_w(W)),
             served=dict(note="diagnostic only, never in the verdict; fitted steps read other stations; partner nets are trained through 2021", steps=STACK, left_out=sorted(notes), cells=scells,
                         mean_of_15=dict(zip(("mean", "lo", "hi"), s15)), blend_w=dict(base=SW[0], arm=SW[1]), blend_w_mean=mean_w(SW)),
             flight=dict(note="report only, raw members: density-descent landing, 0-30 m rail wind, peak shear, Max-Q proxy", base=mean_card[0]["flight"], arm=mean_card[1]["flight"]),
             trace=TRACE, **(dict(case_set=a.cases, years=[first, last]) if early else {}), seconds=round(time.time() - t0))
    if early:       # its columns below repeat the raw score
        d["served"] = dict(note="not run on b5e: the partner nets trained on these years"); print("served stack not run on b5e, its column repeats the raw score")
    if mask:
        O, N = table(old), table(near); ocells = {m: boot(O, [m]) for m in O}; size = {m: (int(np.isfinite(t).sum()), len(set(st[np.isfinite(t)]))) for m, t in N.items()}
        d["reported"] = dict(note="the cells above and the verdict read 100-300 m wind on reported levels only", version=mask["version"], sha256=mask["sha256"], masked_cells=list(RW.CELLS), levels=RW.counts(mask, z, whole.station.to_numpy(str), H),
                             near_ground={m: dict(zip(("mean", "lo", "hi"), boot(N, [m])), cases=size[m][0], stations=size[m][1], readable=size[m][0] >= RW.MIN_CASES and size[m][1] >= RW.MIN_STATIONS) for m in N})
        d["all_levels"] = dict(note="old score, shown for continuity, never in the verdict", cells=ocells, mean_of_15=dict(zip(("mean", "lo", "hi"), boot(O, cells15))), other_cells_worse=[m for m, v in ocells.items() if m not in named and v[0] > 1 and v[1] > 0])
        print(f"\n100-300 m wind on reported levels only ({mask['version']}, sha256 {mask['sha256'][:16]})\n{'cell':24s} {'REPORTED (decides)':>28s} {'all levels (old, shown)':>30s}")
        for m in RW.CELLS:
            r, o = cells[m], ocells[m]; print(f"{m:24s} {r[0]:+7.2f} % [{r[1]:+6.2f}, {r[2]:+6.2f}] {o[0]:+14.2f} % [{o[1]:+6.2f}, {o[2]:+6.2f}]")
        for m, r in d["reported"]["near_ground"].items():
            print(f"{m:24s} {r['mean']:+7.2f} % [{r['lo']:+6.2f}, {r['hi']:+6.2f}] shown only, {r['cases']} cases, {r['stations']} stations{'' if r['readable'] else ': too few, not read'}")
    print(f"\n{'cell':24s} {'RAW (decides)':>28s} {'blended (diagnostic)':>30s} {'served stack (diagnostic)':>30s}")
    for m in cells:
        r, b, s = cells[m], bcells[m], scells[m]; print(f"{m:24s} {r[0]:+7.2f} % [{r[1]:+6.2f}, {r[2]:+6.2f}] {'worse' if r[1] > 0 else 'better' if r[2] < 0 else 'tie':6s} {b[0]:+7.2f} % [{b[1]:+6.2f}, {b[2]:+6.2f}] {s[0]:+7.2f} % [{s[1]:+6.2f}, {s[2]:+6.2f}]")
    print("blend_w reference -> arm (0 = the raw model needs no help): " + ", ".join(f"{k} {W[0][k]:.2f}->{W[1][k]:.2f}" for k in W[0]))
    print(f"mean of 15 cells: raw {m15[0]:+.2f} %, blended {b15[0]:+.2f} %, served stack {s15[0]:+.2f} %; mean blend_w raw {mean_w(W)}, after the served stack {mean_w(SW)}")
    F = [SC.flat(m["flight"]) for m in mean_card]; print("flight, reference -> arm (report only): " + ", ".join(f"{n} {F[0][k]:.4g}->{F[1][k]:.4g}" for n, k in FLIGHT))
    for f in d["advisory"]:
        print(f"FLAG (advisory, {len(a.arm)} seed{'s' * (len(a.arm) > 1)}: no veto): {f}")
    for q_, r in got:
        print(f"target {q_}: {'shown' if r['ok'] is None else 'ok' if r['ok'] else 'MISSED'}: {r['text']}")
    print(f"    {lab[1]} vs {lab[0]}: {word} raw; {why}"[:900]); print(f"DONE {lab[1]} {word}", flush=True)
    return d


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--row", default="smoke"); p.add_argument("--base", nargs="+"); p.add_argument("--arm", nargs="+"); p.add_argument("--target", default="crps 0-1 km -.5 %")
    p.add_argument("--stations"); p.add_argument("--rule", choices=("within2pct",)); p.add_argument("--models", default=os.path.join("models", "rebuild")); p.add_argument("--ztrop", default=ZTROP)
    p.add_argument("--reported", metavar="FILE", help="judge 100-300 m wind on reported balloon levels only (D-27), e.g. configs/scoring/reported_wind_2019-21_v1.json")
    p.add_argument("--cases", choices=tuple(CASE_YEARS), default="b5", help="b5e = 0x101, 1995-2000, for nets trained with --min-year 2001 (no served stack, no --reported)")
    p.add_argument("--out", required=True); p.add_argument("--smoke", action="store_true", help="a fifth of the cases; without --base / --arm two finished nets")
    a = p.parse_args(argv)
    if a.smoke and not a.arm:
        a.base, a.arm = ["b5_gxs_lr4nf4k_s100"], ["b5_gxs_lr4nf4kb16_s100"]
    if not a.base or not a.arm:
        p.error("--base and --arm are needed")
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    d = run(a); os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "x", encoding="utf-8") as f:
        json.dump(d, f, indent=1)


if __name__ == "__main__":
    main()
