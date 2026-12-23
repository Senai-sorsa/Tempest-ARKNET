"""Patch test on in-memory copies (no source touched): (a) depart_scale_low, an opt-in per-zone factor on the departure anomaly below 1 km;
(b) seed mixture in blocks of K = 4; (c) payload expand() that refuses a missing config file; (d) Grace array task -> config."""
import types, subprocess, tempfile, os, pathlib, tomllib, numpy as np
src = open("tempest/generator/train.py", encoding="utf-8").read()
def rep(s, a, b): assert s.count(a) == 1, (s.count(a), a[:80]); return s.replace(a, b)
new = rep(src, "demean_zmin=None, smooth_ramp=None):", "demean_zmin=None, smooth_ramp=None, scale_low=None):")
new = rep(new, '''    assert not smooth_ramp or (scale_smooth and''', '''    assert set(scale_low or {}) <= set(scale_zmin or {}) and all(len(z) == 3 for z in (scale_low or {}).values()), \\
        f"depart_scale_low: keys in depart_scale_zmin, 3 factors each (tropics, mid, polar); got {scale_low}"
    assert not smooth_ramp or (scale_smooth and''')
new = rep(new, "                    a = a * fz\n", '''                    a = a * fz
                if v in (scale_low or {}):   # anomaly factor below 1 km by the row's zone, back to x1 at 2 km
                    lo = np.asarray(scale_low[v], np.float64)[zrow][:, None]
                    a = a * (lo + (1.0 - lo) * np.clip((h - 1000.0) / 1000.0, 0.0, 1.0))
''')
new = rep(new, '                depart_scale_smooth={},     # T59n', '                depart_scale_low={},        # opt-in: per-variable anomaly factors below 1 km by zone [tropics, mid, polar], x1 from 2 km; needs depart_scale_zmin; {} = off\n                depart_scale_smooth={},     # T59n')
new = rep(new, 'cfg["depart_demean_zmin"], cfg["depart_scale_smooth_ramp"])\n', 'cfg["depart_demean_zmin"], cfg["depart_scale_smooth_ramp"], cfg["depart_scale_low"])\n')
def mod(s, n): m = types.ModuleType(n); m.__file__ = "tempest/generator/train.py"; m.__package__ = "tempest.generator"; exec(compile(s, n, "exec"), m.__dict__); return m
A, B = mod(src, "a"), mod(new, "b"); c = tomllib.load(open("configs/rebuild/gxs_lr4nf4k_s100.toml", "rb")); assert B.DEFAULTS["depart_scale_low"] == {}
kw = dict(var_scale=c["depart_var_scale"], var_zmin=c["depart_var_zmin"], scale_anom=True, scale_zmax=c["depart_scale_zmax"], scale_zmin=c["depart_scale_zmin"], scale_smooth=c["depart_scale_smooth"])
nt = 179; la = np.array([0., 45., 80.]); f = lambda M, **k: M.depart_tables(c["depart_bank"], c["depart_vars"], np.ones(nt), la, np.full(3, 15.), nt, **kw, **k)
a, b, d = f(A), f(B), f(B, scale_low={"T": [.4, 1., 1.]}); assert all(np.array_equal(a[k], b[k]) for k in a); print("(a) default: bank bit-identical")
H = np.asarray(A.HEIGHTS); ix = [int(np.argmin(abs(H - h))) for h in (10, 100, 500, 1000, 1500, 2000, 5000)]; nh = len(H)
for z, i in (("tropics", 0), ("mid", 1), ("polar", 2)):
    r = slice(a["start"][a["key"][i]], a["start"][a["key"][i]] + a["cnt"][a["key"][i]]); p, q = (np.cumsum(x["bank"][r].astype(float)[:, 2 * nh:3 * nh], 1)[:, ix] for x in (a, d))
    print(f"    {z:8s} T departure sd ratio at 10/100/500/1000/1500/2000/5000 m", (q.std(0) / p.std(0)).round(2), "largest mean change K", abs(q.mean(0) - p.mean(0)).max().round(4))
    assert np.array_equal(a["bank"][r][:, :2 * nh], d["bank"][r][:, :2 * nh])
def mix(a, b, k=4):
    assert a.shape == b.shape; out = a.copy(); j = (np.arange(a.shape[1]) // k) % 2 == 1; out[:, j] = b[:, j]; return out
net = np.arange(100) % 4; x = np.stack([net, net])[..., None]; m = mix(x, x + 10)[0, :, 0]; o = x.copy(); o[:, 1::2] = x[:, 1::2] + 10
print("(b) networks used: old", sorted(set(o[0, :, 0].tolist())), "new", sorted(set(m.tolist())), "members from each seed", int((m < 10).sum()), int((m >= 10).sum()))
pay = open("scripts/global/v3_check_payload.py", encoding="utf-8").read()
pn = rep(pay, 'v.startswith(("data/", "models/")) and os.path.exists(os.path.join(ROOT, v)):', 'v.startswith(("data/", "models/")):')
root = tempfile.mkdtemp(); pathlib.Path(root, "c.toml").write_text('init = "models/none.pt"\n')
for lab, s in (("old", pay), ("new", pn)):
    g = {"__name__": "x", "__file__": os.path.abspath("scripts/global/v3_check_payload.py")}; exec(compile(s, lab, "exec"), g); g["ROOT"] = root
    try: print(f"(c) {lab}: missing init ->", g["expand"](["c.toml"]))
    except SystemExit as e: print(f"(c) {lab}: missing init -> refused:", e)
old = '[ "$T" = 0 ] && CFG=$CFG0 || CFG=$CFG1'; assert old in open("scripts/global/v3_grace_gx22le.slurm", encoding="utf-8").read()
fix = 'V=CFG$T; CFG=${!V:-}; [ -n "$CFG" ] || { echo "no $V for array task $T" >&2; exit 1; }'
for lab, s in (("old", old), ("new", fix)):
    print(f"(d) {lab}:", [(lambda r: (t, r.stdout.strip() or r.stderr.strip()))(subprocess.run(["bash", "-c", f'CFG0=a; CFG1=b; T={t}; {s}; echo "$CFG"'], capture_output=True, text=True)) for t in (0, 1, 2)])
