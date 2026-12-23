"""ONE REPAIR of q6 (narrow FAIL: sharpest warmings 2-10 km .81-.83 of real, because sheets that cross a model height are cut in two). Every library piece knows
what followed it in nature (temperature and wind change over the first 100 m above, roughness of the next piece); the next piece is the one of K candidates
that continues this best. Replaces the linked roughness field. Rules unchanged; 2019 is then read a second time (disclosed).
Third form of the fine detail 0-18 km: one REAL piece of atmosphere per model segment, wind and temperature detail together (10 m departures from the
straight line between the two model heights), so sheets, layers and their link (strong shear sits in stable sheets) come along by themselves.
Pick: the K library segments (same band and length) nearest in mean stability (weight 4) and mean shear size (ranks); among them the one whose wind roughness rank follows
a normal field linked from segment to segment (link measured on the library). The piece is turned so its mean shear points along the segment's own shear,
mirrored for the other hemisphere. Every model height is exact by construction. No noise sizes, slopes or quantile tables.
Tuning: library 2017, tested on 2018. Judge once: library 2017-18, sondes of 2019, seeds 6 and 7.
Rules, set before the judge run: those of q4 for temperature (rms of T change over 50/100/250 m .9-1.1; warm and cool peaks over 50/100 m, mean and 95 %, .85-1.15;
Ri < .25 share .8-1.2; layers steeper than 12 K/km not above 1.5 x real) AND for wind: rms of change over 50/100/250 m .9-1.1, peak over 50/100/250 m mean and 95 % .85-1.15.
Tuning found: weight 1-8 and K 5-30 all alike; the over-steep share at 10-18 km follows the library year (real 2017 .0018, 2018 .0008), not the matching.
Usage: python q7_joined_pieces.py [judge K]"""
import sys
_a = sys.argv[1:]
exec(open("docs/ideas/upper_levels_2026-12-22/scripts_flight/q4_stability_detail.py", encoding="utf8").read().split('\nif __name__')[0])
from scipy.spatial import cKDTree
Hh = np.asarray(H, float); IX = np.searchsorted(FINE, Hh); WST = 4.; WF = np.array([1., .5, .5, .5]); SG = [k for k in range(len(Hh) - 1) if IX[k + 1] - IX[k] > 1]
KEY = {k: (int(sg.BAND_OF_SEG[k]), int(IX[k + 1] - IX[k])) for k in SG}


def cut(X, k):
    """piece k of every profile: departures (n, 3, m+1) from the straight line, end-to-end change (n, 3)"""
    a, b = IX[k], IX[k + 1]; x = X[:, :, a:b + 1]; f = np.linspace(0, 1, b - a + 1)
    return x - x[:, :, :1] * (1 - f) - x[:, :, -1:] * f, x[:, :, -1] - x[:, :, 0]


def xy(p, ch):
    n = len(p["st"]); return np.stack([np.searchsorted(p["st"], ch[:, 2]) / n * WST, np.searchsorted(p["sh"], np.hypot(ch[:, 0], ch[:, 1])) / n], 1)


def feat(d, ch):
    """T change and along/across wind change over the first 100 m (turned to the mean shear), log roughness"""
    m = d.shape[2] - 1; q = min(10, m); e = d[:, :, q] + ch * q / m; w = (e[:, 0] + 1j * e[:, 1]) * np.exp(-1j * np.angle(ch[:, 0] + 1j * ch[:, 1])) / q
    return np.stack([e[:, 2] / q, w.real, np.abs(w.imag), np.log(np.sqrt((d[:, :2] ** 2).mean((1, 2))) + .02)], 1)


def library(X, la):
    P = {}
    for key in sorted(set(KEY.values())):
        ks = [k for k in SG if KEY[k] == key]; c = [cut(X, k) for k in ks]; dep = np.concatenate([q[0] for q in c]); ch = np.concatenate([q[1] for q in c])
        p = P[key] = dict(dep=dep, ch=ch, st=np.sort(ch[:, 2]), sh=np.sort(np.hypot(ch[:, 0], ch[:, 1])), sou=np.tile(la < 0, len(ks)), r=np.sqrt((dep[:, :2] ** 2).mean((1, 2))))
        p["tree"] = cKDTree(xy(p, ch))
    for a_, k in enumerate(SG):    # what follows piece k in nature
        p = P[KEY[k]]; p.setdefault("suc", []); p.setdefault("own", []); p["own"].append(feat(*cut(X, k)))
        p["suc"].append(feat(*cut(X, SG[a_ + 1])) if a_ + 1 < len(SG) else np.zeros((len(X), 4)))
    for p in P.values(): p["suc"] = np.concatenate(p["suc"]); p["own"] = np.concatenate(p["own"]); p["sd"] = p["own"].std(0)
    prev = None; L = []
    for k in SG:    # roughness rank inside the own neighbourhood, link from segment to segment
        d, ch = cut(X, k); p = P[KEY[k]]; i = p["tree"].query(xy(p, ch), 40)[1]
        z = ndtri(((p["r"][i] < np.sqrt((d[:, :2] ** 2).mean((1, 2)))[:, None]).sum(1) + .5) / 41)
        if prev is not None: L.append((KEY[k][0], np.corrcoef(prev, z)[0, 1]))
        prev = z
    P["link"] = np.array([np.mean([r for b, r in L if b == j]) for j in range(3)])
    return P


