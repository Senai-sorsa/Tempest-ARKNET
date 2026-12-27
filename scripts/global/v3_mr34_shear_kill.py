"""mr.34 (I-04 / C7): is there anything to gain from a trained shear head? Free test by resampling the members, no training.
Members of the bare nets only swap values, so no value at any height changes. Three ways:
  turn    u and v are dealt anew at every height in the rank order of the 100 most alike balloons up to 2018 (likeness of the member-mean
          column; balloons of the other hemisphere enter mirrored, v -> -v, so the turning follows the sign of the latitude; balloons within
          200 km of the scored station are left out)
  stable  whole wind columns are dealt anew to the T columns, strong shear to stable air (cost of s1.207 without its near-ground term)
  both    turn, then stable
Pass (the head is worth training): one way makes the turning error or the low-Ri excess at least 30 % smaller, range of the drop below 0,
and no CRPS of u, v, T or wind speed in the four bands is more than .3 % worse. Turning error = mean |member - balloon| turning over two
hemispheres and four bands (shadow card SH-3); low-Ri excess = rule 1 of s1.207. FAIL: no trained shear head, and mr.35 runs without BT-4v2.
  python scripts/global/v3_mr34_shear_kill.py --arms b5_A b5_B b5_C --out F.json [--smoke]
"""
import argparse, sys, time

sys.path[:0] = [".", "scripts/global"]
import numpy as np

import v3_served as S

WAYS = ("turn", "stable", "both"); NAMES = ("turning error", "low-Ri excess")


def templates(X, c, B, last=2018, k=100):
    """-> (n, k, 2, 44) u, v of the k most alike balloons of the bank per case"""
    use = np.flatnonzero(B["year"] <= last); obs = B["obs"][use][:, :3].astype(np.float32); la, lo = B["lat"][use], B["lon"][use]; sg = np.where(la < 0, -1, 1)
    obs[:, 1] *= sg[:, None]; m = np.stack([X[v].mean(1) for v in "uvT"], 1).astype(np.float32); sq = np.where(c.lat.to_numpy(float) < 0, -1, 1); m[:, 1] *= sq[:, None]
    mu, sd = obs.mean(0), obs.std(0) + 1e-6; fb, fq = ((obs - mu) / sd).reshape(len(obs), -1), ((m - mu) / sd).reshape(len(m), -1); n2 = (fb ** 2).sum(1)
    out = np.empty((len(c), k, 2, obs.shape[-1]), np.float32); ok = {}
    for i, r in enumerate(c.itertuples()):
        if r.station not in ok:
            ok[r.station] = S.far(la, lo, r.lat, r.lon)
        d = np.where(ok[r.station], n2 - 2 * fb @ fq[i], np.inf); j = np.argpartition(d, k)[:k]; out[i] = obs[j[np.argsort(d[j])]][:, :2]; out[i, :, 1] *= sq[i]
    return out


def turn(x, t):
    """u, v at every height take the rank order of the templates; T keeps its order"""
    out = dict(x)
    for q, v in enumerate("uv"):
        r = np.argsort(np.argsort(t[:, :, q], 1, kind="stable"), 1, kind="stable"); out[v] = np.take_along_axis(np.sort(x[v], 1), r, 1)
    return out


def stable(x, lat, H):
    from tempest.output import turb_pair as TP
    Z = TP.pair(np.stack([x[v] for v in "uvT"], 2), lat, H, np.zeros((3, 5))); return {v: Z[:, :, q] for q, v in enumerate("uvT")}


def turn_error(x, y, sh, H):
    from v3_shadow_card import turning
    r = turning(x, y, sh, H); q = [abs(p["m"] - p["o"]) for b in r.values() for p in b.values()]
    return float(np.nanmean(q))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arms", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--smoke", action="store_true"); a = ap.parse_args(); t0 = time.time()
    from tempest.output.member_snap import load_bank
    arms = a.arms[:1] if a.smoke else a.arms; c, y, H, X = S.nets(arms, .3 if a.smoke else 1.); lat, st = c.lat.to_numpy(float), c.station.to_numpy(str); sh = lat < 0; B = load_bank(); E = {w: [] for w in ("as drawn", *WAYS)}
    for x in X:
        t = turn(x, templates(x, c, B)); E["as drawn"].append(x); E["turn"].append(t); E["stable"].append(stable(x, lat, H)); E["both"].append(stable(t, lat, H)); print(f"net done ({time.time() - t0:.0f} s)", flush=True)

    def err(w, k):
        cut = lambda d: {v: d[v][k] for v in "uvT"}  # noqa: E731
        return np.mean([[turn_error(cut(x), cut(y), sh[k], H), S.ri_excess(cut(x), cut(y), H)] for x in E[w]], 0)
    us = np.unique(st); rows = {s: np.flatnonzero(st == s) for s in us}; rng = np.random.default_rng(3); al = np.arange(len(c)); base = err("as drawn", al)
    draws = [np.concatenate([rows[s] for s in rng.choice(us, len(us))]) for _ in range(10 if a.smoke else 200)]; b0 = np.array([err("as drawn", k) for k in draws]); s0 = S.mean_cells([S.cells(x, y, H) for x in E["as drawn"]]); R, good, cells = {}, [], {}
    for w in WAYS:
        e = err(w, al); d = 100 * (e / base - 1); q = np.quantile(100 * (np.array([err(w, k) for k in draws]) / b0 - 1), [.025, .975], 0); s1 = S.mean_cells([S.cells(x, y, H) for x in E[w]])
        cr = {m: S.change(s0[m], s1[m], st) for m in s0}; worst = max(cr, key=lambda m: cr[m][0]); hit = [n for j, n in enumerate(NAMES) if d[j] <= -30 and q[1, j] < 0]
        good += [w] * int(bool(hit) and cr[worst][0] <= .3)
        cells.update({f"{w}: {n}": [d[j], min(q[0, j], d[j]), max(q[1, j], d[j])] for j, n in enumerate(NAMES)}); cells.update({f"{w}: crps {m}": v for m, v in cr.items()})
        R[w] = dict(turning_error=[base[0], e[0]], low_ri_excess=[base[1], e[1]], change=d.tolist(), worst_crps=[worst, *cr[worst]], hit=hit)
        print(f"  {w:7s} turning error {base[0]:.3f} -> {e[0]:.3f} ({d[0]:+.0f} %), low-Ri excess {base[1]:.2f} -> {e[1]:.2f} ({d[1]:+.0f} %), worst CRPS {worst} {cr[worst][0]:+.2f} % ({time.time() - t0:.0f} s)", flush=True)
    S.finish(a.out, "mr.34", bool(good), "; ".join(f"{w}: turning error {q['change'][0]:+.0f} %, low-Ri excess {q['change'][1]:+.0f} %, worst CRPS {q['worst_crps'][1]:+.2f} %" for w, q in R.items())
             + f". Ways that pass: {good or 'none'}" + ("" if good else ": no trained shear head, mr.35 without BT-4v2"), cells, a.smoke, t0, ways=R, arms=arms, cases=len(c))


if __name__ == "__main__":
    main()
