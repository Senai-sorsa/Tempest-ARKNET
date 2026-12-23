p = "l8_wind_and_fade.py"; s = open(p, encoding="utf8").read(); a = s.index("        X = [C0, sea("); b = s.index('for nm, per in (("2015-21"')
new = '''        o_ = sea(np.c_[mb[:, k] - cAn[:, v, k], top]); ow = np.arange(10, 10 + o_.shape[1]); t = W_[:, v, k]
        def put(P, b):
            for a, (p, s) in P.items(): e = t - b - p; RW.setdefault((v, a), np.full((n, 30), np.nan, "f2"))[:, k] = crps(e, s); HW.setdefault((v, a), np.full((n, 30), -1, "i1"))[:, k] = np.where(np.isfinite(e), abs(e) < 1.645 * s, -1)
        for L in LS:                                                    # one age at a time: small memory
            f = full(OW[L][:, :, v, min(k, 16)].astype("f4")); X = np.concatenate([C0, o_, f, f * cs, f * sn], 1).astype("f4"); al = np.arange(10, X.shape[1]); b = FX[L][:, 1 + v, k].astype("f4")
            put(fit_many(X, t - mb[:, k], {f"out{L}": al, **({"chain": [], "own": ow} if L == 5 else {})}), mb[:, k]); put(fit_many(X, t - b, {f"in{L}": ow, f"both{L}": al}), b)
'''
out = s[:a] + new + s[b:]; open(p, "w", encoding="utf8").write(out)
