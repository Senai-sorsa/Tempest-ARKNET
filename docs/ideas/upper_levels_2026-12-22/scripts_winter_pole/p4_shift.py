"""T3 (idea 1, river flood routing): do last pass's temperatures ABOVE a level predict today's error at the level, because a warming's trace travels down?
Written before the run. MLS field 10 and 20 days old at the site (site value and zonal mean, both minus today's net mean). Each level fitted alone, own column + season as base, winters left out.
Arms per level z: same (z-2..z+2 km); up (z-2..z+20 km); down (z-20..z+2 km); all 36-76 km. Truth: T of MLS and of SABER.
PASS: 'up' beats 'same' by >= 2 % at 36-70 km on both satellites, winter interval below 0, AND beats 'down' (else it is just more levels). KILL: less than 1 %. Usage: p4_shift.py WP"""
from p3_ceiling import *
from common import ZO
X0 = np.c_[M["own"], M["sea"]]; Zk = ZO / 1000
for L in (10, 20):
    F = load([f"mls_{L}"])[f"mls_{L}"]
    for tn, kd in (("MLS", 0), ("SABER", 1)):
        Y = M["eT"]; ok = (M["kind"] == kd) & np.isfinite(Y).all(1) & np.isfinite(F).all(1); q = ok & pole; pr = {a: np.full(Y.shape, np.nan, np.float32) for a in ("own", "same", "up", "down", "all")}; ls = {}
        for k in range(21):
            y = np.where(ok, Y[:, k], 0)[:, None]
            for a, (u, d) in dict(own=(None, None), same=(2, 2), up=(20, 2), down=(2, 20), all=(99, 99)).items():
                G = X0 if u is None else np.c_[X0, F[:, np.tile((Zk >= Zk[k] - d) & (Zk <= Zk[k] + u), 2)]]
                p, l = fitpred(G, y, ok, (.1, .3, 1)); pr[a][:, k] = p[:, 0]; ls.setdefault(a, []).append(l)
        print(f"\nMLS field {L} d old, truth T on {tn}: rows {(q & ~dev).sum()} winters {len(np.unique(win[q & ~dev]))}")
        for a in ("same", "up", "down", "all"): line(a + " vs own", Y, pr[a], pr["own"], q, np.median(ls[a]))
        for a, b in (("up", "same"), ("up", "down"), ("all", "same")): line(f"{a} vs {b}", Y, pr[a], pr[b], q, 0)
