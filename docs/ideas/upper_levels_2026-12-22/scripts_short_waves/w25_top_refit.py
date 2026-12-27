"""s1.182, refit of the joint wind draw above 66 km (claude3 task_004 part D). w13_top.py (SPIKE=1 LAG=1) is too rough at 68-76 km: its pairwise covariances mix flights that end early, and the last 3 km of a flight are too rough.
Fit: top `blank` km of flights ending at 58-76 km left out; below 56 km pairwise from all flights, as today; 56-77 km built up by regression of (u, v) on the `order` levels below (ridge .5, pooled by belt, all belts if under 100 flights at 76 km); no eigenvalue clip.
Changed after a smoke run on 2,500 flights: the recipe asked for flights complete over 50-66 km as the base, but some cells hold 9-20 of them for 70 numbers and the base was not positive (-.15 to -.39). 56 km is the first level the blanking can touch. The rule was not changed.
Same flights, folds, members and noise for every arm: 'old' = w13_top with SPIKE and LAG, 'fade' = s1.182 as first built, 'o<order>b<blank>' = new.
RULE (row s1.182, set before the run), each arm: (1) roughness 62-74 km u, v .8-1.25 of the rockets; (2) wind 64-70 and 70-76 km not worse than 'fade' (upper end <= +1 %); (3) 1 and 2 km steps there >= 5 % better than 'fade'; (4) 36-64 km wind within .5 % of 'fade'; (5) 90 % range .78-.88;
(6) smallest eigenvalue above 0 in every fold and cell; (7) bend, model / flights left out (blanked 3 km), 66-76 km: mean .90-1.10 for u and v, no height outside .75-1.25; (8) log score of 60-76 km, stations left out, not worse than 'old' (range not above 0); (9) same sign of (2), (3) and (8) on sensors 40x and on the others.
Order 3 only if its log score beats order 2 with the range below 0. Rule 3 is read strictly, against 'fade'; the text of w13_top.py can also mean 'five', shown as steps_vs_five and not used. The main arm is o2b3; the rest are there to read. Rockets 1969-88 were seen before, so a PASS is no fresh proof."""
import argparse, json, os, sys, numpy as np
P = argparse.ArgumentParser(); P.add_argument("--rockets", default="data/kit/v3/upper/laneE/rocket.npz"); P.add_argument("--served", default="data/kit/v3/upper/laneE/rocket_served2.npz")
P.add_argument("--spread", required=True); P.add_argument("--inputs", choices=("noisy", "clean"), default="noisy"); P.add_argument("--flights", type=int, default=9000); P.add_argument("--out", required=True); P.add_argument("--smoke", action="store_true"); a_ = P.parse_args()
if a_.smoke: a_.flights = 2500
if os.path.exists(a_.out): sys.exit("out exists: " + a_.out)
R, V, B = (dict(np.load(p, allow_pickle=True)) for p in (a_.rockets, a_.served, a_.spread)); rng = np.random.default_rng(0)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "../scripts_upper_34_80"), os.path.join(HERE, "../../../.."), HERE]
from w2_noisy import eps as eps_, S0, S1, B0
from w1_wind import layer
from tempest.output import upper_f1a as uf
NOISY = a_.inputs == "noisy"
G = R["Z"].astype(int); gi = lambda hs: [int(np.where(G == h)[0][0]) for h in hs]
lo, hi = np.arange(28, 35, 2), np.arange(36, 78); nl, nh = len(lo), len(hi); n = 24
st, lat = R["station"].astype(str), R["lat"].astype(float); t_ = R["t"]; dy = t_.astype("M8[D]"); yy = t_.astype("M8[Y]").astype(int) + 1970
do = (dy - t_.astype("M8[Y]").astype("M8[D]")).astype(int); hr = (t_ - dy.astype("M8[m]")).astype(int); A = {}
for i in range(len(st)): A.setdefault((st[i], yy[i], do[i], hr[i]), []).append(i)
sv = V["st"].astype(str); idx = np.array([(lambda c: c[0] if len(c) == 1 else -1)(A.get((sv[j], int(V["year"][j]), int(round(V["doy"][j])), int(round(V["hour"][j] * 60))), [])) for j in range(len(sv))])
J = np.where((idx >= 0) & (R["wsen"].astype(str)[np.maximum(idx, 0)] != "051"))[0]; J = np.sort(rng.permutation(J)[:a_.flights]); K = idx[J]; print("flights", len(J))
zo = uf.geometric(uf.Z)[uf.OUT_K] / 1000.; f = lambda a: np.apply_along_axis(lambda y: np.interp(hi, zo, y), -1, a)
N = len(J); X0 = np.zeros((N, 5, uf.Z.size)); X0[:, :, :9] = V["X"][J]; X0[:, 4] = V["X"][J][:, 4, :1]
dd0 = dict(lat=V["lat"][J], lon=V["lon"][J], month=V["month"][J].astype(int), year=V["year"][J], doy=V["doy"][J], hour=V["hour"][J].astype(float))
def chain(X):
    _, m, s = uf.predict(B0, dict(dd0, X=X)); L = [layer(dd0, c, X[:, i, 8])[0] for i, c in ((1, "u"), (2, "v"))]
    return f(np.stack([.5 * m[:, 1] + .5 * L[0], L[1]], 1)), f(np.stack([.5 * s[:, 1], 0 * L[1]], 1))
