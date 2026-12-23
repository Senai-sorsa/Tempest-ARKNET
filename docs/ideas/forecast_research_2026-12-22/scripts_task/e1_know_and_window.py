"""E1. (a) How much is left over climatology, per user outcome? CRPS of served members against the DULL climatology: ERA5 outcomes of the same place, half year (Apr-Sep / Oct-Mar), 2021.
RULE (before the run): the tool should say "no better than climatology" where the 95 % range of (served / climatology - 1) reaches above -5 %.
(b) A 6-hour launch window, strongest wind 0-12 km below X in all 7 hours. Same members (as served with one seed), independent members (another seed per hour), and hourly noise with
the memory inferred in d1 (day 1: .41 after 3 h, day 5: .59 after 3 h, exp law on the copula normals). The forecast is held constant through the window (no archive has the hours), so this shows how far
the ANSWERS lie apart; it cannot say which is right. RULE: a window product needs its own memory if same-seed and independent differ by > .10 in told probability in >= 20 % of the cases that are in doubt
(same-seed probability .1-.9) and the inferred memory lies > .05 from both on average. One variant each. 100 points, 60 members."""
import numpy as np
from fclib import load, boot
from common_b import *
P = np.arange(0, 400, 4); LI = [0, 2, 4, 6, 9]; N = 60; A = {}; W6 = {}; rng = np.random.default_rng(5); j = NAMES.index("max wind 0-12 km")
for y in (2021, 2022):
    for mo in range(1, 13):
        d = load(y, [mo]); half = int(4 <= mo <= 9)
        if y == 2021:
            ob = d["obs"][:, P]; ok = np.isfinite(ob).all(-1); pt = np.repeat(np.arange(100)[None], len(ob), 0)[ok]; o = outcomes(ob[ok][:, None], d["oro"][P][pt])[:, 0]
            for p, q in zip(pt, o): A.setdefault((p, half), []).append(q)
            continue
        for l in LI:
            ob = d["obs"][:, P]; fc = ob + d["err"][:, l][:, P] + d["mu"][:, l][:, P]; sd = d["sd"][:, l][:, P]; ok = np.isfinite(ob).all(-1) & np.isfinite(fc).all(-1) & np.isfinite(sd).all(-1)
            pt = np.repeat(np.arange(100)[None], len(ob), 0)[ok]; vt = np.repeat(np.arange(len(ob))[:, None] + 10 * mo, 100, 1)[ok]; ob, fc, sd = ob[ok], fc[ok], sd[ok]; oro = d["oro"][P][pt]; C = CH[LB[l]]["S"]
            def draw(z):
                x = fc[:, None] + sd[:, None] * (z @ C.T); x[..., 132:] = np.clip(x[..., 132:], 0, 100); return x
            nz = lambda: rng.standard_normal((len(ob), N, 176), dtype=np.float32)
            z = nz(); o = outcomes(ob[:, None], oro)[:, 0]; m = outcomes(draw(z), oro); c1 = np.stack([ecrps(m[..., k], o[:, k]) for k in range(9)], 1)
            c0 = np.full_like(c1, np.nan)
            for i, p in enumerate(pt):
                h = np.array(A.get((p, half), [])); c0[i] = [ecrps(h[None, :, k], o[i:i + 1, k])[0] for k in range(9)] if len(h) > 9 else np.nan
            W6.setdefault(("c", l), []).append((c1, c0, vt))
            if l in (0, 4):
                a = {0: .41, 4: .59}[l] ** (1 / 3); mx = lambda q: np.hypot(q[..., :44], q[..., 44:88])[..., H <= 12000].max(-1); s = mx(draw(z)); ind, mem, zz = s.copy(), s.copy(), z
                for t in range(6): ind = np.maximum(ind, mx(draw(nz()))); zz = a * zz + np.sqrt(1 - a * a) * nz(); mem = np.maximum(mem, mx(draw(zz)))
                W6.setdefault(("w", l), []).append(np.stack([[(q < X).mean(1) for q in (s, mem, ind)] for X in (20, 30, 40)]))
print("(a) CRPS served against climatology, % [95 % range]")
for k, nm in enumerate(NAMES):
    line = f"{nm:34s}"
    for l in LI:
        a, b, v = (np.concatenate([q[i] for q in W6["c", l]]) for i in range(3)); g = np.isfinite(b[:, k]); r = 100 * np.array(boot(bysum(a[g, k], v[g]), bysum(b[g, k], v[g]))) - 100
        line += f"| d{l+1} {r[0]:+.0f} [{r[1]:+.0f},{r[2]:+.0f}] "
    print(line)
print("(b) window calm in all 7 hours: mean told probability among cases in doubt")
for l in (0, 4):
    q = np.concatenate(W6["w", l], -1)
    for i, X in enumerate((20, 30, 40)):
        s, m, n = q[i]; g = (s > .1) & (s < .9)
        print(f"day {l+1} X {X}: in doubt {g.sum()} of {len(s)} | same members {s[g].mean():.2f} | inferred memory {m[g].mean():.2f} | independent {n[g].mean():.2f} | share same - independent > .10: {(s - n > .1)[g].mean():.2f}")
