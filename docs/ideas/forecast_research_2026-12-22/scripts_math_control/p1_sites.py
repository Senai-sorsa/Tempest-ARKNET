"""P1. A list of launch sites as a portfolio: are the members of several places right TOGETHER?
Outcome per place = strongest wind 0-12 km. Groups = a base place and its nearest neighbours (within 1500 km, whole valid column). Same mean, sd and height copula
(served) in every arm; only the tie between the places differs:
  same  = identical normals at every place (a fixed seed reused per place)      ind = a new seed per place
  joint = Gaussian copula over places x heights, corr(place) = c exp(-(d/a)^p), fitted on 2021 z of u, v (3-12 km) per lead bin; Kronecker with the height copula
  blend = DULL, no joint draws: P(all) = w min(p) + (1-w) prod(p), P(any) likewise from the misses; w per lead bin, distance class and event fitted on 2021
Scores 2022: Brier of ALL good (corridor of 3) and ANY good (3 sites), good = wind below the 2021 median (hard: 25 % point) of that place;
CRPS of the worst and of the best site's wind; share of truths above the told 95 % point of the worst site and mean excess there (value at risk, expected shortfall).
Choice: from 5 sites pick 2 with the highest P(any good) under each arm; seen success rate.
KILL RULE (before the run): joint draws matter if against BOTH same and ind the CRPS of worst or best site falls >= 2 % (CI < 0) in a lead group; breakthrough at >= 5 % against the
way served today. Joint beats 'blend' only if Brier is >= 1 % lower with CI < 0; if not, the blend is the cheaper answer for events. Choice counts if success rises >= 1 point, CI > 0.
Leads d1, 3, 5, 7, 10; 120 base places; 100 members; one sample of normals per case. One variant, no tuning after the look."""
import numpy as np
from scipy.optimize import curve_fit
from fclib import load, HEIGHTS
H = np.asarray(HEIGHTS, float); k12 = np.flatnonzero(H <= 12000); nk = len(k12); col = np.r_[k12, 44 + k12]; mid = np.flatnonzero((H >= 3000) & (H <= 12000))[::4]; zc = np.r_[mid, 44 + mid]
LI = np.array([0, 2, 4, 6, 9]); LB = np.array([1, 1, 2, 3, 3]); N = 100; K = 5; ARMS = ("same", "ind", "joint")
C = np.load("models/global/modeF_v2_full/tables.npz")["C"].astype(float); CH = {b: np.linalg.cholesky(C[b][np.ix_(col, col)] + 1e-5 * np.eye(len(col))).astype("f4") for b in (1, 2, 3)}
c = load(2021, [1]); ok = np.isfinite(c["mu"]).all((0, 1, 3)); la, lo = np.radians(c["lat"]), np.radians(c["lon"]); X = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], 1)
D = 6371 * np.arccos(np.clip(X @ X.T, -1, 1)); np.fill_diagonal(D, 0); D[~ok] = 9e9; D[:, ~ok] = 9e9
nb = np.argsort(D, 1)[:, :K]; base = np.flatnonzero(ok & (np.take_along_axis(D, nb, 1)[:, -1] < 1500)); base = base[np.linspace(0, len(base) - 1, min(120, len(base))).astype(int)]
G = nb[base]; g3 = np.take_along_axis(D, nb, 1)[base][:, 2]; far = (g3 > np.median(g3)).astype(int); print("groups", len(G), "third site km", np.quantile(g3, [0, .25, .5, .75, 1]).round())
# ---- distance law and place limits, 2021
ii, jj = np.triu_indices(400, 1); q = D[ii, jj] < 3000; ii, jj = ii[q], jj[q]; dd = D[ii, jj]; edge = np.array([0, 150, 300, 450, 600, 800, 1000, 1300, 1600, 2000, 2500, 3000]); bi = np.digitize(dd, edge) - 1
xy = {b: np.zeros(11) for b in (1, 2, 3)}; xx = {b: np.zeros(11) for b in (1, 2, 3)}; W21 = []
for m in range(1, 13):
    d = load(2021, [m]); o = d["obs"]; W21.append(np.hypot(o[..., k12], o[..., 44 + k12]).max(-1))
    z = ((d["err"][..., zc] + d["mu"][..., zc]) / d["sd"][..., zc])
    for l in range(10):
        b = [1, 1, 1, 2, 2, 2, 3, 3, 3, 3][l]; a, e = z[:, l][:, ii], z[:, l][:, jj]
        f = lambda v: np.bincount(bi, np.nan_to_num(v).sum((0, 2)), 11); xy[b] += f(a * e); xx[b] += .5 * f(np.where(np.isfinite(a * e), a * a + e * e, 0))
