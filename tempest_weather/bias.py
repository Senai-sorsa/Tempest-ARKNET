"""Online bias state for the live forecast feed (IL-98 item B), numpy + json only.

State file (written by scripts/update_bias.py) per site and model:
    {"site": ..., "model": ..., "lat": ..., "lon": ..., "updated": "YYYY-MM-DD", "alpha": 1/30,
     "temperature_2m": {"1": {"b": [24 floats], "n": [24], "se": [24]}, ... "7": {...}},
     "wind_speed_10m": {...}}
b = EWMA of (forecast - observation) per hour of day (UTC) at that lead in days. `correction` returns what to subtract for a forecast valid at a given hour, only where the
state has at least MIN_N updates and |b| > 2 se (the gate that the back-test, scripts/bias_backtest.py, used). Only for queries within MAX_KM of the site the state was built for.
"""
import json
import os

import numpy as np

MIN_N = 20
MAX_KM = 60.0


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def find(bias_dir, lat, lon, model="ecmwf_ifs025"):
    """The state of the nearest site within MAX_KM, or None."""
    if not bias_dir or not os.path.isdir(bias_dir):
        return None
    best = None
    for f in os.listdir(bias_dir):
        if f.endswith(f"_{model}.json"):
            s = load(os.path.join(bias_dir, f))
            dl = s["lon"] - lon
            dl = (dl + 180.0) % 360.0 - 180.0 if abs(dl) > 180.0 else dl           # audit D3-012: across the antimeridian (no-op otherwise)
            d = np.hypot((s["lat"] - lat) * 111.0, dl * 111.0 * np.cos(np.radians(lat)))
            if d <= MAX_KM and (best is None or d < best[0]):
                best = (d, s)
    return None if best is None else best[1]


def correction(state, variable, lead_days, hour_utc):
    """What to subtract from the forecast of `variable` (K for 2 m temperature, m/s for 10 m wind speed); 0.0 when the gate is closed or no state."""
    if state is None or variable not in state:
        return 0.0
    k = str(int(np.clip(round(lead_days), 1, 7)))
    e = state[variable].get(k)
    if e is None:
        return 0.0
    h = int(hour_utc) % 24
    b, n, se = e["b"][h], e["n"][h], e["se"][h]
    return float(b) if (n >= MIN_N and abs(b) > 2 * se) else 0.0


def apply_to_fields(fields, state, lead_days, hour_utc):
    """Correct t2m and the 10 m wind speed of a forecast `fields` dict in place; the wind direction is kept. -> (dT, dWS) applied."""
    dT = correction(state, "temperature_2m", lead_days, hour_utc)
    dW = correction(state, "wind_speed_10m", lead_days, hour_utc)
    fields["t2m"] = fields["t2m"] - dT
    ws = float(np.hypot(fields["u10"], fields["v10"]))
    if ws > 1e-6 and dW:
        new = max(ws - dW, 0.0)
        fields["u10"], fields["v10"] = fields["u10"] * new / ws, fields["v10"] * new / ws
    return dT, dW


def widen_wind(phys, state, lead_days, hour_utc, nh, max_factor=2.2, scale_m=150.0, heights=None):
    """IL-101: station-scale widening of the 10 m wind. If the forecast-minus-observation spread at the site (state sd, same lead and hour) is larger than the spread of the sampled
    10 m wind speed, scale the deviations of u and v from their sample medians by k(z) = 1 + (k0 - 1) exp(-z / scale_m) with k0 = sd_obs / sd_samples (at most max_factor), so the
    lowest levels widen coherently and the profile fades back to the unchanged samples aloft. Ranks are kept. -> k0 applied (1.0 if nothing was done). phys (n, >= 2 nh) in place."""
    if state is None or "wind_speed_10m" not in state:
        return 1.0
    e = state["wind_speed_10m"].get(str(int(np.clip(round(lead_days), 1, 7))))
    if e is None or e["n"][int(hour_utc) % 24] < MIN_N:
        return 1.0
    sd_obs = float(e.get("sd", [0.0] * 24)[int(hour_utc) % 24])
    ws = np.hypot(phys[:, 0], phys[:, nh])
    sd_s = float(ws.std())
    if sd_s < 1e-6 or sd_obs <= sd_s:
        return 1.0
    k0 = min(sd_obs / sd_s, max_factor)
    z = np.asarray(heights if heights is not None else np.arange(nh), float)
    k = 1.0 + (k0 - 1.0) * np.exp(-z / scale_m)
    for off in (0, nh):
        blk = phys[:, off:off + nh]
        med = np.median(blk, axis=0, keepdims=True)
        phys[:, off:off + nh] = med + (blk - med) * k[None, :]
    return float(k0)


def widen_temperature(phys, state, lead_days, hour_utc, nh, max_factor=1.6, scale_m=500.0, heights=None, i_t=2):
    """Loop 2 H3: the same observed-spread widening for the temperature profile near the ground and 2 m temperature (index 4 nh of phys). The check (2025-26 ASOS, Midland and Spaceport) showed
    the tool's 2 m temperature interval is right at leads 1-5 days (90 % holds 90-94 %) and too narrow at 7 days (79-86 %); the observed forecast-error sd restores 89 %. Only acts when the
    observed sd is larger than the sampled sd. -> factor applied (1.0 if none)."""
    if state is None or "temperature_2m" not in state:
        return 1.0
    e = state["temperature_2m"].get(str(int(np.clip(round(lead_days), 1, 7))))
    h = int(hour_utc) % 24
    if e is None or e["n"][h] < MIN_N:
        return 1.0
    sd_obs, sd_s = float(e.get("sd", [0.0] * 24)[h]), float(phys[:, 4 * nh].std())
    if sd_s < 1e-6 or sd_obs <= sd_s:
        return 1.0
    k0 = min(sd_obs / sd_s, max_factor)
    z = np.asarray(heights if heights is not None else np.arange(nh), float)
    k = 1.0 + (k0 - 1.0) * np.exp(-z / scale_m)
    from tempest_weather._core import es_liquid
    t_old, t2_old = phys[:, i_t * nh:(i_t + 1) * nh].copy(), phys[:, 4 * nh].copy()
    blk = phys[:, i_t * nh:(i_t + 1) * nh]
    med = np.median(blk, axis=0, keepdims=True)
    phys[:, i_t * nh:(i_t + 1) * nh] = med + (blk - med) * k[None, :]
    m2 = np.median(phys[:, 4 * nh])
    phys[:, 4 * nh] = m2 + (phys[:, 4 * nh] - m2) * k0
    if phys.shape[1] > 4 * nh + 2 and np.all(t_old > 150) and np.all(t2_old > 150):            # Gemini bug 8: keep the dewpoint when the temperature is widened (relative humidity follows, in %), as the site shift does
        r = i_t + 1
        phys[:, r * nh:(r + 1) * nh] = np.clip(phys[:, r * nh:(r + 1) * nh] * es_liquid(t_old) / es_liquid(phys[:, i_t * nh:(i_t + 1) * nh]), 0.0, 100.0)
        phys[:, 4 * nh + 2] = np.clip(phys[:, 4 * nh + 2] * es_liquid(t2_old) / es_liquid(phys[:, 4 * nh]), 0.0, 100.0)
    return float(k0)
