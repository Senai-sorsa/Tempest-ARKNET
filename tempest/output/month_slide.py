"""s1.188 (opt-in, api.MONTH_SLIDE): read monthly tables as straight lines between mid-month values instead of steps, so one run
does not jump at midnight on the 1st of a month.

weights(doy, keep)  (n, 12) shares of the 12 calendar-month tables at day-of-year doy (0-based, with fraction); copy of
                    docs/ideas/upper_levels_2026-12-22/scripts_density/b2_month_slide.py. keep=True moves the nodes so each
                    calendar month's own average over the month stays that month's table value (the weights then sum to 1 but
                    may be slightly negative).
qbo(tab, t, n, seed) (n, 2) qbo30, qbo50 for the 19-34 km extension at time t: a line in time between the two nearest mid-month
                    values (b5_qbo_slide.py 'slide' arm). A month past the record is a ridge forecast draw from the
                    distribution the served path uses (index_forecast.draw_z). Both months share their normals, so a member stays
                    itself along the line and the spread does not shrink between two mid-months. At mid-month an observed value is
                    exactly the step-read one; a forecast one has the same distribution, not the same numbers.
"""
import numpy as np
import pandas as pd

ML = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
START = np.r_[0, np.cumsum(ML)[:-1]]
MID = START + ML / 2


def _w(doy):
    d = np.atleast_1d(np.asarray(doy, float)) % 365.25
    x = np.r_[MID[-1] - 365.25, MID, MID[0] + 365.25]
    j = np.clip(np.searchsorted(x, d, side="right") - 1, 0, 12)
    f = (d - x[j]) / (x[j + 1] - x[j])
    w = np.zeros((len(d), 12)); i = np.arange(len(d))
    w[i, (j - 1) % 12] += 1 - f; w[i, j % 12] += f
    return w


_FINE = np.arange(0, 365.25, .05)
_OWN = np.searchsorted(START, _FINE, side="right") - 1
KEEP = np.linalg.inv(np.stack([_w(_FINE)[_OWN == k].mean(0) for k in range(12)]))


def weights(doy, keep=False):
    """(n, 12) shares of the monthly tables on day-of-year (0-based, with fraction)."""
    w = _w(doy)
    return w @ KEEP if keep else w


def doy_of(t: pd.Timestamp) -> float:
    """0-based day on the 365.25 day circle of this file, in t's own clock (UTC for the served path): start of the month plus
    the elapsed share of the real month times its length here. So the 1st of a month is START in every year and there is no
    jump at the year's end (the plain day of year slips by .75 day in leap years and by .25 day in the others)."""
    share = (t.day - 1 + (t.hour + t.minute / 60.0 + t.second / 3600.0) / 24.0) / t.days_in_month
    return float(START[t.month - 1] + share * ML[t.month - 1])


def noon_share(hour):
    """Weight of a 12 UTC table against its 00 UTC twin at this UTC hour: one daily cosine, 0 at 00, 1 at 12, .5 at 06 and 18."""
    return float(0.5 - 0.5 * np.cos(2.0 * np.pi * hour / 24.0))


def qbo(tab, t: pd.Timestamp, n: int, seed):
    """-> (q (n, 2), src). tab: the served _qbo_table (month-start index); t: naive UTC time."""
    from tempest.ingest import index_forecast
    first, last = tab.index[0], tab.index[-1]
    M = t.to_period("M").to_timestamp()
    mid = lambda m: m + pd.Timedelta(days=m.days_in_month / 2.0)
    a = M if t >= mid(M) else M - pd.DateOffset(months=1)
    b = a + pd.DateOffset(months=1)
    if a < first:                                             # before the record: the step-read month (as served)
        a = b = M
    f = 0.0 if a == b else float((t - mid(a)) / (mid(b) - mid(a)))

    def at(m):
        if m <= last:
            return np.tile(tab.loc[m, ["qbo30", "qbo50"]].to_numpy(float), (n, 1)), "observed"
        h = int(min(60, (m.year - last.year) * 12 + m.month - last.month))
        return index_forecast.draw_z(tab, last, h, np.random.default_rng([seed, 1]).standard_normal((n, 4)))[:, 1:3], f"ridge-forecast-{h}mo"
    qa, sa = at(a)
    if f == 0.0:
        return qa, sa + "-month-slide"
    qb, sb = at(b)
    src = sa if sa == sb else f"{sa}-to-{sb}"
    return (1.0 - f) * qa + f * qb, src + "-month-slide"