LIM = np.nanquantile(np.concatenate(W21), [.5, .25], axis=0); law = lambda d, c, a, p: c * np.exp(-(d / a) ** p); R = {}
for b in (1, 2, 3):
    y = xy[b] / xx[b]; x = np.array([dd[bi == t].mean() for t in range(11)]); p, _ = curve_fit(law, x, y, p0=(.9, 500, 1), bounds=([.1, 50, .5], [1, 5000, 2])); R[b] = p
    print("bin", b, "corr by distance", dict(zip(x.round().astype(int), y.round(2))), "fit c a p", p.round(2))
def rootcorr(b):
    S = law(D[G[:, :, None], G[:, None]], *R[b]); S[:, range(K), range(K)] = 1; w, v = np.linalg.eigh(S); w = np.clip(w, 1e-4, None); A = v * np.sqrt(w)[:, None]; return (A / np.sqrt((A ** 2).sum(-1, keepdims=True))).astype("f4")
LS = {b: rootcorr(b) for b in (1, 2, 3)}
def crps(x, y):      # fair ensemble CRPS, members last
    s = np.sort(x, -1); n = x.shape[-1]; return np.abs(x - y[..., None]).mean(-1) - (s * (2 * np.arange(1, n + 1) - n - 1)).sum(-1) / (n * (n - 1))
rows = []
for y in (2021, 2022):
    for m in range(1, 13):
        d = load(y, [m]); rng = np.random.default_rng(y * 100 + m); n = len(d["valid"])
        for q, (l, b) in enumerate(zip(LI, LB)):
            for t in range(n):
                ob = d["obs"][t][G][..., col]; mean = ob + d["err"][t, l][G][..., col] + d["mu"][t, l][G][..., col]; sd = d["sd"][t, l][G][..., col]; good = np.isfinite(mean + sd).all((1, 2))
                e = rng.standard_normal((len(G), K, N, len(col)), dtype="f4") @ CH[b].T; tr = np.hypot(ob[..., :nk], ob[..., nk:]).max(-1); r = dict(y=y, vt=m * 100 + t, q=q, b=b, good=good, tr=tr)
                for a in ARMS:
                    z = np.broadcast_to(e[:, :1], e.shape) if a == "same" else e if a == "ind" else np.einsum("gij,gjnk->gink", LS[b], e, optimize=True)
                    x = mean[:, :, None] + sd[:, :, None] * z; r[a] = np.hypot(x[..., :nk], x[..., nk:]).max(-1).astype("f4")
                rows.append(r)
    print(y, "done", flush=True)
J = np.random.default_rng(0)
def ratio(a, b, vt):   # change in % of the mean with valid times resampled
    u, i = np.unique(vt, return_inverse=True); A, B = np.bincount(i, a), np.bincount(i, b); j = J.integers(0, len(u), (600, len(u))); f = 100 * (A[j].sum(1) / B[j].sum(1) - 1); return "%+.1f [%+.1f, %+.1f]" % (100 * (A.sum() / B.sum() - 1), *np.quantile(f, [.025, .975]))
def diff(a, vt):
    u, i = np.unique(vt, return_inverse=True); A, B = np.bincount(i, a), np.bincount(i); j = J.integers(0, len(u), (600, len(u))); return "%+.3f [%+.3f, %+.3f]" % (a.mean(), *np.quantile(A[j].sum(1) / B[j].sum(1), [.025, .975]))
def pack(y, qs):
    S = [r for r in rows if r["y"] == y and r["q"] in qs]; g = np.concatenate([r["good"] for r in S]); f = lambda k: np.concatenate([r[k] for r in S])[g]; s = lambda k: np.concatenate([np.full(len(G), r[k]) for r in S])[g]
    return dict(vt=s("vt"), far=np.concatenate([far for _ in S])[g], lim=np.concatenate([LIM[:, G].transpose(1, 2, 0) for _ in S])[g], tr=f("tr"), **{a: f(a) for a in ARMS})
