"""V3 s1.200 (+ dr.31) judge: launch-day update of the global climate set on one earlier balloon of the same station
(api kw balloon=, balloon_form=; tempest/output/launch_day.py), served code, tool members.

Rules, set 2026-12-23 in the plan row before this judge was run (s1.200 row; against dr.31's form, balloons 2022-23,
unlocked stations):
  (a) option off = bit for bit (balloon=None against the call without it; a balloon that is not served (48 h, other
      station) = the off set with its flag); on = u, v, T changed only, RH, t2m shift, sp kept, p and rho finite;
  (b) mean over the scored quantities of the CRPS change storm (served "s1200") against dr.31 ("dr31") at least 5 %
      better at 12 h and 2 % at 24 h, none worse with its station-bootstrap range above 0;
  (c) 90 % range of the largest 1 km shear holds in .85-.95 of cases at 12 and at 24 h (storm);
  (d) not offered at 48 h: the served s1200 form leaves a 48 h old balloon unapplied (flag), checked on every 48 h case.
Reported, not judged: storm against none, pattern, uniform (o1 / o2 arms on the same normal); dr.31 against none.
Quantities, CRPS, bootstrap: copies of docs/ideas/upper_levels_2026-12-22/scripts_flight/o2_storm_memory.py.
v3 opt-in --carry FILE (carry_coef.npz of v3_s1200_fit_carry.py): adds arms storm_c (carry factor 0-5 km) and storm_cf
(carry + fresh-size factor 0-5 km); rules (b) and (c) are then judged on each of them instead of the served storm arm
(a) and (d) still on the served form; PASS if either passes (rule in the s1.200 row, set before the v3 run).
usage: v3_s1200_launch_day_judge.py OUT [--per 4] [--n 100] [--bank DIR] [--carry FILE] [--smoke]
"""
import argparse
import json
import os
import sys
import time

sys.path[:0] = [".", "scripts/global"]
import numpy as np
import pandas as pd

from tempest_arknet import api
from tempest.output import launch_day as ld
import v3_s1200_fit_storm as FS

H = np.asarray(api._core.HEIGHTS, float)
NH = api._core.NH
kk = [int(np.argmin(abs(H - h))) for h in np.arange(1000, 18001, 1000)]
dz = np.gradient(H)
w = 8 * np.exp(H / 14400)
k5 = H <= 5000
mid = (H >= 5000) & (H <= 15000)
LAGS = (12, 24, 48)
ARMS = ("none", "dr31", "uniform", "pattern", "storm")
SHEAR = "largest 1 km shear"


def stat(x, x0):
    d = x - x0; e = x[:, :2, kk[1:]] - x[:, :2, kk[:-1]]; s = np.hypot(e[:, 0], e[:, 1]); f = np.hypot(d[:, 0], d[:, 1]); sp = np.hypot(x[:, 0], x[:, 1])
    return {"wind, each height": x[:, :2].reshape(len(x), -1), "T, each height": x[:, 2], "1 km wind steps": e.reshape(len(x), -1),
            "1 km shear, each height": s, SHEAR: s.max(1)[:, None], "top wind speed": sp.max(1)[:, None],
            "largest wind change since balloon, 0-5 km": f[:, k5].max(1)[:, None], "largest wind change since balloon, 5-15 km": f[:, mid].max(1)[:, None],
            "landing 5 km": (x[:, :2, k5] / w[k5] * dz[k5]).sum(2), "landing 18 km": (x[:, :2] / w * dz).sum(2)}


def crps(e, o):
    r = np.sort(e, 0); n = len(e)
    return abs(e - o).mean(0) - (r * (2 * np.arange(1, n + 1) - n - 1)[:, None]).sum(0) / n ** 2


def boot(A, B, st):
    us = np.unique(st); p = np.array([A[st == s].sum() for s in us]); q = np.array([B[st == s].sum() for s in us])
    g = np.random.default_rng(1).multinomial(len(us), np.ones(len(us)) / len(us), 1000)
    r = np.percentile((g @ p) / (g @ q) * 100 - 100, [2.5, 97.5])
    return float(A.sum() / B.sum() * 100 - 100), float(r[0]), float(r[1])


def uvt(atm):
    return np.stack([np.asarray(atm[v], float) for v in ("u", "v", "T")], 1)


def climate(site, t, n, seed, **kw):
    return api._global_climate_set(site, pd.Timestamp(t).tz_localize("UTC"), n, seed, **kw)


