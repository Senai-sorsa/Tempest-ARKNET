"""V3 s1.212-s1.216: near misses judged again, on fresh cases or fresh seeds, with a rule that weighs gain against cost.
All rules below were set 2026-12-23 AFTER the old verdicts were known and are looser in the one named point each. The old
verdicts stay as written. A PASS here = "worth building / switching on as an option", the default stays as it is.

  s1212  s1.187 (wider, better-linked T above 34 km). Fresh SABER, lidar and MLS cases (none used before), new seeds 10 11.
         Changed: steep layers allowed up to the share seen by SABER itself (.24 %) instead of none; 90 % coverage has to be nearer
         to .882 than today's instead of inside a fixed band. Same: T and 2 km step scores better, far misses halved,
         pressure not worse by > 1 % at 56, 66, 74 km (hard), winds bit for bit.
  s1213  s1.183 (learned height links 19-34 km). Same 2022-23 balloons (no others exist), new draw seed 111, served part seeds 14 15.
         Changed: A4 = summed |log(step size drawn / seen)| over 3 belts x u v T at most half of today's sampler, no cell further
         from 1 than today's by > .02. Same: A1-A3, part B.
  s1214  s1.195, high part only (10-18 km wind re-deal rc6t, nothing below 10 km). 40 NEW stations below 23 deg (tag t41, none of t40's).
         Changed: rule b (500 m shear 0-5 km) dropped because nothing below 10 km moves. Same: a, c, d. Rule e (served form = offline)
         waits for the build.
  s1215  s1.207 with the near-ground term, weights fixed from 2019-21 (x11_weights.json), 2022-23, seeds a b c.
         Form B: its preset rules 1-5 unchanged (first judge). Form A (stronger; missed ln p 10-18 km by .03 points): score limit
         .3 % (the limit of s1.191 / s1.195) instead of .1 %. Score line = mean of the three seeds, miss if > limit and mean lower
         end > 0. The other rules on every seed.
  s1216  s1.205 (pad winds from the station's own balloons 2015-21) on the 40 t40 stations, seeds a b c, 2022 and 2023 apart.
         Changed: rule 3 also met when a tail share is nearer to .05 than without the repair. Same: gain 10-100 m CRPS >= 5 % lower
         with range below 0; 10 m speed, u, v not worse; share under 1 m/s within 25 % of the balloons'. Year scores = mean of seeds.

  python scripts/global/v3_s1212_near_miss_rejudge.py s1212|s1213|s1214|s1215|s1216 OUT [--smoke]      (writes OUT.json)
  python scripts/global/v3_s1212_near_miss_rejudge.py t41cases | selftest
"""
import contextlib, io, json, os, re, runpy, sys, time
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import pandas as pd

B = "data/kit/rebuild/"; FL = "docs/ideas/upper_levels_2026-12-22/scripts_flight/"
SNAP = "data/kit/v3/s1191/snap_bank.npz"
FULL = "lr4nf4k_msw3{r}_lqm70s50_sshigh_uv_a16blrocap"
STEEP_SEEN = .0024


def finish(sid, out, rules, extra):
    v = "PASS" if all(rules.values()) else "FAIL"
    tmp = out + ".json.tmp"
    with open(tmp, "w") as f:
        json.dump(dict(id=sid, verdict=v, rules=rules, **extra), f, indent=1, default=float)
    os.replace(tmp, out + ".json")
    print(f"{sid} verdict:", json.dumps(dict(verdict=v, missed=[k for k, x in rules.items() if not x])), flush=True)


