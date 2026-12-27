"""V3-04 (row 0ov): splice above the mesosphere into NRLMSIS 2.1 (pymsis), opt-in via api extension="msis".

Up to z0 (default 70 km MSL) each run keeps its own column (model to 18 km above ground, then the 1976 standard-atmosphere
shape with its offset, as extension="std76"). Between z0 and z1 (85 km) a C1 cosine weight w(z) = (1 - cos(pi s)) / 2,
s = (z - z0) / (z1 - z0), moves T, ln p, ln rho and the sound speed to NRLMSIS 2.1; w' = 0 at both ends, so value and
slope are continuous where each source is. Above z1 (to 1000 km) the column is MSIS: T, mass density, p = n k T, and a
composition-aware sound speed a = sqrt(gamma R T / Mw) (gamma from the diatomic / monatomic species mix).
MSIS is one deterministic profile per (time, place, indices): spread above z1 is zero; it is climatology, not model
output (flagged). Winds above the model top stay held (HWM14 is a Stage 2 item). MSIS altitude is geodetic; the
column's MSL heights are passed as is (geoid offset < 110 m, negligible at these scale heights).

Space weather: give f107 / f107a / ap, or a preset ("min", "mean", "max": solar-cycle envelope, GRAM-style
mission-design bounds). No index download happens: pymsis is always called with explicit indices.
"""
import numpy as np

Z0_M, Z1_M, TOP_M = 70_000.0, 85_000.0, 1_000_000.0
PRESETS = {"min": (70.0, 70.0, 4.0), "mean": (150.0, 150.0, 4.0), "max": (250.0, 250.0, 45.0)}
K_B, R_UNIV = 1.380649e-23, 8.314462618
# pymsis Variable order after MASS_DENSITY: N2, O2, O, HE, H, AR, N, ANOMALOUS_O, NO, TEMPERATURE
SPECIES = ("N2", "O2", "O", "He", "H", "Ar", "N", "O_anom", "NO")
MOLAR = np.array([28.0134, 31.9988, 15.9994, 4.0026, 1.00794, 39.948, 14.0067, 15.9994, 30.0061]) * 1e-3
CP_R = np.array([3.5, 3.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 3.5])          # cp / R: diatomic 7/2, monatomic 5/2
FLAG = "msis21-splice-70-85km-climatology-not-model-output"


def indices(space_weather=None):
    """None / preset name / (f107, f107a, ap) -> (f107, f107a, ap) floats."""
    sw = "mean" if space_weather is None else space_weather
    if isinstance(sw, str):
        if sw not in PRESETS:
            raise ValueError(f"space_weather must be one of {tuple(PRESETS)} or (f107, f107a, ap)")
        return PRESETS[sw]
    f, fa, ap = (float(x) for x in sw)
    if not (0 < f < 1000 and 0 < fa < 1000 and 0 <= ap <= 400):
        raise ValueError("space weather indices out of range")
    return f, fa, ap


def column(z_m, lat, lon, t, space_weather=None):
    """NRLMSIS 2.1 at heights z_m (m) over (lat, lon) at UTC time t -> dict T, rho, p, mw, gamma, a, n_<species> (m^-3)."""
    from pymsis import msis
    f, fa, ap = indices(space_weather)
    z = np.asarray(z_m, float)
    o = msis.calculate(np.datetime64(np.datetime64(t, "s")), float(lon), float(lat), z / 1000.0, f, fa, [[ap] * 7], version=2.1)
    o = np.asarray(o, float).reshape(len(z), 11)
    n = np.nan_to_num(o[:, 1:10])                                        # MSIS returns NaN where a species is not modelled
    nt = n.sum(1)
    x = n / nt[:, None]
    mw = x @ MOLAR
    cp_r = x @ CP_R
    gamma = cp_r / (cp_r - 1.0)
    T = o[:, 10]
    out = {"T": T, "rho": o[:, 0], "p": nt * K_B * T, "mw": mw, "gamma": gamma, "a": np.sqrt(gamma * R_UNIV * T / mw)}
    out.update({f"n_{s}": n[:, i] for i, s in enumerate(SPECIES)})
    return out


def weight(z_m, z0=Z0_M, z1=Z1_M):
    s = np.clip((np.asarray(z_m, float) - z0) / (z1 - z0), 0.0, 1.0)
    return 0.5 * (1.0 - np.cos(np.pi * s))


