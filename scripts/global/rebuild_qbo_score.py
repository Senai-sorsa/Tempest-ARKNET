"""Tropical (|lat| < 30) DEV 2022-23 split by QBO phase at 30 hPa (CPC qbo.u30 monthly; westerly >= 0, easterly < 0).
Asks whether the tropical tw spd>q90 12-18 km cost of the balloon fine-tune (+4.3..4.7 %, exp_zone_SB.log) sits in one phase.
Same report as rebuild_t46_score, vs t43.
    python scripts/global/rebuild_qbo_score.py ARM [ARM ...] > data/kit/rebuild/exp_qbo_X.log"""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB, rebuild_exp as RE
from tempest.ingest import indices as IX


def phase(q30):
    """-> 'W' / 'E' per value; NaN (missing month) is an error, not a phase."""
    q = np.asarray(q30, float)
    assert np.isfinite(q).all(), "QBO index missing for a DEV month"
    return np.where(q >= 0, "W", "E")


if __name__ == "__main__":
    assert list(phase([-3.0, 0.0, 12.5])) == ["E", "W", "W"]
    c, y, m, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy()
    trop = np.abs(c.lat.to_numpy()) < 30
    ph = np.full(len(c), "?")
    ph[dev] = phase(IX.at(IX.load(), c.time_utc[dev])[:, IX.COLS.index("qbo30")])
    mods = {k: RB.load_model(k, c) for k in ["t43_am_daily"] + sys.argv[1:]}
    for nm in ("W", "E"):
        z = dev & trop & (ph == nm)
        RE.report(f"trop QBO30 {'westerly' if nm == 'W' else 'easterly'} (n = {int(z.sum())}) vs t43 - DEV 2022-23", mods, y, z, c.station.to_numpy(), base="t43_am_daily", tw=True)
