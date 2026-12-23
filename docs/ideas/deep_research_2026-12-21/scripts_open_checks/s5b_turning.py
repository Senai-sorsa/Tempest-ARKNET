"""Item 5, the turning residual: can the existing RA28 step (rotate each member's departure from the ensemble mean by theta(z), mean kept) remove it on the
stack of record, and does a score respond? theta(z) = median balloon veer minus median member veer from the lowest level to z <= 1500 m, per |lat| > 15 hemisphere, fitted on
b5 (<= 2021) with the scored station fold left out, applied to DEV. Arms: hem = one table per hemisphere, odd = one table with the sign of latitude, nosign = one table
without the sign (what a hemisphere-blind correction can do). Usage: s5b_turning.py a|b|c"""
import sys; sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_open_checks")
from oc import *
r_ = sys.argv[1]
def get(tag, name): c, k = cases(tag); allc = pd.read_csv(K + tag + "_cases.csv").case.astype(str).tolist(); return c, load(name, k, allc), truth(tag, k)
B, D_ = get("b5", f"b5_lr4nf4k_msw3{r_}"), get("dev", f"lr4nf4k_msw3{r_}_lqm70s50_sshigh_uv"); lo = np.flatnonzero(H <= 1500)
def veer(u, v): a = u[..., :1] * v[..., lo] - v[..., :1] * u[..., lo]; b = u[..., :1] * u[..., lo] + v[..., :1] * v[..., lo]; return -np.degrees(np.arctan2(a, b))   # positive = clockwise with height
us = np.unique(np.r_[B[0].station, D_[0].station]); fo = dict(zip(us, np.random.default_rng(0).permutation(len(us)) % 4)); fb, fd = (q[0].station.map(fo).to_numpy() for q in (B, D_))
lb, ld = B[0].lat.to_numpy(), D_[0].lat.to_numpy(); vt, vm = veer(B[2]["u"], B[2]["v"]), veer(B[1]["u"], B[1]["v"])
md = lambda r: np.nanmedian(vt[r], 0) - np.nanmedian(vm[r].reshape(-1, len(lo)), 0)
th = {a: np.zeros((len(ld), 44)) for a in ("hem", "odd", "nosign")}; taper = np.clip((1500 - H[lo]) / 500, 0, 1)
for f in range(4):
    n, s = np.flatnonzero((fb != f) & (lb > 15)), np.flatnonzero((fb != f) & (lb < -15)); tn, ts = md(n), md(s)
    for sg, t in ((1, tn), (-1, ts)):
        w = np.flatnonzero((fd == f) & (sg * ld > 15)); th["hem"][np.ix_(w, lo)] = t * taper; th["odd"][np.ix_(w, lo)] = sg * (tn - ts) / 2 * taper; th["nosign"][np.ix_(w, lo)] = (tn + ts) / 2 * taper
X, Y = D_[1], D_[2]; mu, mv = X["u"].mean(1, keepdims=True), X["v"].mean(1, keepdims=True); P = {"none": (X["u"], X["v"])}
for a, t in th.items(): c, s = np.cos(np.radians(t))[:, None], np.sin(np.radians(t))[:, None]; du, dv = X["u"] - mu, X["v"] - mv; P[a] = ((mu + c * du + s * dv).astype(np.float32), (mv - s * du + c * dv).astype(np.float32))
bt = Boot(D_[0].station.to_numpy()); st = D_[0].station.to_numpy(); ip = [int(np.argmin(abs(H - h))) for h in (H[0], 500, 1000, 1500)]
def es(p):                                                   # energy score of (u, v) at 4 low levels together: a joint score
    x = np.concatenate([p[0][..., ip], p[1][..., ip]], -1).astype(float); y = np.concatenate([Y["u"][:, ip], Y["v"][:, ip]], -1); n = x.shape[1]
    return np.linalg.norm(x - y[:, None], axis=-1).mean(1) - np.array([np.linalg.norm(q[:, None] - q[None], axis=-1).sum() / (2 * n * (n - 1)) for q in x])
print("theta at 1000 m (last fold): NH %+.1f SH %+.1f" % (tn[np.argmin(abs(H[lo] - 1000))], ts[np.argmin(abs(H[lo] - 1000))])); E0 = es(P["none"]); i1 = int(np.argmin(abs(H[lo] - 1000)))
VT = veer(Y["u"], Y["v"])
for z, m in (("NH", ld > 15), ("SH", ld < -15)): print(z, "median veer lowest level - 1 km: balloon %+.1f" % np.nanmedian(VT[m, i1]), *("%s %+.1f" % (a, np.median(veer(*p)[m][..., i1])) for a, p in P.items()))
C0 = [crps(P["none"][i], Y[v]) for i, v in enumerate("uv")]
for a in ("hem", "odd", "nosign"):
    e = es(P[a]); ok = np.isfinite(E0) & np.isfinite(e); w = np.where(ok, 1, np.nan); s_ = ld < -15
    print(a, "| joint energy score", bt.fmt(e * w, E0 * w), "| SH only", Boot(st[s_]).fmt((e * w)[s_], (E0 * w)[s_]), "|", *(f"{v} {b} " + bt.fmt(np.nanmean(crps(P[a][i], Y[v])[:, BAND[b]], 1), np.nanmean(C0[i][:, BAND[b]], 1)) for i, v in enumerate("uv") for b in ("0-1", "1-5")), flush=True)
