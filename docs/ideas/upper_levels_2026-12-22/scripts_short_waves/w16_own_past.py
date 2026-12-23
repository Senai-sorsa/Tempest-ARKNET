"""Does a rocket station's own past beat the model above 34 km? (same trick as u1_own_past_19_34.py)
Rival: 24 earlier-year flights of the same station within 30 days of the season (whole seen profiles). Arms: 'served' = tool default, 'joint' = s1.182 v3 (station left out of its fit).
Reading (set before): a fault = own past better by >= 3 % with the range clear of zero, on any single height or profile measure. Heights 36-60 km, flights and rivals complete there.
Usage as w13_top.py: <rocket.npz> <rocket_served2.npz> <upper_wind_spread.npz> noisy -"""
src = open("w13_top.py", encoding="utf8").read().split("wf = np.clip((68. - hi)")[0]
exec(compile(src, "w13_top.py", "exec"))
g = np.arange(0, 25); z = hi[g]; Yh = yh[..., g]; full = np.isfinite(Yh).all((1, 2)); t0 = R["t"][K]; DOY = V["doy"][J]; Y_ = V["year"][J]
# rivals come from ALL flights of the station, not only the 9000 drawn; one flight per hour stamp
P = np.stack([R[c][:, gi(z)] for c in "UV"], 1).astype(float); okP = np.isfinite(P).all((1, 2)); allst = st; own = np.full((N, 2, n, len(g)), np.nan); keep = np.zeros(N, bool)
for i in np.where(full)[0]:
    q = np.where(okP & (allst == s_[i]) & (yy < Y_[i]) & (np.abs((do - DOY[i] + 182) % 365 - 182) <= 30))[0]
    if len(q) < 24: continue
    own[i] = P[rng.choice(q, n, replace=False)].transpose(1, 0, 2); keep[i] = True
k = np.where(keep)[0]; print("cases", len(k), "stations", len(set(s_[k])), "belts <25/25-50/>50", np.bincount(be[k], minlength=3))
Yk = Yh[k]; arm = {"own": own[k], "served": served[k][..., g], "joint": joint[k][..., g]}
def cr(x, y): x = np.sort(x, 1); w = 2 * np.arange(1, n + 1) - n - 1; return np.abs(x - y[:, None]).mean(1) - (x * w[None, :]).sum(1) / (n * (n - 1))
sp = lambda a: np.hypot(a[:, 0], a[:, 1])
F = {"largest 1 km change": lambda a: np.hypot(*np.moveaxis(np.diff(a, axis=-1), 1, 0)).max(-1), "roughness (rms 2nd diff)": lambda a: np.sqrt((np.diff(a, 2, axis=-1) ** 2).mean((1, -1))), "top speed": lambda a: sp(a).max(-1),
     "u change 36-60": lambda a: a[:, 0][..., -1] - a[:, 0][..., 0], "v change 36-60": lambda a: a[:, 1][..., -1] - a[:, 1][..., 0], "layer mean u": lambda a: a[:, 0].mean(-1), "layer mean v": lambda a: a[:, 1].mean(-1), "height of top speed": lambda a: z[sp(a).argmax(-1)].astype(float)}
for h in (36, 40, 44, 48, 52, 56, 60):
    for c in (0, 1): F[f"{'uv'[c]} {h} km"] = lambda a, h=h, c=c: a[:, c][..., h - 36]
ub, B_ = np.unique(np.array([f"{p}{q}" for p, q in zip(s_[k], mon[k])]), return_inverse=True); nb = len(ub); wB = rng.multinomial(nb, np.full(nb, 1 / nb), 1000)
def line(nm, f, m):
    y = f(Yk); sc = {a: cr(f(x), y) for a, x in arm.items()}; out = []
    for a in ("served", "joint"):
        p, q = (np.bincount(B_[m], sc[b][m], nb) for b in ("own", a)); r = 100 * (1 - (wB @ q) / (wB @ p)); x = f(arm[a])[m]
        out.append(f"{a} {100*(1-q.sum()/p.sum()):6.1f} [{np.quantile(r,.025):6.1f},{np.quantile(r,.975):6.1f}] in {((y[m]>=np.quantile(x,.05,1))&(y[m]<=np.quantile(x,.95,1))).mean():.2f} mean {x.mean():7.2f}")
    o = f(arm["own"])[m]; print(f"  {nm:26s} " + " | ".join(out) + f" | own in {((y[m]>=np.quantile(o,.05,1))&(y[m]<=np.quantile(o,.95,1))).mean():.2f} mean {o.mean():7.2f} | seen {y[m].mean():7.2f}")
print("plus = better than the station's own past, %")
for nm, m in [("all", np.ones(len(k), bool))] + [(f"belt {b}", be[k] == i) for i, b in enumerate(("<25", "25-50", ">50"))] + [(f"season {s}", SE[k] == i) for i, s in enumerate(("winter", "summer", "Apr+Oct"))]:
    if m.sum() < 60: print(nm, "too few", m.sum()); continue
    print(nm, m.sum())
    for a, f in F.items(): line(a, f, m)
