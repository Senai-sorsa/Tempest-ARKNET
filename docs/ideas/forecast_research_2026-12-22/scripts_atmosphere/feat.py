"""Flow features from the 7483-place HRES store at the shared sample's cases. python feat.py OUTDIR YYYYMM ...
Per (valid, lead, point, 44 heights), 7 groups x (u, v, T, RH): 0 d/dx, 1 d/dy at constant height (per 100 km), 2 rms texture around the local plane,
3 / 4 signed change to the run 12 / 24 h earlier (older run minus this run, same valid time), 5 rms of the 24 h change around the place (Gauss 500 km),
6 the same around the upstream place (500 hPa wind x 24 h, at most 2500 km). Only runs OLDER than the served one are used; NaN where none exists."""
import os, sys
import numpy as np
from tempest.geo import global_store as gs
from tempest.forecast import modeF_global as mf
from tempest.profiles.to_heights import HEIGHTS, geometric_height
out = sys.argv[1]; R = 6371.0
pts = gs.points(gs.STORE)
xyz = lambda la, lo: np.stack([np.cos(np.radians(la)) * np.cos(np.radians(lo)), np.cos(np.radians(la)) * np.sin(np.radians(lo)), np.sin(np.radians(la))], -1)
X = xyz(pts["lat"], pts["lon"])


def nbr(c, k):
    d = R * np.arccos(np.clip(c @ X.T, -1, 1)); j = np.argpartition(d, k, 1)[:, :k]
    return j, np.take_along_axis(d, j, 1)


def interp(zp, a, agl):
    """a (P, 13, F) on heights zp (P, 13, increasing) -> (P, 44, F); held constant below / above."""
    k = np.clip((zp[:, None] <= agl[:, :, None]).sum(-1) - 1, 0, 11); i = np.arange(len(zp))[:, None]
    w = np.clip((agl - zp[i, k]) / (zp[i, k + 1] - zp[i, k]), 0, 1)[..., None]
    return a[i, k] * (1 - w) + a[i, k + 1] * w


def month(ym):
    h = gs.hres(ym, gs.HRES); m, oro = mf.hres_month(h, pts, True)
    F = np.stack([m["u"], m["v"], m["t"], m["r"]], -1).astype(np.float32)
    return F, geometric_height(m["z"]).astype(np.float32), oro, np.asarray(h["valid"], "datetime64[h]"), np.asarray(h["lead_h"])


for ym in sys.argv[2:]:
    assert "202101" <= ym <= "202212"
    with np.load(f"{os.environ['FC']}/cube_{ym}.npz") as c:
        p, V, leads, vi = c["point"], c["valid"].astype("datetime64[h]"), c["lead_h"], c["vi"]
    F, Z, oro, valid, lead = month(ym)
    la, lo = np.radians(pts["lat"][p]), np.radians(pts["lon"][p])
    E = np.stack([-np.sin(lo), np.cos(lo), 0 * lo], -1); N = np.stack([-np.sin(la) * np.cos(lo), -np.sin(la) * np.sin(lo), np.cos(la)], -1)
    c0 = X[p]; j, d = nbr(c0, 24); q = X[j]
    w = np.exp(-.5 * (d / 350) ** 2)
    A = np.stack([np.ones_like(d), (q * E[:, None]).sum(-1) * R / 100, (q * N[:, None]).sum(-1) * R / 100], -1)     # tangent plane, 100 km
    AW = A * w[..., None]; pin = np.einsum("pab,pkb->pak", np.linalg.inv(np.einsum("pka,pkb->pab", AW, A) + np.diag([0, 1e-3, 1e-3])), AW)
    jb, db = nbr(c0, 48); wb = np.exp(-.5 * (db / 500) ** 2); wb /= wb.sum(1, keepdims=True)
    G = np.full((len(vi), len(p), 44, 28), np.nan, np.float16)
    agl = np.asarray(HEIGHTS, np.float32)[None] + geometric_height(oro[p] * 9.80665)[:, None]
    for n in range(len(vi)):
        at = lambda a: np.flatnonzero((valid == V[vi[n]]) & (lead == leads[n] + a))
        i, = at(0); old = [at(12), at(24)]
        f = np.moveaxis(F[i], 0, 1); zp = Z[i].T                                      # (7483, 13, 4), (7483, 13)
        fit = np.einsum("pak,pklf->palf", pin, f[j]); gz = np.einsum("pak,pkl->pal", pin[:, 1:], zp[j])
        z0, f0 = zp[p], f[p]; dfdz = np.stack([np.gradient(f0[..., b], axis=1) / np.gradient(z0, axis=1) for b in range(4)], -1)
        g = fit[:, 1:] - dfdz[:, None] * gz[..., None]                                # constant pressure -> constant height
        res = f[j] - np.einsum("pka,palf->pklf", A, fit)
        parts = [g[:, 0], g[:, 1], np.sqrt((res ** 2 * w[..., None, None]).sum(1) / w.sum(1)[:, None, None])]
        nan = np.full_like(f0, np.nan)
        parts += [np.moveaxis(F[o[0]], 0, 1)[p] - f0 if len(o) else nan for o in old]
        if len(old[1]):
            D2 = (np.moveaxis(F[old[1][0]], 0, 1) - f) ** 2
            uv = f0[:, 7, :2] * 86.4; uv = uv * np.minimum(1, 2500 / np.maximum(np.hypot(*uv.T), 1))[:, None]
            cu = c0 - (E * uv[:, :1] + N * uv[:, 1:]) / R; cu /= np.linalg.norm(cu, axis=1, keepdims=True)
            ju, du = nbr(cu, 48); wu = np.exp(-.5 * (du / 500) ** 2); wu /= wu.sum(1, keepdims=True)
            parts += [np.sqrt((D2[jb] * wb[..., None, None]).sum(1)), np.sqrt((D2[ju] * wu[..., None, None]).sum(1))]
        else:
            parts += [nan, nan]
        G[n] = interp(z0, np.concatenate(parts, -1), agl)
    np.savez(f"{out}/feat_{ym}.npz", G=G); print(ym, G.shape, np.nanmean(np.abs(G[:10].astype(np.float32)), (0, 1, 2)).round(3), flush=True)
