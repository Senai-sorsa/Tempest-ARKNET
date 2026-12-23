"""V3-22: rare-event (3-sigma) load estimates from the global sampler: a pointwise code -> member map and a Max-Q
q-alpha response, for importance sampling (tempest.calibrate.ice_vmfn).

The sampler calibrates members in blocks of M_CAL (spread calibration, rank-preserving climatology blend), so a member
depends on the others in its block and cannot be evaluated at a single code. FrozenMap fixes that: it draws one reference
block at the place and time, and per column maps the raw generator output to the calibrated value by the block's own
monotone raw -> final transfer (piecewise linear, end slopes extrapolated). Any code u = (eps, chi in normal scores) then
gives one member. Row p of a batch uses driver / input row p % M_CAL of the reference block (the sampler's own rows).

The generator has K member heads (row i -> head i % K) that give quite different members for the same code, so a code
alone does not fix a member: heads(u) evaluates every code on all K heads (n, K, 179), and subspace_is uses that (the
sampler's members are an equal mixture over the heads; tail_prob / subspace_ce, the iCE-vMFN routes, are kept but
collapse on this rough map, V3-22 / 0ph). The INT8 graph quantizes activations per batch, so a row also moves with the
rest of its batch (V3-24: up to ~0.3 ensemble sd); the V3-22 fidelity check covers it. n_ref > 1 (opt-in, V3-23b) pools
several reference blocks for the transfer; it did not close the ~0.8 % CRPS cost of a frozen transfer (0pi).

    >>> from tempest.output.global_atmosphere import GlobalAtmosphere
    >>> from tempest_arknet.certify import FrozenMap, qalpha, subspace_is
    >>> fm = FrozenMap(GlobalAtmosphere(), 28.5, -80.6, "2023-02-10 12:00")
    >>> fn = lambda u: qalpha(fm.heads(u).reshape(-1, 179))[0].reshape(len(u), -1)
    >>> pf, info = subspace_is(fn, fm.d, threshold=400.0)                    # P(max q-alpha > 400 kPa deg)
"""
import numpy as np
import pandas as pd

from tempest.profiles.thermo import G0, RD as R_D   # V3 s1.14: one source (was 287.05, 9.80665)

V_MAXQ, H_MAXQ, SPEED_EXP = 450.0, 12000.0, 0.75   # generic vertical ascent: V(h) = V_MAXQ (h / H_MAXQ)^SPEED_EXP m/s
QA_BAND = (2000.0, 18000.0)                        # heights (m above the grid ground) searched for the q-alpha maximum
END_PAIRS = 10                                     # sorted pairs used for the end slopes of the transfer


