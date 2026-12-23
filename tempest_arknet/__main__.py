"""Command line: weather above a launch site for one local time.

    python -m tempest_arknet --lat 31.024 --lon -103.6616 --elev 900 --time "2026-06-15 13:00" --tz America/Chicago
    python -m tempest_arknet ... --mc 500 --out results/
    python -m tempest_arknet ... --csv table.csv
    python -m tempest_arknet global --lat -75 --lon 0 --when "2027-01-15 12:00" [--n 199 --out g.npz --elevation 117]   (global mode, UTC)
    python -m tempest_arknet global --mode auto --lat -75 --lon 0 --when "2026-12-03 12:00"   (corrected forecast 0-10 days, else climate)

Run from the Tempest-ARKNET folder (or put it on PYTHONPATH).
"""
import argparse
import sys
from pathlib import Path

from . import LaunchSite, monte_carlo, openrocket_wind_csv, profile, summary_table


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    if argv[:1] == ["global"]:
        gmode, rest = _split_mode(argv[1:])
        if gmode != "climate":
            return _global_forecast_cli(gmode, rest)
    if argv[:1] == ["global"]:                      # global mode: the G5 bundle runtime, its own options
        from tempest.output.global_atmosphere import main as global_main
        try:
            global_main(rest)
        except (ValueError, FileNotFoundError) as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        return 0
    ap = argparse.ArgumentParser(prog="tempest_arknet", description=__doc__.splitlines()[0])
    ap.add_argument("--lat", type=float, required=True, help="geodetic latitude, deg N")
    ap.add_argument("--lon", type=float, required=True, help="longitude, deg E (west negative)")
    ap.add_argument("--elev", type=float, required=True, help="site elevation, m above MSL")
    ap.add_argument("--time", required=True, help='local time, e.g. "2026-06-15 13:00"')
    ap.add_argument("--tz", default="UTC", help="IANA timezone of --time")
    ap.add_argument("--top", type=float, default=30_000,
                    help="top altitude, m MSL (Tempest stops 18 km above --elev; above that a flagged standard-atmosphere extension)")
    ap.add_argument("--step", type=float, default=250, help="altitude step, m")
    ap.add_argument("--mc", type=int, default=0, help="number of Monte Carlo runs (0 = mean only)")
    ap.add_argument("--n", type=int, default=1024, help="atmospheres behind the mean/sd when --mc is 0")
    ap.add_argument("--seed", type=int, default=1234)
    ap.add_argument("--mode", choices=["auto", "ensemble", "forecast", "past", "ai"], default="auto",
                    help="source: auto (by lead time), ensemble (live ECMWF + WeatherNext 2, -3 to +15 days), "
                         "forecast (Tempest's corrected IFS, 0.75-7.5 days), past (ERA5 store), ai (climate)")
    ap.add_argument("--obs", choices=["auto", "on", "off"], default="auto",
                    help="condition the ground wind/temperature on the latest nearby METAR (auto: launch within 6 h of now or earlier)")
    ap.add_argument("--out", type=Path, help="folder for CSV outputs")
    ap.add_argument("--csv", type=Path, help="also write the printed table to this CSV file")
    a = ap.parse_args(argv)

    site = LaunchSite("site", a.lat, a.lon, a.elev)
    kw = dict(seed=a.seed, top_m=a.top, step_m=a.step, mode=a.mode, obs={"auto": "auto", "on": True, "off": False}[a.obs])
    try:
        if a.mc:
            res = monte_carlo(site, a.time, a.tz, n=a.mc, **kw)
        else:
            res = profile(site, a.time, a.tz, n=a.n, **kw)
    except (ValueError, FileNotFoundError, RuntimeError, LookupError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    print(f"Tempest-ARKNET at {a.lat}, {a.lon} ({a.elev:.0f} m), {res.time_utc:%Y-%m-%d %H:%M} UTC")
    print(f"source: {res.info['source']} (mode {res.info['mode']}); quality: {', '.join(res.info['quality']) or 'ok'}")
    # column -> (format, unit)
    cols = {"alt_m": ("{:.0f}", "m"), "alt_ft": ("{:.0f}", "ft"), "temp": ("{:.1f}", "K"),
            "temp_sd": ("{:.2f}", "K"), "p": ("{:.0f}", "Pa"), "rho": ("{:.4f}", "kg/m^3"),
            "speed": ("{:.2f}", "m/s"), "speed_sd": ("{:.2f}", "m/s"), "speed_mph": ("{:.1f}", "mph"),
            "dir_from": ("{:.0f}", "deg, wind blows FROM")}
    table = summary_table(res.mean)[list(cols)]
    print(table.to_string(index=False, formatters={c: f.format for c, (f, _) in cols.items()}))
    print("units: " + ", ".join(f"{c} {u}" for c, (_, u) in cols.items()))
    if "model_top_m" in res.info:
        # s1.225 (peer P13): name the extensions actually used (info quality flags), not a fixed "wind held" text
        ext = [q for q in res.info.get("quality", []) if "not-model-output" in q]
        print(f"note: above {res.info['model_top_m']:.0f} m the values are extensions, not model output"
              + (": " + "; ".join(ext) if ext else ""))

    if a.csv:
        a.csv.parent.mkdir(parents=True, exist_ok=True)
        table.to_csv(a.csv, index=False)
        print(f"\nwrote {a.csv.resolve()}")
    if a.out:
        a.out.mkdir(parents=True, exist_ok=True)
        res.mean.to_csv(a.out / "mean_profile.csv", index=False)
        openrocket_wind_csv(res.mean, a.out / "openrocket_wind.csv")
        if a.mc:
            res.runs.to_csv(a.out / "monte_carlo_runs.csv", index=False)
            res.percentiles().to_csv(a.out / "percentiles.csv", index=False)
        print(f"\nwrote CSVs to {a.out.resolve()}")
    return 0


def _split_mode(args):
    """global args -> (mode, the rest): --mode climate | forecast | auto (default climate, the old CLI unchanged)."""
    rest, mode, i = [], "climate", 0
    while i < len(args):
        if args[i] == "--mode" and i + 1 < len(args):
            mode, i = args[i + 1], i + 2
        elif args[i].startswith("--mode="):
            mode, i = args[i].split("=", 1)[1], i + 1
        else:
            rest.append(args[i])
            i += 1
    return mode, rest


def _global_forecast_cli(mode, args) -> int:
    """global --mode forecast | auto: the global corrected forecast (auto: climate generator where it does not answer)."""
    import json

    import numpy as np
    import pandas as pd

    from .api import GLOBAL_MODES, global_atmosphere
    ap = argparse.ArgumentParser(prog="tempest_arknet global --mode forecast|auto")
    ap.add_argument("--bundle", default="models/global/bundle_v3", help="climate bundle (auto falls back to it)")
    ap.add_argument("--forecast-bundle", default="models/global/modeF_v2_full")   # 0ot flip 2026-12-15, as api.FORECAST_BUNDLE
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--when", required=True, help="UTC time (naive) or a time with an offset")
    ap.add_argument("--n", type=int, default=199)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", help="write samples + info to this .npz")
    ap.add_argument("--elevation", type=float, help="site elevation (m above MSL): heights above the site, forecast or climate")
    ap.add_argument("--station", help="IGRA station id near the place (0ot, opt-in): route toward its launches after 8 days of lead")
    a = ap.parse_args(args)
    if mode not in GLOBAL_MODES:
        print(f"error: --mode must be one of {GLOBAL_MODES}", file=sys.stderr)
        return 2
    try:
        tz = None if pd.Timestamp(a.when).tzinfo else "UTC"            # naive --when is UTC (as the climate CLI)
        df, info = global_atmosphere(a.lat, a.lon, a.when, tz, n=a.n, seed=a.seed, bundle=a.bundle, elevation=a.elevation,
                                     mode=mode, forecast_bundle=a.forecast_bundle, station=a.station)
    except (ValueError, FileNotFoundError, RuntimeError, LookupError, SystemExit) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    from . import MODEL_VERSION                                          # audit S3-13: provenance in the saved info
    info = dict(info, model_version=MODEL_VERSION)
    print(json.dumps(info, indent=1, default=str))
    if a.out:
        np.savez(a.out, samples=df.to_numpy(np.float32), names=np.array(list(df.columns)), info=json.dumps(info, default=str))
        print(f"wrote {a.out}: {df.shape}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
