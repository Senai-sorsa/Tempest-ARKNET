"""Second run: t1c_combo.log is INVALID (ln p converted twice: rocket_wind.py was corrected during that run). Same rule.
After the unit fix (ln p in Pa): F1a weight and 24 h tide together on rocketsondes. Tide goes on the layer part only, factor (1 - w), F1a knows the hour.
Every arm gets its own honest constant spread per level (its rms on odd years), scored on even years. |lat| >= 15 and < 15, 36-70 km.
RULE (before the run): (a) v weight .25 + tide beats v weight 0 + tide, station-month CI < 0, better at >= 80 % of stations with >= 100 soundings;
(b) v weight .25 + tide beats today's mean by >= 5 % = BREAKTHROUGH. Other weights are shown, not chosen here."""
from rk import *
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_main"))
import rocket_wind as rw
from w2_noisy import run, arm
d = rw.rockets(); d["X"][:, 4] += np.log(100.0) * (np.median(d["X"][:, 4, 8]) < 4); assert 6 < np.median(d["X"][:, 4, 8]) < 7; o = run(d, 2)
clu = np.unique(np.char.add(np.char.add(d["st"].astype(str), "_"), (d["year"] * 12 + d["month"]).astype(str)), return_inverse=True)[1]
q = bi(36, 70); odd = d["year"] % 2 == 1; aL = np.abs(d["lat"]); lst = (d["hour"] + d["lon"] / 15) % 24
for i, c in ((1, "v"), (0, "u")):
    f, _ = tide(c.upper()); W = np.nan_to_num(f(d["month"], d["lat"], lst)); Wt = W[:, uf.OUT_K] - W[:, uf.K34][:, None] * np.exp(-(ZG - ZG[0]) / 30e3); y = d["Y"][:, i]
    E = {f"w{w:g}{'+tide' if h else ''}": arm(o[c], w)[0] + h * (1 - w) * Wt for w in (0, .25, .5, .75, 1) for h in (0, 1)}
    for zn, s in (("|lat|>=15", aL >= 15), ("|lat|<15", aL < 15)):
        e = s & ~odd; C = {k: np.where(np.isfinite(y[e]), crps_g(y[e], m[e], np.sqrt(np.nanmean((m - y)[s & odd] ** 2, 0))), np.nan) for k, m in E.items()}
        P = {k: np.nanmean(v[:, q], 1) for k, v in C.items()}; base = "w0" if c == "v" else "w0.5"
        print(f"\n{c} {zn} even years n {e.sum()}, today = {base}")
        for k in E:
            S = [x for x in np.unique(d["st"][e]) if (d["st"][e] == x).sum() >= 100]; g = lambda r: sum(np.nanmean(P[k][d["st"][e] == x]) < np.nanmean(P[r][d["st"][e] == x]) for x in S)
            print(f"  {k:11s} vs today %6.2f [%6.2f, %6.2f]" % boot_ratio(P[k], P[base], clu[e]), "vs w0+tide %6.2f [%6.2f, %6.2f] |" % boot_ratio(P[k], P["w0+tide"], clu[e]), " ".join("%6.1f" % (100 * np.nanmean(C[k][:, bi(*B)]) / np.nanmean(C[base][:, bi(*B)]) - 100) for B in BANDS), f"| stations better than today {g(base)}/{len(S)}, than w0+tide {g('w0+tide')}/{len(S)}", flush=True)