class FrozenMap:
    """Pointwise code -> member map of GlobalAtmosphere.sample at one place and time (see the module docstring).

    __call__(u): u (n, d) standard-normal codes, d = noise_dim + chi_dims (chi as normal scores of chi2(nu)) -> (n, 179).
    ref: the reference block's sample() output; ground_m: the grid ground (m above MSL)."""

    def __init__(self, atm, lat, lon, when, seed=0, scale=1.0, rh_spread=None, n_ref=1):
        from scipy.stats import chi2, norm
        from tempest.generator import features as feat, sample as smp
        from tempest.generator.sample import to_physical
        from tempest.output.global_atmosphere import M_CAL
        from tempest.scoring.score import physical_names
        self.atm, self.m = atm, M_CAL
        self.d_eps, self.nu = atm.noise_dim, atm.nu
        self.d_chi = atm.chi_dims if atm.nu else 0
        self.d = self.d_eps + self.d_chi
        rng = np.random.default_rng([seed, 22])
        self.u0 = u0 = rng.standard_normal((M_CAL, self.d))   # the reference block's codes (fm(u0) gives ref back)
        eps, chi = self._noise(u0, chi2, norm)
        self.ref, info = atm.sample(lat, lon, when, M_CAL, seed, noise=(eps, chi), scale=scale, rh_spread=rh_spread)
        self.ground_m, self.info = float(info["ground_m"]), info
        # the sample() inputs again (same seed, same order of draws) for the raw generator output of the block
        lon = (float(lon) + 180.0) % 360.0 - 180.0
        t = pd.Timestamp(when)
        t = t.tz_convert("UTC").tz_localize(None) if t.tzinfo is not None else t
        feat.set_active(atm.names)
        smp.set_rh_target("dpd")
        r2 = np.random.default_rng(seed)
        drv, _ = atm.drivers(t, M_CAL, r2)
        self.cond, _ = atm.cond(float(lat), lon, t, drv)
        raw = to_physical(atm.raw(self.cond, r2, (eps, chi))).astype(np.float64)
        fin = self.ref.astype(np.float64)
        self.xs, self.ys = np.sort(raw, 0), np.sort(fin, 0)
        if int(n_ref) > 1:   # V3-23b, opt-in: pool n_ref reference blocks (sorted raw vs sorted final) for a smoother transfer
            rx, ry = [raw], [fin]
            for b in range(1, int(n_ref)):
                ub = np.random.default_rng([seed, 22, b]).standard_normal((M_CAL, self.d))
                eb, cb = self._noise(ub, chi2, norm)
                fb, _ = atm.sample(lat, lon, when, M_CAL, seed, noise=(eb, cb), scale=scale, rh_spread=rh_spread)
                rx.append(to_physical(atm.raw(self.cond, None, (eb, cb))).astype(np.float64)), ry.append(fb.astype(np.float64))
            self.xs, self.ys = np.sort(np.concatenate(rx), 0), np.sort(np.concatenate(ry), 0)
        from scipy.stats import spearmanr
        self.rh_cols = np.array([n.startswith("RH") or n == "rh2m" for n in physical_names()])
        ok = [j for j in range(fin.shape[1]) if fin[:, j].std() > 0 and not self.rh_cols[j]]
        self.monotone = float(np.mean([spearmanr(raw[:, j], fin[:, j])[0] > 0.999 for j in ok]))   # share of non-RH columns
        k = END_PAIRS
        dx_lo, dx_hi = self.xs[k] - self.xs[0], self.xs[-1] - self.xs[-1 - k]
        with np.errstate(divide="ignore", invalid="ignore"):
            self.s_lo = np.clip(np.where(dx_lo > 0, (self.ys[k] - self.ys[0]) / dx_lo, 1.0), 0, 10)
            self.s_hi = np.clip(np.where(dx_hi > 0, (self.ys[-1] - self.ys[-1 - k]) / dx_hi, 1.0), 0, 10)

    def _noise(self, u, chi2, norm):
        eps = u[:, :self.d_eps].astype(np.float32)
        if self.d_chi:
            chi = chi2.ppf(np.clip(norm.cdf(u[:, self.d_eps:]), 1e-12, 1 - 1e-12), self.nu).astype(np.float32)
        else:
            chi = np.ones((len(u), 1), np.float32)
        return eps, chi

    def transfer(self, raw):
        """(n, 179) raw physical -> calibrated, per column by the reference block's transfer."""
        out = np.empty_like(raw, dtype=np.float64)
        for j in range(raw.shape[1]):
            x, xs, ys = raw[:, j], self.xs[:, j], self.ys[:, j]
            y = np.interp(x, xs, ys)
            y = np.where(x < xs[0], ys[0] + self.s_lo[j] * (x - xs[0]), y)
            out[:, j] = np.where(x > xs[-1], ys[-1] + self.s_hi[j] * (x - xs[-1]), y)
        out[:, self.rh_cols] = np.clip(out[:, self.rh_cols], 0, 100)
        return out

    def heads(self, u, chunk=19900):
        """(n, d) codes -> (n, K, 179): each code on every member head (input row: the reference block's first)."""
        u = np.atleast_2d(np.asarray(u, float))
        K = self.atm.K
        x = self(np.repeat(u, K, 0), chunk=chunk - chunk % K, pos=np.zeros(len(u) * K, int))
        return x.reshape(len(u), K, -1)

    def __call__(self, u, chunk=19900, pos=None):
        from scipy.stats import chi2, norm
        from tempest.generator.sample import to_physical
        u = np.atleast_2d(np.asarray(u, float))
        if u.shape[1] != self.d or not np.isfinite(u).all():
            raise ValueError(f"u must be finite (n, {self.d})")
        out = []
        for a in range(0, len(u), chunk):
            uu = u[a:a + chunk]
            p = np.arange(a, a + len(uu)) % self.m if pos is None else pos[a:a + len(uu)]
            raw = to_physical(self.atm.raw(self.cond[p], None, self._noise(uu, chi2, norm))).astype(np.float64)
            out.append(self.transfer(raw))
        return np.concatenate(out)


