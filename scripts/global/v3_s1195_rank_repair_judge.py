"""V3 s1.195 judge (CPU, offline + served form): repair low_rc6t of the recipe's wind rank-order step on 40 NEW tropical stations.
Bench tag t40 (rebuild_bench.py cases --tag t40 --per-year 8; 40 of the 169 j4_new_stations below 23 deg, seed 1195, 2022-23 only),
inference only: t40 benches of gxs_lr4nf4k_s100/200/300, gxs_lr4nf4kb16_s100/200/300, i5e_base (laneE_t18bench.sh).

  build   the full recipe on t40 from arrays, seeds a b c (a = s100 first, b = s200, c = s300), with the bench numerics:
          3-seed mean-swap (4k and 16k) -> lapse map w .7 split .5 (table data/kit/v3/e0/lqm_lr4nf4k_msw3<r>.npz)
          -> SimSchaake high on u, v (bank fit on b5_<first seed>) -> a16 -> 50/50 blend with i5e_base -> T re-order (b5 <= 2021 fit) -> cap.
          Files t40_lr4nf4k_msw3<r>[...]; never overwritten. selftest: the same code on dev rebuilds the adopted dev files bit for bit.
  judge   for r in a b c: j2_rank_templates.py (another session's script, run unchanged via runpy, NOSS=1, variant low_rc6t,
          snap bank data/kit/v3/s1191/snap_bank.npz, balloons <= 2021) with the dev file names mapped to the t40 files; then
          tempest/output/rank_repair.low_rc6t (served form) on every case, same seed, compared with j2's output bit for bit.
Rules (plan row s1.195, set 2026-12-23 before any run on these stations), full recipe against the same recipe with the repair:
  (a) largest 1 km wind change 12-18 km better, mean of the three seeds, station range below 0;
  (b) largest 500 m change 0-5 km better, range below 0;
  (c) squared 1 km steps at 12-15 km .80-1.20 of the balloons' (below 23 deg; mean of the seeds);
  (d) no u, v band, landing 5 / 18 km, strongest wind or variogram worse by > .3 % with range above 0;
  (e) offline and served form equal bit for bit with a fixed seed.
Miss = the recipe step stays. Station range: the j2 bootstrap (1000 station draws, seed 0) on the seed-summed station totals.

  python scripts/global/v3_s1195_rank_repair_judge.py build
  python scripts/global/v3_s1195_rank_repair_judge.py judge OUT_PREFIX
  python scripts/global/v3_s1195_rank_repair_judge.py selftest
  python scripts/global/v3_s1195_rank_repair_judge.py check_high OUT [TAG]   (s1.214: high_rc6t == j2 rc6t bit for bit, tag t41)
"""
import json, os, re, runpy, sys, tempfile, time
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import pandas as pd

B = "data/kit/rebuild/"; TAG = "t40"
J2 = "docs/ideas/upper_levels_2026-12-22/scripts_flight/j2_rank_templates.py"
SNAP = "data/kit/v3/s1191/snap_bank.npz"
SEEDS = {"a": (100, 200, 300), "b": (200, 100, 300), "c": (300, 100, 200)}
FULL = "lr4nf4k_msw3{r}_lqm70s50_sshigh_uv_a16blrocap"
V = ("u", "v", "T")
D_KEYS = [f"{n} {a}-{b} km" for n in "uv" for a, b in ((0, 1), (1, 5), (5, 12), (12, 18))] + ["landing 5 km", "landing 18 km", "top wind", "vario u", "vario v"]


def ld(name):
    z = np.load(B + name + ".npz")
    return z["case"], {v: z[v] for v in V}


def save(name, case, x):
    out = B + name + ".npz"; assert not os.path.exists(out), f"{out} exists (never overwrite)"
    tmp = out + ".tmp.npz"; np.savez_compressed(tmp, case=case, **{v: np.asarray(x[v]).astype(np.float32) for v in V}); os.replace(tmp, out)