mu, _ = chain(X0); com = {c: eps_(rng, N) for c in "tuv"}; rr = np.linspace(0, 1, 9); MU, SD, LOW = np.empty((N, 2, n, nh)), np.empty((N, 2, n, nh)), np.empty((N, 2, n, nl))
for m_ in range(n):
    X = X0.copy()
    if NOISY:
        for i, c in ((0, "t"), (1, "u"), (2, "v")): X[:, i, :9] += (com[c] + eps_(rng, N)) * (S0[c] + (S1[c] - S0[c]) * rr)
    MU[:, :, m_], SD[:, :, m_] = chain(X); LOW[:, :, m_] = X[:, 1:3, 5:9]
print("inputs", a_.inputs, "| served member sd at 36/50/64 km", MU.std(2).mean(0)[:, [0, 14, 28]].round(1).tolist())
yh = np.stack([R[c][K][:, gi(hi)] for c in "UV"], 1).astype(float); yl = np.stack([R[c][K][:, gi(lo)] for c in "UV"], 1).astype(float); y35 = np.stack([R[c][K][:, gi([35])] for c in "UV"], 1).astype(float)
la, s_ = np.abs(lat[K]), st[K]; mon = t_[K].astype("M8[M]").astype(int) % 12; ms = (mon + np.where(lat[K] < 0, 6, 0)) % 12
SE = np.where(np.isin(ms, [10, 11, 0, 1, 2]), 0, np.where(np.isin(ms, [4, 5, 6, 7, 8]), 1, 2)); be = np.digitize(la, [25, 50]); ce = 3 * be + SE
S_ = sorted(set(s_), key=lambda s: (np.median(la[s_ == s]), s)); fo = np.array([{s: i % 5 for i, s in enumerate(S_)}[s] for s in s_])
r = yh - mu; a = yl - mu[:, :, :1]
end = np.where(np.isfinite(R["U"][K]).any(1), G[R["U"].shape[1] - 1 - np.argmax(np.isfinite(R["U"][K])[:, ::-1], 1)], 0); sen = np.char.startswith(R["wsen"].astype(str)[K], "40"); print("sensor 40x flights", int(sen.sum()), "| flights ending at 58-76 km", int(((end >= 58) & (end <= 76)).sum()))
def blanked(b): x = r.copy(); q = ((end >= 58) & (end <= 76))[:, None] & (hi > end[:, None] - b); x[np.broadcast_to(q[:, None], x.shape)] = np.nan; return x
def unspiked(x):
    b2 = x[..., 2:] - 2 * x[..., 1:-1] + x[..., :-2]; sp = np.abs(b2) > 5 * 1.4826 * np.nanmedian(np.abs(b2), 0); x = x.copy(); x[..., 1:-1] = np.where(sp, np.nan, x[..., 1:-1]); return x