def qalpha(x, band=QA_BAND, moist=False, lat=None):
    """(n, 179) members -> (max q-alpha over band (kPa deg), height of the maximum (m above the grid ground)).

    Vertical ascent at V(h) = V_MAXQ (h / H_MAXQ)^SPEED_EXP; alpha = atan(|wind| / V) (worst azimuth); q = rho V^2 / 2 with
    rho from a dry hydrostatic integration of the member's T profile from its surface pressure.
    V3 s2.10 (opt-in): moist=True takes rho from thermo.column (virtual T from the member's RH, fixed-point passes to
    1e-6 Pa; lat -> WGS84 gravity). Default: the dry constant-g integration, unchanged."""
    from tempest.scoring.score import HEIGHTS
    x = np.atleast_2d(np.asarray(x, float))
    nh = len(HEIGHTS)
    u, v, T = x[:, :nh], x[:, nh:2 * nh], x[:, 2 * nh:3 * nh]
    t2m, sp = x[:, 4 * nh], x[:, 4 * nh + 1]
    z = np.concatenate([[0.0], HEIGHTS.astype(float)])
    Tz = np.column_stack([t2m, T])
    lnp = np.log(sp)[:, None] - np.cumsum(G0 * np.diff(z) / (R_D * 0.5 * (Tz[:, 1:] + Tz[:, :-1])), 1)
    rho = np.exp(lnp) / (R_D * T)
    if moist:
        from tempest.profiles import thermo
        rho = thermo.column(HEIGHTS.astype(float), T, x[:, 3 * nh:4 * nh], sp, t_sfc=t2m, rh_sfc=x[:, 4 * nh + 2], lat=lat, tol=1e-6)["rho"]
    h = HEIGHTS.astype(float)
    V = V_MAXQ * (h / H_MAXQ) ** SPEED_EXP
    qa = 0.5 * rho * V ** 2 * np.degrees(np.arctan(np.hypot(u, v) / V)) / 1000.0
    k = (h >= band[0]) & (h <= band[1])
    qk = np.where(np.isfinite(qa[:, k]), qa[:, k], -np.inf)
    i = qk.argmax(1)
    return qk[np.arange(len(qk)), i], h[k][i]


def wilks_confidence(m, coverage, r=1):
    """Confidence that the r-th largest of m iid draws is at or above the coverage-quantile (Wilks 1941, distribution-free):
    P(Binomial(m, 1 - coverage) >= r)."""
    from math import comb
    q = 1.0 - coverage
    return 1.0 - sum(comb(m, k) * q ** k * coverage ** (m - k) for k in range(r))


def wilks_min_m(coverage=0.99, confidence=0.95, r=1):
    """Fewest members for which the r-th largest is a coverage / confidence upper bound (0.99 / 0.95, r 1 -> 299)."""
    m = r
    while wilks_confidence(m, coverage, r) < confidence:
        m += 1
    return m


def wilks_upper(values, coverage=0.99, confidence=0.95, r=1):
    """V3 s2.11 (R-B5): distribution-free upper bound on a load (e.g. qalpha(...)[0] per member): the r-th largest member
    value bounds the coverage-quantile with the given confidence. Refuses (bound None, sufficient False) when the members
    are too few: M = 100 is insufficient for 0.99 / 0.95 (needs 299); 0.95 / 0.95 at r = 2 needs 93.
    -> {bound, sufficient, m, m_needed, r, coverage, confidence, achieved}."""
    x = np.asarray(values, float).ravel()
    if not np.isfinite(x).all():
        raise ValueError("non-finite member value")
    need = wilks_min_m(coverage, confidence, r)
    ok = len(x) >= need
    return dict(bound=float(np.sort(x)[-r]) if ok else None, sufficient=ok, m=len(x), m_needed=need, r=r,
                coverage=coverage, confidence=confidence, achieved=wilks_confidence(len(x), coverage, r))


def tail_prob(fm, response, threshold, n=1000, seed=0, stop="paper", **kw):
    """P(response(member) > threshold) over the sampler's members (codes u ~ N(0, I), K heads equally mixed) by iCE-vMFN
    importance sampling, stratified by head: pf = mean over heads of pf_h, one iCE run per head (the heads' failure regions
    point different ways, one vMFN cannot hold them all). stop="paper": see tempest.calibrate.ice_vmfn.
    response: (m, 179) members -> (m,). -> (pf, info) with per-head pf, codes and generator rows evaluated."""
    from tempest.calibrate.ice_vmfn import ice_vmfn
    K = fm.atm.K
    out = []
    for h in range(K):
        g = lambda u, h=h: threshold - np.asarray(response(fm.heads(u)[:, h]), float)  # noqa: E731
        out.append(ice_vmfn(g, fm.d, n=n, seed=[seed, h] if not isinstance(seed, list) else seed + [h], stop=stop, **kw))
    pfh = [p for p, _ in out]
    codes = int(sum(i["samples"] for _, i in out))
    return float(np.mean(pfh)), dict(pf_head=pfh, samples=codes, rows=codes * K, levels=[i["levels"] for _, i in out],
                                     ess=[i["ess"] for _, i in out], converged=all(i["converged"] for _, i in out))


