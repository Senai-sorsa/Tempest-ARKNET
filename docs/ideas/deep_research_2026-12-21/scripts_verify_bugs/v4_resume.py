"""Item 4 (CPU toy, seconds): (a) the shipped resume check accepts a changed config; (b) a compatible full-config fix, tested
on a patched COPY of train.py held in memory (source untouched)."""
import hashlib, importlib.util, json, os, sys, tempfile, types
from pathlib import Path
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
import numpy as np, torch
import test_v3_resume as R
from tempest.generator import train as T0

SRC = Path(T0.__file__).read_text(encoding="utf-8")

# ---- the fix, as exact (old, new) text pairs ----
OLD_FP = '''        fp = dict(steps=cfg["steps"], seed=cfg["seed"], members=members, rows=len(tr_idx), n_cond=cond.shape[1], n_out=target.shape[1])
'''
NEW_FP = OLD_FP + '''        full = resume_config(cfg, cond, target, tr_idx)
'''
OLD_CK = '''                raise ValueError(f"resume file {rpath} is from another run: {rs['fingerprint']} vs {fp}")
'''
NEW_CK = OLD_CK + '''            if "config" not in rs:                       # written before the full check existed: still loads
                log(f"WARNING: {rpath} has no full config; only {sorted(fp)} were checked")
            elif rs["config"] != full:
                bad = {k: (rs["config"].get(k), full.get(k)) for k in sorted(set(rs["config"]) | set(full)) if rs["config"].get(k) != full.get(k)}
                raise ValueError(f"resume file {rpath} is from another run, changed (file, now): {bad}")
'''
OLD_SV = "torch.save(dict(step=step, fingerprint=fp, members="
NEW_SV = "torch.save(dict(step=step, fingerprint=fp, config=full, members="
OLD_DEF = "def train(cond, target, year,"
NEW_DEF = '''RESUME_FREE = ("eval_every",)                            # logging only when keep_last; checked otherwise


def resume_config(cfg, cond, target, tr_idx):
    """Everything that decides the weights: the merged config, the content of every file it names, and a data sample."""
    import hashlib
    import json
    free = RESUME_FREE if cfg.get("keep_last") else ()
    out = {k: json.dumps(v, sort_keys=True, default=str) for k, v in cfg.items() if k not in free}
    for k, v in cfg.items():
        if isinstance(v, str) and os.path.isfile(v):
            h = hashlib.sha256()
            with open(v, "rb") as f:
                for b in iter(lambda: f.read(1 << 22), b""):
                    h.update(b)
            out[k] = "sha256:" + h.hexdigest()           # content, not path: a moved file still resumes
    i = tr_idx[np.linspace(0, len(tr_idx) - 1, min(4096, len(tr_idx))).astype(np.int64)]
    out["data_sample"] = hashlib.sha256(np.ascontiguousarray(cond[i]).tobytes() + np.ascontiguousarray(target[i]).tobytes()).hexdigest()
    return out


''' + OLD_DEF


def patched():
    s = SRC
    for a, b in ((OLD_FP, NEW_FP), (OLD_CK, NEW_CK), (OLD_SV, NEW_SV), (OLD_DEF, NEW_DEF)):
        assert s.count(a) == 1, (s.count(a), a[:60])
        s = s.replace(a, b)
    m = types.ModuleType("train_patched"); m.__file__ = T0.__file__; m.__package__ = "tempest.generator"
    exec(compile(s, "train_patched.py", "exec"), m.__dict__)
    return m


def go(tmp, extra=None, log=lambda *_: None, **kw):
    """tests/test_v3_resume.run, but extra may replace its defaults"""
    cond, base, year = R.data()
    cfg = {**dict(width=16, depth=2, noise_dim=4, batch=128, steps=40, eval_every=10, val_years=2, lr=2e-3, val_rows=500), **(extra or {})}
    torch.manual_seed(0)
    ck = R.T.train(cond, base, year, cfg, out=str(tmp / "m.pt"), device="cpu", log=log, members=2,
                   meta=dict(cond_names=list(R.FEATURES), target_names=R.target_names()), **kw)
    return [(m["history"], {k: v.clone() for k, v in m["state"].items()}) for m in ck["members"]]


def kill(d, extra=None):
    try:
        go(d, extra, log=R.killer(20), resume="auto", ckpt_every=20)
    except R.Killed:
        return
    raise AssertionError("not killed")


def dist(a, b):
    n = sum(float(((sa[k].double() - sb[k].double()) ** 2).sum()) for (_, sa), (_, sb) in zip(a, b) for k in sa if sa[k].is_floating_point())
    q = sum(float((sa[k].double() ** 2).sum()) for (_, sa), _ in zip(a, b) for k in sa if sa[k].is_floating_point())
    return (n / q) ** .5


def main():
    base = Path(tempfile.mkdtemp())
    new = lambda n: (base / n).mkdir() or base / n
    print("== shipped code: start with lr 2e-3, stop at step 20 of 40, resume with a changed key ==")
    old_full = go(new("s_old"))
    for name, ex in (("lr", dict(lr=2e-4)), ("weight_decay", dict(weight_decay=0.5)), ("ssr_weight", dict(ssr_weight=1.0)), ("cross_corr_weight", dict(cross_corr_weight=1.0)), ("batch", dict(batch=64))):
        assert set(ex) <= set(T0.DEFAULTS), ex
        d = new("o_" + name); kill(d)
        try:
            r = go(d, ex, resume="auto", ckpt_every=20)
        except ValueError as e:
            print(f"  {name}: refused ({e})"); continue
        want = go(new("w_" + name), ex)
        print(f"  {name:18s} ACCEPTED; rel. weight distance to the old-config run {dist(old_full, r):.4f}, to a clean new-config run {dist(want, r):.4f}")
    P = patched(); R.T = P
    print("== patched copy ==")
    R.same(old_full, go(new("p_s"), resume="auto", ckpt_every=20)); print("  unbroken run bit-identical to shipped code: ok")
    d = new("p_same"); kill(d); R.same(old_full, go(d, resume="auto", ckpt_every=20)); print("  same config resumes, bit-identical: ok")
    for name, ex in (("lr", dict(lr=2e-4)), ("ssr_weight", dict(ssr_weight=1.0)), ("batch", dict(batch=64))):
        d = new("p_" + name); kill(d)
        try:
            go(d, ex, resume="auto", ckpt_every=20); print("  FAIL accepted", name)
        except ValueError as e:
            print(f"  changed {name} refused: ...{str(e)[-60:]}")
    R.T = T0; d = new("p_oldfile"); kill(d); R.T = P; msgs = []
    R.same(old_full, go(d, log=lambda m: msgs.append(str(m)), resume="auto", ckpt_every=20))
    assert any("no full config" in m for m in msgs); print("  file written by the shipped code still resumes, with a warning, bit-identical: ok")
    f = base / "a.bin"; f.write_bytes(b"1"); c, t, _ = R.data(); ix = np.arange(100)
    g = lambda: P.resume_config(dict(init=str(f), keep_last=True, eval_every=5), c, t, ix)
    a = g(); f.write_bytes(b"2"); assert a != g(); assert "eval_every" not in a; print("  init file with the same name but other content is seen: ok")


main()