def chain(pre, r, cases):
    """The full recipe from the bench member files of prefix pre ('' = dev, 't40_') -> {stage name: {v: array}}, case list."""
    import v3_lapse_map as LM, v3_post_stack as PS
    from tempest.output import v3_post as VP
    from v3_base_blend import blend
    h = PS._H(); s = SEEDS[r]
    c0, x4 = zip(*[ld(f"{pre}gxs_lr4nf4k_s{k}") for k in s]); c1, x16 = zip(*[ld(f"{pre}gxs_lr4nf4kb16_s{k}") for k in s])
    case = c0[0]; assert all(list(c) == list(case) for c in c0 + c1) and list(case) == cases.case.astype(str).tolist()
    st = {}
    st[f"lr4nf4k_msw3{r}"] = m4 = VP.meanswap(list(x4)); st[f"lr4nf4kb16_msw3{r}"] = m16 = VP.meanswap(list(x16))
    tab = VP.lapse_table(os.path.join("data", "kit", "v3", "e0", f"lqm_lr4nf4k_msw3{r}.npz"))
    k = LM.classes(cases, by_lat=max(tab) > 3); assert set(np.unique(k)) <= set(tab)
    lq = {"u": m4["u"], "v": m4["v"], "T": LM.apply(m4["T"].astype(float), VP.heights(), k, tab, .7, None, .5).astype(m4["T"].dtype)}
    st[f"lr4nf4k_msw3{r}_lqm70s50"] = lq
    with tempfile.TemporaryDirectory() as d:
        VP.fit_bank(f"gxs_lr4nf4k_s{s[0]}", os.path.join(d, "bank.npz")); bank = VP.load_bank(os.path.join(d, "bank.npz"))
    uv = VP.simschaake(lq, bank, ("u", "v")); st[f"lr4nf4k_msw3{r}_lqm70s50_sshigh_uv"] = uv
    x = {v: np.asarray(uv[v]).astype(np.float32).astype(float) for v in V}   # as make(): the stage is read back from its float32 file
    x = PS.aloft16(x, {v: m4[v].astype(float) for v in V}, {v: m16[v].astype(float) for v in V}, h)
    bb = ld(f"{pre}i5e_base")[1]; x = {v: blend(x[v], bb[v].astype(float), h) for v in V}
    cf = pd.read_csv(B + "b5_cases.csv"); kk = (cf.year <= 2021).to_numpy(); t = np.load(B + "b5_truth.npz")
    cb, xf = PS._members(f"b5_lr4nf4k_msw3{r}"); assert list(cb) == cf.case.astype(str).tolist() == list(t["case"])
    x = {**x, "T": PS.reorder_T(x["T"], cases.lat.to_numpy(), cases.station.to_numpy(), xf["T"][kk], t["T"][kk].astype(float),
                                 cf.lat.to_numpy()[kk], cf.station.to_numpy()[kk], h, PS._G())}
    x = {**x, "T": PS.cap_T(x["T"], h)}
    st[FULL.format(r=r)] = x
    return st, case


def build():
    c = pd.read_csv(B + f"{TAG}_cases.csv")
    for r in "abc":
        if os.path.exists(B + f"{TAG}_" + FULL.format(r=r) + ".npz"):
            print(r, "built already"); continue
        st, case = chain(f"{TAG}_", r, c)
        for n, x in st.items():
            if not os.path.exists(B + f"{TAG}_{n}.npz"):
                save(f"{TAG}_{n}", case, x)
        print("built", r, "stages", list(st), flush=True)