def splice(cols, alt_m, lat, lon, t, space_weather=None, z0=Z0_M, z1=Z1_M, mode="log"):
    """cols {temp, p, rho, sos, ...: (n, k)} on alt_m (m MSL) -> same dict with temp, p, rho, sos spliced into MSIS.
    Columns at heights > z1 may hold anything (they are replaced); u, v, w, rh are untouched.
    mode="tv_hydro" (B4-01, opt-in): see _splice_hydro."""
    if mode not in ("log", "tv_hydro"):
        raise ValueError(f"mode must be 'log' or 'tv_hydro', got {mode!r}")
    alt = np.asarray(alt_m, float)
    sel = alt > z0
    if not sel.any():
        return cols
    m = column(alt[sel], lat, lon, t, space_weather)
    w = weight(alt[sel], z0, z1)[None, :]
    if mode == "tv_hydro":
        return _splice_hydro(cols, alt, sel, m, w, z1, lambda z: column(z, lat, lon, t, space_weather), z0)
    out = dict(cols)
    for c, mc, log in (("temp", "T", False), ("p", "p", True), ("rho", "rho", True), ("sos", "a", False)):
        lo = np.array(cols[c], np.float64)[:, sel]
        lo = np.where(w >= 1.0, 0.0 if not log else 1.0, lo)             # fully replaced heights: lower values never used
        hi = np.broadcast_to(m[mc][None, :], lo.shape)
        mix = np.exp((1 - w) * np.log(lo) + w * np.log(hi)) if log else (1 - w) * lo + w * hi
        full = np.array(cols[c], np.float64)
        full[:, sel] = mix
        out[c] = full
    return out


def _splice_hydro(cols, alt, sel, m, w, z1, msis_at, z0, step=250.0):
    """B4-01: only Tv is blended over z0-z1, Tv = (1 - w) Tv_column + w Tv_msis (Tv_msis = p / (rho Rd): the MSIS mean molar mass is
    in it); p follows from it hydrostatically on a `step` m grid plus the asked heights, from the column's last height at or below z0
    (so p depends only weakly on the asked heights), and rho = p / (Rd Tv). sos: gamma and molar mass blended with w. Above z1: MSIS T and sos, MSIS p and
    rho times (integrated p / MSIS p at z1), so no step at z1. temp is the kinetic temperature Tv Mw / Mw_dry."""
    from tempest.physics.constants import G0, R_D, R_EARTH
    from tempest.physics.spine_hydro_ashl import msis_blend_tv_hydro
    lo = np.flatnonzero(~sel)
    if not lo.size:
        raise ValueError("tv_hydro needs a column height at or below z0")
    j, mw_d = lo[-1], R_UNIV / R_D
    out = {k: (np.array(c, np.float64) if k in ("temp", "p", "rho", "sos") else c) for k, c in cols.items()}
    fair = np.flatnonzero(sel & (alt <= z1))
    G = np.unique(np.concatenate([[alt[j]], np.arange(z0, z1, step), [z1], alt[fair]]))
    G = G[G >= alt[j]]
    M = msis_at(G)
    src = np.concatenate([[j], fair])                                     # the column's own T, held above its last height below z1
    Tc = np.stack([np.interp(G, alt[src], r[src]) for r in np.asarray(cols["temp"], np.float64)])
    wg = weight(G, z0, z1)
    g = G0 * (R_EARTH / (R_EARTH + 0.5 * (G[1:] + G[:-1]))) ** 2
    tv, lnp, rho = msis_blend_tv_hydro(Tc, (M["p"] / (M["rho"] * R_D))[None], wg[None], G, np.log(out["p"][:, j]), g)
    mw, gam = (1 - wg) * mw_d + wg * M["mw"], (1 - wg) * 1.4 + wg * M["gamma"]
    k = np.searchsorted(G, alt[fair])
    T = tv * mw / mw_d
    out["temp"][:, fair], out["p"][:, fair], out["rho"][:, fair] = T[:, k], np.exp(lnp[:, k]), rho[:, k]
    out["sos"][:, fair] = np.sqrt(gam * R_UNIV / mw * T)[:, k]
    up = alt > z1
    f = np.exp(lnp[:, -1:]) / M["p"][-1]
    ms = up[sel]
    out["temp"][:, up], out["sos"][:, up] = m["T"][ms], m["a"][ms]
    out["p"][:, up], out["rho"][:, up] = f * m["p"][ms], f * m["rho"][ms]
    return out
