"""Part 1, structure across the 18 km join and the pressure that hangs on it. Measurement only (no pass rule). b5 = 2019-21, dev = 2022-23 (look). All seed a, 100 members.
A step sizes T(z+1)-T(z): sd of members / sd of balloons, and sd of the second difference (kink), whole band; chain vs same extension on the balloon's own top vs balloon.
B rank: correlation of (value - ensemble mean) at 18 km with the same at z: inside the chain's members, and of the balloon around the ensemble mean (what the members should mimic).
C u-T and u-v relation at one height: same comparison, plus lapse 16-18 vs lapse 19-22.
D ln p from T by the hydrostatic equation, 10 -> z km, against the balloon's own ln p: rms error of the ensemble mean, spread, and the parts born below / above 18 km. Floor = same integral with the balloon's own T."""
from co import *
nm = sys.argv[1]; c, X, tp, ot, oe, B = cases(nm, "a"); n = len(c); lb = lat_band(c.lat)
iz = [int(np.flatnonzero(H == z * 1000)[0]) for z in range(10, 19)]; S = ext(c, tp, 11); So = ext(c, {v: np.repeat(ot[v][:, None], 100, 1) for v in VARS}, 11)
C = np.stack([np.concatenate([X[v][:, :, iz], S[v]], 2) for v in VARS], 2); X = None          # (n, 100, 3, 23) 10-34 km
P = C.copy(); P[:, :, :, 9:] = np.stack([So[v] for v in VARS], 2); P[:, :, :, :9] = B[:, None, :3, :9]; O = B[:, :3]; k21 = 21
sd = lambda x: np.nanstd(x)
print("== A sd of T step / kink: chain/balloon, balloon-top/balloon (kink centred on height)")
for b in range(3):
    m = lb == b
    for i, v in enumerate(VARS):
        r = []
        for z in range(15, 30):
            j = z - 10; ok = m & np.isfinite(O[:, i, j - 1:j + 2]).all(1); f = lambda A: A[..., j + 1] - 2 * A[..., j] + A[..., j - 1]; o = sd(f(O[ok][:, i])); r.append(f"{z}:{sd(f(C[ok][:, :, i]))/o:.2f}/{sd(f(P[ok][:, :, i]))/o:.2f}")
        print(f"{BN[b]:6s} {v} " + " ".join(r))
print("== B correlation with 18 km around the ensemble mean: members | balloon")
mu = C.mean(1); D_ = C - mu[:, None]; Eo = O - mu
def cc(a, b):
    k = np.isfinite(a) & np.isfinite(b); return np.corrcoef(a[k], b[k])[0, 1]
for b in range(3):
    m = lb == b
    for i, v in enumerate(VARS): print(f"{BN[b]:6s} {v} " + " ".join(f"{z:.0f}:{cc(D_[m][:, :, i, 8].ravel(), D_[m][:, :, i, j].ravel()):+.2f}|{cc(Eo[m][:, i, 8], Eo[m][:, i, j]):+.2f}" for j, z in enumerate(Z) if z in (14, 16, 17, 19, 20, 22, 24, 26, 30, 32)))
print("== C cross relations around the ensemble mean: members | balloon")
for b in range(3):
    m = lb == b
    for nm2, (p, q) in {"u-v": (0, 1), "u-T": (0, 2), "v-T": (1, 2)}.items(): print(f"{BN[b]:6s} {nm2} " + " ".join(f"{z:.0f}:{cc(D_[m][:, :, p, j].ravel(), D_[m][:, :, q, j].ravel()):+.2f}|{cc(Eo[m][:, p, j], Eo[m][:, q, j]):+.2f}" for j, z in enumerate(Z) if z in (16, 18, 19, 20, 22, 26, 30)))
    la = lambda A, a, b_: A[..., b_ - 10] - A[..., a - 10]; print(f"{BN[b]:6s} T lapse 16-18 with lapse 19-22: members {cc(la(D_[m][:, :, 2], 16, 18).ravel(), la(D_[m][:, :, 2], 19, 22).ravel()):+.2f} balloon {cc(la(Eo[m][:, 2], 16, 18), la(Eo[m][:, 2], 19, 22)):+.2f}")
print("== D ln p error in %, 10 km to z (100 x ln p); height error in m ~ value/100 x RT/g")
g0 = 9.80665 * (1 - 0.0026373 * np.cos(2 * np.radians(c.lat.to_numpy()))); elev = c.elev_.to_numpy(float); G = lambda zz: g0 * (6371e3 / (6371e3 + zz * 1000 + elev)) ** 2
def lnp(T):   # T (..., 23) -> (..., 23) from 10 km; layer mean by the trapezium of 1/T
    out = np.zeros(T.shape); 
    for j in range(1, 23): dz = (Z[j] - Z[j - 1]) * 1000; g = G((Z[j] + Z[j - 1]) / 2).reshape((-1,) + (1,) * (T.ndim - 2)); out[..., j] = out[..., j - 1] - g * dz / 287.05 * .5 * (1 / T[..., j] + 1 / T[..., j - 1])
    return out
off = 273.15 if np.nanmean(O[:, 2]) < 100 else 0.; Lc, Lp, Lo = lnp(C[:, :, 2] + off), lnp(P[:, :, 2] + off), lnp(O[:, 2] + off); tr = B[:, 3] - B[:, 3, :1]
for b in (*range(3), -1):
    m = (lb == b) if b >= 0 else lb >= 0; print("--", BN[b] if b >= 0 else "all")
    for z in (18, 20, 24, 27, 30, 32):
        j = int(np.flatnonzero(Z == z)[0]); ok = m & np.isfinite(tr[:, j]) & np.isfinite(Lo[:, j]); e = 100 * (Lc[ok].mean(1) - tr[ok]); q = lambda x: float(np.sqrt(np.mean(x ** 2)))
        lo_, up = e[:, 8], e[:, j] - e[:, 8]; fl = 100 * (Lo[ok] - tr[ok])[:, j]; ep = 100 * (Lp[ok].mean(1) - tr[ok]); ep = ep[:, j] - ep[:, 8]; eT = 100 * np.log((C[ok][:, :, 2, j].mean(1) + off) / (O[ok][:, 2, j] + off)); er = e[:, j] - eT
        print(f" z {z} n {ok.sum():4d} lnp rms {q(e[:, j]):.2f} bias {e[:, j].mean():+.2f} spread {100*np.sqrt(Lc[ok][:, :, j].var(1).mean()):.2f} | born below 18 {q(lo_):.2f} above {q(up):.2f} r {np.corrcoef(lo_, up)[0,1] if z > 18 else 0:+.2f} | above, real top {q(ep):.2f} | floor {q(fl):.2f} | density rms {q(er):.2f}")
