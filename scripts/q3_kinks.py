"""Q3 pre-freeze kink checks (2026-12-11). Read-only on data and models; DEV/train years only (never 2024+ scores).
Each check appends one JSON line {id, time, status PASS/FAIL/SKIP, summary, next_action, log} to data/kit/rebuild/q3/results.jsonl
and writes its detail log to data/kit/rebuild/q3/<id>.log. Runbook for any reader (human or AI): data/kit/rebuild/q3/README_Q3.md.
    PYTHONPATH=. python scripts/q3_kinks.py K2 K3 K4 K5        run checks
    PYTHONPATH=. python scripts/q3_kinks.py report             table of the latest status of every check + queue verdicts -> q3/REPORT.md
Rules are in CHECKS below (set before the first run)."""
import contextlib, importlib.util, io, json, os, re, subprocess, sys, datetime
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "tests")]
Q3 = os.path.join(ROOT, "data", "kit", "rebuild", "q3")
RB_DIR = os.path.join(ROOT, "data", "kit", "rebuild")
QLOG = os.path.join(RB_DIR, "queue_bag_2026-12-11.log")
os.makedirs(os.path.join(Q3, "ref"), exist_ok=True)
TAG = os.environ.get("Q3_TAG", "")          # opt-in: a rerun writes <id>_<TAG>.log, results_<TAG>.jsonl, REPORT_<TAG>.md (old logs never overwritten); unset = old names
IDS = os.environ.get("Q3_IDS", "0m")        # K5 id prefix regex (default: the 0m* ids); e.g. 0[mno] for the final investigation


def lg(name):
    """Log path for `name` (e.g. K2.log) with the optional rerun tag."""
    b, e = os.path.splitext(name)
    return os.path.join(Q3, f"{b}_{TAG}{e}" if TAG else name)


def head_module(path, name):
    """The committed (git HEAD) version of a repo file, imported as module `name` (copy kept in q3/ref/)."""
    src = subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    f = os.path.join(Q3, "ref", name + ".py")
    open(f, "w", encoding="utf-8").write(src)
    spec = importlib.util.spec_from_file_location(name, f)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def same(a, b, path="ck"):
    """Recursive bit-equality of checkpoints / arrays; -> list of differing paths."""
    import torch
    if isinstance(a, dict) and isinstance(b, dict):
        out = [f"{path}: keys {sorted(set(a) ^ set(b))}"] if set(a) != set(b) else []
        return out + [d for k in set(a) & set(b) for d in same(a[k], b[k], f"{path}.{k}")]
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return [f"{path}: len"] if len(a) != len(b) else [d for i, (x, y) in enumerate(zip(a, b)) for d in same(x, y, f"{path}[{i}]")]
    if torch.is_tensor(a):
        return [] if torch.equal(a, b) else [path]
    if isinstance(a, np.ndarray):
        return [] if np.array_equal(a, b, equal_nan=True) else [path]
    if isinstance(a, float) and isinstance(b, float) and np.isnan(a) and np.isnan(b):
        return []
    return [] if a == b else [path]