def run_j2(r, tag=TAG, variant="low_rc6t"):
    """j2 unchanged, NOSS=1, variant low_rc6t, on the tag's cases: RB.load -> the tag's cases and truth, dev member files -> tag files."""
    import rebuild_bench as RB, earthgram_global as EG
    c = pd.read_csv(B + f"{tag}_cases.csv"); t = dict(np.load(B + f"{tag}_truth.npz")); assert list(t["case"]) == c.case.tolist()
    y = {v: t[v].astype(float) for v in EG.VARS}
    old_load, old_np, old_argv, old_env = RB.load, np.load, sys.argv, os.environ.get("NOSS")
    seen = []

    def np_load(p, *a, **k):
        d, f = os.path.split(str(p))
        if os.path.normpath(d) == os.path.normpath(B) and re.match(r"(lr4nf4k|i5e_base)", f):
            p = os.path.join(d, f"{tag}_{f}"); seen.append(f)
        return old_np(p, *a, **k)
    RB.load = lambda: (c, y, None, None); np.load = np_load; os.environ["NOSS"] = "1"
    sys.argv = [J2, tag, FULL.format(r=r), SNAP, variant]
    try:
        g = runpy.run_path(J2, run_name="__main__")
    finally:
        RB.load, np.load, sys.argv = old_load, old_np, old_argv
        if old_env is None:
            os.environ.pop("NOSS", None)
        else:
            os.environ["NOSS"] = old_env
    assert g["v"] == variant and len(g["c"]) == len(g["Z"]), f"j2 did not end on {variant}"
    print("j2 read (mapped to t40):", sorted(set(seen)), flush=True)
    return g


def served_check(g, r, high=False):
    """high=True (s1.214): rank_repair.high_rc6t against j2 variant rc6t; else low_rc6t against low_rc6t."""
    from tempest.output import rank_repair as RR
    tb = RR.template_bank(r); n_bad = 0; worst = 0.
    for i in range(len(g["c"])):
        if high:
            o = RR.high_rc6t(g["X0"][i], g["TM"][i], g["la"][i], g["lo"][i], g["doy"][i], g["lst"][i], tb, g["B"],
                             lim=g["lim"], station=g["st"][i], time=g["tm"][i], H=g["H"])
        else:
            o = RR.low_rc6t(g["X0"][i], g["TM"][i], g["la"][i], g["lo"][i], g["doy"][i], g["lst"][i], tb, g["B"], np.random.default_rng([1, i]),
                            lim=g["lim"], station=g["st"][i], time=g["tm"][i], H=g["H"])
        if not np.array_equal(o, g["Z"][i]):
            n_bad += 1; worst = max(worst, float(np.nanmax(abs(o.astype(float) - g["Z"][i]))))
    return n_bad, worst


