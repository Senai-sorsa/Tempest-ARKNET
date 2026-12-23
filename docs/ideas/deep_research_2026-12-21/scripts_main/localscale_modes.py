"""Second version of localscale_swap.py: only the part of each tail profile above vertical DCT mode `cut` gets the height-local scale, applied in level space, so the
smooth part and nearly all level spread stay as trained. Arms = (cut, AR length in levels, own AR per variable, own sign too).
Idea 1 of lit_noise_design.md, cheapest test: the Student-t scale of the tail head varies with height at sampling time, no training.
t_k(z) = eps_k sqrt(2 / chi_k(z)), chi_k(z) = sum_j g_kj(z)^2, g(z) = sqrt(rho) g0 + sqrt(1 - rho) AR1(z) (length 2 levels), on the increment columns;
level 0 and the trunk keep g0. "v" = own AR1 per variable. Set-up, scorer and bootstrap are those of d4_swap.py (rows 2019-21 lie inside the training
span: a diagnostic, not a gate). The nets were trained with one scale per profile, so every swap is handicapped. Kill rule (from the report): drop if step
or vario scores are > 0.5 % worse at every rho AND the lag-16 |step| correlation does not halve.
Usage: python localscale_modes.py <checkpoint> [cases]"""
import pathlib, re
p4 = pathlib.Path("docs/ideas/deep_research_2026-12-21/scripts_lit_noise_design/d4_swap.py").resolve(); src4 = p4.read_text(encoding="utf-8")
__file__ = str(p4); exec(src4[:src4.index("V = [")])   # data, truth rows, sampler (its __file__ finds d3_paths.py)
ARMS = {"trained": None, "c4 L2": (4, 2, 0, 0), "c4 L6": (4, 6, 0, 0), "c8 L2": (8, 2, 0, 0), "c4 L6v": (4, 6, 1, 0), "c8 L6sg": (8, 6, 0, 1)}; V = list(ARMS); out = {k: [] for k in V}
def ar1(*s, L=2):
    PH = np.exp(-1 / L)
    a = rng.standard_normal(s).astype(np.float32)
    for z in range(1, s[-1]): a[..., z] = PH * a[..., z - 1] + np.sqrt(1 - PH ** 2) * a[..., z]
    return a
_t = ar1(20000, 44); assert abs(_t.var() - 1) < .02 and abs((_t[:, 5] * _t[:, 7]).mean() - np.exp(-1)) < .03
with torch.inference_mode():
    for model, n in S.members:
        hold = {}; model.head[0].register_forward_hook(lambda mod, i, o: hold.__setitem__("hn", o))
        x = (c - n["cm"]) / n["cs"]; ts, tm = n["ts"], n["tm"]; eps = torch.randn(NC * per, 32); g0 = torch.randn(NC * per, 8, 4); chi = (g0 ** 2).sum(-1)
        e = eps[:, :4].reshape(NC, per, 4, 1, 1).numpy(); G0 = g0[:, :4].reshape(NC, per, 4, 1, 1, 4).numpy()
        Lv = lev((model(x, per, eps=eps, chi=chi) * ts + tm).numpy())
        dP = (model.tail(hold["hn"]).view(NC, per, 4, 179) * ts)[..., :132].reshape(NC, per, 4, 3, 44).numpy()
        tt = lambda q: np.clip(e * np.sqrt(2 / q), -8, 8); t0 = tt((G0 ** 2).sum(-1)); body = Lv - (t0 * dP).cumsum(-1).sum(2)
        for k, a in ARMS.items():
            if a is None: out[k].append(Lv); continue
            cut, L, own, sg = a; f = dct(dP.cumsum(-1), norm="ortho", axis=-1); f[..., :cut] = 0; hi = idct(f, norm="ortho", axis=-1)
            q = sum(ar1(NC, per, 4, 3 if own else 1, 44, L=L) ** 2 for _ in range(4))
            t1 = np.clip(ar1(NC, per, 4, 1, 44, L=L) * np.sqrt(2 / q), -8, 8) if sg else tt(q)
            out[k].append((Lv + ((t1 - t0) * hi).sum(2)).astype(np.float32))
exec(src4[src4.index("H = np.array(["):src4.index("R = {k: scores")])
def burst(X, lag):   # correlation of |standardised step| between heights lag apart: one member per case for the ensemble, truth against the same mean and sd
    d = np.diff(X); m, s = d.mean(1), d.std(1); dt = np.diff(tr); o = []
    for z in (np.abs((dt - m) / s), *(np.abs((d[:, j] - m) / s) for j in range(0, 100, 10))):
        z = np.where(s > np.quantile(s, .02, 0), np.minimum(z, 4), np.nan)
        o.append([np.nanmean([(lambda k: np.corrcoef(z[k, v, i], z[k, v, i + lag])[0, 1])(np.isfinite(z[:, v, i] + z[:, v, i + lag])) for i in range(4, 43 - lag)]) for v in range(3)])
    return np.array(o[0]), np.mean(o[1:], 0)
def tab(R):
    day = np.asarray(mm(base_f, "row_time")[ix]).astype("datetime64[D]"); u, g = np.unique(day, return_inverse=True)
    W = rng.multinomial(len(u), np.ones(len(u)) / len(u), 1000)[:, g].astype(np.float32); print("cases", NC, "| % change from trained, * = 95 % day-bootstrap CI excludes 0"); print(f"{'':28s}", *[f"{k:>9s}" for k in V[1:]])
    for s, a in R["trained"].items():
        if np.ndim(a) == 0: print(f"{s:28s}", *[f"{R[k][s]:8.3f} " for k in V[1:]], f"trained {a:.3f}"); continue
        row = []
        for k in V[1:]:
            b = R[k][s]; l, h = np.quantile((W @ b) / (W @ a) - 1, [.025, .975]); row.append(f"{100 * (b.mean() / a.mean() - 1):+8.2f}{'*' if l * h > 0 else ' '}")
        print(f"{s:28s}", *row)
R = {}
for k in V:
    X = np.concatenate(out.pop(k), 1); R[k] = scores(X); f = [burst(X, l) for l in (4, 16)]
    print(f"{k:8s} |step| corr u v T, lag 4: truth {f[0][0].round(2)} members {f[0][1].round(2)}; lag 16: truth {f[1][0].round(2)} members {f[1][1].round(2)}; level sd u v T {X.std(1).mean((0, 2)).round(2)}", flush=True)
tab(R)