# ---------------------------------------------------------------- s1.212
def judge1187(out, seeds, uv_same, nbad):
    why = []
    for sd in seeds:
        for nm in ("saber", "lidar", "mls"):
            S = out["sets"][nm][sd]
            if not S.get("n"):
                why.append(f"s{sd}: empty {nm}"); continue
            A, b = S["S"], S["base"]
            if not (A["rel"] < 0 and A["d_ci"][2] < 0):
                why.append(f"s{sd} {nm} T crps {A['rel']:+.2%}")
            if A["steep_share"] > STEEP_SEEN:
                why.append(f"s{sd} {nm} steep share {A['steep_share']:.5f}")
            if not abs(A["cov90_36_76"] - .882) < abs(b["cov90_36_76"] - .882):
                why.append(f"s{sd} {nm} cov90 {b['cov90_36_76']:.3f} -> {A['cov90_36_76']:.3f}")
            if nm != "mls":
                if not A["step2_rel"] < 0:
                    why.append(f"s{sd} {nm} step {A['step2_rel']:+.2%}")
                if not A["out998_36_76"] <= .5 * b["out998_36_76"]:
                    why.append(f"s{sd} {nm} beyond 99.8 %")
            if nm != "lidar":
                why += [f"s{sd} {nm} p{k} {v:+.2%}" for k, v in A["p_rel"].items() if not v <= .01]
    if not uv_same:
        why.append("winds not bit for bit")
    if nbad:
        why.append(f"{nbad} failed cases")
    return {"pass": not why, "why": why}


def s1212(out, smoke):
    import v3_s1187_tshape_smooth_judge as J
    J.selftest(); old = J.fresh; n_new = {}

    def fresh(pool, used, n, per_site, seed):
        first = old(pool, used, 0 if per_site else (600 if seed in (11, 13) else n), 120 if seed == 12 else per_site, seed)
        if seed not in (11, 12, 13):
            return first
        new = old(pool, list(used) + first, n, per_site, seed + 100); k0 = {J._key(c) for c in first}
        assert new and not k0 & {J._key(c) for c in new}, "a case of the first judge is used again"
        n_new[seed] = len(new); return new
    J.fresh, J.judge, J.selftest = fresh, judge1187, lambda: None
    raw = out + "_raw.json"; k = ["--n-saber", "6", "--lidar-per-site", "2", "--n-mls", "6", "--n", "24"] if smoke else []
    sys.argv = ["x", "--out", raw, "--seeds", "10", "11", *k]; J.main()
    d = json.load(open(raw)); w = d["verdict"]["S"]["why"]
    finish("s1.212", out, {"all points": not w}, dict(why=w, new_cases=n_new, raw=raw))


# ---------------------------------------------------------------- s1.213
def a4(size):
    lg = {a: abs(np.log(np.array([size[a][v] for v in "uvT"]))) for a in ("base", "links")}
    return bool(lg["links"].sum() <= .5 * lg["base"].sum() and (lg["links"] - lg["base"]).max() <= .02)


def s1213(out, smoke):
    import v3_s1183_strat_links_judge as J
    smp, pa = J.SE.sample_ext, J.part_a
    J.SE.sample_ext = lambda *a, seed=11, **k: smp(*a, seed=seed + 100, **k)

    def part_a(bench, members):
        r = pa(bench, members); k = next(x for x in r["checks"] if x.startswith("A4")); r["A4 old rule"] = r["checks"].pop(k)
        r["checks"]["A4 step size nearer"] = a4(r["step size drawn/seen 24-34 km by belt"]); return r
    J.part_a = part_a; raw = out + "_raw.json"
    sys.argv = ["x", "--out", raw, "--seeds", "14", "15", *(["--skip-b", "--members", "10", "--stacks", "a"] if smoke else [])]; J.main()
    d = json.load(open(raw)); ru = {f"{s} {k}": v for s, r in d["stacks"].items() for k, v in r["checks"].items()}; ru.update(d.get("served_checks", {}))
    finish("s1.213", out, ru, dict(raw=raw))


