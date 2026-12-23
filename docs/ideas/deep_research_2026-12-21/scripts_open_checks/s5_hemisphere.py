"""Item 5 on balloons, stack of record. (1) mean residual by hemisphere in units of the climatology SD, station CI, and NH - SH. (2) turning of the
departures with height: q = mean over level pairs 1-3 km apart of (du_lo dv_hi - dv_lo du_hi)/(sd_u sd_v), truth against members, by hemisphere.
(3) correction fitted on b5 with the scored stations left out: offset and slope of the ensemble-mean anomaly per variable x band, one for all
stations (ALL) against one per hemisphere (HEM); % CRPS change on DEV. (4) the same with a random split of stations into two groups in place of the
hemisphere (20 draws), as the reference for (3). Usage: s5_hemisphere.py a|b|c"""
import sys; sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_open_checks")
from oc import *
from tempest.geo import clim_global as cg
r_ = sys.argv[1]; tab = cg.load("models/global/clim_1deg_le2020.npz"); nm = [str(x) for x in tab["names"]]
def get(tag, name):
    c, k = cases(tag); allc = pd.read_csv(K + tag + "_cases.csv").case.astype(str).tolist(); mu, sd = cg.predict(tab, c.lat.to_numpy(), c.lon.to_numpy(), pd.to_datetime(c.time_utc).to_numpy())
    I = {v: [nm.index(f"{v}_{int(h)}") for h in H] for v in V}; return c, load(name, k, allc), truth(tag, k), {v: mu[:, I[v]] for v in V}, {v: sd[:, I[v]] for v in V}
S = {"b5": get("b5", f"b5_lr4nf4k_msw3{r_}"), "dev": get("dev", f"lr4nf4k_msw3{r_}_lqm70s50_sshigh_uv")}; rng = np.random.default_rng(0)
def ci(x, g, w):                                          # station means pooled over rows, NH, SH, NH - SH
    u, i = np.unique(g, return_inverse=True); ok = np.isfinite(x); s, n = np.bincount(i[ok], x[ok], len(u)), np.bincount(i[ok], minlength=len(u)); sh = np.array([w[i == j][0] for j in range(len(u))]); o = []
    for z in (~sh, sh): q = np.flatnonzero(z); J = rng.choice(q, (2000, len(q))); o.append((s[q].sum() / n[q].sum(), s[J].sum(1) / n[J].sum(1)))
    o.append((o[0][0] - o[1][0], o[0][1] - o[1][1])); return "  ".join("%+.3f [%+.3f,%+.3f]" % (a, *np.percentile(b, [2.5, 97.5])) for a, b in o)
pairs = [(i, j) for i in range(44) for j in range(44) if 1000 <= H[j] - H[i] <= 3000]
for t, (c, X, Y, mu, sd) in S.items():
    st, sh = c.station.to_numpy(), c.lat.to_numpy() < 0; print(f"\n{t} {r_}: rows NH {(~sh).sum()} SH {sh.sum()}, stations NH {len(set(st[~sh]))} SH {len(set(st[sh]))}\n(1) mean residual / clim SD: NH  SH  NH-SH")
    for v in V:
        r = (Y[v] - X[v].mean(1)) / sd[v]
        for b, m in BAND.items(): print(f"  {v} {b:6s}", ci(np.nanmean(r[:, m], 1), st, sh))
    e = {v: Y[v] - X[v].mean(1) for v in "uv"}; d = {v: X[v] - X[v].mean(1, keepdims=True) for v in "uv"}; s = {v: X[v].std(1) for v in "uv"}; print("(2) turning of departures with height, truth | member | difference (NH SH NH-SH each)")
    for b, m in BAND.items():
        P = [(i, j) for i, j in pairs if m[i]]; f = lambda u, w, a, q: np.nanmean([(u[..., i] * w[..., j] - w[..., i] * u[..., j]) / (a[..., i] * q[..., j]) for i, j in P], 0)
        A, B = f(e["u"], e["v"], s["u"], s["v"]), np.mean([f(d["u"][:, k], d["v"][:, k], s["u"], s["v"]) for k in range(0, 100, 5)], 0); print(f"  {b:6s}", ci(A, st, sh), "|", ci(B, st, sh), "|", ci(A - B, st, sh))
B, Dv = S["b5"], S["dev"]; us = np.unique(np.r_[B[0].station, Dv[0].station]); fo = dict(zip(us, np.random.default_rng(0).permutation(len(us)) % 4)); fb, fd = (q[0].station.map(fo).to_numpy() for q in (B, Dv)); bt = Boot(Dv[0].station.to_numpy())
def corr(gb, gd):
    out = {}
    for v in V:
        x = Dv[1][v]; em = x.mean(1); sh_ = np.zeros_like(em, dtype=float); emb = B[1][v].mean(1)
        for m in BAND.values():
            for f in range(4):
                for g in np.unique(gd):
                    a, t = (fb != f) & (gb == g), np.flatnonzero((fd == f) & (gd == g)); z, r = ((emb - B[3][v]) / B[4][v])[a][:, m].ravel(), ((B[2][v] - emb) / B[4][v])[a][:, m].ravel(); ok = np.isfinite(r)
                    if len(t) and ok.sum() > 200: k = np.linalg.lstsq(np.c_[np.ones(ok.sum()), z[ok]], r[ok], rcond=None)[0]; J = np.ix_(t, m); sh_[J] = (k[0] + k[1] * (em[J] - Dv[3][v][J]) / Dv[4][v][J]) * Dv[4][v][J]
        out[v] = crps(x + sh_[:, None].astype(np.float32), Dv[2][v])
    return out
c0 = {v: crps(Dv[1][v], Dv[2][v]) for v in V}; hb, hd = B[0].lat.to_numpy() < 0, Dv[0].lat.to_numpy() < 0; one, hem = corr(0 * hb, 0 * hd), corr(hb, hd); ref = []
for q in range(20): w = dict(zip(us, np.random.default_rng(100 + q).random(len(us)) < np.mean([hd[Dv[0].station.to_numpy() == u].any() for u in us]))); ref.append(corr(B[0].station.map(w).to_numpy(), Dv[0].station.map(w).to_numpy()))
print("\n(3) DEV, % CRPS: ALL vs none | HEM vs none | HEM vs ALL | HEM vs ALL on SH rows; (4) random groups vs ALL, median [min, max]")
for v in V:
    for b, m in BAND.items():
        a = [np.nanmean(q[v][:, m], 1) for q in (c0, one, hem)]; bs = Boot(Dv[0].station.to_numpy()[hd]); rr = [bt.ratio(np.nanmean(q[v][:, m], 1), a[1])[0] for q in ref]
        print(f"  {v} {b:6s}", bt.fmt(a[1], a[0]), "|", bt.fmt(a[2], a[0]), "|", bt.fmt(a[2], a[1]), "|", bs.fmt(a[2][hd], a[1][hd]), "| %+.2f [%+.2f,%+.2f]" % (np.median(rr), min(rr), max(rr)), flush=True)