def lag(C):
    sd = np.sqrt(np.diag(C)); K = C / sd[:, None] / sd; Z = np.abs(hi[:, None] - hi); top = np.maximum(hi[:, None], hi) > 70; base = (np.minimum(hi[:, None], hi) >= 56) & ~top
    for p in (nl, d + nl):
        for q in (nl, d + nl):
            B = K[p:p + nh, q:q + nh].copy(); L = np.array([B[base & (Z == l)].mean() if l <= 14 else 0. for l in range(nh)]); f = np.clip((14 - Z) / 6., 0, 1); K[p:p + nh, q:q + nh] = np.where(top, f * L[Z] + (1 - f) * B, B)
    return K * sd[:, None] * sd
d = nl + nh; iL = np.r_[0:nl, d:d + nl]; iH = np.r_[nl:d, d + nl:2 * d]; ih = lambda h: [nl + h - 36, d + nl + h - 36]; hz = np.r_[lo, hi, lo, hi]
def pcov(x):
    m = np.isfinite(x); x0 = np.where(m, x, 0); c = m.T.astype(float) @ m; return (x0.T @ x0) / np.maximum(c, 1), c
def psd(C):
    s = np.sqrt(np.diag(C)); w, Q = np.linalg.eigh(C / s[:, None] / s); return (Q * np.maximum(w, 1e-3)) @ Q.T * s[:, None] * s
def smooth(rng_, L, size, zz):  # unit smooth noise
    C = np.exp(-.5 * ((zz[:, None] - zz) / L) ** 2) + 1e-6 * np.eye(len(zz)); return rng_.standard_normal(size + (len(zz),)) @ np.linalg.cholesky(C).T
base = smooth(rng, 6., (N, 2, n), hi.astype(float)); served = MU + SD * base
z4 = np.digitize(la, B["zone_edges"]); c16 = z4 * 4 + ((ms + 1) % 12) // 3; zt = B["z_m"] / 1000.; five = served.copy()
for q, key in enumerate(("u_const", "v")):
    e = rng.standard_normal((N, n, len(zt))) @ B["chol_" + "uv"[q]].astype(float).T; e = np.apply_along_axis(lambda y: np.interp(hi, zt, y), -1, e)
    five[:, q] += e * np.stack([np.interp(hi, zt, B[key][c]) for c in c16])[:, None] * np.clip((hi - 34.) * 1000 / float(B["ramp_m"]), 0, 1)
DATA = {b: (lambda x: np.concatenate([a, unspiked(x)], 2).reshape(N, -1))(blanked(b)) for b in (0, 3)}
def cells(W, tr):
    cl = []
    for c in range(9):
        x = W[tr & (ce == c)]; med = np.nanmedian(x, 0); rs = 1.4826 * np.nanmedian(np.abs(x - med), 0); ok = np.abs(x - med) < 5 * rs; mm = np.nanmean(np.where(ok, x, np.nan), 0); mm[iH] = 0; cl.append((mm, np.where(ok, x - mm, np.nan)))
    return cl