def judge(out):
    t0 = time.time(); per = {}; tot = {}; T0s, T1s = [], []; us = rr = None; e_bad = {}
    for r in "abc":
        g = run_j2(r); nb, wd = served_check(g, r); e_bad[r] = dict(cases=len(g["c"]), differ=nb, max_abs=wd)
        print(f"seed {r}: served vs offline differ on {nb} of {len(g['c'])} cases (max |diff| {wd:.3g}); {time.time() - t0:.0f} s", flush=True)
        if us is None:
            us, rr = g["us"], g["r"]
        assert list(g["us"]) == list(us), "station list differs between seeds"
        st = g["st"]; per[r] = {}
        for k in g["a"]:
            A = np.array([g["a"][k][st == u].sum() for u in us]); B0 = np.array([g["base"][k][st == u].sum() for u in us])
            per[r][k] = float(100 * (A.sum() / B0.sum() - 1))
            a0, b0 = tot.get(k, (0, 0)); tot[k] = (a0 + A, b0 + B0)
        T0s.append(g["T0"]); T1s.append(g["T1"])
    res = {}
    for k, (A, B0) in tot.items():
        w = 100 * (A[rr].sum(1) / B0[rr].sum(1) - 1)
        res[k] = dict(pct=float(100 * (A.sum() / B0.sum() - 1)), lo=float(np.nanquantile(w, .025)), hi=float(np.nanquantile(w, .975)), seeds=[per[r][k] for r in "abc"])
    T0, T1 = np.nanmean(T0s, 0), np.nanmean(T1s, 0); row = 1   # belt 0-23 deg, 1000 m steps; column 4 = 12-15 km
    sq0, sq1 = float(T0[row, 4]), float(T1[row, 4])
    ka, kb = "shear 1 km 12-18 below 23 deg", "shear 500 m 0-5"
    rule = {"a": res[ka]["pct"] < 0 and res[ka]["hi"] < 0, "b": res[kb]["pct"] < 0 and res[kb]["hi"] < 0, "c": .80 <= sq1 <= 1.20,
            "d": not [k for k in D_KEYS if res[k]["pct"] > .3 and res[k]["lo"] > 0], "e": all(v["differ"] == 0 for v in e_bad.values())}
    worse = [k for k in D_KEYS if res[k]["pct"] > .3 and res[k]["lo"] > 0]
    verdict = "PASS" if all(rule.values()) else "FAIL"
    print("\nseed mean of the three, change against the full recipe [95 % range over stations]; per seed a / b / c")
    for k, q in res.items():
        print(f"  {k:30s} {q['pct']:+6.2f} % [{q['lo']:+.2f}, {q['hi']:+.2f}]   " + " / ".join(f"{s:+.2f}" for s in q["seeds"]))
    print(f"  squared 1 km step 12-15 km / balloons, below 23 deg: {sq0:.3f} -> {sq1:.3f}")
    rep = dict(verdict=verdict, rules=rule, worse=worse, sq_step_12_15=[sq0, sq1], served=e_bad, scores=res, stations=len(us), seconds=round(time.time() - t0))
    tmp = out + ".json.tmp"; open(tmp, "w").write(json.dumps(rep, indent=1, default=float)); os.replace(tmp, out + ".json")
    print("s1.195 verdict:", json.dumps(dict(verdict=verdict, rules=rule, worse=worse)))


def check_high(out, tag="t41", seeds="abc"):
    """V3 s1.214 served form: tempest/output/rank_repair.high_rc6t equals j2 variant rc6t bit for bit on every case of the tag
    (the t41 files exist from nm_t41bench / nm_1214). Writes OUT.json; exit code 1 when any case differs."""
    t0 = time.time(); rep = {}
    for r in seeds:
        g = run_j2(r, tag, "rc6t"); nb, wd = served_check(g, r, high=True); rep[r] = dict(cases=len(g["c"]), differ=nb, max_abs=wd)
        print(f"seed {r}: high_rc6t vs j2 rc6t differ on {nb} of {len(g['c'])} cases (max |diff| {wd:.3g}); {time.time() - t0:.0f} s", flush=True)
    ok = all(v["differ"] == 0 for v in rep.values())
    tmp = out + ".json.tmp"; open(tmp, "w").write(json.dumps(dict(ok=ok, tag=tag, seeds=rep, seconds=round(time.time() - t0)), indent=1)); os.replace(tmp, out + ".json")
    print("s1.214 served check:", "PASS" if ok else "FAIL", json.dumps(rep))
    if not ok:
        raise SystemExit(1)


def selftest():
    """The array chain rebuilds the adopted dev files bit for bit (seed b: stages msw, lqm, sshigh_uv, full recipe)."""
    import rebuild_bench as RB
    c = pd.read_csv(RB.CASES); st, case = chain("", "b", c)
    for n, x in st.items():
        f = ld(n)[1]
        for v in V:
            assert np.array_equal(np.asarray(x[v]).astype(np.float32), f[v], equal_nan=True), f"{n} {v} differs from the dev file"
        print("same as dev file:", n, flush=True)
    from tempest.output import rank_repair as RR
    RR._test()
    print("s1.195 selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["build"]:
        build()
    elif a[:1] == ["judge"]:
        judge(a[1])
    elif a[:1] == ["check_high"]:
        check_high(a[1], *a[2:3])
    elif a[:1] == ["selftest"]:
        selftest()
    else:
        raise SystemExit(__doc__)
