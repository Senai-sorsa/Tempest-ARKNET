"""Why s1.184 failed when served: where does the extra size of place-to-place differences above 18 km come from?
Same kind of cases and served builds as the judge (2022-23, look only, nothing fitted). For every cell: size at one place = drawn spread / rms(seen - member mean);
size of the difference, option off and on; likeness drawn between the two places against the likeness of the real errors. Heights 18 km (the input of the upper sampler) and up.
size(diff)^2 = size(one place)^2 x (1 - drawn likeness) / (1 - real likeness), so the overshoot splits into 'spread' and 'likeness'.
Usage: p1_why_s1184.py <kind D|L|S> <pairs>"""
import sys, time; sys.path[:0] = [".", "scripts/global"]
import numpy as np, v3_s1184_corridor_noise_judge as J
kind, npairs = sys.argv[1], int(sys.argv[2]); J.BH = (18e3, 20e3, 24e3, 30e3); rng = np.random.default_rng(77); t0 = time.time()
hs = J.SH if kind == "S" else J.BH; vs = ("T",) if kind == "S" else ("u", "v", "T")
C = J.saber_cases(npairs, rng) if kind == "S" else [c for c in J.balloon_cases(npairs, rng) if c["kind"] == kind]; g = J.api._global_runtime("models/global/bundle_v3"); X = {"off": [], "on": []}; Y = []; la = []
for i, c in enumerate(C):
    try: o = {k: J.ab(J.build(c, 48, 5000 + i, g, f), kind) for k, f in (("off", None), ("on", J.KERN))}
    except Exception as e: print("skip", repr(e)[:80]); continue
    for k in X: X[k].append(o[k])
    Y.append(np.stack([c["A"]["y"], c["B"]["y"]])); la.append(abs(c["A"]["lat"]))
Y = np.stack(Y).astype(float); la = np.array(la); X = {k: np.stack(v).astype(float) for k, v in X.items()}
if kind != "S" and Y[:, :, 2].mean() < 100: Y[:, :, 2] += 273.15 if X["off"][:, :, 2].mean() > 100 else 0
print(f"{kind}: {len(Y)} cases, {time.time() - t0:.0f} s. bias of the member mean (seen - drawn), then: size at one place | size of difference off, on | likeness: real errors, drawn off, drawn on")
for nm, w in (("all", la < 91), ("<20 deg", la < 20), ("20-45", (la >= 20) & (la < 45)), (">=45", la >= 45)):
    if w.sum() < 25: continue
    print(f"-- {nm}, {w.sum()} cases")
    for iv, v in enumerate(vs):
        for ih, h in enumerate(hs):
            y = Y[w][:, :, iv, ih]; r = {}
            for k in X:
                x = X[k][w][:, :, iv, :, ih]; m = x.mean(2); e = y - m; d = x[:, 1] - x[:, 0]; xa = x - m[:, :, None]
                r[k] = (np.sqrt(x.var(2, ddof=1).mean() / (e ** 2).mean()), np.sqrt(d.var(1, ddof=1).mean() / ((e[:, 1] - e[:, 0]) ** 2).mean()), 2 * (xa[:, 0] * xa[:, 1]).mean() / (xa ** 2).sum(1).mean(), 2 * (e[:, 0] * e[:, 1]).mean() / (e ** 2).sum(1).mean(), e.mean())
            a, b = r["off"], r["on"]; print(f"  {v} {h / 1000:.0f} km  bias {a[4]:+.2f} | one place {a[0]:.2f} | difference {a[1]:.2f} {b[1]:.2f} | likeness real {a[3]:.2f} off {a[2]:.2f} on {b[2]:.2f}")
