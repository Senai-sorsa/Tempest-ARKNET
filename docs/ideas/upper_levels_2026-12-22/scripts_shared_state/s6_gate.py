"""Idea 1, the ONE repair, and a check on stations that played no part in it.
Seen on the judged stations before this was written: v in the tropics +1.3 % and heights 32-34 km in the tropics and south +12 to +28 % at 1 day (s2_score_kf.log).
Repair: correction = k x filter correction, spread = base spread x c; k and c per output, 5 latitude zones and delay, fitted ONLY on the source stations of the other blocks
(each source station's state comes from the other half of the sources). Zones are pulled towards the all-zone value with the weight of 3000 rows. k is kept in 0-1.2, c in 0.5-1.
RULE (written before the first run) = the PASS rule of s1_kf.py, asked TWICE: (A) judged stations (they showed the fault, so weaker evidence), (B) the 45 comparison stations, 1991-2021,
same left-out blocks: never used in the nets, shapes, filter, k or c here, and not looked at before for this filter. Both must pass. Raw filter shown on (B) as well.
Usage: s6_gate.py gate | s6_gate.py net <folds> | s6_gate.py check. Writes <SS>/gate_<f>.npz, <SS>/cmp_<f>.npz"""
from s1_kf import *
ZE = np.array([-50, -15, 15, 50])
def fit_gate(f, i, r, src, bk, q):
    """k, c (5 zones, 4 delays, 42) from source rows of the other blocks"""
    a = np.flatnonzero(src & (bk != f)); z = np.digitize(M["lat"][i[a]], ZE); k, c = np.zeros((5, 4, 42)), np.zeros((5, 4, 42)); R = r[a]; ok = np.isfinite(R); R = np.nan_to_num(R)
    for l in range(4):
        p = np.where(ok, q["m"][a, l] @ q["V"].T, 0); S = lambda x: np.stack([x[z == u].sum(0) for u in range(5)]).astype(float); n = S(ok * 1.); rp, pp, rr = S(R * p), S(p * p), S(R * R); w = 3000 / n.sum(0)
        k[:, l] = np.clip((rp + w * rp.sum(0)) / (pp + w * pp.sum(0)), 0, 1.2); kk = k[:, l]; s2 = rr - 2 * kk * rp + kk ** 2 * pp; g = k_all = np.clip(rp.sum(0) / pp.sum(0), 0, 1.2); sa = rr.sum(0) - 2 * g * rp.sum(0) + g ** 2 * pp.sum(0); c[:, l] = np.clip(np.sqrt((s2 + w * sa) / (rr + w * rr.sum(0))), .5, 1)
    return k, c
def use_gate(k, c, lat, mu, sd, V, m):
    z = np.digitize(lat, ZE); return np.stack([mu + sd * k[z, l] * (m[:, l] @ V.T) for l in range(4)], 1).astype("f4"), np.stack([sd * c[z, l] for l in range(4)], 1).astype("f4")