for gn, qs in (("d1", (0,)), ("d3", (1,)), ("d5", (2,)), ("d7+10", (3, 4))):
    P1, P2 = pack(2021, qs), pack(2022, qs); vt = P2["vt"]; print(f"\n## {gn} cases {len(vt)}")
    for nm, f in (("worst of 3", lambda x: x[:, :3].max(1)), ("best of 3", lambda x: x[:, :3].min(1))):
        S = {a: crps(f(P2[a]), f(P2["tr"])) for a in ARMS}; print(f"{nm:11s} crps joint {S['joint'].mean():.3f} | joint v same {ratio(S['joint'], S['same'], vt)} | joint v ind {ratio(S['joint'], S['ind'], vt)}", end="")
        for h in (0, 1): k = P2["far"] == h; print(f" | {('near', 'far')[h]}: v same {ratio(S['joint'][k], S['same'][k], vt[k])} v ind {ratio(S['joint'][k], S['ind'][k], vt[k])}", end="")
        print()
    t = P2["tr"][:, :3].max(1); print("worst of 3, told 95 % limit: truth above it (want .05), mean excess seen / told:", end=" ")
    for a in ARMS:
        x = P2[a][:, :3].max(1); v = np.quantile(x, .95, -1); k = t > v; told = np.where(x > v[:, None], x - v[:, None], 0).sum(1) / np.maximum((x > v[:, None]).sum(1), 1); print(f"{a} {k.mean():.3f}, {(t - v)[k].mean():.2f}/{told.mean():.2f}", end=" | ")
    print()
    for j, ln in enumerate(("median limit", "25 % limit")):
        for ev in ("ALL", "ANY"):
            def pr(P):
                hit = {a: P[a][:, :3] < P["lim"][:, :3, j, None] for a in ARMS}; o = P["tr"][:, :3] < P["lim"][:, :3, j]; red = (lambda h: h.all(1)) if ev == "ALL" else (lambda h: h.any(1))
                p = hit["ind"].mean(-1); p = p if ev == "ALL" else 1 - p; return red(o).astype(float), {a: red(hit[a]).mean(-1) for a in ARMS}, p.min(1), p.prod(1), P["far"]
            o1, _, a1, b1, f1 = pr(P1); o2, q2, a2, b2, f2 = pr(P2); bl = np.zeros(len(o2)); ws = []
            for h in (0, 1):
                y = o1 if ev == "ALL" else 1 - o1; k = f1 == h; w = np.clip((((y - b1) * (a1 - b1))[k]).sum() / (((a1 - b1) ** 2)[k]).sum(), 0, 1); ws.append(w); k = f2 == h; bl[k] = w * a2[k] + (1 - w) * b2[k]
            q2["blend"] = bl if ev == "ALL" else 1 - bl; B = {a: (q2[a] - o2) ** 2 for a in q2}
            print(f"{ln:12s} {ev} good, seen {o2.mean():.3f} | told-seen " + " ".join(f"{a} {diff(q2[a] - o2, vt)}" for a in q2) + f" | Brier joint {B['joint'].mean():.4f} v same {ratio(B['joint'], B['same'], vt)} v ind {ratio(B['joint'], B['ind'], vt)} v blend {ratio(B['joint'], B['blend'], vt)} | w {np.round(ws, 2)}")
        o = P2["tr"] < P2["lim"][..., j]; pi, pj = np.triu_indices(5, 1); win = {}
        for a in ARMS: h = P2[a] < P2["lim"][..., j, None]; s = (h[:, pi] | h[:, pj]).mean(-1).argmax(1); r_ = np.arange(len(o)); win[a] = (o[r_, pi[s]] | o[r_, pj[s]]).astype(float)
        print(f"{ln:12s} pick 2 of 5: success joint {win['joint'].mean():.3f}, minus same {diff(win['joint'] - win['same'], vt)}, minus ind {diff(win['joint'] - win['ind'], vt)}", flush=True)
