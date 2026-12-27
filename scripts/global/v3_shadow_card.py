"""Shadow diagnostic scorecard (mr.02, I-00c, FR-B1): what the gate cannot see, as one compact JSON per arm. Report only: it never sets,
changes or blocks a verdict, and a shadow line never decides one arm (V3_SPRINT_PLAN §2.12.1, SH-1 to SH-7).

Usage (repo root):
  python scripts/global/v3_shadow_card.py ARM [ARM ...]             part A, bench members data/kit/rebuild/ARM.npz against DEV 2022-23 balloons
  python scripts/global/v3_shadow_card.py --seeds A_s1 A_s2 A_s3    part A on the seeds of one arm, plus their mean and seed-to-seed sd
  python scripts/global/v3_shadow_card.py --served [--smoke]        part B, the served 0-80 km tool, once per bundle (about 5 min on CPU)
Part A (0-18 km, the arm itself): p18/p1, p12/p1, density ratio and T CRPS; low/high T link; v-T and u-T ties; Ri < .25 and < 1 by band;
  steep layers and 500-750 m; hemisphere turning; 3 km likeness 13-17 km; 10 m wind and T; calm + inversion; wind integral to 10 km;
  flight: density-descent landing (s1.219: drogue 20 m/s, main 6 m/s from 300 m), 0-30 m launch-rail wind, peak shear, Max-Q load proxy;
  FR-B1: linear landing kernel (time spent per layer under a parachute) with the landing error each height band brings.
Part B (served tool, cached by bundle and tool settings): likeness across 18 km, roughness 24-34 km, joins at 18 / 34 / 76 km, hydrostatic
  residual, day cycle of 10 m wind and 2 m T, 2 / 10 / 30 m, and 2023 alone beside 2022-23 above 18 km (the 19-34 km net was trained through
  2022, iss.27). Bench files hold no level above 18 km, so an arm's card carries the newest part B block marked "served tool, not this arm".
Seed noise: `--seeds` writes the seed-to-seed sd; the card of a single arm carries the sd of the reference triple (GX25b).
Output: data/kit/v3/cards/<name>[_rN].json; a file is never overwritten, the same input gives the same card back."""
import glob, hashlib, json, os, sys, time, warnings
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import pandas as pd

VERSION = "card_v2"                                          # v2: the flight block
OUT = os.path.join("data", "kit", "v3", "cards")
REF = [f"lr4nf4k_msw3{k}_lqm70s50_sshigh_uv_a16blrocap" for k in "abc"]     # GX25b with dr.01, dr.26, dr.02
G0, RD = 9.80665, 287.05
RI_BANDS = ((1000, 3000), (3000, 6000), (6000, 10000), (10000, 14000), (14000, 18000))
BELTS = ((0, 25), (25, 55), (55, 91))
LEAK = "19-34 km net trained through 2022: 2022 scores above 18 km are partly in-sample, read 2023 alone (iss.27)"


# ---------- part A: diagnostics on arrays (n, m, 44) or (n, 44); each returns plain numbers ----------
def crps(t, o):
    m = t.shape[1]
    return np.abs(t - o[:, None]).mean(1) - (np.sort(t, 1) * (2 * np.arange(1, m + 1) - m - 1)).sum(1) / m ** 2


def richardson(u, v, T, H):
    """per layer between model heights; 0 where the layer is unstable (x1_shear_stability.py)"""
    dz = np.diff(H); s = np.hypot(np.diff(u), np.diff(v)) / dz; g = np.diff(T) / dz + .0098
    return np.where(g <= 0, 0., G0 / ((T[..., 1:] + T[..., :-1]) / 2) * g / np.maximum(s, 1e-6) ** 2)


def ri_shares(x, y, H):
    ok = np.isfinite(y["u"] + y["v"] + y["T"]).all(1); a = richardson(*(x[k][ok] for k in "uvT"), H); b = richardson(*(y[k][ok] for k in "uvT"), H); r = {}
    for l, h in RI_BANDS:
        k = (H[:-1] >= l) & (H[:-1] < h)
        r[f"{l // 1000}-{h // 1000}"] = {f"lt{t:g}": pair((a[..., k] < t).mean(), (b[:, k] < t).mean()) for t in (.25, 1.)}
    return dict(n=int(ok.sum()), bands=r)


def turning(x, y, sh, H):
    """(du_lo dv_hi - dv_lo du_hi) / (sd_u sd_v) over level pairs 1-3 km apart, by band of the lower level (s5_hemisphere.py part 2)"""
    BAND = {"0-1": H <= 1000, "1-5": (H > 1000) & (H <= 5000), "5-12": (H > 5000) & (H <= 12000), "12-18": H > 12000}      # as s5
    e = {v: y[v] - x[v].mean(1) for v in "uv"}; s = {v: x[v].std(1) for v in "uv"}; d = {v: x[v][:, ::5] - x[v].mean(1, keepdims=True) for v in "uv"}; r = {}
    for b, m in BAND.items():
        i, j = np.array([(i, j) for i in np.flatnonzero(m) for j in range(len(H)) if 1000 <= H[j] - H[i] <= 3000]).T
        den = s["u"][:, i] * s["v"][:, j]
        o = np.nanmean((e["u"][:, i] * e["v"][:, j] - e["v"][:, i] * e["u"][:, j]) / den, 1)
        q = ((d["u"][..., i] * d["v"][..., j] - d["v"][..., i] * d["u"][..., j]).mean(1) / den).mean(1)
        r[b] = {n: pair(q[k].mean(), np.nanmean(o[k])) for n, k in (("NH", ~sh), ("SH", sh))}
    return r