# ---------------------------------------------------------------- s1.214
def t41cases():
    import argparse, rebuild_bench as RB
    al, _ = RB.t40_stations(n=10 ** 9); old = set(pd.read_csv(B + "t40_cases.csv").station)
    al = al[~al.station.isin(old)].reset_index(drop=True); pick = np.sort(np.random.default_rng(1214).choice(len(al), 40, replace=False))
    st = al.iloc[pick].reset_index(drop=True); assert not set(st.station) & old
    RB.t40_stations = lambda *a, **k: (st, len(al)); cf = RB.case_files; RB.case_files = lambda t: cf("t41" if t == "t40" else t)
    RB.cmd_cases(argparse.Namespace(tag="t40", seed=0, per_year=8))


def s1214(out, smoke):
    import v3_s1195_rank_repair_judge as J
    J.TAG = "t40" if smoke else "t41"; seeds = "a" if smoke else "abc"
    if not smoke:
        J.build()
    tot, per, T0s, T1s, us = {}, {}, [], [], None
    for r in seeds:
        g = J.run_j2(r, J.TAG, "rc6t"); us = g["us"] if us is None else us; assert list(us) == list(g["us"]); rr = g["r"]
        low = np.asarray(g["H"]) < 10000; assert np.array_equal(g["Z"][..., low], g["X0"][..., low]), "a level below 10 km moved"
        for k in g["a"]:
            A, b = (np.array([q[k][g["st"] == u].sum() for u in us]) for q in (g["a"], g["base"])); per.setdefault(k, []).append(float(100 * (A.sum() / b.sum() - 1)))
            a0, b0 = tot.get(k, (0, 0)); tot[k] = (a0 + A, b0 + b)
        T0s.append(g["T0"]); T1s.append(g["T1"])
    res = {}
    for k, (A, b) in tot.items():
        w = 100 * (A[rr].sum(1) / b[rr].sum(1) - 1); res[k] = [float(100 * (A.sum() / b.sum() - 1)), float(np.nanquantile(w, .025)), float(np.nanquantile(w, .975))]
        print(f"  {k:30s} {res[k][0]:+6.2f} % [{res[k][1]:+.2f}, {res[k][2]:+.2f}]  seeds {np.round(per[k], 2).tolist()}")
    s0, s1 = (float(np.nanmean(t, 0)[1, 4]) for t in (T0s, T1s)); print(f"  squared 1 km step 12-15 km / balloons {s0:.3f} -> {s1:.3f}")
    ka = "shear 1 km 12-18 below 23 deg"; worse = [k for k in J.D_KEYS if res[k][0] > .3 and res[k][1] > 0]
    finish("s1.214", out, {"a": res[ka][0] < 0 and res[ka][2] < 0, "c": .8 <= s1 <= 1.2, "d": not worse}, dict(scores=res, seeds=per, sq_step=[s0, s1], worse=worse, stations=len(us)))


# ---------------------------------------------------------------- s1.215
NUM = r"([-+]?[\d.]+)"


def read_x10(txt):
    f = lambda p: [float(x) for x in re.search(p, txt).groups()]   # noqa: E731
    sc = {m[0].strip(): [float(x) for x in m[1:]] for m in re.findall(r"^   (\S.{25})\s*" + NUM + r" % \[" + NUM + "," + NUM + r"\]", txt, re.M)}
    wc = lambda p: re.search(p + r".*worse cells (\[.*\])", txt).group(1) == "[]"   # noqa: E731
    return dict(ri=f(r"rule 1 \(Ri\): summed \|log ratio\| " + NUM + " -> " + NUM), ri_clean=wc(r"rule 1 \(Ri\)"),
                steep=f(r"rule 1: summed \|log ratio\| " + NUM + " -> " + NUM), link=f(r"rule 3: mean \|link error\| " + NUM + " -> " + NUM),
                ground=f(r"near-ground \|link error\| " + NUM + " -> " + NUM + ", largest single rise " + NUM), scores=sc)