def k1():
    """Full pytest after today's patches (coherence retie, Mode F B4 / conv, dp6 C2 / fc-derived, aud scripts)."""
    log = lg("K1_pytest.log")
    with open(log, "w", encoding="utf-8") as f:
        subprocess.run([os.path.join(ROOT, ".venv", "Scripts", "python.exe"), "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT,
                       env={k: v for k, v in os.environ.items() if k not in ("OMP_NUM_THREADS", "MKL_NUM_THREADS")})   # golden hashes are thread-count sensitive (queue sets 8)
    tail = open(log, encoding="utf-8", errors="replace").read().strip().splitlines()[-1]
    bad = re.search(r"(\d+) (failed|error)", tail)
    return ("FAIL" if bad or "passed" not in tail else "PASS"), tail, \
        "FAIL: open K1_pytest.log, fix each failing test's root cause (or the patch that broke it, backups in the session scratchpad *_before*.py) before any freeze; rerun K1." \
        if bad or "passed" not in tail else "none: suite green."


def k2():
    """Defaults bit-for-bit vs git HEAD: (a) modeF_global.train + predict with default kwargs on fake rows, same seed;
    (b) dp6_gefs.preds for the shipped DP6 arms A and G on the 2019 judge rows (current code vs HEAD code with HEAD modeF_global)."""
    import torch, test_modeF_global as T
    from tempest.forecast import modeF_global as mg
    hm = head_module("tempest/forecast/modeF_global.py", "modeF_global_HEAD")
    r = T.fake_rows(1500)
    kw = dict(width=16, depth=2, epochs=1, device="cpu", log=lambda *_: None, seed=0)
    ca = mg.train(r, os.path.join(Q3, "ref", "k2_cur.pt"), **kw); cb = hm.train(r, os.path.join(Q3, "ref", "k2_head.pt"), **kw)
    d = same(ca, cb)
    X = mg.inputs(r) if hasattr(mg, "inputs") else None
    if X is not None:
        pa, pb = mg.predict(ca, X), hm.predict(cb, X)
        d += [f"predict[{i}]" for i in range(2) if not np.array_equal(pa[i], pb[i])]
    lines = [f"(a) modeF_global train+predict default vs HEAD: {'identical' if not d else 'DIFF ' + ', '.join(d[:8])}"]
    # (b) dp6 preds, HEAD dp6 bound to HEAD modeF_global
    import dp6_gefs as cur
    pkg = sys.modules["tempest.forecast"]
    keep = sys.modules["tempest.forecast.modeF_global"]
    sys.modules["tempest.forecast.modeF_global"] = hm; pkg.modeF_global = hm
    try:
        hd = head_module("scripts/global/dp6_gefs.py", "dp6_gefs_HEAD")
    finally:
        sys.modules["tempest.forecast.modeF_global"] = keep; pkg.modeF_global = keep
    for k in ("ROOT", "GEFS", "ROWS", "OUTD"):             # HEAD copy lives in q3/ref: point its paths at the repo
        setattr(hd, k, getattr(cur, k))
    z = np.load(cur.ROWS); te = z["year"] == 2019
    base = {k: v[te] for k, v in z.items()}
    db = []
    for arm in ("A", "G"):
        if not os.path.exists(cur.arm_path(arm)):
            lines.append(f"(b) arm {arm}: no checkpoint, skipped"); continue
        rr = dict(base)
        if arm == "G":
            rr["fc"] = rr["fc_lag"]
        (m1, s1), (m2, s2) = cur.preds(arm, dict(rr)), hd.preds(arm, dict(rr))
        e = max(np.abs(m1 - m2).max(), np.abs(s1 - s2).max())
        db.append(e); lines.append(f"(b) dp6 preds arm {arm} current vs HEAD on 2019 rows: max |diff| = {e:.3g}")
    ok = not d and all(e == 0 for e in db)
    open(lg("K2.log"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return ("PASS" if ok else "FAIL"), "; ".join(lines), \
        "none: default paths unchanged since the last commit." if ok else \
        "FAIL: an uncommitted patch changed a default path (HARD LOCK 'defaults bit-for-bit'). Diff the file vs `git show HEAD:<file>` and the scratchpad *_before*.py backups; make the new logic opt-in; rerun K2. Do NOT freeze."


def k3():
    """Bench output integrity for the freeze candidates: shapes, finite share on DEV 2022-23 rows, physical ranges, non-zero spread."""
    import pandas as pd
    c = pd.read_csv(os.path.join(RB_DIR, "dev_cases.csv")); dev = c.year.isin([2022, 2023]).to_numpy()
    names = ["gx22k_tfade3", "gx22k_tfade3_s100", "gx22k_tfade3_s200", "s2_gx19b_i17c", "s2_gx19b_i17c_s100", "s2_gx19b_i17c_s200",
             "gx22tp2_s100", "gx22tp2_s200"]
    lines, bad = [], []
    for n in names:
        f = os.path.join(RB_DIR, n + ".npz")
        if not os.path.exists(f):
            lines.append(f"{n}: missing (not benched yet)"); continue
        z = np.load(f); assert list(z["case"]) == c.case.tolist(), n
        for v, (lo, hi) in {"u": (-150, 150), "v": (-150, 150), "T": (150, 330)}.items():
            x = z[v][dev].astype(float); fin = np.isfinite(x).mean()
            rng_ok = np.nanmin(x) >= lo and np.nanmax(x) <= hi
            sp = np.nanmean(np.nanstd(x, 1)); probs = []
            if x.shape[1:] != (100, 44): probs.append(f"shape {x.shape}")
            if fin < 0.95: probs.append(f"finite {fin:.3f}")
            if not rng_ok: probs.append(f"range [{np.nanmin(x):.1f}, {np.nanmax(x):.1f}]")
            if not sp > 0: probs.append("zero spread")
            lines.append(f"{n} {v}: finite {fin:.4f} range [{np.nanmin(x):.1f}, {np.nanmax(x):.1f}] mean spread {sp:.2f} {'OK' if not probs else 'BAD ' + ', '.join(probs)}")
            if probs: bad.append(f"{n} {v}")
    open(lg("K3.log"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return ("FAIL" if bad else "PASS"), f"{len(bad)} bad var x arm: {', '.join(bad) or 'none'}", \
        "none: candidate ensembles are well formed." if not bad else \
        "FAIL: rebench the bad arm with the same command as its chain script (new --model-out tag, never overwrite), then rerun K3 and every score that used it."


LOCK_TOKENS = ["locked_2024_26", "nexrad_nvw_t3", "TEMPEST_FINAL_GLOBAL=1", "--confirm-test", "gruan_cookie", "dl_gruan/", "2025-11", "2025-12",
               "year == 2024", "isin([2024", "2026-01", "--confirm "]


def k4():
    """Lock scan of everything changed since HEAD (modified + new files in scripts/, tempest*/, tests/, data/kit/rebuild/*.sh)."""
    st = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all", "--", "scripts", "tempest", "tempest_weather", "tempest_arknet", "tests",
                         "data/kit/rebuild"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    files = [l[3:].strip('"') for l in st if l[3:].endswith((".py", ".sh"))]
    hits, guards = [], []
    for f in files:
        if f.endswith("q3_kinks.py"):
            continue
        try:
            new = open(os.path.join(ROOT, f), encoding="utf-8", errors="replace").read().splitlines()
        except OSError:
            continue
        old = subprocess.run(["git", "show", f"HEAD:{f}"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.splitlines()
        added = set(new) - set(old)                    # only lines this session's changes added
        for l in added:
            for t in LOCK_TOKENS:
                if t in l:                              # an assert/raise that enforces the lock is a guard, not a breach
                    (guards if re.match(r"\s*(assert|raise|if .*raise)", l) else hits).append(f"{f}: {t!r}: {l.strip()[:120]}")
    open(lg("K4.log"), "w", encoding="utf-8").write(f"{len(files)} changed files scanned\nBREACH candidates:\n" + "\n".join(hits)
                                                              + "\nguards (assert/raise keeping a lock, fine):\n" + "\n".join(guards) + "\n")
    return ("FAIL" if hits else "PASS"), f"{len(files)} changed files, {len(hits)} breach-candidate lines, {len(guards)} guard lines", \
        "none: no added line touches a locked path or year." if not hits else \
        "FAIL: read K4.log; each hit is either a guard/assert that keeps the lock (fine: note it) or a real breach (stop, revert that line to opt-out, and say so in the handover). Never score or read the locked data to 'check'."


def k5():
    """Logging completeness: every 0m* id in MASTER_PLAN §7 has a REBUILD_LOCAL_EXPERIMENTS section and a To-do line."""
    mp = open(os.path.join(ROOT, "docs", "plans", "MASTER_PLAN.md"), encoding="utf-8").read()
    rb = open(os.path.join(ROOT, "docs", "results", "REBUILD_LOCAL_EXPERIMENTS.md"), encoding="utf-8").read()
    td = open(os.path.join(ROOT, "To-do-Concise.md"), encoding="utf-8").read()
    ids = re.findall(rf"^\| ({IDS}[0-9a-z]) \|", mp, re.M)
    miss = [f"{i}: {'REBUILD ' if not re.search(rf'^## {i}\b', rb, re.M) else ''}{'To-do' if i not in td else ''}".strip() for i in ids]
    miss = [m for m in miss if not m.endswith(":")]
    open(lg("K5.log"), "w", encoding="utf-8").write(f"{len(ids)} ids: {' '.join(ids)}\nmissing:\n" + "\n".join(miss) + "\n")
    return ("FAIL" if miss else "PASS"), f"{len(ids)} {IDS}* ids, {len(miss)} incomplete: {'; '.join(miss[:6])}", \
        "none: logging complete." if not miss else \
        "FAIL: add the missing REBUILD section (## <id>: title, rule, result) / To-do '- [x] <id> ...' line from the §7 row text; no numbers invented."


def k6():
    """AUD-105 decision robustness: X6 split-half replication of gx22tp2 vs gx22k_tfade3 (seed pairs 100, 200)."""
    out, verdicts = [], []
    for s in ("s100", "s200"):
        a, b = f"gx22tp2_{s}", f"gx22k_tfade3_{s}"
        if not os.path.exists(os.path.join(RB_DIR, a + ".npz")):
            out.append(f"{a}: not benched"); continue
        p = subprocess.run([sys.executable, "-W", "ignore", os.path.join(ROOT, "scripts", "global", "aud_spacex_dev.py"), "X6", "--arms", a, b],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONPATH": ROOT, "PYTHONIOENCODING": "utf-8"})
        out.append(p.stdout + p.stderr[-2000:]); v = [l for l in p.stdout.splitlines() if l.startswith("X6 ")]
        verdicts.append(f"{s}: {v[-1] if v else 'no verdict (see log)'}")
    open(lg("K6.log"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    if not verdicts:
        return "SKIP", "gx22tp2 not benched", "rerun K6 after data/kit/rebuild/chain_GX22tp2.log says 'GX22tp2 all scored'."
    wins0 = all(": 0/0 " in v for v in verdicts)
    ok = all("PASS" in v for v in verdicts)
    act = ("gx22tp2 has no cell better than gx22k on full DEV: AUD-105 retrain adds nothing -> keep v1 (gx22k_tfade3) unless the GX22tp2 ADOPT rule in exp_GX22tp2_s*_devvs.log says otherwise." if wins0 else
           "gx22tp2 wins replicate in all halves on both seeds: supports ADOPT if the 0mg ADOPT rule (exp_GX22tp2_s*_devvs.log) also passes; record in the 0mg row." if ok else
           "gx22tp2 wins do not replicate on both seeds: treat its gain as noise; keep v1 unless the 0mg ADOPT rule clearly passes, and note this in the 0mg row.")
    return ("PASS" if ok and not wins0 else "FAIL"), " | ".join(verdicts), act


def k7():
    """Queue health: every job in the bag queues ended with a verdict, no 'failed' lines, guard waits counted."""
    if not os.path.exists(QLOG):
        return "SKIP", "no queue log", "start data/kit/rebuild/run_bag_queue.sh"
    t = open(QLOG, encoding="utf-8").read().splitlines()
    fails = [l for l in t if "failed" in l]; waits = sum("guard wait" in l for l in t)
    done = {k: any(k in l for l in t) for k in ("queue done", "queue2 done", "queue3 done")}
    s = f"{len(t)} lines, failed lines {len(fails)}, guard waits {waits}, " + ", ".join(f"{k}: {'yes' if v else 'no'}" for k, v in done.items())
    return ("FAIL" if fails else "PASS"), s, ("FAIL: for each 'failed train/judge <tag>' open data/kit/rebuild/train_dp6_G<tag>.log or judge_G<tag>.log, "
                                             "fix the cause, rerun that tag ALONE with a new tag suffix (never overwrite)." if fails else
                                             "none; if a queue is not done, it is still running or was killed: check `ps -ef | grep run_bag_queue`.")


def _defaults(src):
    """{qualified function name: {arg: default source}} and {module dict name: {key: value source}} for one file's source."""
    import ast
    t = ast.parse(src); fn, dicts = {}, {}
    def walk(node, pre):
        for c in ast.iter_child_nodes(node):
            if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef)):
                a = c.args; pos = a.posonlyargs + a.args
                d = {x.arg: ast.unparse(v) for x, v in zip(pos[len(pos) - len(a.defaults):], a.defaults)}
                d.update({x.arg: ast.unparse(v) for x, v in zip(a.kwonlyargs, a.kw_defaults) if v is not None})
                d.update({x.arg: "<required>" for x in pos[:len(pos) - len(a.defaults)]})
                d.update({x.arg: "<required>" for x, v in zip(a.kwonlyargs, a.kw_defaults) if v is None})
                fn[pre + c.name] = d; walk(c, pre + c.name + ".")
            elif isinstance(c, ast.ClassDef):
                walk(c, pre + c.name + ".")
            elif isinstance(c, ast.Assign) and not pre and isinstance(c.value, ast.Dict) and len(c.targets) == 1 and isinstance(c.targets[0], ast.Name) \
                    and c.targets[0].id.isupper():
                dicts[c.targets[0].id] = {ast.unparse(k): ast.unparse(v) for k, v in zip(c.value.keys, c.value.values) if k is not None}
    walk(t, ""); return fn, dicts


OFF = {"None", "False", "0", "0.0", "''", '""', "()", "<required>"}


def k8():
    """Defaults unchanged (static): in every changed library file (tempest*/), no existing argument default or UPPER-case module dict value
    differs from git HEAD, and every NEW argument / dict key defaults to an off value (None/False/0/''); non-off new defaults are listed for review."""
    st = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all", "--", "tempest", "tempest_weather", "tempest_arknet", "tempest_weather_v2"],
                        cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    files = [l[3:].strip('"') for l in st if l[3:].endswith(".py") and l[:2].strip() != "D"]
    changed, review, lines = [], [], []
    for f in files:
        new = open(os.path.join(ROOT, f), encoding="utf-8").read()
        old = subprocess.run(["git", "show", f"HEAD:{f}"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout
        (nf, nd), (of, od) = _defaults(new), (_defaults(old) if old else ({}, {}))
        for q, d in nf.items():
            for a, v in d.items():
                if q in of and a in of[q] and of[q][a] != v:
                    changed.append(f"{f}: {q}({a}) {of[q][a]} -> {v}")
                elif (q not in of or a not in of[q]) and v not in OFF and q in of:
                    review.append(f"{f}: {q}(+{a}={v})")
        for n, d in nd.items():
            for k, v in d.items():
                if n in od and k in od[n] and od[n][k] != v:
                    changed.append(f"{f}: {n}[{k}] {od[n][k]} -> {v}")
                elif n in od and k not in od[n] and v not in OFF:
                    review.append(f"{f}: {n}[+{k}]={v}")
        lines.append(f"{f}: {len(nf)} functions")
    open(lg("K8.log"), "w", encoding="utf-8").write(f"{len(files)} changed library files\n" + "\n".join(lines) + "\nCHANGED existing defaults:\n"
                                                    + "\n".join(changed) + "\nREVIEW (new arg/key in an existing function/dict with a non-off default):\n" + "\n".join(review) + "\n")
    return ("FAIL" if changed else "PASS"), f"{len(files)} files, {len(changed)} changed defaults, {len(review)} new non-off defaults to review", \
        "none (read the REVIEW list in K8.log: each must be inert unless its opt-in switch is set)." if not changed else \
        "FAIL: each CHANGED line flips a default; revert it to opt-in or record the user's OK for the flip."


def k9():
    """Shipped artefacts untouched: sha256[:16] of every file in docs/plans/FREEZE_CHECKLIST_DRAFT.md §1 matches the recorded prefix."""
    import hashlib
    txt = open(os.path.join(ROOT, "docs", "plans", "FREEZE_CHECKLIST_DRAFT.md"), encoding="utf-8").read()
    rows = re.findall(r"^\| (models/\S+)[^|]*\| ([0-9a-f]{16}) \|", txt, re.M)
    bad, lines = [], []
    for f, h in rows:
        p = os.path.join(ROOT, f)
        if not os.path.exists(p):
            bad.append(f"{f}: missing"); continue
        d = hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
        lines.append(f"{f}: {d} {'OK' if d == h else 'DIFFERS (recorded ' + h + ')'}")
        if d != h: bad.append(f)
    open(lg("K9.log"), "w", encoding="utf-8").write("\n".join(lines + ["BAD:"] + bad) + "\n")
    return ("FAIL" if bad or not rows else "PASS"), f"{len(rows)} artefacts, {len(bad)} differ/missing: {', '.join(bad[:4])}", \
        "none: shipped bundles are the recorded bytes." if not bad and rows else "FAIL: a shipped artefact changed: find which job wrote it (never overwrite bundles), restore from backup, record it."


PII = [r"[A-Za-z0-9._%+-]+@(?!anthropic\.com)[A-Za-z0-9.-]+\.(?:edu|com|org|net)\b", r"@tamu\b", r"(?i)\bnetid\s*[:=]\s*\w", r"(?i)^\s*co-authored-by:\s*\S",
       r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{8,}", r"ghp_[A-Za-z0-9]{20,}", r"hf_[A-Za-z0-9]{20,}", r"AKIA[0-9A-Z]{16}"]


def k10():
    """Secret / personal-data scan of every changed or new text file (code, docs, shell) since HEAD: e-mail addresses, NetID, tokens, attribution lines."""
    st = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    files = [l[3:].strip('"') for l in st if l[3:].strip('"').endswith((".py", ".sh", ".md", ".txt", ".json", ".yml", ".yaml", ".toml", ".cfg"))
             and l[:2].strip() != "D" and not l[3:].startswith(("data/raw", "models/"))]
    hits = []
    for f in files:
        try:
            if os.path.getsize(os.path.join(ROOT, f)) > 5e6: continue
            txt = open(os.path.join(ROOT, f), encoding="utf-8", errors="replace").read().splitlines()
        except OSError:
            continue
        for n, l in enumerate(txt, 1):
            for pat in PII:
                if re.search(pat, l) and "PII = [" not in l:
                    hits.append(f"{f}:{n}: {pat[:24]}: {l.strip()[:100]}")
    open(lg("K10.log"), "w", encoding="utf-8").write(f"{len(files)} files scanned\n" + "\n".join(hits) + "\n")
    return ("FAIL" if hits else "PASS"), f"{len(files)} files, {len(hits)} hits", \
        "none: no personal data or secret in the uncommitted work." if not hits else "FAIL: read K10.log; remove each real hit before any commit (false positives: note them)."


CHECKS = {"K1": k1, "K2": k2, "K3": k3, "K4": k4, "K5": k5, "K6": k6, "K7": k7, "K8": k8, "K9": k9, "K10": k10}


def run(ids):
    for i in ids:
        t0 = datetime.datetime.now()
        try:
            st, summ, act = CHECKS[i]()
        except Exception as e:                          # a crashed check is a FAIL with its error, never silent
            import traceback
            open(lg(f"{i}_error.log"), "w", encoding="utf-8").write(traceback.format_exc())
            st, summ, act = "FAIL", f"check crashed: {type(e).__name__}: {e}"[:300], f"read q3/{i}_error.log; fix the check (not the data) and rerun {i}."
        rec = dict(id=i, time=t0.isoformat(timespec="seconds"), minutes=round((datetime.datetime.now() - t0).total_seconds() / 60, 1),
                   status=st, summary=summ, next_action=act, doc=(CHECKS[i].__doc__ or "").strip().replace("\n", " "))
        with open(lg("results.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"{i} {st}: {summ}")


def report():
    rows = {}
    p = lg("results.jsonl")
    for l in (open(p, encoding="utf-8") if os.path.exists(p) else []):
        r = json.loads(l); rows[r["id"]] = r                   # latest record per check wins
    md = ["# Q3 report (latest status of each check)", "", "| id | when | status | summary | what to do |", "|---|---|---|---|---|"]
    for i in CHECKS:
        r = rows.get(i)
        md.append(f"| {i} | {r['time'] if r else '-'} | {r['status'] if r else 'NOT RUN'} | {(r['summary'] if r else '').replace('|', '/')} | "
                  f"{(r['next_action'] if r else 'run it').replace('|', '/')} |")
    md += ["", "## Queue verdicts (data/kit/rebuild/queue_bag_2026-12-11.log)", "", "```"]
    md += open(QLOG, encoding="utf-8").read().splitlines() if os.path.exists(QLOG) else ["(no queue log)"]
    md += ["```", "", "How to act on each queue verdict: see README_Q3.md section 3."]
    open(lg("REPORT.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


def selfcheck():
    import torch
    assert same({"a": torch.ones(2), "b": [1, np.nan]}, {"a": torch.ones(2), "b": [1, np.nan]}) == []
    assert same({"a": torch.ones(2)}, {"a": torch.zeros(2)}) == ["ck.a"]
    f, d = _defaults("X = {'a': True}\ndef g(a, b=1, *, c=None):\n    pass\nclass K:\n    def m(self, z=2): pass\n")
    assert f == {"g": {"b": "1", "c": "None", "a": "<required>"}, "K.m": {"z": "2", "self": "<required>"}} and d == {"X": {"'a'": "True"}}, (f, d)


if __name__ == "__main__":
    selfcheck()
    a = sys.argv[1:]
    if a == ["report"]:
        report()
    elif a and all(x in CHECKS for x in a):
        run(a)
    else:
        sys.exit(__doc__)