def check_a(site, t, n, seed, bal, form):
    """-> (problems list, atm on, flag). Off = bit for bit; on: only u, v, T (and t2m) change, p / rho finite."""
    off, io = climate(site, t, n, seed)
    off2, _ = climate(site, t, n, seed)
    on, ii = climate(site, t, n, seed, balloon=bal, balloon_form=form)
    bad = []
    for k in ("u", "v", "T", "RH", "t2m", "sp", "rh2m", "p", "rho"):
        if not np.array_equal(off[k], off2[k]):
            bad.append(f"off not repeatable: {k}")
        if k in ("RH", "sp", "rh2m") and not np.array_equal(off[k], on[k]):
            bad.append(f"on changed {k}")
    if not (np.isfinite(on["p"]).all() and np.isfinite(on["rho"]).all()):
        bad.append("on p / rho not finite")
    fl = [q for q in ii["quality"] if q.startswith(ld.FLAG)]
    if io["quality"] != [q for q in ii["quality"] if not q.startswith(ld.FLAG)]:
        bad.append("other flags differ")
    return bad, on, off, (fl[0] if fl else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--per", type=int, default=4)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--bank", default=None, help="default api.LAUNCH_DAY_BANK")
    ap.add_argument("--carry", default=None, help="v3: carry_coef.npz -> arms storm_c, storm_cf judged")
    a = ap.parse_args()
    if a.bank:
        api.LAUNCH_DAY_BANK = a.bank
    if os.path.exists(a.out + ".json"):
        raise SystemExit(f"{a.out}.json exists: not overwritten")
    M = ld.load(api.LAUNCH_DAY_BANK)
    CF = dict(np.load(a.carry)) if a.carry else None
    arms = ARMS + (("storm_c", "storm_cf") if CF else ())
    judged = ("storm_c", "storm_cf") if CF else ("storm",)
    ga = api._global_runtime(api.GLOBAL_BUNDLE)
    st = FS.stations()
    if a.smoke:
        st = [q for k in range(len(M["E"])) for q in [r for r in st if ld.belt(M, r[1]) == k][:3]]
    rng = np.random.default_rng(1201)
    S, C, ST, A_bad, D_bad, nflag, t0 = {}, {}, {l: [] for l in LAGS}, [], [], {}, time.time()
    for si, (s, la, lo, el, d) in enumerate(st):
        site = api.LaunchSite(s, la, lo, el)
        b = ld.belt(M, la)
        for l in LAGS:
            for i, j in FS.pairs(d, l, (2022, 2023), a.per, rng):
                xa = FS.full_on_H(d, i)
                if xa is None:
                    continue
                bal = FS.profile(d, i)
                tj = pd.Timestamp(d["time"][j].astype("M8[h]"))
                truth = FS.full_on_H(d, j)
                seed = 31 + si
                bad, on_s, off, fl_s = check_a(site, tj, a.n, seed, bal, "s1200")
                if l == 48:
                    if fl_s is None or "not-applied" not in fl_s or not all(np.array_equal(on_s[k], off[k]) for k in ("u", "v", "T", "t2m")):
                        D_bad.append(f"{s} {tj}: 48 h applied ({fl_s})")
                elif fl_s is None or "not-applied" in fl_s:
                    bad.append(f"s1200 not applied: {fl_s}")
                on_d, idd = climate(site, tj, a.n, seed, balloon=bal, balloon_form="dr31")
                fl_d = [q for q in idd["quality"] if q.startswith(ld.FLAG)]
                if not fl_d or "not-applied" in fl_d[0]:
                    bad.append(f"dr31 not applied: {fl_d}")
                if bad:
                    A_bad.append(f"{s} {tj} {l}h: {bad}")
                x1 = uvt(off)
                y = ld.balloon_levels(bal, H)
                m0 = FS.members(ga, la, lo, el, bal["time_utc"], api.LAUNCH_DAY_NORMAL_N, seed + 1200).mean(0)
                lag_s = min(ld.LAGS, key=lambda q: abs(l - q))
                X = {"none": x1, "dr31": uvt(on_d),
                     "uniform": ld.update_s1200(x1, m0, y, lag_s, la, M, arm="uniform"),
                     "pattern": ld.update_s1200(x1, m0, y, lag_s, la, M, arm="pattern"),
                     "storm": uvt(on_s) if l != 48 else ld.update_s1200(x1, m0, y, lag_s, la, M, arm="storm")}
                if CF:
                    ca, fs = ld.carry_factors(CF, lag_s, b, H)
                    X["storm_c"] = ld.update_s1200(x1, m0, y, lag_s, la, M, arm="storm", carry=ca)
                    X["storm_cf"] = ld.update_s1200(x1, m0, y, lag_s, la, M, arm="storm", carry=ca, fresh=fs)
                T = stat(truth[None], xa)
                ST[l].append(s)
                for arm, Xa in X.items():
                    G = stat(Xa, xa)
                    for Q in G:
                        S.setdefault((l, Q, arm), []).append(float(crps(G[Q], T[Q][0]).mean()))
                        u, o = np.percentile(G[Q], [5, 95], axis=0)
                        C.setdefault((l, Q, arm), []).append(float(((T[Q][0] >= u) & (T[Q][0] <= o)).mean()))
        if si % 25 == 0:
            print(f"  {si + 1}/{len(st)} stations {time.time() - t0:.0f}s cases " + " ".join(f"{l}h:{len(v)}" for l, v in ST.items()), flush=True)
    R, why = {"a_problems": A_bad[:20], "d_problems": D_bad[:20], "cases": {l: len(v) for l, v in ST.items()}}, []
    why_arm = {}
    if A_bad:
        why.append(f"(a) {len(A_bad)} cases")
    if D_bad:
        why.append(f"(d) {len(D_bad)} cases applied at 48 h")
    for l in LAGS:
        st_ = np.array(ST[l])
        if len(st_) == 0:
            why.append(f"no cases at {l} h"); continue
        Qs = list(dict.fromkeys(k for q, k, _ in S if q == l))
        rl = {}
        print(f"== balloon {l} h old: {len(st_)} pairs, {len(set(st_))} stations. CRPS change of storm against each arm [range] | 90 % holds per arm", flush=True)
        for Q in Qs:
            Av = {arm: np.array(S[l, Q, arm]) for arm in arms}
            rl[Q] = {f"storm/{arm}": boot(Av["storm"], Av[arm], st_) for arm in ARMS if arm != "storm"}
            for j_ in (judged if CF else ()):
                rl[Q][f"{j_}/dr31"] = boot(Av[j_], Av["dr31"], st_)
                rl[Q][f"{j_}/storm"] = boot(Av[j_], Av["storm"], st_)
            rl[Q]["dr31/none"] = boot(Av["dr31"], Av["none"], st_)
            rl[Q]["cov90"] = {arm: float(np.mean(C[l, Q, arm])) for arm in arms}
            print(f"  {Q:44s} " + " ".join(f"{k} {v[0]:+6.1f} [{v[1]:+.1f},{v[2]:+.1f}]" for k, v in rl[Q].items() if k != "cov90")
                  + " | " + " ".join(f"{v:.2f}" for v in rl[Q]["cov90"].values()), flush=True)
        mean = {k: float(np.mean([rl[Q][k][0] for Q in Qs])) for k in rl[Qs[0]] if k != "cov90"}
        print(f"  mean: " + " ".join(f"{k} {v:+.2f}" for k, v in mean.items()), flush=True)
        R[f"{l}h"] = dict(quantities=rl, mean=mean)
        if l in (12, 24):
            need = -5.0 if l == 12 else -2.0
            for j_ in judged:
                wj = why_arm.setdefault(j_, [])
                if not mean[f"{j_}/dr31"] <= need:
                    wj.append(f"(b) {l} h mean {j_}/dr31 {mean[f'{j_}/dr31']:+.2f} % (rule {need:+.0f})")
                worse = [Q for Q in Qs if rl[Q][f"{j_}/dr31"][1] > 0]
                if worse:
                    wj.append(f"(b) {l} h {j_} worse than dr31: {worse}")
                cv = rl[SHEAR]["cov90"][j_]
                if not .85 <= cv <= .95:
                    wj.append(f"(c) {l} h {j_} largest 1 km shear cov90 {cv:.3f}")
    ok_arms = [j_ for j_ in judged if not why_arm.get(j_)]
    if not ok_arms:
        for j_ in judged:
            why.extend(why_arm.get(j_, []))
    R["passing_arms"] = ok_arms
    R["pass"] = not why
    R["why"] = why
    R["secs"] = round(time.time() - t0)
    tmp = a.out + ".json.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(R, f, indent=1, default=str)
    os.replace(tmp, a.out + ".json")
    print("s1.200 verdict:", json.dumps({"pass": R["pass"], "why": why, "cases": R["cases"],
                                         **{f"{l}h_mean": R.get(f"{l}h", {}).get("mean") for l in LAGS}}), flush=True)


if __name__ == "__main__":
    main()