if __name__ == "__main__":
    i, r, Y, mu, sd, held, src = load_base(); bk = block(M["yr"][i]); what = sys.argv[1]
    if what == "gate":
        for f in range(6):
            q = np.load(os.path.join(SS, f"kf_{f}.npz")); q = {k: q[k] for k in ("m", "V")}; k, c = fit_gate(f, i, r, src, bk, q); w = np.flatnonzero(held & (bk == f)); m2, s2 = use_gate(k, c, M["lat"][i[w]], mu[w], sd[w], q["V"], q["m"][w]); np.savez(os.path.join(SS, f"gate_{f}.npz"), i=i[w], mu=m2, sd=s2, k=k, c=c)
            if f == 0:
                for z in range(5): print("zone", z, "delay 1: k at 22 26 30 34 km, u v T", k[z, 0][[3, 7, 11, 13, 17, 21, 25, 27, 31, 35, 39, 41]].round(2), "c", c[z, 0][[3, 7, 11, 13, 17, 21, 25, 27, 31, 35, 39, 41]].round(2))
    if what == "net":                                       # the same base nets again (same rows, same seed), now predicting the comparison stations
        from nets import fit, torch
        torch.set_num_threads(4); h_, s_, *_ = stations(); ba = block(M["yr"]); thin = (M["yr"] < 2021) | (np.random.default_rng(1).random(len(M["yr"])) < 0.3)
        for f in map(int, sys.argv[2:]):
            o = os.path.join(SS, f"cmp_{f}.npz")
            if os.path.exists(o): continue
            t0 = time.time(); tr = np.flatnonzero(s_ & (ba != f) & thin); te = np.flatnonzero((M["grp"] == 2) & (ba == f)); assert M["yr"][te].max() <= 2021; X, Yt = xy(tr); p = fit(X, Yt, epochs=20, seed=f); m2, s2 = p(xy(te)[0]); j = np.flatnonzero(held & (bk == f))[:2000]; dm = p(xy(i[j])[0])[0] - mu[j]
            np.savez(o, i=te, mu=m2, sd=s2); print(f, len(te), f"same net as s0_base? rms difference of the mean {np.sqrt((dm ** 2).mean()):.4f}  {time.time() - t0:.0f}s", flush=True)
    if what == "check":
        z = [np.load(os.path.join(SS, f"cmp_{f}.npz")) for f in range(6)]; ic, mc, sc = (np.concatenate([a[k] for a in z]) for k in ("i", "mu", "sd")); fc = block(M["yr"][ic]); lt, lo = M["lat"][ic], M["lon"][ic]; Yc = xy(ic)[1]; HT = H_(lt, lo).astype("f4")
        cv = lambda a, b: np.stack([np.cos(np.radians(a)) * np.cos(np.radians(b)), np.cos(np.radians(a)) * np.sin(np.radians(b)), np.sin(np.radians(a))], 1)
        us, fs = np.unique(M["st"][ic], return_index=True); up, fp = np.unique(M["st"][i[src]], return_index=True); dg = np.degrees(np.arccos(np.clip((cv(lt[fs], lo[fs]) @ cv(M["lat"][i[src]][fp], M["lon"][i[src]][fp]).T).max(1), -1, 1))); far = np.isin(M["st"][ic], us[dg > 1]); print(f"comparison stations {len(us)}, farther than 1 degree from every source {int((dg > 1).sum())}; only those are scored; rows {int(far.sum())}")
        P = {n: (np.zeros((len(ic), 4, 42), "f4"), np.zeros((len(ic), 4, 42), "f4")) for n in ("raw filter", "repaired filter")}
        for f in range(6):
            q = np.load(os.path.join(SS, f"kf_{f}.npz")); g = np.load(os.path.join(SS, f"gate_{f}.npz")); w = np.flatnonzero(fc == f); zz, ee = project(r[src], q["V"], q["N"]); m, e, _ = run(cells(i[src], zz, ee, 1), (q["A"], q["Q"], q["a"]), int(q["infl"]), (DAY[ic[w]], HT[w]))
            for l in range(4): P["raw filter"][0][w, l], P["raw filter"][1][w, l] = apply(mc[w], sc[w], q["V"], m[:, l], e[:, l])
            P["repaired filter"][0][w], P["repaired filter"][1][w] = use_gate(g["k"], g["c"], lt[w], mc[w], sc[w], q["V"], m)
        np.savez(os.path.join(SS, "cmp_pred.npz"), i=ic, far=far, mu=P["repaired filter"][0], sd=P["repaired filter"][1]); yr = M["yr"][ic]; cb = crps_g(Yc, mc, sc); uc = np.concatenate([cols("u", b) for b in ("23-26", "27-30", "32-34")]); cell = lambda C, m, o: boot(np.nansum((C - cb)[m][:, o], 1), yr[m], np.nansum(cb[m][:, o], 1))
        ZN = {"all": far, "S of 50 S": far & (lt < -50), "50-15 S": far & (lt >= -50) & (lt < -15), "tropics": far & (np.abs(lt) < 15), "15-50 N": far & (lt >= 15) & (lt < 50), "N of 50 N": far & (lt >= 50)}; print({k: (int(m.sum()), len(np.unique(M["st"][ic][m]))) for k, m in ZN.items()})
        for n, (a, b) in P.items():
            C = [crps_g(Yc, a[:, l], b[:, l]) for l in range(4)]; print(f"\n== {n}, comparison stations: CRPS change %, delays 1, 5, 10, 30 days\nMAIN u 23-34 km ", "  ".join("%+.1f [%+.1f, %+.1f]" % cell(c, far, uc) for c in C))
            for zn, m in ZN.items():
                if m.sum() < 200: continue
                for v_, v in enumerate(VARS): print(f"{zn:12s} {v} 19-34 ", "  ".join("%+.1f [%+.1f, %+.1f]" % cell(c, m, np.arange(v_ * E, v_ * E + E)) for c in C), "| delay 1 by band", " ".join("%+.1f" % cell(C[0], m, cols(v, x))[0] for x in BAND))
            x = (Yc - a[:, 0]) / b[:, 0]; x = x[far]; print("90 % band holds u v T, delay 1:", [round(float((np.abs(x[:, k * E:k * E + E]) < 1.645).sum() / np.isfinite(x[:, k * E:k * E + E]).sum()), 3) for k in range(3)])
