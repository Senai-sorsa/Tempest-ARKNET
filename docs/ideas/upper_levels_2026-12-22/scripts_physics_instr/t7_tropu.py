"""Does the SABER + MERRA-2 table (t2, average of both) help tropical u high up in CRPS on rockets, |lat| < 15?
Mean = w(z) F1a + (1 - w(z)) (layer + ramp(z) * (joined table - served climatology)); ramp 0 -> 1 over 4 km from z0; w = .5 below, w1 above the same ramp.
z0 in 54, 58, 62, 66; w1 in .5, .25, 0; also w1 alone without the table. The table holds no rocket data. CHOICE on ODD years (own constant spread),
JUDGE on EVEN years. RULE (before the run): chosen arm with the table beats today (w .5, own honest spread) over 56-76 km, station-month CI < 0,
better at >= 80 % of stations with >= 100 soundings; breakthrough if >= 5 %. Also: beats 'w1 alone' (is the table needed?), CI < 0.
Limits: few rockets above 70 km, table is the mean of 8 S and 8.7 N, 3-5 stations."""
from rk import *
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_main"))
import rocket_wind as rw
from rocket_wind import run, arm
import t2_eqwind as e2
print("\n==== t7")
d = rw.rockets(); g = np.abs(d["lat"]) < 15; d = {k: v[g] for k, v in d.items()}; o = run(d, 2)["u"]; y = d["Y"][:, 0]; zk = ZG / 1e3; F, L = arm(o, 1)[0], arm(o, 0)[0]
dl = np.stack([np.interp(zk, e2.H, r) for r in e2.E["SABER+MERRA-2"] - e2.E["served layer"]])[d["month"]]
def mk(z0, w1, tab): r = np.clip((zk - z0) / 4, 0, 1); w = .5 + (w1 - .5) * r; return w * F + (1 - w) * (L + tab * r * dl)
E = {"today": mk(80, .5, 0)}; E.update({(z0, w1, tab): mk(z0, w1, tab) for z0 in (54, 58, 62, 66) for w1 in (.5, .25, 0) for tab in (0, 1) if not (w1 == .5 and tab == 0)})
clu = np.unique(np.char.add(np.char.add(d["st"].astype(str), "_"), (d["year"] * 12 + d["month"]).astype(str)), return_inverse=True)[1]; odd = d["year"] % 2 == 1; q = (zk >= 56) & (zk <= 77)
print("n odd/even", odd.sum(), (~odd).sum(), "| finite u by level, even", dict(zip(zk.round().astype(int).tolist(), np.isfinite(y[~odd]).sum(0).tolist())))
def P(m, e, B=q): return np.nanmean(np.where(np.isfinite(y[e]), crps_g(y[e], m[e], np.sqrt(np.nanmean((m - y)[odd] ** 2, 0))), np.nan)[:, B], 1)
sc = {k: np.nanmean(P(m, odd)) for k, m in E.items()}; print("odd years, vs today:", " ".join(f"{k}:{100 * v / sc['today'] - 100:.1f}" for k, v in sc.items() if k != "today"))
t1 = min((k for k in sc if k[2] == 1 and k != "today"), key=sc.get); t0 = min((k for k in sc if k[2] == 0 and k != "today"), key=sc.get); t66 = (66, .5, 1); e = ~odd; st = d["st"].astype(str)[e]; S = [x for x in np.unique(st) if (st == x).sum() >= 100]
for nm, a, r in (("chosen table vs today", t1, "today"), ("chosen weight only vs today", t0, "today"), ("chosen table vs weight only", t1, t0), ("table from 66 km vs today", t66, "today")):
    p, b = P(E[a], e), P(E[r], e); ok = np.isfinite(p)
    print(f"{nm:30s} {a} %6.2f [%6.2f, %6.2f]" % boot_ratio(p[ok], b[ok], clu[e][ok]), "| 36-70 km %6.2f [%6.2f, %6.2f]" % boot_ratio(P(E[a], e, bi(36, 70)), P(E[r], e, bi(36, 70)), clu[e]),
          f"| stations {sum(np.nanmean(p[st == x]) < np.nanmean(b[st == x]) for x in S)}/{len(S)} |", " ".join("%d-%d: %.1f" % (B[0], B[1], 100 * np.nanmean(P(E[a], e, bi(*B))) / np.nanmean(P(E[r], e, bi(*B))) - 100) for B in BANDS))
for k in ("today", t0, t1, t66): print("bias even years", k, " ".join("%.1f" % np.nanmean((E[k] - y)[e][:, bi(*B)]) for B in BANDS))
