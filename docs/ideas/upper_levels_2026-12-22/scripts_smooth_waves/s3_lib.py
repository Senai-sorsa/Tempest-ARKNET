"""rocket errors, outliers out, as in s3_wind.py"""
from sw import *
E = {i: r["Y"][:, i - 1] - mean(r, i) for i in (1, 2)}
for i in E: E[i][np.abs(E[i]) > 8 * 1.4826 * np.nanmedian(np.abs(E[i]), 0)] = np.nan