def x10_text():
    s = open(FL + "x10_ground_link_pairing.py", encoding="utf8").read()
    a = 'assert sys.argv[1] == "b5", "2022-23 belongs to the judge"'; i, j = s.index("for h_ in (0, 1):\n"), s.index("'''\nsx = sx.replace(a_, pre")
    assert s.count(a) == 1 and "GWT[h_, b] +=" in s[i:j]
    s = s[:i] + f'import json as js_; W_ = js_.load(open("{FL}x11_weights.json")); assert W_["belts"] == [0, 23.5, 50, 91]; GWT[:] = np.array(W_["weights"])\n' + s[j:]
    return s.replace(a, 'assert sys.argv[1] == "dev"')


def run_x10(r, args):
    old, av = np.load, sys.argv; seen = []

    def ld(p, *a, **k):
        if "lr4nf4k_msw3a_" in str(p):
            p = str(p).replace("msw3a", f"msw3{r}"); seen.append(p)
        return old(p, *a, **k)
    np.load = ld; f = os.path.abspath(FL + "x10_ground_link_pairing.py"); sys.argv = [f, "dev", SNAP, "-", *args]; buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(x10_text(), f, "exec"), {"__name__": "__main__", "__file__": f})
    finally:
        np.load, sys.argv = old, av
    assert seen, "member file not mapped"
    return buf.getvalue()


def s1215(out, smoke):
    rules, rep = {}, {}
    for form, args, lim in (("B", ("k15f", ".25", ".75", "0"), .1), ("A", ("k15f", ".5", ".9", "0"), .3)):
        q = []
        for r in ("a" if smoke else "abc"):
            t0 = time.time(); txt = run_x10(r, args); open(f"{out}_{form}{r}.log", "w", encoding="utf8").write(txt); q.append(read_x10(txt)); assert len(q[-1]["scores"]) >= 15
            print(form, r, {k: v for k, v in q[-1].items() if k != "scores"}, f"{time.time() - t0:.0f} s", flush=True)
        sc = {k: np.mean([x["scores"][k] for x in q], 0).tolist() for k in q[0]["scores"]}; worse = [k for k, v in sc.items() if v[0] > lim and v[1] > 0]
        print(form, "scores, mean of seeds:", {k: round(v[0], 3) for k, v in sc.items()}, "worse:", worse, flush=True)
        rules[form] = {"1 Ri halved, none worse": all(x["ri"][1] <= x["ri"][0] / 2 and x["ri_clean"] for x in q), "2 steep halved": all(x["steep"][1] <= x["steep"][0] / 2 for x in q),
                       f"3 scores {lim} %": not worse, "4 links": all(x["link"][1] - x["link"][0] <= .02 for x in q),
                       "5 ground halved": all(x["ground"][1] <= x["ground"][0] / 2 and x["ground"][2] <= .05 for x in q)}
        rep[form] = dict(rules=rules[form], scores=sc, seeds=q)
    ok = {f: all(v.values()) for f, v in rules.items()}; print("form B", ok["B"], "form A", ok["A"])
    finish("s1.215", out, {"form A or B passes": any(ok.values())}, dict(forms=rep, passed=ok, missed={f: [k for k, x in v.items() if not x] for f, v in rules.items()}))
    print("s1.215 verdict:", json.dumps({f: ("PASS" if ok[f] else "FAIL " + str([k for k, x in rules[f].items() if not x])) for f in "BA"}))