def pair(m, o):
    m, o = float(m), float(o)
    return dict(m=m, o=o, r=m / o if o else None)


def _corr(a, b):
    a, b = np.ravel(a), np.ravel(b); k = np.isfinite(a + b)
    return np.corrcoef(a[k], b[k])[0, 1] if k.sum() > 2 else np.nan


def links(x, y, lat, H):
    """correlation of departures from the ensemble mean between band means: members against balloons"""
    mu = {v: x[v].mean(1) for v in x}; sg = np.sign(lat)
    band = lambda v, a, b, w: w[v][..., (H >= a) & (H <= b)].mean(-1)
    dm = {v: x[v] - mu[v][:, None] for v in x}; do = {v: y[v] - mu[v] for v in x}; dm["v"] = dm["v"] * sg[:, None, None]; do["v"] = do["v"] * sg[:, None]
    P = {"T low-high 5-10/12.5-17": (("T", 5000, 10000), ("T", 12500, 17000)), "T low-high 1-5/12-18": (("T", 1000, 5000), ("T", 12000, 18000)),
         "v0-1 T0-1": (("v", 10, 1000), ("T", 10, 1000)), "v1-5 T0-1": (("v", 1000, 5000), ("T", 10, 1000)), "u5-12 T1-5": (("u", 5000, 12000), ("T", 1000, 5000))}
    return {n: {f"{a}-{b}": pair(*(_corr(band(*p, w)[k], band(*q, w)[k]) for w in (dm, do)))
                for a, b in BELTS for k in [(np.abs(lat) >= a) & (np.abs(lat) < b)]} for n, (p, q) in P.items()}


def likeness(x, y, st, mon, H):
    """correlation of levels 3 km apart after each station-month's mean is taken out (balloons), against members about their own mean"""
    g = pd.Series(st).astype(str) + "/" + pd.Series(mon).astype(str); r = {}
    for a, b in ((10000, 13000), (13000, 16000), (14000, 17000), (15000, 18000)):
        i, j = int(np.flatnonzero(H == a)[0]), int(np.flatnonzero(H == b)[0]); r[f"{a // 1000}-{b // 1000}"] = q = {}
        for v in x:
            mu = x[v].mean(1); e = pd.DataFrame(dict(g=g, a=y[v][:, i] - mu[:, i], b=y[v][:, j] - mu[:, j])).dropna()
            q[v] = pair(_corr(x[v][..., i] - mu[:, i, None], x[v][..., j] - mu[:, j, None]), _corr(e.a, e.b))
    return r


def landing(x, y, H):
    """FR-B1 as a diagnostic: drift under a parachute is linear in the wind, D = sum K(z) wind(z), K = time spent per layer
    (8 m/s near the ground, x exp(z / 14.4 km): density descent). Per apogee: energy score, error / spread, and the share of the landing error
    variance that comes from each height band (the band's own drift error times the total)."""
    g = np.gradient(H); ok = np.isfinite(y["u"] + y["v"]).all(1); r = {}
    for top in (3000, 10000, 17500):
        w = np.where(H <= top, g, 0.) / (8. * np.exp(H / 14400.)); w = w * (H <= top)
        D = np.stack([x[v][ok] @ w for v in "uv"], -1); o = np.stack([y[v][ok] @ w for v in "uv"], -1)
        e1 = np.linalg.norm(D - o[:, None], axis=-1).mean(1); e2 = np.mean([np.linalg.norm(D - np.roll(D, k, 1), axis=-1).mean(1) for k in range(1, 50, 4)], 0) * (1 - 1 / D.shape[1])
        err = o - D.mean(1); sh = {}
        for a, b in ((0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)):
            k = (H >= a) & (H < b) & (w > 0)
            if k.any():
                p = np.stack([(y[v][ok] - x[v][ok].mean(1))[:, k] @ w[k] for v in "uv"], -1); q = np.stack([x[v][ok][..., k] @ w[k] for v in "uv"], -1); q = q - q.mean(1, keepdims=True)
                sh[f"{a // 1000}-{b // 1000}"] = pair((q * (D - D.mean(1, keepdims=True))).sum() / ((D - D.mean(1, keepdims=True)) ** 2).sum(), (p * err).sum() / (err ** 2).sum())
        r[f"{top / 1000:g} km"] = dict(energy_m=float((e1 - e2 / 2).mean()), error_over_spread=float(np.sqrt((err ** 2).sum(-1).mean() / D.var(1, ddof=1).sum(-1).mean())), variance_share_by_band=sh)
    return r


def fall_drift(u, v, T, H, top, v_drogue=20., v_main=6., main=300., dz=50.):
    """(..., L) arrays -> (..., 2) drift in m from apogee `top` (m AGL): the rule of rocketry.landing_dispersion(descent="density"), s1.219:
    each layer is crossed at the ground rate times sqrt(rho_ground / rho). Steps of 50 m; the tool steps 10 m (test: within 1 %)."""
    lay = np.concatenate([np.full(int(main / 10), 10.), np.full(int((top - main) / dz), dz)]); mid = np.cumsum(lay) - lay / 2; t = lay / np.where(mid > main, v_drogue, v_main)
    P = np.stack([np.interp(mid, H, e) for e in np.eye(len(H))])                      # (L, steps): the same straight lines as np.interp
    lp = -np.cumsum(G0 / RD * np.diff(H) * .5 * (1 / T[..., 1:] + 1 / T[..., :-1]), -1); lr = np.concatenate([0 * T[..., :1], lp], -1) + np.log(T[..., :1] / T)
    w = np.exp(.5 * (lr @ P)) * t
    return np.stack([((q @ P) * w).sum(-1) for q in (u, v)], -1)