def shrunk(cv):  # cv(list of cells) -> C, count; cell leans on belt, belt on all
    Cg = cv(range(9))[0]; out = []
    for c in range(9):
        Cb, cn = cv(range(3 * (c // 3), 3 * (c // 3) + 3)); w = cn / (cn + 300.); Cb = w * Cb + (1 - w) * Cg; C, cn = cv([c]); w = cn / (cn + 300.); out.append(w * C + (1 - w) * Cb)
    return out
def fit_old(tr):
    cl = cells(DATA[0], tr); C = [psd(lag(C)) for C in shrunk(lambda q: pcov(np.concatenate([cl[c][1] for c in q])))]; return cl, [(c + c.T) / 2 for c in C]
def fit_new(tr, order, blank):
    cl = cells(DATA[blank], tr); Cs = shrunk(lambda q: pcov(np.concatenate([cl[c][1] for c in q])))
    for b in range(3):
        xb = np.concatenate([cl[3 * b + s][1] for s in range(3)])
        if np.isfinite(xb[:, ih(76)]).all(1).sum() < 100: xb = np.concatenate([cl[c][1] for c in range(9)])
        for h in range(56, 78):
            y, p = ih(h), sum([ih(h - j) for j in range(1, order + 1)], []); q = np.isfinite(xb[:, y + p]).all(1); X_, Y_ = xb[q][:, p], xb[q][:, y]
            Ar = np.linalg.solve(X_.T @ X_ / q.sum() + .5 * np.eye(len(p)), X_.T @ Y_ / q.sum()).T; E_ = Y_ - X_ @ Ar.T; Sr = E_.T @ E_ / q.sum(); L_ = np.where(hz < h)[0]
            for s in range(3): C = Cs[3 * b + s]; m = Ar @ C[np.ix_(p, L_)]; C[np.ix_(y, L_)] = m; C[np.ix_(L_, y)] = m.T; C[np.ix_(y, y)] = Ar @ C[np.ix_(p, p)] @ Ar.T + Sr
    return cl, [(c + c.T) / 2 for c in Cs]
NEW = {f"o{o}b{b}": (o, b) for o in (2, 3) for b in (0, 3)}; ARMS = ["old"] + list(NEW); J_ = {}; EIG = {q: [] for q in ARMS}; LS = {q: np.full(N, np.nan) for q in ARMS}; BV = {q: np.full((N, 2, nh), np.nan) for q in ARMS}; LSB = {q: np.full(N, np.nan) for q in ARMS}
rl = blanked(3); g60 = np.where((hi >= 60) & (hi <= 76))[0]
for q in ARMS:
    rj = np.random.default_rng(1); jt = np.empty_like(served)
    for k in range(5):
        cl, Cs = fit_old(fo != k) if q == "old" else fit_new(fo != k, *NEW[q])
        for c in range(9):
            te = np.where((fo == k) & (ce == c))[0]; mm, x = cl[c]; C = Cs[c]; sd = np.sqrt(np.diag(C)); EIG[q].append(float(np.linalg.eigvalsh(C / sd[:, None] / sd)[0]))
            H = C[np.ix_(iH, iL)] @ np.linalg.inv(C[np.ix_(iL, iL)] + np.eye(2 * nl)); Q = C[np.ix_(iH, iH)] - H @ C[np.ix_(iL, iH)]; Q = (Q + Q.T) / 2
            if q == "old" or np.linalg.eigvalsh(Q)[0] <= 0: Q = psd(Q); Q = (Q + Q.T) / 2  # new arm: only so the run can end, rule 6 fails then
            Lq = np.linalg.cholesky(Q); al = np.where(np.isfinite(x[:, iL]), x[:, iL], 0); e = x[:, iH] - al @ H.T; k2 = np.nanmean((e / np.sqrt(np.diag(Q))) ** 2, 1); k2 = k2[(np.isfinite(e).sum(1) > 20) & np.isfinite(k2)]; k2 = np.clip(k2, *np.quantile(k2, [.01, .99])); k2 = k2 / k2.mean()
            if not len(te): continue
            A1 = (LOW - MU[..., :1])[te].transpose(0, 2, 1, 3).reshape(len(te), n, -1) - mm[iL]; ep = (rj.standard_normal((len(te), n, 2 * nh)) @ Lq.T) * np.sqrt(rj.choice(k2, (len(te), n, 1)))
            jt[te] = MU[te] + (A1 @ H.T + ep).reshape(len(te), n, 2, nh).transpose(0, 2, 1, 3)
            for u in (0, 1): i_ = nl + u * d + np.arange(1, nh - 1); BV[q][te, u, 1:-1] = C[i_ - 1, i_ - 1] + 4 * C[i_, i_] + C[i_ + 1, i_ + 1] - 4 * C[i_, i_ - 1] - 4 * C[i_, i_ + 1] + 2 * C[i_ - 1, i_ + 1]
            kq = np.quantile(k2, np.linspace(.0025, .9975, 199)); al = a[te].reshape(len(te), -1) - mm[iL]
            for src, dst in ((r, LS), (rl, LSB)):
                for t in range(len(te)):
                    if not np.isfinite(al[t]).all(): continue
                    y = (src[te[t]].reshape(-1) - H @ al[t])[np.r_[g60, nh + g60]]; ok = np.isfinite(y)
                    if ok[[6, 7, 8]].sum() < 3: continue
                    s = np.r_[g60, nh + g60][ok]; w_, U_ = np.linalg.eigh(Q[np.ix_(s, s)]); qf = ((U_.T @ y[ok]) ** 2 / w_).sum(); l_ = -.5 * (len(s) * np.log(kq) + qf / kq); dst[q][te[t]] = -(l_.max() + np.log(np.exp(l_ - l_.max()).mean())) + .5 * np.log(w_).sum()
    J_[q] = jt; print("arm", q, "smallest eigenvalue (correlation)", f"{min(EIG[q]):.5f}", flush=True)
joint = J_["old"]
wf = np.clip((68. - hi) / 4., 0, 1); d64 = joint - MU; i64 = int(64 - hi[0]); d64[..., i64 + 1:] = d64[..., i64:i64 + 1]; blend = wf * (MU + d64) + (1 - wf) * five
def crps(x, y): x = np.sort(x, 2); w = 2 * np.arange(1, n + 1) - n - 1; return np.abs(x - y[:, :, None]).mean(2) - (x * w[None, None, :, None]).sum(2) / (n * (n - 1))
blk = np.unique(np.array([f"{p}{q}" for p, q in zip(s_, mon)]), return_inverse=True)[1]; nb = blk.max() + 1; wB = rng.multinomial(nb, np.full(nb, 1 / nb), 1000)
def rat_(A0, B0_, keep=None):
    q = np.isfinite(A0) & np.isfinite(B0_); q = q if keep is None else q & keep.reshape((-1,) + (1,) * (q.ndim - 1)); f_ = lambda v: np.bincount(blk, np.where(q, v, 0).reshape(N, -1).sum(1), nb); A_, B_ = f_(A0), f_(B0_); t = (wB @ A_) / (wB @ B_) - 1
    return [round(float(v), 2) for v in (100 * (A_.sum() / B_.sum() - 1), 100 * np.nanquantile(t, .025), 100 * np.nanquantile(t, .975))]
def dif(x, keep=None):  # mean per flight, blocks redrawn
    q = np.isfinite(x) if keep is None else np.isfinite(x) & keep; f_ = np.bincount(blk, np.where(q, x, 0), nb); c_ = np.bincount(blk, q, nb); t = (wB @ f_) / np.maximum(wB @ c_, 1); return [round(float(v), 3) for v in (f_.sum() / max(c_.sum(), 1), np.quantile(t, .025), np.quantile(t, .975))]
GR = {"all": None, "40x": sen, "other": ~sen}; res = {q: {"score_vs_fade": {}, "range90": {}, "steps_vs_five": {}} for q in ARMS}; arms = dict(J_, fade=blend)
for z0, z1 in ((36, 64), (64, 70), (70, 76)):
    for dz in (0, 1, 2, 5):
        g = np.where((hi >= z0) & (hi + dz <= z1))[0]; dd = (lambda x: x[..., g + dz] - x[..., g]) if dz else (lambda x: x[..., g]); y = dd(yh); fd = crps(dd(blend), y); f5 = crps(dd(five), y); ok = np.isfinite(y)
        for q in ARMS:
            x = dd(J_[q]); sc = crps(x, y); q0, q1 = np.quantile(x, [.05, .95], 2); nm = f"{z0}-{z1} " + ("wind" if not dz else f"step{dz}")
            res[q]["score_vs_fade"][nm] = {gn: rat_(sc, fd, kp) for gn, kp in GR.items()}; res[q]["steps_vs_five"][nm] = rat_(sc, f5); res[q]["range90"][nm] = [round(float(((y >= q0) & (y <= q1))[:, c][ok[:, c]].mean()), 3) for c in (0, 1)]
HR = (62, 64, 66, 68, 70, 72, 74); b2 = lambda x, h: x[..., h - 38] - 2 * x[..., h - 36] + x[..., h - 34]; rb = unspiked(rl); bo = np.full(rb.shape, np.nan); bo[..., 1:-1] = rb[..., 2:] - 2 * rb[..., 1:-1] + rb[..., :-2]
for q in ARMS:
    e = res[q]; e["rough"] = {c: [round(float(np.nanmedian(np.abs(b2(J_[q], h))[:, i]) / np.nanmedian(np.abs(b2(yh, h))[:, i])), 2) for h in HR] for i, c in enumerate("uv")}; e["min_eig"] = min(EIG[q])
    m = np.isfinite(bo) & np.isfinite(BV[q]); z = slice(66 - 36, 77 - 36); bd = np.sqrt((np.where(m, BV[q], 0).sum(0) / m.sum(0))[:, z] / (np.where(m, bo, 0) ** 2).sum(0)[:, z] * m.sum(0)[:, z]); e["bend"] = {c: bd[i].round(2).tolist() for i, c in enumerate("uv")}
    e["logscore_vs_old"] = {gn: dif(LS[q] - LS["old"], kp) for gn, kp in GR.items()}; e["logscore_vs_old_blanked"] = {gn: dif(LSB[q] - LSB["old"], kp) for gn, kp in GR.items()}
    if q == "old": print(q, json.dumps(e)); continue
    if q.startswith("o3"): e["logscore_vs_order2"] = dif(LS[q] - LS[q.replace("o3", "o2")])
    s = e["score_vs_fade"]; up = ("64-70", "70-76"); chk = [s[f"{z} {k}"] for z in up for k in ("wind", "step1", "step2")]; ls = e["logscore_vs_old"]
    e["rules"] = {"1 rough": all(.8 <= v <= 1.25 for c in "uv" for v in e["rough"][c]), "2 wind": all(s[f"{z} wind"]["all"][2] <= 1 for z in up), "3 steps": all(s[f"{z} {k}"]["all"][0] <= -5 for z in up for k in ("step1", "step2")), "4 below 64": abs(s["36-64 wind"]["all"][0]) <= .5,
        "5 range": all(.78 <= v <= .88 for z in up for v in e["range90"][f"{z} wind"]), "6 eigen": e["min_eig"] > 0, "7 bend": all(.9 <= np.mean(e["bend"][c]) <= 1.1 and min(e["bend"][c]) >= .75 and max(e["bend"][c]) <= 1.25 for c in "uv"), "8 logscore": ls["all"][1] <= 0, "9 sensors": all(np.sign(v["40x"][0]) == np.sign(v["other"][0]) for v in chk + [ls])}
    e["pass"] = all(e["rules"].values()); print(q, json.dumps(e, default=bool), flush=True)
out = dict(flights=N, flights_40x=int(sen.sum()), inputs=a_.inputs, smoke=a_.smoke, log_flights={gn: int((np.isfinite(LS["old"]) & (True if kp is None else kp)).sum()) for gn, kp in GR.items()}, arms=res); os.makedirs(os.path.dirname(a_.out) or ".", exist_ok=True)
json.dump(out, open(a_.out + ".tmp", "w"), indent=1, default=bool); os.replace(a_.out + ".tmp", a_.out); print("PASS" if res["o2b3"]["pass"] else "FAIL", "main arm o2b3 | wrote", a_.out)