def _sub_dirs(u, y, k):
    """k orthonormal directions (d, k) from a pilot: the ridge direction of y on u, then the leading principal axes of the
    top-decile codes' offsets (the part of the failure geometry a straight line misses)."""
    b = np.linalg.solve(u.T @ u + 1.0 * np.eye(u.shape[1]), u.T @ (y - y.mean()))
    top = u[y >= np.quantile(y, 0.9)]
    _, _, vt = np.linalg.svd(top - top.mean(0), full_matrices=False)
    q, _ = np.linalg.qr(np.column_stack([b] + list(vt[:max(k - 1, 0)])))
    return q[:, :k]


def subspace_ce(fn, d, threshold, k=2, n=1000, n_pilot=2000, n_final=4000, alpha=0.1, rho=0.1, max_iter=20, seed=0):
    """P(y_h > threshold), averaged over heads h, by defensive subspace cross-entropy importance sampling.

    fn: (m, d) codes u ~ N(0, I) -> (m, H) responses, one column per head (all heads seen on every code). Each head gets
    a Gaussian component N(m_h, S_h) in its own k-dim subspace W_h (from a pilot), the complement left standard normal;
    the proposal is alpha * N(0, I) + (1 - alpha) * mean_h component_h, so the weight phi / q depends on the k-dim
    projections only and stays bounded by 1 / alpha (the defensive part). CE levels per head at the 1 - rho quantile until
    the threshold is reached; the estimate comes from n_final fresh codes. -> (pf, info)."""
    rng = np.random.default_rng(seed)
    u = rng.standard_normal((n_pilot, d))
    y = np.atleast_2d(np.asarray(fn(u), float).T).T
    H = y.shape[1]
    W = [_sub_dirs(u, y[:, h], k) for h in range(H)]
    m = [np.zeros(k) for _ in range(H)]
    S = [np.eye(k) for _ in range(H)]

    def draw(nn):
        comp = np.where(rng.random(nn) < alpha, -1, rng.integers(0, H, nn))
        x = rng.standard_normal((nn, d))
        for h in range(H):
            i = comp == h
            if i.any():
                z0 = x[i] @ W[h]
                z = m[h] + rng.standard_normal((i.sum(), k)) @ np.linalg.cholesky(S[h]).T
                x[i] = x[i] + (z - z0) @ W[h].T
        return x

    def weight(x):
        r = np.zeros(len(x))
        for h in range(H):
            z = x @ W[h]
            Si = np.linalg.inv(S[h])
            dz = z - m[h]
            lr = -0.5 * np.einsum("ij,jk,ik->i", dz, Si, dz) - 0.5 * np.log(np.linalg.det(S[h])) + 0.5 * (z * z).sum(1)
            r += np.exp(np.minimum(lr, 700.0))
        return 1.0 / (alpha + (1.0 - alpha) * r / H)

    levels, used = [], n_pilot
    lev = [min(threshold, np.quantile(y[:, h], 1 - rho)) for h in range(H)]
    x, w = u, np.ones(len(u))
    for it in range(max_iter):
        for h in range(H):
            e = (y[:, h] >= lev[h]) * w
            if e.sum() <= 0:
                continue
            z = x @ W[h]
            mh = (e[:, None] * z).sum(0) / e.sum()
            dz = z - mh
            S[h] = (e[:, None, None] * dz[:, :, None] * dz[:, None, :]).sum(0) / e.sum() + 1e-3 * np.eye(k)
            m[h] = mh
        levels.append([float(v) for v in lev])
        if all(v >= threshold for v in lev):
            break
        x = draw(n)
        y = np.atleast_2d(np.asarray(fn(x), float).T).T
        w = weight(x)
        used += n
        lev = [min(threshold, max(lev[h], np.quantile(y[:, h], 1 - rho))) for h in range(H)]
    x = draw(n_final)
    y = np.atleast_2d(np.asarray(fn(x), float).T).T
    w = weight(x)
    used += n_final
    contrib = w[:, None] * (y > threshold)
    pfh = contrib.mean(0)
    pf = float(pfh.mean())
    per = contrib.mean(1)
    se = float(per.std(ddof=1) / np.sqrt(len(per)))
    ess = float(per.sum() ** 2 / max((per ** 2).sum(), 1e-300))
    return pf, dict(pf_head=[float(v) for v in pfh], se=se, ess=ess, samples=int(used), levels=levels,
                    converged=bool(levels and all(v >= threshold for v in levels[-1])), k=k, alpha=alpha)