def energy(D, o):
    """energy score of points D (n, m, 2) against o (n, 2), per case"""
    a = np.linalg.norm(D - o[:, None], axis=-1).mean(1); b = np.mean([np.linalg.norm(D - np.roll(D, k, 1), axis=-1).mean(1) for k in range(1, D.shape[1] // 2, 4)], 0) * (1 - 1 / D.shape[1])
    return a - b / 2


def flight(x, y, H):
    """what a launch crew feels, members (m) against balloons (o). Report only: no SH line reads it.
    landing: density-descent drift per apogee; rail_0_30m: mean wind of 0-30 m with the served tool's rule (10 m wind held to the ground, straight
    line 10-50 m); peak_shear: largest |dV/dz| between levels; max_q: rho x 125 x wind at 0.5-3 km in Pa rad (q alpha of a 250 m/s rocket) and the
    largest wind pressure 1/2 rho W^2 below 12 km. Ground pressure is taken as 1013.25 hPa for both, so only T and wind differ."""
    ok = np.isfinite(y["u"] + y["v"] + y["T"]).all(1); X = {k: x[k][ok] for k in ("u", "v", "T")}; Y = {k: y[k][ok] for k in ("u", "v", "T")}; r = {"n": int(ok.sum()), "landing": {}}
    es = lambda m, o: float(np.sqrt(((m.mean(1) - o) ** 2).mean() / m.var(1, ddof=1).mean()))
    for top in (3000, 10000, 17500):
        D, o = (fall_drift(q["u"], q["v"], q["T"], H, top) for q in (X, Y)); sd = np.sqrt(D.var(1, ddof=1).sum(-1))
        r["landing"][f"{top / 1000:g} km"] = dict(energy_m=float(energy(D, o).mean()), drift_m=pair(np.linalg.norm(D, axis=-1).mean(), np.linalg.norm(o, axis=-1).mean()), spread_m=float(sd.mean()),
                                                 miss_of_mean_m=float(np.linalg.norm(D.mean(1) - o, axis=-1).mean()), error_over_spread=float(np.sqrt((((D.mean(1) - o) ** 2).sum(-1)).mean() / (sd ** 2).mean())))
    i = int(np.flatnonzero(H == 50)[0]); rail = lambda q: np.hypot(*(q[k][..., 0] * 5 / 6 + q[k][..., i] / 6 for k in "uv")); a, b = rail(X), rail(Y)
    r["rail_0_30m"] = dict(wind_crps=float(crps(a, b).mean()), wind_mean=pair(a.mean(), b.mean()), wind_p95=pair(np.quantile(a, .95), np.quantile(b, .95)), error_over_spread=es(a, b))
    sh = lambda q: np.hypot(np.diff(q["u"]), np.diff(q["v"])) / np.diff(H); r["peak_shear"] = {}; sa, sb = sh(X), sh(Y)
    for lo, hi in ((0, 3000), (3000, 12000)):
        k = (H[:-1] >= lo) & (H[1:] <= hi); a, b = sa[..., k].max(-1), sb[..., k].max(-1)
        r["peak_shear"][f"{lo // 1000}-{hi // 1000} km"] = dict(crps_per_s=float(crps(a, b).mean()), mean_per_s=pair(a.mean(), b.mean()), p95_per_s=pair(np.quantile(a, .95), np.quantile(b, .95)))
    def load(q):
        T = q["T"]; lp = np.concatenate([0 * T[..., :1], -np.cumsum(G0 / RD * np.diff(H) * .5 * (1 / T[..., 1:] + 1 / T[..., :-1]), -1)], -1); rho = 101325 * np.exp(lp) / (RD * T); w = np.hypot(q["u"], q["v"])
        return (125 * rho * w)[..., (H >= 500) & (H <= 3000)].max(-1), (.5 * rho * w ** 2)[..., H <= 12000].max(-1)
    r["max_q"] = {n: dict(crps=float(crps(a, b).mean()), mean=pair(a.mean(), b.mean()), p95=pair(np.quantile(a, .95), np.quantile(b, .95))) for n, a, b in zip(("q_alpha_0.5-3km", "wind_pressure_0-12km"), load(X), load(Y))}
    return r


def part_a(x, y, c):
    """x {v: (n, m, 44)}, y {v: (n, 44)}, c the case table -> card dict"""
    import rebuild_exp as RE
    import v3_report_rows as RR
    H = np.asarray(RE.H, float); lat = c.lat.to_numpy(float); al = np.abs(lat); r = {}
    der = {k: (crps(f(x["T"]), f(y["T"])), f(x["T"]), f(y["T"])) for k, f in RR.DER.items()}
    r["pressure"] = {k: dict(crps=float(np.nanmean(s)), error_over_spread=float(np.sqrt(np.nanmean((a.mean(1) - o) ** 2) / a.var(1, ddof=1).mean()))) for k, (s, a, o) in der.items()}
    r["links"] = links(x, y, lat, H); r["ri"] = ri_shares(x, y, H); r["turning"] = turning(x, y, lat < 0, H); r["likeness"] = likeness(x, y, c.station.to_numpy(), pd.to_datetime(c.time_utc).dt.strftime("%Y-%m"), H)
    lr = lambda t: -1000 * np.diff(t) / np.diff(H); kT = np.isfinite(y["T"]).all(1); a, b = lr(x["T"][kT]), lr(y["T"][kT]); lo = H[:-1]; share = lambda q, k, t: float((q[..., k][np.isfinite(q[..., k])] > t).mean())
    r["steep"] = {n: pair(share(a, k, t), share(b, k, t)) for n, k, t in (("500-750 m > 10.5 K/km", lo == 500, 10.5), ("200-1000 m > 10.5", (lo >= 200) & (lo < 1000), 10.5), ("above 1 km > 9.8", lo >= 1000, 9.8))}
    s, t10 = np.hypot(x["u"][..., 0], x["v"][..., 0]), x["T"][..., 0]; so, to = np.hypot(y["u"][:, 0], y["v"][:, 0]), y["T"][:, 0]
    r["surface_10m"] = dict(wind_crps=float(np.nanmean(crps(s, so))), T_crps=float(np.nanmean(crps(t10, to))), wind_mean=pair(s.mean(), np.nanmean(so)), calm_lt2=pair((s < 2).mean(), (so[np.isfinite(so)] < 2).mean()),
                            wind_10_over_100m=pair(s.mean() / np.hypot(x["u"][..., H == 100], x["v"][..., H == 100]).mean(), np.nanmean(so) / np.nanmean(np.hypot(y["u"][:, H == 100], y["v"][:, H == 100]))))
    i3 = int(np.flatnonzero(H == 300)[0]); cm = (s < 2) & (x["T"][..., i3] - t10 > 2); co = (so < 2) & (y["T"][:, i3] - to > 2); ok = np.isfinite(so + y["T"][:, i3] + to)
    r["calm_and_inversion"] = {f"{p:g}-{q:g}": pair(cm[k & ok].mean(), co[k & ok].mean()) for p, q in ((0, 23.5), (23.5, 50), (50, 91)) for k in [(al >= p) & (al < q)]}
    j = H <= 10000; iv = {v: (np.trapezoid(x[v][..., j], H[j], axis=-1), np.trapezoid(y[v][:, j], H[j], axis=-1)) for v in "uv"}
    r["wind_integral_10km"] = {v: dict(crps=float(np.nanmean(crps(*q))), error_over_spread=float(np.sqrt(np.nanmean((q[0].mean(1) - q[1]) ** 2) / q[0].var(1, ddof=1).mean()))) for v, q in iv.items()}
    r["landing_kernel"] = landing(x, y, H); r["flight"] = flight(x, y, H)
    return r


def lines_a(r):
    """the SH lines that part A can answer: {line: {check: pass}}"""
    near = lambda p, f=.2: bool(p["o"] and np.isfinite(p["m"]) and abs(p["m"] / p["o"] - 1) <= f)
    out = {"SH-1": {"p18/p1 error over spread": bool(abs(r["pressure"]["p18/p1"]["error_over_spread"] - 1) <= .2), "T low-high 25-55": near(r["links"]["T low-high 5-10/12.5-17"]["25-55"]),
                    "v-T tie 25-55": near(r["links"]["v0-1 T0-1"]["25-55"]), **{f"Ri<.25 {b} km": near(q["lt0.25"]) for b, q in r["ri"]["bands"].items()}},
           "SH-2 (below 18 km)": {k: near(q) for k, q in r["steep"].items()},
           "SH-3": {f"SH {b}": bool(q["SH"]["m"] * q["SH"]["o"] > 0 and near(q["SH"], .5)) for b, q in r["turning"].items()},
           "SH-5 (below 18 km)": {f"{v} {b} km": bool(abs(q["m"] - q["o"]) <= .1) for b, d in r["likeness"].items() for v, q in d.items()}}
    return out


# ---------- files ----------
def digest(*parts):
    h = hashlib.sha256()
    for p in parts:
        if os.path.isfile(p):
            with open(p, "rb") as f:
                for b in iter(lambda: f.read(1 << 22), b""):
                    h.update(b)
        else:
            h.update(str(p).encode())
    return h.hexdigest()[:16]


def _round(o):
    if isinstance(o, dict):
        return {str(k): _round(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_round(v) for v in o]
    if isinstance(o, (bool, np.bool_)):
        return bool(o)
    if isinstance(o, (float, np.floating)):
        return float(f"{o:.5g}") if np.isfinite(o) else None
    return int(o) if isinstance(o, np.integer) else o


def cached(name, dig):
    """(card with this digest or None, free path): cards are never overwritten"""
    for n in range(1, 1000):
        p = os.path.join(OUT, name + (f"_r{n}" if n > 1 else "") + ".json")
        if not os.path.exists(p):
            return None, p
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        if d.get("digest") == dig:
            return d, p
    raise SystemExit(f"too many cards for {name}")


def save(p, d):
    os.makedirs(OUT, exist_ok=True)
    d = _round(d)
    with open(p, "x", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"), ensure_ascii=False)
    return d


def newest_served():
    f = [p for p in glob.glob(os.path.join(OUT, "served_*.json")) if "smoke" not in p]
    if not f:
        return dict(note="no part B card yet: python scripts/global/v3_shadow_card.py --served")
    with open(max(f, key=os.path.getmtime), encoding="utf-8") as g:
        d = json.load(g)
    return dict(note="served tool, not this arm", file=os.path.basename(max(f, key=os.path.getmtime)), digest=d["digest"], lines=d["lines"], leakage=d["leakage"])


def flat(d, p=""):
    return {k2: v2 for k, v in d.items() for k2, v2 in (flat(v, f"{p}{k}|") if isinstance(v, dict) else {f"{p}{k}": v}).items()}


def member_values(card):
    """the model's own numbers (not the balloons' and not ratios), for the seed-to-seed sd"""
    return {k: v for k, v in flat(card).items() if isinstance(v, (int, float)) and not isinstance(v, bool) and k.split("|")[-1] not in ("o", "r", "n")}


def seed_sd(cards):
    q = [member_values(c) for c in cards]
    return {k: dict(mean=float(np.mean([a[k] for a in q])), sd=float(np.std([a[k] for a in q], ddof=1))) for k in q[0] if all(a.get(k) is not None for a in q)}


def dev_data():
    import rebuild_bench as RB, rebuild_exp as RE
    c = pd.read_csv(RB.CASES); z = np.load(os.path.join(RB.OUT, "dev_truth.npz")); assert list(z["case"]) == c.case.tolist()
    dev = c.year.isin([2022, 2023]).to_numpy()                     # DEV only: later rows are never read past this mask
    import wind_qc
    return RB, RE, c, dev, wind_qc.truth({v: z[v][dev].astype(float) for v in RE.V})


def run_arms(arms, seeds=False, quiet=False):
    RB, RE, c, dev, y = dev_data(); cards = []
    noise = None
    if not seeds:
        f = [p for p in sorted(glob.glob(os.path.join(OUT, "seeds_*.json"))) if json.load(open(p, encoding="utf-8"))["arms"] == REF]
        noise = dict(source="+".join(REF), sd={k: v["sd"] for k, v in json.load(open(f[-1], encoding="utf-8"))["seeds"].items()}) if f else dict(source="none: run --seeds on the reference triple")
    for a in arms:
        t0 = time.time(); p = os.path.join(RB.OUT, a + ".npz"); dig = digest(VERSION, p); d, path = cached(a, dig)
        if d is None:
            q = np.load(p); assert list(q["case"]) == c.case.tolist(), a
            r = part_a({v: q[v][dev].astype(float) for v in RE.V}, y, c[dev].reset_index(drop=True))
            d = save(path, dict(card=VERSION, arm=a, digest=dig, data=f"DEV 2022-23 balloons, n {int(dev.sum())}", report_only=True, part_a=r, lines=lines_a(r), seed_noise=noise, part_b=newest_served()))
        cards.append(d)
        if not quiet:
            show(d, path, time.time() - t0)
    if seeds:
        dig = digest(VERSION, *[d["digest"] for d in cards]); s, path = cached("seeds_" + arms[0], dig)
        if s is None:
            s = save(path, dict(card=VERSION, arms=list(arms), digest=dig, report_only=True, seeds=seed_sd([d["part_a"] for d in cards]), lines={a: d["lines"] for a, d in zip(arms, cards)}))
        print(f"CARD seeds {len(arms)}: {path}")
        for k in ("pressure|p18/p1|crps", "pressure|p18/p1|error_over_spread", "ri|bands|1-3|lt0.25|m", "ri|bands|10-14|lt0.25|m", "steep|500-750 m > 10.5 K/km|m", "turning|0-1|SH|m", "links|v0-1 T0-1|25-55|m",
                  "surface_10m|wind_crps", "wind_integral_10km|v|crps", "landing_kernel|10 km|energy_m", "flight|landing|3 km|energy_m", "flight|landing|10 km|energy_m",
                  "flight|rail_0_30m|wind_crps", "flight|peak_shear|0-3 km|crps_per_s", "flight|max_q|q_alpha_0.5-3km|crps"):
            if k in s["seeds"]:
                print(f"    {k:45s} {s['seeds'][k]['mean']:.4g} +- {s['seeds'][k]['sd']:.2g}")
    return cards


def show(d, path, secs):
    r = d["part_a"]; f = lambda p: f"{p['m']:.3g}/{p['o']:.3g}"
    print(f"CARD {d['arm']} (report only, members/balloons) -> {path} [{secs:.0f} s]")
    print(f"    p18/p1 CRPS {r['pressure']['p18/p1']['crps']:.3g}, error/spread {r['pressure']['p18/p1']['error_over_spread']:.2f} | Ri<.25 per 1000 " + " ".join(f"{b} km {1000 * q['lt0.25']['m']:.1f}/{1000 * q['lt0.25']['o']:.1f}" for b, q in r["ri"]["bands"].items()))
    print("    steep " + "; ".join(f"{k} {f(q)}" for k, q in r["steep"].items()) + " | SH turning " + " ".join(f"{b} {f(q['SH'])}" for b, q in r["turning"].items()))
    print("    T low-high 25-55 " + f(r["links"]["T low-high 5-10/12.5-17"]["25-55"]) + " | v-T tie 25-55 " + f(r["links"]["v0-1 T0-1"]["25-55"]) + " | likeness 13-16 km " + " ".join(f"{v} {f(q)}" for v, q in r["likeness"]["13-16"].items()))
    print("    calm + inversion " + " ".join(f"{b} {f(q)}" for b, q in r["calm_and_inversion"].items()) + " | 10 m wind CRPS " + f"{r['surface_10m']['wind_crps']:.3g}, T {r['surface_10m']['T_crps']:.3g} | wind integral CRPS u {r['wind_integral_10km']['u']['crps']:.4g} v {r['wind_integral_10km']['v']['crps']:.4g}")
    F = r.get("flight")
    if F:
        print("    flight: landing " + "; ".join(f"{k} energy {q['energy_m']:.0f} m, drift {q['drift_m']['m']:.0f}/{q['drift_m']['o']:.0f} m, spread {q['spread_m']:.0f} m, err/spread {q['error_over_spread']:.2f}" for k, q in F["landing"].items()))
        print(f"    flight: rail 0-30 m wind CRPS {F['rail_0_30m']['wind_crps']:.3g} m/s, mean {f(F['rail_0_30m']['wind_mean'])}, p95 {f(F['rail_0_30m']['wind_p95'])} | peak shear /s "
              + " ".join(f"{k} {f(q['mean_per_s'])}" for k, q in F["peak_shear"].items()) + " | Max-Q load Pa rad " + f(F["max_q"]["q_alpha_0.5-3km"]["mean"]))
    print("    " + " | ".join(f"{k} {sum(q.values())} of {len(q)} met" for k, q in d["lines"].items()))


# ---------- part B: the served tool ----------
def station_months(lo, hi, k, seed):
    """k balloon stations with one month of the year each, that month in 2022 and in 2023 (same places and season in both years, so the years can
    be compared), locked places left out -> [(2022 dict, 2023 dict)]"""
    from tempest.geo.holdout import locked_mask
    rng = np.random.default_rng(seed); fs = sorted(glob.glob("data/igra_heights/*.npz")); rng.shuffle(fs); out = []
    for f in fs:
        with np.load(f) as z:
            if not z.files or not len(z["lat"]):
                continue
            la, lon, el = (float(z[n][-1]) for n in ("lat", "lon", "elev")); t = z["time"]
            if not lo <= abs(la) < hi or bool(np.ravel(locked_mask(np.array([la]), np.array([lon])))[0]) or t[-1] < np.datetime64("2023-01-01"):
                continue
            mo = int(rng.integers(1, 13)); mt = t.astype("datetime64[M]"); two = []
            for y in (2022, 2023):
                q = np.flatnonzero(mt == np.datetime64(f"{y}-{mo:02d}"))
                if len(q) >= 12:
                    w = t[q].astype("datetime64[h]").astype(int) % 24; hh = int(np.bincount(w).argmax()); q = q[w == hh]
                if len(q) < 12:
                    break
                two.append(dict(lat=la, lon=lon, elev=el, month=f"{y}-{mo:02d}", hour=hh, H=z["heights"].astype(float), **{v: np.where(z[v][q] < -9000, np.nan, z[v][q] / 10.) for v in "uvT"}))
        if len(two) == 2:
            out.append(tuple(two))
        if len(out) == k:
            break
    return out


def _ratio(num, den):
    return float(np.sqrt(np.mean(np.concatenate(num) ** 2) / np.mean(np.concatenate(den) ** 2))) if num else None


def upper_block(smoke):
    """balloon station-months against the tool at the same place and month: likeness 3 km apart, 2 km step roughness, joins, hydrostatic residual"""
    import tempest_arknet.api as A
    k = 1 if smoke else 8; res = {}; hyd = {}; join = {}; gas = []
    LK = ((13, 16), (14, 17), (16, 19), (17, 20)); RG = ((24, 26), (26, 28), (28, 30), (30, 32), (32, 34)); T_ = {}
    for b, (lo, hi) in enumerate(((0, 30), (30, 60), (60, 90))):
        for n, two in enumerate(station_months(lo, hi, k, 2300 + b)):
            for y, s in zip((2022, 2023), two):
                mc = A.monte_carlo(A.LaunchSite("x", s["lat"], s["lon"], s["elev"]), f"{s['month']}-15 {s['hour']:02d}:00", "UTC", n=60, seed=100 + n, top_m=80000., step_m=250., obs=False)
                z = mc.mean["alt_m"].to_numpy(float); X = {v: mc.values(c) for v, c in (("u", "u"), ("v", "v"), ("T", "temp"))}; p, rho = mc.values("p"), mc.values("rho")
                above = z - s["elev"]; at = lambda v, h: np.stack([np.interp(h, above, q) for q in X[v]]); ob = lambda v, h: s[v][:, int(np.argmin(np.abs(s["H"] - h)))]
                for v in "uvT":
                    for kind, L in (("like", LK), ("rough", RG)):
                        for p0, p1 in L:
                            if min(abs(s["H"] - 1000 * h).min() for h in (p0, p1)) > 1:
                                continue
                            o0, o1 = ob(v, 1000 * p0), ob(v, 1000 * p1); g = np.isfinite(o0 + o1)
                            if g.sum() < 10:
                                continue
                            m0, m1 = at(v, 1000 * p0), at(v, 1000 * p1); d = lambda q: q - q.mean()
                            T_.setdefault((kind, v, f"{p0}-{p1}"), {}).setdefault((y, f"{lo}-{hi}"), []).append((d(m0), d(m1), d(o0[g]), d(o1[g])))
                # joins: second difference of T and wind on 1 km steps at the join, against the same at 2 and 3 km either side
                for h, d0 in ((18000., 0.), (34000., 0.), (76000., s["elev"])):      # 18 and 34 km above ground, 76 km above sea level
                    h_ = h - d0
                    step = {q: tuple(at(v, h_ + q + 1000) - 2 * at(v, h_ + q) + at(v, h_ + q - 1000) for v in "Tu") for q in (-3000, -2000, 0, 2000, 3000) if h_ + q + 1000 <= above[-1]}
                    for i, v in enumerate("Tu"):
                        join.setdefault((int(h // 1000), v), []).append((step[0][i], np.concatenate([q[i] for a, q in step.items() if a])))
                # hydrostatic: ln p step against the column's own rho, with one standard gravity (the frame the model levels are built in, api.py
                # height_frame) and with the gravity of the site (WGS84); band sums, so a drift adds up
                sl = np.sin(np.radians(s["lat"])) ** 2; gs = 9.7803253359 * (1 + .00193185265241 * sl) / np.sqrt(1 - .00669437999013 * sl); mid = (z[1:] + z[:-1]) / 2 - s["elev"]
                for nm, g0 in (("standard g", G0), ("site g", gs)):
                    q = rho * g0 * (6371000. / (6371000. + z)) ** 2 / p; e = np.diff(np.log(p)) + (q[:, 1:] + q[:, :-1]) / 2 * np.diff(z)
                    hyd.setdefault(nm, []).append([np.abs(e[:, (mid >= a) & (mid < b_)].sum(1)).max() for a, b_ in ((0, 18000), (18000, 34000), (34000, 70000), (70000, 90000))])
                gas.append([np.abs(p / (rho * RD * X["T"]) - 1)[:, (above >= a) & (above < b_)].max() for a, b_ in ((18000, 34000), (34000, 70000), (70000, 90000))])
    c2 = lambda a, b: float((a * b).mean() / np.sqrt((a * a).mean() * (b * b).mean())); j = lambda l, i: np.concatenate([np.ravel(q[i]) for q in l])
    for (kind, v, lab), q in sorted(T_.items()):
        for span in ("2022", "2023", "2022-23", "0-30", "30-60", "60-90"):       # years over all belts, then belts over both years
            l = [o for (y, b), w in q.items() if span in (str(y), b, "2022-23") for o in w]
            if l:
                f = (lambda a, b: c2(j(l, a), j(l, b))) if kind == "like" else (lambda a, b: float(np.sqrt(np.mean((j(l, b) - j(l, a)) ** 2))))
                res.setdefault(kind, {}).setdefault(lab, {}).setdefault(v, {})[span if span[:2] == "20" else "|lat| " + span] = dict(pair(f(0, 1), f(2, 3)), n=len(l))
    return dict(likeness=res.get("like", {}), roughness=res.get("rough", {}), calls=len(gas),
                join_ratio={f"{h} km {v}": _ratio([a.ravel() for a, _ in q], [b.ravel() for _, b in q]) for (h, v), q in join.items()},
                hydrostatic_max_abs_ln_p={nm: dict(zip(("0-18", "18-34", "34-70", "70-80"), np.max(q, 0).tolist())) for nm, q in hyd.items()}, gas_law_max_rel=dict(zip(("18-34", "34-70", "70-80"), np.max(gas, 0).tolist())))


def surface_block(smoke):
    """airports 2022-23 against the served set: 10 m wind and 2 m T by local solar hour (r2_hour_of_day.py, same sites and seeds as its published log),
    and what the tool gives at 2, 10 and 30 m (iss.21)"""
    from concurrent.futures import ThreadPoolExecutor
    from tempest.geo.holdout import locked_mask
    from tempest.output.global_atmosphere import GlobalAtmosphere
    import tempest_arknet.api as A
    st = pd.read_csv("data/raw/asos_global/stations.csv"); st = st[~locked_mask(st.lat.to_numpy(), st.lon.to_numpy())].sample(3 if smoke else 24, random_state=1)

    def read(r):
        fs = [f for f in (f"data/raw/asos_global/{r.id}/{y}.csv" for y in (2022, 2023)) if os.path.exists(f)]
        return pd.concat([pd.read_csv(f, na_values=["M", "T"], usecols=["valid", "sknt", "tmpf"], low_memory=False) for f in fs]) if fs else None
    rows = list(st.itertuples())
    with ThreadPoolExecutor(4) as ex:
        obs = list(ex.map(read, rows))
    ga = GlobalAtmosphere(threads=4); out = []; cr = []
    for r, o in zip(rows, obs):
        if o is None:
            continue
        w = pd.to_datetime(o.valid); ws = pd.to_numeric(o.sknt, errors="coerce").to_numpy() * .514444; T = (pd.to_numeric(o.tmpf, errors="coerce").to_numpy() - 32) / 1.8 + 273.15
        sh = ((w.dt.hour + w.dt.minute / 60).to_numpy() + r.lon / 15) % 24; dy = w.dt.dayofyear.to_numpy()
        for mo in (1, 4, 7, 10):
            d0 = pd.Timestamp(2022, mo, 15); dd = np.abs(dy - d0.dayofyear); dd = np.minimum(dd, 365 - dd)
            for h in range(0, 24, 3):
                dh = np.abs(sh - h); k = (dd <= 15) & (np.minimum(dh, 24 - dh) <= .75); kw, kt = k & np.isfinite(ws), k & np.isfinite(T)
                if kw.sum() < 25 or kt.sum() < 25:
                    continue
                x = np.asarray(ga.sample(r.lat, r.lon, d0 + pd.Timedelta(hours=(h - r.lon / 15) % 24), 128, h + mo * 100)[0], float); s = np.hypot(x[:, 0], x[:, 44])
                out.append((r.id, mo, h, ws[kw].mean(), s.mean(), T[kt].mean(), x[:, 176].mean()))
                q = lambda m, v: crps(np.broadcast_to(m, (len(v), len(m))), v).mean()
                cr.append((q(s, ws[kw]), q(x[:, 176], T[kt]), (s < 1).mean(), (ws[kw] < 1).mean()))
    d = pd.DataFrame(out, columns="id mo h wo wm To Tm".split()); full = d.groupby(["id", "mo"]).h.transform("size") == 8; d = d[full]; cyc = {}
    for v in "wT":
        a, b = (d[v + q] - d.groupby(["id", "mo"])[v + q].transform("mean") for q in "om"); cyc[v] = float((a * b).sum() / (a ** 2).sum())
    cr = np.mean(cr, 0); low = []
    for la, lo, el in ((40., -100., 700.), (-30., 145., 100.), (5., 10., 300.), (65., 25., 200.)):
        p = A.monte_carlo(A.LaunchSite("x", la, lo, el), "2022-07-15 06:00", "UTC", n=60, seed=5, top_m=el + 60., step_m=2., obs=False); z = p.mean["alt_m"].to_numpy(float) - el
        s = p.values("speed").mean(0); t = p.mean["temp"].to_numpy(float); low.append([np.interp(h, z, s) / np.interp(10, z, s) for h in (2, 30)] + [np.interp(2, z, t) - np.interp(h, z, t) for h in (10, 30)])
    low = np.mean(low, 0)
    return dict(sites=int(d.id.nunique()), day_cycle_ratio=dict(wind_10m=cyc["w"], T_2m=cyc["T"]), wind_10m_crps=float(cr[0]), T_2m_crps=float(cr[1]), calm_lt1=pair(cr[2], cr[3]),
                lowest_30m=dict(wind_2_over_10=low[0], wind_30_over_10=low[1], T2_minus_T10=low[2], T2_minus_T30=low[3], note="tool only: no 2 m wind or 30 m truth in the airport files"))


def lines_b(r):
    u, s = r["upper"], r["surface"]; sp = "2022-23"
    return {"SH-2 (24-34 km)": {f"{v} {b} km": bool(abs(q[sp]["r"] - 1) <= .2) for b, d in u["roughness"].items() for v, q in d.items() if sp in q},
            "SH-4": {k: bool(.7 <= q <= 1.3) for k, q in s["day_cycle_ratio"].items()},
            "SH-5 (across 18 km)": {f"{v} {b} km": bool(abs(q[sp]["m"] - q[sp]["o"]) <= .1) for b, d in u["likeness"].items() for v, q in d.items() if sp in q}}


def run_served(smoke):
    import tempest_arknet.api as A
    t0 = time.time(); b = A.GLOBAL_BUNDLE; files = [p for q in (b, A.STRAT_BUNDLE) for p in sorted(glob.glob(os.path.join(str(q), "*"))) if os.path.isfile(p)]
    sett = {k: str(v) for k, v in vars(A).items() if k.isupper() and isinstance(v, (str, int, float, bool, type(None)))}
    dig = digest(VERSION, json.dumps(sett, sort_keys=True), *files, "smoke" if smoke else "full")
    d, path = cached(f"served_{os.path.basename(str(b))}" + ("_smoke" if smoke else ""), dig)
    if d is None:
        r = dict(upper=upper_block(smoke), surface=surface_block(smoke))
        d = save(path, dict(card=VERSION, served=os.path.basename(str(b)), digest=dig, report_only=True, smoke=smoke, data="balloons and airports 2022-23", leakage=LEAK, part_b=r, lines=lines_b(r), secs=time.time() - t0))
    u, s = d["part_b"]["upper"], d["part_b"]["surface"]; g = lambda q: " ".join(f"{k} {p['m']:.2f}/{p['o']:.2f}" for k, p in q.items())
    print(f"CARD served {d['served']} (report only, tool/balloons) -> {path} [{time.time() - t0:.0f} s]\n    {LEAK}")
    for n in ("likeness", "roughness"):
        for lab, q in u[n].items():
            print(f"    {n} {lab} km: " + " | ".join(f"{v} {g(p)}" for v, p in q.items()))
    print(f"    join second difference / neighbours: {u['join_ratio']}\n    hydrostatic |ln p| {u['hydrostatic_max_abs_ln_p']} gas law {u['gas_law_max_rel']}")
    print(f"    day cycle ratio {s['day_cycle_ratio']} sites {s['sites']} | 10 m wind CRPS {s['wind_10m_crps']:.3g}, 2 m T {s['T_2m_crps']:.3g} | lowest 30 m {s['lowest_30m']}")
    print("    " + " | ".join(f"{k} {sum(q.values())} of {len(q)} met" for k, q in d["lines"].items()))
    return d


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        sys.exit(__doc__)
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    if "--served" in argv:
        return run_served("--smoke" in argv)
    arms = [a for a in argv if not a.startswith("--")]
    return run_arms(arms, seeds="--seeds" in argv)


if __name__ == "__main__":
    main(sys.argv[1:])
