"""The gate's nine tail cells (RE.tails, station q10 / q90) for every arm of basemix_stack.py plus per-height u/v spread; the earlier checks
did not print them. Flags the gate's own limit (> 0.5 % worse with CI above 0). CPU, prints only, writes no results row.
Usage: python tail_cells.py a|b|c"""
src = open(__file__.replace("tail_cells", "height_spread"), encoding="utf-8").read().replace("height_spread", "tail_cells").replace('"tail_cells", "basemix_stack"', '"tail_cells", "basemix_stack"')
exec(src.split('arms = {"stack + g')[0])
adds = {"blend": blend, "re-order": {**X, "T": reorder(X["T"])}, "all three + g(uv)": wide(full, "uv")}
st_ = cd.station.to_numpy(); sel = np.arange(len(cd))
arms = {"wind base mix": arms["wind base mix"], **{k: adds[k] for k in ("blend", "re-order")}, "all three": full, "all three + g(uv)": adds["all three + g(uv)"]}
t0 = RE.tails(X, Y, sel, st_); T = {k: RE.tails(a, Y, sel, st_) for k, a in arms.items()}
st, gi = np.unique(cd.station, return_inverse=True); R = np.random.default_rng(0).integers(0, len(st), (2000, len(st)))
def ch(a, b):
    m = np.isfinite(a) & np.isfinite(b); A, C = (np.bincount(gi[m], q[m], len(st)) for q in (a, b)); z = 100 * (A[R].sum(1) / C[R].sum(1) - 1)
    e = 100 * (A.sum() / C.sum() - 1); lo, hi = np.percentile(z, [2.5, 97.5]); return "%+.2f [%+.2f,%+.2f]%s" % (e, lo, hi, "!" if e > .5 and lo > 0 else " ")
print(r_, "n", len(cd), " " * 10, *(f"{k:>22s}" for k in arms))
for k in t0: print(f"{k:20s}", *(f"{ch(T[a][k], t0[k]):>22s}" for a in arms), flush=True)
