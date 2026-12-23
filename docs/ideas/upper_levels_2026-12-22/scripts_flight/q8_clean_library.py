"""Why q6 and q7 give too many over-steep layers (more than 12 K/km over 50 m) at 10-18 km: a few old radiosonde types hold them (types 79, 80, 114: .0014-.0097 of layers; the
others .0001-.0012), so they are instrument noise in the library, not air. This form leaves out, from the library only, every type with more than 20 flights and a share above .0015
in the library years (rule uses no test year). Everything else as q7 with K 15; the judged rules are unchanged. Disclosed: third look at 2019; the recorded verdict of the line
stays the one of q6 / q7. Usage: q8_clean_library.py test|judge"""
import sys; MODE = sys.argv[1]; sys.argv = [sys.argv[0]]
exec(open("docs/ideas/upper_levels_2026-12-22/scripts_flight/q7_joined_pieces.py", encoding="utf8").read().split('\nif __name__')[0])
def clean(ys, cut=.0015):
    A, la, ty = [], [], []
    for f in sorted(glob.glob("data/kit/rebuild/gx21_raw_t/*.npz")):
        z = dict(np.load(f)); X = z["X"]; ok = np.isin(z["year"], ys) & np.isfinite(X).all((1, 2)) & (z["dz"] < 12); A.append(X[ok]); la.append(z["lat"][ok]); ty.append(z["stype"][ok].astype(str))
    X, la, ty = np.concatenate(A).astype(float), np.concatenate(la), np.concatenate(ty); X[:, 2] += 273.15 if np.median(X[:, 2]) < 150 else 0
    s = ((X[:, 2, 1004:] - X[:, 2, 999:-5]) / 5 * 100 < -12).mean(1); out = [k for k in np.unique(ty) if (ty == k).sum() > 20 and s[ty == k].mean() > cut]; print("left out of the library:", out, int(np.isin(ty, out).sum()), "of", len(ty)); w = ~np.isin(ty, out); return X[w], la[w]
j = MODE == "judge"; P = library(*clean([2017, 2018] if j else [2017])); Y, yl, ym = load([2019] if j else [2018]); t = tst(Y[:, 0], Y[:, 1], Y[:, 2])
r = [run6(P, Y, yl, s, 15, t) for s in ((6, 7) if j else (5,))]; print("PASS" if all(r) else "FAIL", r)
