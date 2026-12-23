"""For every logged gate FAIL that rests only on tail cells and whose bench files still exist: the failing cells again, thresholds from the
scored truth (gate) and from 2019-21 truth of the same station (>= 20 cases). Same limit: > 0.5 % worse with CI above 0. CPU, prints only."""
import re, ast, os, sys, pathlib, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import rebuild_exp as RE, earthgram_global as EG
B = "data/kit/rebuild/"; jobs = {}
for p in sorted(pathlib.Path("data/kit/v3").rglob("*.log")):
    if p.stat().st_size > 5e6: continue
    t = p.read_text(encoding="utf-8", errors="replace"); base = None
    for m in re.finditer(r"V3 E: .*? vs (\S+) - DEV|^RESULT (\S+): worse (\[.*?\]), target better (\[.*?\])", t, re.M):
        if m[1]: base = m[1]; continue
        w = ast.literal_eval(m[3])
        if w and base and all(x.startswith("tw") for x in w): jobs[(m[2], base)] = w, ast.literal_eval(m[4])
c = pd.read_csv(B + "dev_cases.csv"); k = c.year.isin([2022, 2023]).to_numpy(); sd = c.station.to_numpy()[k]
cf = pd.read_csv(B + "b5_cases.csv"); kf = (cf.year <= 2021).to_numpy(); sf = cf.station.to_numpy()[kf]
rd = lambda f, q: (lambda z: {v: z[v][q].astype(float) for v in RE.V})(np.load(B + f))
Y, yf = rd("dev_truth.npz", k), rd("b5_truth.npz", kf); com = np.array([(sf == s).sum() >= 20 for s in sd])
g_ = lambda d, s: np.hypot(d["u"], d["v"]) if s else d["T"]
mem = {}
def cell(f, met, own):
    if (f, met, own) in mem: return mem[f, met, own]
    q = np.load(B + f + ".npz"); assert list(q["case"]) == c.case.astype(str).tolist(), f
    _, nm, band = met.split(" ", 2); s = nm[0] == "s"; j = np.flatnonzero(RE.BAND[band]); hi = ">" in nm; fn = np.maximum if hi else np.minimum
    xx = g_({v: q[v][k].astype(float) for v in (("u", "v") if s else ("T",))}, s)[..., j]; yy = g_(Y, s)[:, j]; ref = (g_(Y, s) if own else g_(yf, s))[:, j]
    thr = np.full(yy.shape, np.nan)
    for a in np.unique(sd[com]): thr[sd == a] = np.nanquantile(ref[(sd if own else sf) == a], .9 if hi else .1, 0)
    mem[f, met, own] = np.nanmean(EG.crps(fn(xx, thr[:, None]), fn(yy, thr)), 1); return mem[f, met, own]
tot = gone = 0
for (a, b), (w, bt) in jobs.items():
    if a.startswith("gxs_stkCnf") or not all(os.path.exists(B + f + ".npz") for f in (a, b)): continue
    o, still = [], {True: 0, False: 0}
    for x in w:
        met = re.sub(r" [+-][\d.]+%$", "", x); r = []
        for own in (True, False):
            A, C = cell(a, met, own), cell(b, met, own); mu, lo, hi = EG.boot(A - C, sd, np.random.default_rng(3)); e = mu / np.nanmean(C)
            bad = lo > 0 and e > .005; still[own] += bad; r.append(f"{100*e:+.1f}{'!' if bad else ''}")
        o.append(met[3:] + " " + " -> ".join(r))
    tot += still[True] > 0; gone += still[True] > 0 and not still[False]
    print(f"{a} vs {b}", "| target better |" if bt else "| |", "; ".join(o), "| no longer a FAIL" if still[True] and not still[False] else "", flush=True)
print("FAIL with gate thresholds:", tot, "; of these, no failing cell with 2019-21 thresholds:", gone)