def draw6(P, Xn, la, rng, K):
    """Xn (n, 3, len(FINE)) u, v, T, read at the model heights only -> same shape"""
    n = len(Xn); lin = np.stack([sg._node_interp(Xn[:, j]) for j in range(3)], 1); out = lin.copy(); z = None
    for k in SG:
        p = P[KEY[k]]; a, b = IX[k], IX[k + 1]; ch = lin[:, :, b] - lin[:, :, a]; i = p["tree"].query(xy(p, ch), K)[1]; r = P["link"][KEY[k][0]]
        if z is None: j = rng.integers(0, K, n)
        else: j = ((((p["own"][i] - z[:, None]) / p["sd"]) ** 2) @ WF + 1e-9 * rng.random(i.shape)).argmin(1)
        i = i[np.arange(n), j]; z = p["suc"][i]
        w = p["dep"][i, 0] + 1j * p["dep"][i, 1]; c = p["ch"][i, 0] + 1j * p["ch"][i, 1]; mir = p["sou"][i] != (la < 0); w[mir] = w[mir].conj(); c[mir] = c[mir].conj()
        w = w * np.exp(1j * (np.angle(ch[:, 0] + 1j * ch[:, 1]) - np.angle(c)))[:, None]
        out[:, 0, a:b + 1] += w.real; out[:, 1, a:b + 1] += w.imag; out[:, 2, a:b + 1] += p["dep"][i, 2]
    return out


def wtab(u, v, u0, v0):
    ok = True; g = lambda x, lo, hi: lo <= x <= hi
    for b, (lo, hi) in BAND.items():
        s = f"  wind   {b:6s}"
        for dz in (50, 100, 250):
            m = dz // 10; k = (FINE[:-m] >= max(lo, 50)) & (FINE[m:] <= hi)
            q, q0 = [np.hypot(x[:, m:] - x[:, :-m], y[:, m:] - y[:, :-m])[:, k] for x, y in ((u, v), (u0, v0))]
            a = np.sqrt((q ** 2).mean() / (q0 ** 2).mean()); p, p0 = q.max(1), q0.max(1); e = [p.mean() / p0.mean()] + [np.quantile(p, c) / np.quantile(p0, c) for c in (.95, .99)]
            s += f"{dz} m rms {a:.2f} peak {e[0]:.2f}/{e[1]:.2f}/{e[2]:.2f} | "; ok &= g(a, .9, 1.1) and g(e[0], .85, 1.15) and g(e[1], .85, 1.15)
        print(s, flush=True)
    return bool(ok)


def run6(P, X, la, seed, K, t):
    o = draw6(P, X, la, np.random.default_rng([seed, 109]), K); print(f" K {K} seed {seed} | largest change at a model height {np.abs(o - X)[:, :, IX].max():.1e}")
    a = table("new", tst(o[:, 0], o[:, 1], o[:, 2]), t); return a & wtab(o[:, 0], o[:, 1], X[:, 0], X[:, 1])


if __name__ == "__main__":
    j = "judge" in _a; X, la, mo = load([2017, 2018] if j else [2017]); P = library(X, la); Y, yl, ym = load([2019] if j else [2018]); t = tst(Y[:, 0], Y[:, 1], Y[:, 2])
    print("library", len(X), "JUDGE 2019" if j else "test 2018", len(Y), "| roughness link", P["link"].round(2), {k: len(P[k]["r"]) for k in sorted(set(KEY.values()))})
    if j: print("PASS" if all([run6(P, Y, yl, s, int(_a[1]), t) for s in (6, 7)]) else "FAIL")
    else:
        for K in (5, 15, 40): print(run6(P, Y, yl, 5, K, t))