def subspace_is(fn, d, threshold, n_pilot=2000, n=8000, alpha=0.1, deg=2, seed=0):
    """P(y_h > threshold), averaged over heads h, by one-stage defensive 1-D subspace importance sampling.

    fn: (m, d) codes u ~ N(0, I) -> (m, H) responses. A pilot of n_pilot standard draws gives, per head, the ridge
    direction w_h and a degree-deg fit y ~ mu(z) + N(0, s^2) along z = u . w_h; the head's proposal density along w_h is
    the near-optimal h(z) ~ phi(z) sqrt(P(y > threshold | z)) (piecewise constant on a grid, so drawn and evaluated
    exactly), the complement stays N(0, I). n codes come from alpha * N(0, I) + (1 - alpha) * mean_h (h_h x phi_perp);
    pilot and IS codes are pooled with balance-heuristic weights (the deterministic mixture), so no code is wasted. With
    a linear R^2 of ~0.6 the best VR this design can give at 3 sigma is ~10 (all budget in the estimate). -> (pf, info)."""
    from scipy.stats import norm
    rng = np.random.default_rng(seed)
    u = rng.standard_normal((n_pilot, d))
    y = np.atleast_2d(np.asarray(fn(u), float).T).T
    H = y.shape[1]
    edges = np.linspace(-6.0, 10.0, 801)
    mid, dz = 0.5 * (edges[1:] + edges[:-1]), edges[1] - edges[0]
    W, dens, cdf, r2 = [], [], [], []
    for h in range(H):
        w = _sub_dirs(u, y[:, h], 1)[:, 0]
        z = u @ w
        c = np.polyfit(z, y[:, h], deg)
        if np.polyval(c, 3.0) < np.polyval(c, -3.0):             # orient w so the tail is at +z
            w, z, c = -w, -z, np.polyfit(-z, y[:, h], deg)
        res = y[:, h] - np.polyval(c, z)
        r2.append(float(1 - res.var() / y[:, h].var()))
        ph = norm.pdf(mid) * np.sqrt(np.maximum(norm.sf((threshold - np.polyval(c, mid)) / res.std()), 1e-300))
        ph = ph / (ph.sum() * dz)
        W.append(w), dens.append(ph), cdf.append(np.cumsum(ph) * dz)

    def ratio(x):                                                   # (m, H): h_h(z_h) / phi(z_h)
        out = np.zeros((len(x), H))
        for h in range(H):
            z = x @ W[h]
            i = np.clip(np.searchsorted(edges, z) - 1, 0, len(mid) - 1)
            inside = (z >= edges[0]) & (z < edges[-1])
            out[:, h] = np.where(inside, dens[h][i], 0.0) / norm.pdf(z)
        return out

    comp = np.where(rng.random(n) < alpha, -1, rng.integers(0, H, n))
    x = rng.standard_normal((n, d))
    for h in range(H):
        i = comp == h
        if i.any():
            cell = np.minimum(np.searchsorted(cdf[h], rng.random(i.sum()) * cdf[h][-1]), len(mid) - 1)
            znew = edges[cell] + rng.random(i.sum()) * dz
            x[i] = x[i] + (znew - x[i] @ W[h])[:, None] * W[h][None, :]
    yx = np.atleast_2d(np.asarray(fn(x), float).T).T
    allx, ally = np.vstack([u, x]), np.vstack([y, yx])
    qrel = alpha + (1 - alpha) * ratio(allx).mean(1)                # IS proposal / phi
    wt = (n_pilot + n) / (n_pilot + n * qrel)                       # phi / (balance-heuristic mixture)
    contrib = wt[:, None] * (ally > threshold)
    pfh = contrib.mean(0)
    per = contrib.mean(1)
    return float(pfh.mean()), dict(pf_head=[float(v) for v in pfh], se=float(per.std(ddof=1) / np.sqrt(len(per))),
                                   ess=float(per.sum() ** 2 / max((per ** 2).sum(), 1e-300)), samples=int(n_pilot + n),
                                   r2=r2, alpha=alpha, deg=deg)