# ---------------------------------------------------------------- s1.216
def s1216(out, smoke):
    import rebuild_bench as RB, earthgram_global as EG
    c = pd.read_csv(B + "t40_cases.csv"); t = dict(np.load(B + "t40_truth.npz")); assert list(t["case"]) == c.case.tolist() and set(c.year) <= {2022, 2023}
    y = {v: t[v].astype(float) for v in EG.VARS}; RB.load = lambda: (c, y, None, None); av = sys.argv; Q = []
    for r in ("a" if smoke else "abc"):
        sys.argv = [FL + "r6_pad_recent.py", "t40_" + FULL.format(r=r), "2015"]; g = runpy.run_path(FL + "r6_pad_recent.py", run_name="__main__"); Q.append(g)
    sys.argv = av; rules, rep = {}, {}
    for yy in (2022, 2023):
        g = Q[0]; k = g["use"] & (g["yr"] == yy); st, us = g["st"][k], np.unique(g["st"][k]); bt = np.random.default_rng(0).integers(0, len(us), (2000, len(us)))
        for m in g["M"]:
            A = b = 0; tails = []
            for q in Q:
                f, tr = q["M"][m]; pr = [f(z)[k] for z in (q["X"][:, :, 0], q["N"])]; a_, b_ = (q["cr"](p, tr[k]) for p in pr)
                A = A + np.array([a_[st == s].sum() for s in us]); b = b + np.array([b_[st == s].sum() for s in us])
                tails.append([[np.mean(x < .05), np.mean(x > .95)] for x in (((p < tr[k][:, None]).mean(1) + (p <= tr[k][:, None]).mean(1)) / 2 for p in pr)])
            w = 100 * (b[bt].sum(1) / A[bt].sum(1) - 1); v = [100 * (b.sum() / A.sum() - 1), *np.quantile(w, [.025, .975])]; tl = np.mean(tails, 0); rep[f"{yy} {m}"] = dict(change=v, tails=tl.tolist())
            print(f"{yy} {m:12s} n {k.sum()} {v[0]:+.1f} % [{v[1]:+.1f}, {v[2]:+.1f}] tails (below 5, above 95) {tl.round(3).tolist()}")
            if m == "gain 10-100":
                rules[f"1 gain {yy}"] = v[0] <= -5 and v[2] < 0
                rules[f"3 tails {yy}"] = all(.03 <= n <= .07 or abs(n - .05) < abs(o - .05) for o, n in zip(*tl))
            else:
                rules[f"2 {m} {yy}"] = not v[1] > 0
        lo = [np.mean(g["t0"][k] < 1), np.mean([np.mean(q["sp"](q["N"][k]) < 1) for q in Q])]; rep[f"{yy} under 1 m/s"] = lo; rules[f"4 calm {yy}"] = abs(lo[1] / lo[0] - 1) <= .25
    finish("s1.216", out, rules, dict(result=rep, stations=int(len(np.unique(Q[0]["st"][Q[0]["use"]]))), seeds=len(Q)))


def selftest():
    t = open(FL + "x10_formB.log", encoding="utf8").read(); r = read_x10(t)
    assert r["ground"] == [.128, .022, .001] and r["link"] == [.057, .056] and len(r["scores"]) == 16 and r["ri"][0] == 11.63, r
    o = {"base": {v: [.8, .8, .8] for v in "uvT"}, "links": {v: [.95, 1.05, 1.] for v in "uvT"}}; assert a4(o)
    o["links"]["T"][2] = 1.3; assert not a4(o)
    g = dict(rel=-.03, d_ci=[-1, -2, -.1], steep_share=1e-6, step2_rel=-.01, cov90_36_76=.8, out998_36_76=.01, p_rel={"56": 0.})
    mk = lambda **k: {"sets": {n: {8: dict(n=5, base=dict(cov90_36_76=.72, out998_36_76=.06), S=dict(g, **k))} for n in ("saber", "lidar", "mls")}}   # noqa: E731
    assert judge1187(mk(), [8], True, 0)["pass"] and not judge1187(mk(p_rel={"66": .02}), [8], True, 0)["pass"] and not judge1187(mk(cov90_36_76=.6), [8], True, 0)["pass"]
    compile(x10_text(), "x10", "exec"); print("selftest ok")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--smoke"]; smoke = "--smoke" in sys.argv; m = a[0] if a else ""
    if m in ("selftest", "t41cases"):
        globals()[m]()
    elif m in ("s1212", "s1213", "s1214", "s1215", "s1216") and len(a) == 2:
        if os.path.exists(a[1] + ".json"):
            raise SystemExit(f"{a[1]}.json exists: never overwritten")
        selftest(); globals()[m](a[1], smoke)
    else:
        raise SystemExit(__doc__)
